# 阶段 1 详细方案：API 自动化框架 + CLI（`backend/`）

## Context

阶段 0 已经交付待测系统 `sut/`：9 个接口、`reject_99` 缺陷开关、docker-compose（mysql + sut）和 CI 的 `sut-test`。按总体方案（`docs/MVP总体方案.md`），阶段 1 要做平台本身的第一层：
- 用 MySQL 保存服务、接口、模块、用例和运行结果。
- 自己写一个数据驱动的执行引擎。
- 用 YAML 导入、导出用例；从 OpenAPI 导入接口。
- 提供 `qp` CLI，供本地和 CI 使用。

后面的阶段都建在这一层上：阶段 2 的助手调用 `runner.run` 和用例模型，阶段 3 的评测靠 `--base-url` 和执行结果，阶段 4 的实时进度接在 `on_progress` 上。所以阶段 1 要把数据模型、用例字段约定、运行语义和 CLI 契约定下来。

本方案补全总体方案留下的细节：表结构、引擎各模块的规则、YAML 格式、CLI 输出和退出码、种子用例、测试清单和 CI，最后给出按 TDD 排的提交顺序。

已和你确认的决定：
- `qp import` **默认不删除**：按 UUID 新增或更新，模块里有、但 YAML 里没有的用例保留，排在文件里的用例之后。加 `--prune` 才删除它们，让模块和文件完全一致。

沿用阶段 0 的做法（与总体方案略有出入，在此说明）：
- 测试库地址用环境变量 `QP_TEST_DATABASE_URL`，默认值指向 `qp_test`，不再单独建 `.env.test`。阶段 0 用的就是 `SUT_TEST_DATABASE_URL`，两边保持一致。
- `qp_test`、`qp_eval` 库在阶段 0 的 init SQL 里已经建好，阶段 1 不需要删卷重建。

## 1. 工程结构与依赖

```
backend/
  pyproject.toml  uv.lock  alembic.ini  README.md
  qp/
    config.py            # pydantic-settings，前缀 QP_：QP_DATABASE_URL、QP_HTTP_TIMEOUT
    cli.py               # Typer 入口，[project.scripts] qp = "qp.cli:app"
    db/
      base.py  session.py  models.py  types.py   # JsonText 类型
      migrations/        # Alembic（async env.py），versions/0001_initial.py
    engine/
      models.py          # CaseSpec、Assertion、ExtractRule、CaseOutcome 等 Pydantic 模型
      jsonpath.py  render.py  assertions.py  http.py  runner.py
    io/
      cases_yaml.py      # YAML 解析、校验、导入、导出、UUID 回写
      openapi.py         # $ref 展开、endpoint/module 同步
    output/
      console.py         # rich 渲染（run 和 report show 共用）
      junit.py           # JUnit XML
  tests/
    conftest.py
    unit/                # 纯函数和 respx 测试，不连库
    db/                  # 连 qp_test
    e2e/                 # 标记 e2e，需要真实 SUT
cases/account.yaml  cases/order.yaml
ci/canary.yaml  ci/check_canary.py
```

- 依赖：sqlalchemy[asyncio]、asyncmy、cryptography、alembic、httpx、typer、rich、pydantic、pydantic-settings、ruamel.yaml。开发依赖：pytest、pytest-asyncio、respx、ruff。FastAPI 到阶段 4 再加。
- ruff 配置、pytest-asyncio 的 session 级事件循环都照抄 `sut/pyproject.toml`。
- 数据库连接沿用 `sut/sut/main.py` 里的处理：连本机或 compose 主机、且 URL 没有查询参数时，设 `allow_public_key_retrieval=True`。两个项目各自独立，这段代码复制一份到 `qp/db/session.py`。
- 用 ruamel.yaml 而不用 PyYAML，因为导入时要把生成的 UUID 回写到 YAML，ruamel 的 round-trip 模式能保留注释、顺序和格式。
- 命令都在 `backend/` 下执行。从仓库根目录运行时用 `uv run --project backend qp ...`，YAML 路径相对于当前目录。

## 2. 数据模型（`qp` 库，Alembic 初始迁移）

| 表 | 字段 | 约束和索引 |
|---|---|---|
| `service` | id BIGINT、name VARCHAR(64)、base_url VARCHAR(512)、openapi_url VARCHAR(512) NULL、openapi_spec、common_headers、created_at、updated_at | UNIQUE(name) |
| `endpoint` | id、service_id、method VARCHAR(10)、path VARCHAR(512)、tag VARCHAR(64) NULL、summary VARCHAR(255) NULL、spec、is_deleted BOOL、时间戳 | UNIQUE(service_id, method, path) |
| `module` | id、service_id、name VARCHAR(64)、时间戳 | UNIQUE(service_id, name) |
| `test_case` | id CHAR(36)（UUID）、module_id、position INT、title VARCHAR(255)、method、path、path_params、query、headers、body_type ENUM(none,json)、body、extract、assertions、notes TEXT NULL、时间戳 | INDEX(module_id, position) |
| `test_run` | id BIGINT、module_id、scope ENUM(single,from,module)、start_case_id CHAR(36) NULL、status ENUM(running,finished,error)、base_url、run_vars_seed、total/passed/failed/skipped/errored INT、is_report BOOL、error TEXT NULL、started_at、finished_at NULL | INDEX(module_id, is_report, id) |
| `case_result` | id BIGINT、run_id、case_id CHAR(36)、position、status ENUM(pass,fail,skip,error)、case_snapshot、request、response NULL、assertion_results、extracted、missing_vars、duration_ms INT NULL、error TEXT NULL、created_at | FK(run_id) ON DELETE CASCADE；INDEX(run_id, position) |

- **JSON 字段一律用自定义类型 `JsonText`**（LONGTEXT，`json.dumps(ensure_ascii=False)`），不用 MySQL 原生 JSON。原因是 MySQL 的 JSON 类型会按自己的规则重排对象的键，导出的 YAML、保存的响应体顺序都会被打乱。阶段 1 不需要在 SQL 里查询 JSON 内容。
- `case_result.case_id` **不设外键**：用例被删除（`--prune`）后，历史结果靠 `case_snapshot` 仍然完整。
- position 只建普通索引，不加唯一约束，避免重排时临时冲突；连续性由导入代码保证（每次写入后按 0..n-1 重新编号）。
- 时间统一存 UTC 的 DATETIME(6)，由应用写入。
- `run_vars_seed` 保存运行开始时预置的变量，阶段 1 只有 `{"run_id": "<12 位 hex>"}`。run_id 用随机值而不用自增 id，这样本地库被清空后重跑，`user-{{run_id}}@example.org` 也不会和 SUT 里的旧账号冲突。
- `test_run` 多存一列 `base_url`，记录这次运行实际请求的地址（`--base-url` 覆盖后的值），阶段 3 对比结果时要用。
- 有一个迁移一致性测试：用 Alembic 的 `compare_metadata` 比较 ORM 模型和迁移后的库，差异必须为空。

## 3. 用例模型与 YAML 格式

### YAML 文件

```yaml
service: shop
module: order
cases:
  - id: 6f1c2a0e-...            # 没有就由 import 生成并回写
    title: 下单 quantity=1 返回 201
    method: POST
    path: /orders
    headers:
      Authorization: Bearer {{token}}
    body: {product: book, quantity: 1}
    assertions:
      - {type: status_eq, expected: 201}
      - {type: json_eq, path: data.quantity, expected: 1}
      - {type: json_exists, path: data.id}
    extract:
      - {var: order_id, path: data.id, required: true}
    notes: 数量下边界
```

- 字段和 `test_case` 表一一对应，可省略的有：`path_params`、`query`、`headers`（默认 `{}`），`extract`、`notes`。
- `body_type` 一般不写：写了 `body` 就是 json，没写就是 none。需要发送 JSON `null` 时显式写 `body_type: json`。
- YAML 里的顺序就是 position。

### 校验（Pydantic `CaseSpec`，导入时做，不合法就整个文件不写入）
- method 限定为 GET/POST/PUT/PATCH/DELETE。
- path 里的 `{name}` 占位符必须和 `path_params` 的键完全一致，多了少了都报错。
- 断言是按 `type` 区分的联合类型：`status_eq{expected:int}`、`json_eq{path, expected}`、`json_exists{path}`、`json_not_exists{path}`；path 先按 jsonpath 语法解析一次，写错直接报。
- 提取规则 `{var, path, required=false}`，var 必须是标识符，不能叫 `run_id`。
- 报错信息带位置，如 `cases[3].assertions[0].type: ...`，CLI 以退出码 2 结束。

## 4. 引擎 `qp/engine/`

### jsonpath
- 语法：点号分隔的键加 `[n]` 下标，如 `data.items[0].id`；`[-1]` 取最后一个；键里有点号或特殊字符时写 `["a.b"]`；空字符串表示整个响应体。
- `resolve(doc, path)` 返回值或哨兵 `MISSING`，**「缺失」和「值为 null」严格区分**：键不存在、下标越界、对非对象取键、对非数组取下标，都是 MISSING。
- `parse(path)` 单独暴露，导入校验也用它。

### render
- 占位符正则 `\{\{\s*([A-Za-z_]\w*)\s*\}\}`。
- 字符串**整体**就是一个占位符时，替换为变量的原始值，保留类型（int、bool、null、对象都保留）。
- 否则按字符串插值：字符串直接拼接，其他类型用 JSON 写法（`true`、`null`、`1`），避免出现 Python 的 `True`。
- 递归处理 dict 和 list 的**值**，键不渲染；非字符串标量原样返回。
- 返回 `(rendered, missing: set[str])`。缺失的占位符保留原文，便于在结果里查看。

### assertions
- `evaluate(assertion, status, body) -> AssertionResult{type, path, expected, actual, missing, passed, message}`。
- `json_eq` 是**完整相等**，不做子集匹配（修正前司框架 §9-7）。比较时 bool 和数字不互相相等（`True != 1`），int 和 float 按数值比较（JSON 本来就不区分），对象和数组递归比较。
- `json_exists` 只看路径能否取到，值为 `null`、`0`、`false`、`""` 都算存在（修正 §9-6）。
- 响应不是 JSON 时，`json_*` 断言都判失败，actual 记为 `<non-JSON response>`；`json_not_exists` 也判失败，因为无法确认。响应体为空（如 204）也按这条处理，这类接口只断言 `status_eq`。

### http
- `build_request(case, base_url, common_headers, vars)`：
  1. 先合并请求头：服务的 common_headers 加上用例的 headers，用例里值为 `null` 的头直接去掉；头名按大小写不敏感合并。
  2. 再渲染 path_params、query、headers、body 和断言里的 expected，汇总缺失变量。被去掉的头不参与渲染，所以不会因它导致跳过。
  3. path 参数渲染后必须是字符串或数字，URL 编码后填进 path；query 的值可以是标量或标量列表，`null` 表示不发送；头的值渲染后转成字符串，渲染出对象或数组就是用例错误。
- `send(client, request)`：用 `httpx.AsyncClient` 发请求，超时默认 10 秒（`QP_HTTP_TIMEOUT`）。响应体为空时 body 记为 `None`；能按 JSON 解析就存解析结果，否则存文本。
- 保存时截断：响应体序列化后超过 64 KiB 就存截断后的文本并标记 `body_truncated: true`。断言和提取始终用内存里的完整响应。响应头的键转成小写。
- 请求记录里保存合并、渲染后的请求头（包括 token）。演示环境不脱敏，README 写明。

### runner
`runner.run(session_factory, *, module_id=None, scope, case_id=None, on_progress=None, base_url=None, client=None) -> RunSummary`

内部分两层，便于分别测试：
- `execute_case(case, vars, ctx) -> CaseOutcome`：单条用例，不碰数据库，用 respx 测。
- `run(...)`：读快照、建 test_run、逐条执行、写 case_result、汇总。

单条用例的规则：
1. 渲染，有缺失变量时：批量运行（from、module）记为 **skip**，写明缺哪些变量，不发请求；单条运行记为 **error**，信息提示「单条运行只有 run_id，可用 `--from` 从上游用例开始」。
2. 发请求。连接失败、超时、渲染出的值类型不合法，记为 **error**，批量运行继续执行后面的用例。
3. 逐条断言（不短路，每条都给出结果）。
4. 全部断言通过后才做提取。required 字段缺失时用例记为 **fail**，信息注明路径；这时这条用例的所有提取都不写入变量表。非 required 的字段缺失就跳过这个变量。
5. 状态优先级：error > skip > fail > pass。没有断言的用例，请求成功就是 pass。

运行级的规则：
- **快照**：开始时按 position 一次读出选中的用例和服务配置（base_url、common_headers），之后不再读 test_case。每条结果的 `case_snapshot` 存它执行时的完整用例。
- **范围**：`module` 是整个模块；`from` 是同模块中 position ≥ 起始用例的部分；`single` 只有一条，模块从用例推出。`is_report` 只在 module 范围为真。
- **变量表**：一次运行共用一个 dict，预置 `run_id`，任何后续用例都能读，同名时后写的覆盖（修正 §9-3）。
- **每条用例执行完立即提交**一次 case_result 并调用 `on_progress`（修正 §9-4：进程中途退出，已执行的结果仍在库里）。`total` 在开始时就写入，阶段 4 的进度条用 `已完成条数 ÷ total`。
- **汇总**：通过率 = passed ÷ total，跳过和出错的都算在分母里。正常结束 status=finished；runner 自身抛出意外异常时，把 status 置为 error、写入 error 信息再向上抛。

## 5. 用例导入导出 `qp/io/cases_yaml.py`

- `qp import <file>...`：每个文件一个事务。
  - service 必须已存在（`qp service add` 建立）；module 不存在就创建，所以 `ci/canary.yaml` 里的 `canary` 模块不需要对应 OpenAPI 的 tag。
  - 按 UUID 新增或更新。UUID 已属于其他模块时报错，不悄悄移动。
  - 文件里的用例按顺序占 position 0..n-1；默认情况下，模块里有、文件里没有的用例保持原来的相对顺序，排在后面。`--prune` 时删除这些用例。
  - method + path 在该服务的 endpoint 里找不到时，只打印警告，不阻止导入。
  - 没有 id 的用例生成 UUID，在**数据库事务提交成功后**用 ruamel 回写到原文件；`--no-write-back` 关闭回写。
  - 打印汇总：「order：新增 2、更新 9、保留 1、删除 0」。`--dry-run` 只打印，不写库也不回写。
- `qp export --module order [--service shop] [-o file]`：按 position 输出同样格式的 YAML，默认写到标准输出。空字段省略，导出后再导入不应产生任何变化（有往返测试）。
- 模块名在多个服务里重名时，`--service` 必填；只有一个服务时可省略。`run`、`report` 同样处理。

## 6. 服务与 OpenAPI 导入 `qp/io/openapi.py`

- `qp service add --name shop --base-url http://127.0.0.1:8001 --openapi-url http://127.0.0.1:8001/openapi.json [--header K=V ...]`
  - 也可以用 `--openapi-file path.json`，测试和离线时使用。
  - 同名服务已存在就更新 base_url、common_headers 并重新同步接口，所以同一条命令重复执行是安全的。
- 同步规则：
  - 每个 operation 按「method + path」更新或插入 endpoint；新文档里没有的 endpoint 置 `is_deleted=1`，重新出现时恢复为 0。
  - `spec` 存这个 operation，其中 `#/components/...` 的 `$ref` 全部展开（遇到循环引用保留 `$ref` 不再展开），这样阶段 2 的助手用 `get_endpoint_spec` 拿到的是自包含的定义。完整文档存在 `service.openapi_spec`。
  - 按每个 operation 的第一个 tag 建 module（已存在不重复建），没有 tag 的归到 `default`。tag 消失时不删除 module。
- `qp service list` 列出服务、接口数和模块。
- 对 SUT 的结果应当是 9 个 endpoint、`account` 和 `order` 两个模块（`/healthz` 不在文档里，不会多出模块）。

## 7. CLI

| 命令 | 说明 |
|---|---|
| `qp service add / list` | 见第 6 节 |
| `qp import <files...> [--prune] [--dry-run] [--no-write-back]` | 见第 5 节 |
| `qp export --module M [--service S] [-o file]` | 见第 5 节 |
| `qp run --module M` | 整个模块，is_report 为真 |
| `qp run --case <uuid>` | 单条 |
| `qp run --module M --from <uuid>` | 从这条到模块末尾；uuid 不属于该模块时报错 |
| `qp run ... --base-url URL --junit PATH` | 覆盖基础地址；输出 JUnit XML |
| `qp report list --module M [--limit 20]` | 只列 is_report 的运行：id、时间、base_url、通过率和各项计数 |
| `qp report show [RUN_ID] [--module M]` | 不给 id 时显示该模块最近一次报告；给 id 时任何范围的运行都能看 |

- **rich 输出**：每执行完一条打印一行，如 `PASS  [3] 登录（85 ms）`。失败的展开一张表，列出每条断言的类型、路径、预期和实际值；跳过的列出缺失变量；提取失败写明路径；出错的写错误信息。最后打印汇总行「通过率 33%（1/3）｜共 3 条，失败 1 条，跳过 1 条，出错 0 条」和 run id。`report show` 复用同一套渲染，数据来自 case_result。
- **退出码**：全部通过为 0；有 fail 或 skip、但没有 error 为 1；有任何 error、runner 异常，或者命令本身出错（库连不上、模块不存在、YAML 不合法）为 2。
- **JUnit XML**（标准库 `xml.etree`）：一个 testsuite 对应一次运行，名字是模块名；testcase 的 name 是 `[position] title`，classname 是模块名。fail 写 `<failure>`（message 是第一条失败断言的摘要，正文是全部断言结果），skip 写 `<skipped message="缺少变量: token">`，error 写 `<error>`。
- **GitHub 汇总**：如果环境变量 `GITHUB_STEP_SUMMARY` 存在，`qp run` 往这个文件追加一段 Markdown（模块、汇总行，以及未通过用例的列表）。CI 不需要再写额外的脚本。
- 异步命令统一包一层 `asyncio.run`。

## 8. 种子用例与 canary

每个模块都要能单独运行（变量表只在一次运行内有效），所以 order 模块自带注册和登录这两条前置用例。邮箱都写成 `...-{{run_id}}@example.org`。

**`cases/account.yaml`（模块 account）**
注册（201，nickname 为 null，没有 password 字段）→ 同一 email 再注册（409 `email_taken`）→ 错误密码登录（401 `invalid_credentials`）→ 登录（提取 token、account_id）→ 修改昵称（200）→ 无 token 修改（401 `missing_token`）→ 无效 token 修改（401 `invalid_token`）→ 删除账号（204）→ 删除后用旧 token 修改（401 `invalid_token`）。

**`cases/order.yaml`（模块 order）**
注册（前置）→ 登录（前置，提取 token）→ 下单 quantity=1（201，提取 order_id）→ 查单（字段和 quantity 都对）→ 获取订单列表（total=1，`data.items[0].id` 等于 `{{order_id}}`）→ 修改订单（改 remark 和 status=cancelled，quantity 不动）→ 修改后查单 → 无 token 下单（401）→ 无效 token 查单（401）→ 删除订单（204）→ 删除后查单（404 `order_not_found`）→ 删除账号（清理）。

- 种子里**只有 quantity=1**，不出现 0、99、100，把这几个边界留给阶段 2、3 的助手去补。
- 两个模块的用例都要用到 `{{var}}` 的类型保留（`json_eq` 的 expected 直接写 `{{order_id}}`）和字符串插值（`Bearer {{token}}`）。

**`ci/canary.yaml`（模块 canary）**：注册 → 登录 → 下单 quantity=99（预期 201）→ 删除账号。打开 `reject_99` 时只有第 3 条失败，删账号不依赖订单，仍然通过。

**`ci/check_canary.py`**：解析 JUnit XML，断言恰好 1 条 failure、它的 name 里有 `quantity=99`、没有 skipped 和 error，其余都通过。

## 9. 测试设计

**夹具（`tests/conftest.py`）**
- `QP_TEST_DATABASE_URL` 默认 `mysql+asyncmy://qp:qp@127.0.0.1:3306/qp_test`；库名不以 `_test` 结尾就拒绝运行（同 SUT）。
- session 级夹具：删除库里所有表（含 `alembic_version`），再用 Alembic 的 API 执行 `upgrade head`，以此保证测试用的就是迁移建出的表。
- 每个 DB 测试在一个外层事务里跑：`session_factory` 绑定到同一个连接，`join_transaction_mode="create_savepoint"`，runner 和导入代码里的 commit 都变成 savepoint，测试结束时整体回滚。
- `pytest` 默认 `-m "not e2e"`；`unit/` 下的测试不需要数据库。

**测试清单**（每组先写测试，确认红了，再实现）

| 文件 | 覆盖 |
|---|---|
| unit/test_jsonpath | 参数化：嵌套键、下标、`[-1]`、引号键、空路径；缺失与 null 的区分；越界、对标量取键；非法语法报错 |
| unit/test_render | 整体占位符保留 int、bool、null、dict；插值时 bool 写成 `true`；嵌套 dict、list；键不渲染；多个缺失变量全部收集且保留原文；占位符里有空格 |
| unit/test_assertions | 四种断言的通过和失败；`json_eq` 完整相等、`True != 1`、`1 == 1.0`；值为 0、false、"" 时 `json_exists` 通过；非 JSON 响应；expected 为对象 |
| unit/test_http | 请求头合并、大小写不敏感、`null` 去掉的头引用缺失变量也不报缺失；path 参数编码；query 列表和 null；body none 与 json；非 JSON 响应存文本；204 空体；截断标记；超时和连接失败抛出可识别的异常（respx） |
| unit/test_execute_case | 缺变量时批量记 skip、单条记 error 且不发请求；断言失败不提取；required 缺失记 fail 并注明路径、其他提取也不写入；非 required 缺失不报错；同名变量覆盖；状态优先级（respx） |
| unit/test_case_spec | path 占位符和 path_params 不一致、未知断言类型、非法 jsonpath、var 为 `run_id`，都报错且带位置 |
| unit/test_openapi_refs | `$ref` 展开、循环引用不死循环 |
| unit/test_junit | fail、skip、error 三种节点的结构和 message |
| db/test_migrations | 迁移后的库和 ORM 模型没有差异 |
| db/test_runner | 三种范围选中的用例和顺序；快照在运行中修改用例后仍不变；每条执行后已提交；`on_progress` 调用次数；统计与通过率（跳过算分母）；is_report 只在 module 为真；runner 异常时 status=error；`--base-url` 覆盖记入 test_run |
| db/test_cases_yaml | 新增、更新、默认保留并排在后面、`--prune` 删除；position 重新编号；UUID 回写且保留注释；回写在事务失败时不发生；UUID 属于别的模块时报错；`--dry-run` 不写库；导出再导入无变化 |
| db/test_openapi_import | 用 SUT 的 openapi.json 快照（`tests/fixtures/shop_openapi.json`）导入得到 9 个 endpoint、2 个模块；重复导入不重复建；接口消失置 is_deleted、恢复后清零；同名服务更新 |
| db/test_cli | `CliRunner` 测各命令的参数、输出和退出码：0/1/2 三种情况、`--from` 的 uuid 不在模块里、模块重名要求 `--service`、`--junit` 生成文件、设了 `GITHUB_STEP_SUMMARY` 时追加 Markdown、`report list/show`（HTTP 用 respx） |
| e2e/test_live | 标记 e2e，需要 `QP_E2E_SUT_URL`：对真实 SUT 导入 OpenAPI 和种子用例；account、order 两个模块全部通过；`--case` 跑「注册」通过；`--from` 从 order 的「下单」开始，下游因缺 token 被跳过、退出码 1；库里 test_run 的 scope 和 case_result 条数正确 |

## 10. CI：在 `.github/workflows/ci.yml` 追加三个 job

公共步骤：checkout，`astral-sh/setup-uv`（Python 3.12，缓存 glob 加上 `backend/uv.lock`），在 `backend/` 下 `uv sync --frozen`；最后 `if: always()` 收集 compose 日志并 `docker compose down -v`。

| job | 步骤 |
|---|---|
| `backend-test` | `docker compose up -d --wait mysql` → `ruff check`、`ruff format --check` → `pytest`（单元测试和 DB 测试，`QP_TEST_DATABASE_URL` 指向 qp_test） |
| `regression` | `docker compose up -d --wait --build mysql sut` → `alembic upgrade head`（`QP_DATABASE_URL` 指向 qp）→ `qp service add` → `qp import ../cases/account.yaml ../cases/order.yaml ../ci/canary.yaml --no-write-back` → 分别 `qp run --module account / order / canary --junit reports/<模块>.xml`（canary 在无缺陷的 SUT 上应当通过，证明 bug-canary 里的失败确实来自缺陷）→ `pytest -m e2e` → `actions/upload-artifact` 上传 `reports/`（`if: always()`） |
| `bug-canary` | `SUT_BUGS=reject_99 docker compose up -d --wait --build mysql sut` → 迁移、`qp service add`、导入 `ci/canary.yaml` → `qp run --module canary --junit canary.xml`，断言退出码正好为 1 → `python ci/check_canary.py canary.xml` |

- 汇总行由 `qp run` 自己写入 `$GITHUB_STEP_SUMMARY`（第 7 节）。
- CI 里导入都加 `--no-write-back`。种子文件里的 UUID 在本地第一次导入时就已经回写并提交，CI 不应改动工作区。

## 11. 实施顺序（TDD，每步一个提交）

0. 开工前先拉开发分支：`git switch master && git pull`，然后 `git switch -c feat/phase-1-api-framework`。下面每一步都提交在这个分支上；全部完成、CI 通过后提 PR 合回 master。
1. 骨架：`backend/` 的 pyproject、ruff、config、空的 Typer app、conftest（只含单元部分）；提交本方案到 `docs/阶段1-API自动化框架方案.md`。
2. jsonpath。
3. render。
4. 用例模型 `CaseSpec` 与校验。
5. assertions。
6. http（构造请求、合并请求头、发送、截断）。
7. `execute_case`：跳过、提取、状态规则。
8. ORM 模型、`JsonText`、Alembic 初始迁移、DB 夹具、迁移一致性测试。
9. `runner.run`：快照、三种范围、逐条提交、统计、on_progress。
10. YAML 导入导出（含 `--prune`、`--dry-run`、UUID 回写）。
11. OpenAPI 导入（`$ref` 展开、endpoint 和 module 同步）。
12. CLI：`service add/list`、`import`、`export`。
13. CLI：`run`，包括 rich 输出、退出码、`--junit`、`--base-url`、GitHub 汇总。
14. CLI：`report list/show`。
15. 种子用例、canary 和检查脚本、e2e 测试（本地先对真实 SUT 跑一遍，把生成的 UUID 回写并提交）。
16. CI 三个 job，以及 `backend/README.md`（启动、迁移、命令示例、退出码、YAML 格式说明）。

## 验收（对应总体方案）

- `cd backend && uv run pytest` 全部通过，`ruff check` 和 `ruff format --check` 无告警；单元测试覆盖 render、jsonpath、assertions，以及 runner 的跳过和提取规则（respx 模拟 HTTP）。
- 本地 `docker compose up -d --wait mysql sut`，迁移、`qp service add`、导入种子后：
  - `qp run --module account`、`qp run --module order` 全部通过，退出码 0；
  - `qp run --case <注册的 uuid>` 通过；`qp run --module order --from <uuid>` 按范围执行；
  - `qp report list/show --module order` 能看到报告，MySQL 里有对应的 test_run 和 case_result。
- 用 `SUT_BUGS=reject_99` 重启 SUT，运行 canary 模块：quantity=99 那条显示 fail，退出码 1。
- push 后 GitHub Actions 的 `sut-test`、`backend-test`、`regression`、`bug-canary` 都通过，`regression` 有 JUnit artifact 和步骤汇总；PR 合入 master。

## 本轮产出

本轮只产出这份阶段 1 详细方案。批准后把它保存到 `docs/阶段1-API自动化框架方案.md`，不写代码。实现在后续对话中进行。

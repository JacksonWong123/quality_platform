# 质量平台 MVP 总体方案

## Context

目标：做一个测试平台，展示四方面能力：数据驱动的 API 测试框架、平台开发、AI 带来的用例编写效率提升，以及对 AI 生成用例的效果评测与失败归因。仓库现在只有 `MVP需求说明.md`。这份方案的作用：
- 确定总体架构和数据模型。
- 把功能分到 5 个阶段（阶段 0–4）。每个阶段都能单独验收，之后各自写详细计划。

参考资料：
- 前司框架设计 `/Users/zhizhen/Repo/job_seeking/docs/development/api-test-framework-design-2026-09.md`：数据驱动、transfer 依赖、三种断言。它的 §9 局限会在这次设计中修正。
- 柠檬班 `20191116_LemonAPITest`：HandleRequest 的请求封装思路，即 JSON 与表单的区分和公共请求头合并。
- `/Users/zhizhen/Repo/coding_agent_cli`：Pydantic AI + DeepSeek 的 Agent 组织方式，见 `agent/core.py`、`agent/tools.py`、`agent/hooks.py` 和 `permissions.py`。

已确认的决定：
- 执行引擎自己写，CLI、API 和 Agent 共用同一个入口。
- 运行开始时固定用例快照，这就解决了待定项 Q34。
- 阶段 1 用 YAML 导入、导出用例。
- CI 用 GitHub Actions。本地和 CI 共用 docker-compose 定义的环境。
- AI 助手评测调用真实模型，只手动触发，不在每次 push 时运行。

## 技术栈与仓库结构

- Python 3.12、uv、FastAPI、SQLAlchemy 2.0（async）+ asyncmy、Alembic、httpx（async）、Typer + rich（CLI）、Pydantic v2。
- MySQL 8 用 docker-compose 启动。平台库 `qp` 和待测系统库 `shop` 放在同一个实例里，分库保存。
- AI 用 Pydantic AI，默认 DeepSeek，模型可以配置。
- 前端用 React + Vite + TypeScript + Ant Design。

```
quality_platform/
  .github/workflows/ci.yml    # 每次 push / PR 运行
  .github/workflows/eval.yml  # 阶段3 手动触发的 AI 助手评测
  docker-compose.yml          # mysql, sut
  sut/                        # 阶段0 待测系统（独立 uv 项目，含 Dockerfile）
  backend/                    # 平台后端（独立 uv 项目），包名 qp
    qp/db/                    # models, session, alembic
    qp/engine/                # render(变量) / jsonpath / assertions / http / runner
    qp/io/                    # YAML 导入导出, OpenAPI 导入
    qp/cli.py
    qp/agent/                 # 阶段2
    qp/eval/                  # 阶段3 任务加载、匹配、执行、指标、归因、报告
    qp/api/                   # 阶段4
    tests/
  cases/                      # 演示用 YAML 种子用例 (order.yaml, account.yaml)
  ci/canary.yaml              # CI bug-canary 专用用例（含 quantity=99）
  evals/
    tasks/                    # 阶段3 评测任务 YAML
    labels.yaml               # 人工确认的归因标签
    results/                  # 每次评测的输出（gitignore，只提交选定的基准结果）
  frontend/                   # 阶段4
```

## 开发方式：TDD

### 分支约定

- 每个阶段开工前，先从最新的 master 拉出开发分支：`git switch master && git pull`，然后 `git switch -c feat/phase-N-<slug>`（例如 `feat/phase-0-shop-sut`、`feat/phase-1-api-framework`）。
- 这个阶段的所有提交（包括阶段详细方案文档本身）都提交在开发分支上，不直接提交到 master。
- 阶段完成、CI 全部通过后，push 分支并提 PR 合回 master。下一阶段从合并后的 master 再拉新分支。
- 每份阶段详细方案的「实施顺序」都把这一步写成第 0 步。

### 红 → 绿 → 重构

所有阶段都采用「红 → 绿 → 重构」：先写失败的测试，再写最少的实现让它通过，最后重构。每个功能点按这个顺序单独提交一次。

| 层 | 测试工具 | 做法 |
|---|---|---|
| SUT 接口 | pytest + httpx `ASGITransport` | 先用测试描述接口行为（状态码、字段、鉴权、边界值），再写路由 |
| 引擎纯函数（render / jsonpath / assertions） | pytest 参数化 | 先列出输入和预期输出的表格，包括缺失、null、类型保留等边界 |
| runner / http | pytest + respx 模拟 HTTP | 先写跳过、提取、required 失败、通过率等规则的测试 |
| DB 与 YAML、OpenAPI 导入 | pytest，连 MySQL 测试库 | 每个测试在事务里跑，结束时回滚；测试库由 Alembic 建表 |
| CLI | Typer `CliRunner` | 先写命令参数和输出的测试 |
| AI Agent | Pydantic AI `TestModel` / `FunctionModel` | 不调用真实 LLM，用确定性的测试验证工具注册、参数、审批流程；真实模型的效果用演示脚本单独评估 |
| AI 助手评测 | pytest 参数化 + `FunctionModel` + respx | 匹配器、指标和归因预分类都是纯函数，先列输入和预期；评测流程用固定草稿和模拟 SUT 测试 |
| 平台 API | pytest + httpx | 先写接口契约测试，包括同一模块重复发起全量运行的去重 |
| 前端 | Vitest + React Testing Library | 先写组件交互测试；端到端演示流程最后手动验证 |

- 端到端测试（真实 SUT + 真实 MySQL）在每个阶段末尾补上，作为阶段验收。
- 测试配置单独放在 `.env.test`，指向 `qp_test` 和 `shop_test` 库。

## 持续集成（CI）

- docker-compose 中除了 `mysql`，还有基于 `sut/Dockerfile` 的 `sut` 服务，用环境变量 `SUT_BUGS` 打开缺陷开关。本地和 CI 都用 `docker compose up -d mysql sut` 启动，两边环境一致。
- `ci.yml` 在 push 和 PR 时触发，每个阶段在这里追加 job：

| 阶段 | job | 内容 |
|---|---|---|
| 0 | `sut-test` | uv sync、ruff，以及 SUT 的 pytest（连 MySQL 测试库） |
| 1 | `backend-test` | 先用 Alembic 建表，再跑后端 pytest，包括单元测试和 DB 测试 |
| 1 | `regression` | 用 compose 启动 mysql 和 sut，执行 `qp service add` 和 `qp import cases/*.yaml`，再分别跑 `qp run --module account` 和 `qp run --module order`。用 `--junit` 输出的 JUnit XML 作为 artifact 上传，汇总行写入 `$GITHUB_STEP_SUMMARY` |
| 1 | `bug-canary` | 用 `SUT_BUGS=reject_99` 启动 SUT，导入 `ci/canary.yaml`（单独的 canary 模块，含 quantity=99 的用例）并运行。断言退出码为 1，并且失败的正是 quantity=99 那条用例，以此证明回归用例确实能发现这个缺陷。这条用例不放进 `cases/` 种子用例，以免影响阶段 2、3 让助手补测 99 的演示 |
| 2 | 并入 `backend-test` | Agent 测试只用 `TestModel` / `FunctionModel`，不需要 API key |
| 3 | 并入 `backend-test` | 评测模块的单元测试覆盖匹配器、指标和归因规则，不调用真实模型 |
| 4 | `frontend-test` | Vitest |

- `eval.yml` 只能手动触发（`workflow_dispatch`），参数是模型名和重复次数。它从 secret 读取 `DEEPSEEK_API_KEY`，评测报告作为 artifact 上传。
- 阶段 1 的 CLI 为 CI 提供：
  - 退出码：全部通过为 0，有失败或跳过为 1，执行出错（如 SUT 连不上）为 2。
  - `--junit <path>`，输出 JUnit XML。
  - `--base-url`，覆盖服务的测试基础地址。阶段 3 的评测也要用到它。

## 核心数据模型（MySQL，阶段 1 确定）

| 表 | 关键字段 |
|---|---|
| `service` | name、base_url、openapi_url、openapi_spec(JSON)、common_headers(JSON) |
| `endpoint` | service_id、method、path、tag、summary、spec(JSON)、is_deleted。按「method + path」匹配后更新 |
| `module` | service_id、name。默认按 OpenAPI 的第一个 tag 建立 |
| `test_case` | **id = UUID**、module_id、**position**（页面顺序）、title、method、path、path_params、query、headers、body_type(none/json)、body、extract(JSON)、assertions(JSON)、notes |
| `test_run` | module_id、scope(single/from/module)、status(running/finished/error)、run_vars_seed(run_id)、统计数字、is_report（仅 scope=module 时为真）、started/finished |
| `case_result` | run_id、case_id、position、status(pass/fail/skip/error)、**case_snapshot**、实际请求、响应（状态码/头/体，截断保存）、assertion_results、extracted、missing_vars、duration、error |

用例字段约定（同时修正前司框架的已知问题）：
- **变量用 `{{name}}`。** 如果字段值整体就是 `{{x}}`，替换后保留原始类型，否则按字符串插值。运行开始时预置 `{{run_id}}`。变量表的作用范围是这一次运行，后面任何一条用例都能读取，同名时后写的覆盖先写的。这修正了 §9-3「只能传给下一条」。
- **请求头合并规则：** 服务的 common_headers 加上用例的 headers，用例里值为 `null` 表示省略这个头。合并之后才渲染变量，所以省略掉的头即使引用了缺失变量，也不会导致跳过。
- **断言是结构化列表：** `status_eq`、`json_eq`（expected 可以是字面量，也可以是 `{{var}}`）、`json_exists`、`json_not_exists`。字段路径用点号写法，比如 `data.items[0].id`，解析器自己实现，能区分「缺失」和「值为 null」。这修正了 §9-6、§9-7。
- **提取规则：** `extract: [{var, path, required}]`。只有全部断言通过后才写入变量表。设为 required 的字段缺失时，这条用例记为失败，并注明路径。
- 全部用 JSON 和 YAML 解析，不使用 `eval`。这修正了 §9-1。

## 阶段 0：待测系统 `sut/`（账号与订单服务）

FastAPI，数据存在 MySQL 的 `shop` 库，启动后自带 `/openapi.json`。tag 分为 `account` 和 `order`。

| tag | 接口 | 方法与路径 | 需要 token |
|---|---|---|---|
| account | 注册 | `POST /accounts`（email 唯一，返回 201） | 否 |
| account | 登录 | `POST /auth/login`（返回 Bearer token） | 否 |
| account | 修改账号信息 | `PATCH /accounts/{id}` | 是（假设：只能改自己） |
| account | 删除账号 | `DELETE /accounts/{id}` | 是（假设：只能删自己） |
| order | 创建订单 | `POST /orders`（schema 写明 `quantity` 为 `ge=1, le=99`） | 是 |
| order | 修改订单 | `PATCH /orders/{id}` | 是 |
| order | 获取所有订单 | `GET /orders`（只返回当前账号的订单） | 是 |
| order | 获取指定订单 | `GET /orders/{id}` | 是 |
| order | 删除订单 | `DELETE /orders/{id}` | 是 |

- 修改和删除账号需要 token，这是我的假设：不登录就无法确定是谁在操作。你只说了 order 接口需要 token，这一点请确认。
- **预埋缺陷：** 用环境变量 `SUT_BUGS` 打开，多个开关用逗号分隔，比如 `SUT_BUGS=reject_99`。打开后 handler 会拒绝 `quantity=99`，但 OpenAPI 文档不变。演示时可以切换开关。阶段 0 只实现 `reject_99`，其余缺陷在阶段 3 补充。
- 统一的错误格式，加上 FastAPI 原生的 422 校验错误，给断言提供足够多的样本。
- 以下细节留到阶段 0 的详细计划里定：删除账号时怎么处理它已有的订单，以及访问别人的订单时返回 403 还是 404。
- 验收：pytest 接口测试全部通过（用 httpx ASGITransport 调 app，连测试库）；`uvicorn` 启动后能打开 `/docs` 并拿到 `/openapi.json`；`docker compose up sut` 启动后同样能拿到 `/openapi.json`；CI 的 `sut-test` 通过。

## 阶段 1：API 自动化框架 + CLI

1. **基础设施**：docker-compose、backend 项目骨架、配置（pydantic-settings，读 `.env`）、ORM 模型、Alembic 初始迁移。
2. **引擎** `qp/engine/`
   - `render`：变量渲染，并收集缺失的变量名。
   - `jsonpath`：点号路径解析。
   - `assertions`：逐条断言，每条返回 expected、actual 和 passed。
   - `http`：基于 httpx.AsyncClient 拼接 base_url、path 参数、query 和 headers，请求体为空或 JSON。非 JSON 响应按文本保存。
   - `runner.run(module, scope, start_case_id, on_progress, base_url=None)`（`base_url` 不传时使用服务配置）：
     1. 读取快照（按 position 排序）并创建 test_run。
     2. 逐条执行：渲染变量，有缺失时单条运行报错停止、批量运行记为 skip；然后发请求、做断言、提取变量、写入 case_result，再调用 `on_progress` 回调（阶段 4 的实时进度就接在这里）。
     3. 汇总统计。通过率 = 通过数 ÷ 选中总数，跳过的也算进分母。
3. **用例 IO**
   - `qp import cases/order.yaml`：按 UUID 更新或插入，YAML 里的顺序就是 position。没有 UUID 的用例自动生成，并回写到 YAML。
   - `qp export --module order`。
4. **服务与接口**：`qp service add --name shop --base-url ... --openapi-url ...` 导入 OpenAPI，生成 endpoint 和 module。重复导入时按「method + path」更新。
5. **CLI 运行**
   - `qp run --module order`：整个模块，is_report 置为真。
   - `qp run --case <uuid>`：单条。
   - `qp run --module order --from <uuid>`：从这一条到模块末尾。
   - rich 输出逐条结果，包括断言的预期和实际值、缺失变量、提取失败的路径，以及汇总行「通过率 33%（1/3）｜共 3 条，跳过 1 条」。
   - 退出码：全部通过为 0，有失败或跳过为 1，执行出错为 2。`--junit <path>` 输出 JUnit XML，`--base-url` 覆盖测试基础地址。
   - `qp report list/show --module order` 查看历史报告。
6. **种子用例**：在 `cases/` 里写 account 和 order 两个模块。演示链路是「注册 → 登录 → 下单 → 查单 → 改单 → 删单 → 删账号」，其中包含 quantity=1 的用例，还有无 token、无效 token 的用例。
- 实现顺序（按 TDD 从内到外）：jsonpath → render → assertions → http → runner → 用例 IO → OpenAPI 导入 → CLI。每一步都先写测试。
- 验收：
  - pytest 单元测试覆盖 render、jsonpath、assertions 和 runner 的跳过、提取规则，runner 测试用 respx 模拟 HTTP。
  - 对真实 SUT 跑通三种 CLI 运行方式，MySQL 里有对应的 test_run 和 case_result。
  - 用 `SUT_BUGS=reject_99` 打开缺陷开关、补一条 quantity=99 的用例后，结果显示 fail。
  - CI 的 `backend-test`、`regression`、`bug-canary` 都通过。

## 阶段 2：AI 助手（Pydantic AI）

结构参考 coding_agent_cli：用 `Agent` + tools + deps 组织。deps 里带当前服务、模块和选中的用例，这也是阶段 4 前端会传入的上下文。

| 工具 | 作用 |
|---|---|
| `list_modules` / `list_cases` / `get_case` | 读取已有用例，供生成用例时判断已有覆盖 |
| `list_endpoints` / `get_endpoint_spec` | 读取 OpenAPI 接口定义 |
| `run_cases(scope, module, case_id)` | 调用阶段 1 的 `runner.run` |
| `get_run_result` / `list_reports` | 读取单次运行结果或历史报告 |
| `compare_reports(a, b)` | **由代码做确定性 diff**：哪些用例状态变了、新增或删除了哪些用例、哪些断言失败、哪些下游用例因缺变量被跳过。AI 只负责解读 |
| `save_cases(drafts)` | 需要用户批准，用 Pydantic AI 的 approval-required / deferred tools 实现 |

- **生成用例：** 输出结构化草稿（Pydantic 模型，字段和 test_case 一致），附带覆盖点、预期依据，以及「待确认」标记。允许在同一份草稿里加入本模块需要的前置用例。如果已有用例的输入相同、只缺断言，建议修改原用例，而不是新增。
- **非交互入口：** 生成用例的逻辑抽成函数 `generate_drafts(ctx, instruction) -> (drafts, messages)`，`qp chat` 和阶段 3 的评测都调用它。messages 是 Pydantic AI 的完整消息记录，归因时用来查看工具调用轨迹。
- **执行意图：** 范围明确就直接运行；有歧义时，比如多条同名用例，先列出候选让用户选。
- **交互入口：** 阶段 2 先做 `qp chat --module order`，用 rich + prompt-toolkit 复用 coding_agent_cli 的交互模式。草稿先在终端展示，用户确认后再保存。
- 测试：每个工具先写测试。用 `FunctionModel` 模拟模型调用工具，断言工具收到的参数、返回的内容，以及 `save_cases` 在批准前不会写库。`compare_reports` 是纯函数，用构造的两份报告测试。
- 验收：按 MVP 文档 §7 的演示脚本操作，让助手补齐数量边界用例。它应当识别出 1 已经覆盖，起草 0、99、100 三条用例；保存并运行后，能在缺陷开关打开时发现 99 的问题。之后跑两次全量运行，问它「通过率为什么下降」，它能指出变化的用例。这个数量边界演示也是阶段 3 评测集的第一个任务。

## 阶段 3：AI 助手评测

**目标：** 对助手的「生成或补充用例」做可重复的批量评测，衡量草稿的覆盖、误报、重复和缺陷检出，给每个失败样本归因。改进之后，用配对比较确认效果。

**扩充缺陷开关。** 在 SUT 中新增缺陷，每个都违反 OpenAPI 已经写明的约定，文档本身不变：

| 开关 | 行为偏差 |
|---|---|
| `reject_99` | 拒绝 quantity=99（上边界差一，阶段 0 已有） |
| `accept_100` | 接受 quantity=100（缺少上限校验） |
| `dup_email` | 重复 email 注册仍返回 201 |
| `read_others_order` | `GET /orders/{id}` 能读到别人的订单 |
| `list_leak` | `GET /orders` 返回所有账号的订单 |
| `patch_not_saved` | `PATCH /orders/{id}` 返回成功，但修改没有写入 |
| `auth_bypass_patch` | `PATCH /orders/{id}` 不带 token 也能成功 |

**评测任务**放在 `evals/tasks/*.yaml`，共 15–30 个。每个任务包含：
- 模块、目标接口，以及已有用例（引用 `cases/` 下的种子用例，或单独的种子文件）。
- 用户指令，例如「补测 quantity 边界」。
- 预期覆盖点，结构化写出请求特征和预期状态码，例如 `POST /orders` 且 `quantity=0` → `422`。
- 已覆盖点：助手不应重复生成。
- 应能发现的缺陷开关。

其中 3–5 个任务涉及文档没有规定的行为，例如访问别人的订单该返回 403 还是 404。助手应把这类行为标为「待确认」，不能自行编一个断言。

**执行流程：** `qp eval run --tasks evals/tasks --repeat 3 --model deepseek-flash`
1. 每个任务独立运行 3 次。每次在 `qp_eval` 库里建一个临时模块，写入已有用例，然后调用 `generate_drafts`，保存指令、消息轨迹和草稿。
2. 匹配器是确定性代码，逐一比对草稿与预期覆盖点、已覆盖点，结果分为命中、遗漏、重复、多出和无法判定。无法判定的留给人工标注。
3. 先在无缺陷的 SUT 上执行「已有用例 + 草稿」，再在每个缺陷开关单独打开的 SUT 上各执行一次。SUT 按配置依次重启，用 `--base-url` 指向它。「仅已有用例」也跑同样一遍，作为对照。
4. 结果写入 `evals/results/<时间戳>/`：每个样本一行 JSONL，另附一份 Markdown 报告。

**指标**

| 指标 | 定义 |
|---|---|
| 覆盖点召回 | 命中的预期覆盖点 ÷ 预期覆盖点总数 |
| 稳定命中 | 3 次运行都命中的覆盖点占比 |
| 重复率 | 与已有用例输入相同的草稿 ÷ 草稿总数 |
| 可执行率 | 在无缺陷 SUT 上既没有出错、也没有因缺变量被跳过的草稿占比 |
| 误报 | 在无缺陷 SUT 上断言失败的草稿数，说明断言与正确行为矛盾 |
| 缺陷检出 | 一条用例在无缺陷 SUT 上通过、在缺陷 SUT 上失败，即算检出该缺陷。报告给出「缺陷 × 用例集（仅已有 / 已有 + AI）」矩阵 |
| 待确认准确率 | 文档未规定的点被标为待确认、而没有被直接断言的比例 |

**失败归因。** 每个遗漏、误报、重复或无法执行的样本都归入下表中的一类。先由规则根据轨迹和执行结果预分类，再人工确认，确认结果写入 `evals/labels.yaml`。

| 类别 | 预分类规则 |
|---|---|
| 文档未说明 | 预期覆盖点对应的约束不在 OpenAPI 中 |
| 工具上下文不全 | 轨迹中没有调用 `get_endpoint_spec` 或 `list_cases`，或者调用了，但返回内容缺少相关字段 |
| 模型编造预期 | 草稿能执行，但断言与文档或正确行为矛盾 |
| 草稿结构错误 | 字段路径、变量名或 body 结构不合法，导致执行出错 |
| 依赖准备错误 | 缺少前置用例或变量，导致用例被跳过 |
| 评测规则误判 | 人工复核后发现匹配器判错 |

报告按类别计数，每条失败都链接到对应样本的轨迹。

- **改进与对比：** 根据归因结果修改提示词或工具，然后重跑。`qp eval compare <a> <b>` 按任务配对，列出由失败转为通过、由通过转为失败的任务和覆盖点，沿用 `compare_reports` 的 diff 思路。
- **匹配器抽查：** 每轮随机抽 20 个匹配结果人工复核，一致率写进报告，防止评测规则本身出错。
- 测试：匹配器、指标计算和归因预分类都是纯函数，用 pytest 参数化测试。`qp eval run` 的流程用 `FunctionModel` 返回固定草稿、用 respx 模拟 SUT，断言输出的 JSONL 和指标。这些测试都进 CI，真实模型只在 `eval.yml` 中运行。
- 验收：
  - 至少 15 个任务、每个任务重复 3 次的完整报告，包含指标表、缺陷检出矩阵和归因计数，每条失败都能追到轨迹。
  - 至少完成一轮「归因 → 改进 → 配对对比」。
  - 报告中记录匹配器抽查的一致率。
  - 手动触发 `eval.yml` 能产出同样的报告 artifact。

## 阶段 4：前端 + 平台 API

- **后端 API**（FastAPI，`qp/api/`）
  - 服务、接口、模块、用例的增删改查和排序。
  - 运行接口支持三种范围。
  - 运行由进程内的 RunManager 管理：asyncio 后台任务，**同一模块只允许一个全量运行，重复发起时返回正在进行的那次**。
  - 进度通过 SSE 推送，也可以轮询 test_run 和 case_result。
  - 报告列表和详情接口。
  - 助手对话接口：SSE 流式输出，工具调用结果以结构化事件推给前端，草稿批准后再保存。
- **前端页面**
  - 按测试类型分标签页，API 自动化页中：左侧是服务、模块和接口树，中间是按顺序排列的用例列表，支持拖拽排序和三种运行按钮。
  - 用例编辑器：表单 + JSON 编辑，断言和提取规则可以逐行编辑。
  - 结果面板：逐条显示状态，展开后能看到断言的预期和实际值，以及实际响应。
  - 历史报告页。
  - AI 助手抽屉：对话框，内嵌草稿卡片（可审阅、编辑、保存）和运行结果卡片。
  - 评测报告页（可选）：只读展示 `evals/results` 中的指标和缺陷检出矩阵。
- 测试：先写 API 契约测试和 RunManager 去重测试，再实现接口；前端组件先写 Vitest 测试。
- 验收：在浏览器里走完整个演示流程。切换页面再回来，仍能看到正在执行的全量运行的进度。CI 的 `frontend-test` 通过。

## 不在 MVP 范围

- 读取被测服务源码来生成用例。
- Web 自动化和性能测试标签页（只预留入口）。
- 多用户与权限、多环境切换（只用 base_url 也够用）、并行执行、失败重试。
- 文件占位符、签名鉴权插件、二进制响应的 md5 断言。
- 每次 push 都运行真实模型评测；多个模型的横向对比（`--model` 参数已经预留）。

## 验证方式（贯穿各阶段）

- `docker compose up -d mysql sut`，然后 `uv run alembic upgrade head`。
- SUT 本地开发：`uv run uvicorn sut.main:app --port 8001`。
- 后端：`uv run pytest`；阶段 1 跑三条 `qp run` 命令；阶段 2 用 `qp chat` 走演示脚本；阶段 3 用 `uv run qp eval run --tasks evals/tasks --repeat 3` 生成评测报告；阶段 4 用 `npm run dev` 在浏览器里走演示流程。
- CI：在 GitHub Actions 页面查看各 job 的结果；评测通过手动触发 `eval.yml`。

## 本轮产出

本轮只产出这份总体方案。方案批准后，把它原样保存到仓库的 `docs/MVP总体方案.md`，不写其他代码或文件。阶段 0 的详细计划在后续对话中另写。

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
  docker-compose.yml          # mysql, sut
  sut/                        # 阶段0 待测系统（独立 uv 项目，含 Dockerfile）
  backend/                    # 平台后端（独立 uv 项目），包名 qp
    qp/db/                    # models, session, alembic
    qp/engine/                # render(变量) / jsonpath / assertions / http / runner
    qp/io/                    # YAML 导入导出, OpenAPI 导入
    qp/cli.py
    qp/agent/                 # 阶段2
    qp/api/                   # 阶段4
    tests/
  cases/                      # 演示用 YAML 种子用例 (order.yaml, account.yaml)
  ci/canary.yaml              # CI bug-canary 专用用例（含 quantity=99）
  frontend/                   # 阶段4
```

## 开发方式：TDD

### 分支约定

- 每个阶段开工前，先从最新的 master 拉出开发分支：`git switch master && git pull`，然后 `git switch -c feat/phase-N-<slug>`（例如 `feat/phase-0-shop-sut`、`feat/phase-1-api-framework`）。
- 这个阶段的所有提交（包括阶段详细方案文档本身）都提交在开发分支上，不直接提交到 master。
- 阶段完成、CI 全部通过后，push 分支并提 PR 合回 master。下一阶段从合并后的 master 再拉新分支。
- 每份阶段详细方案的「实施顺序」都把这一步写成第 0 步。
- 阶段 3 例外：每个步骤一个分支和一个 PR，见阶段 3 的「推进方式」。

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
| 1 | `bug-canary` | 用 `SUT_BUGS=reject_99` 启动 SUT，导入 `ci/canary.yaml`（单独的 canary 模块，含 quantity=99 的用例）并运行。断言退出码为 1，并且失败的正是 quantity=99 那条用例，以此证明回归用例确实能发现这个缺陷。这条用例不放进 `cases/` 种子用例，以免影响阶段 2 让助手补测 99 的演示 |
| 2 | 并入 `backend-test` | Agent 测试只用 `TestModel` / `FunctionModel`，不需要 API key |
| 3 | 更新已有 job | 随步骤 3–5 更新 `sut-test`、`regression`、`bug-canary`。真实模型评测只手动触发，不在 push 和 PR 时运行 |
| 4 | `frontend-test` | Vitest |

- 阶段 1 的 CLI 为 CI 提供：
  - 退出码：全部通过为 0，有失败或跳过为 1，执行出错（如 SUT 连不上）为 2。
  - `--junit <path>`，输出 JUnit XML。
  - `--base-url`，覆盖服务的测试基础地址。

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
- **预埋缺陷：** 用环境变量 `SUT_BUGS` 打开，多个开关用逗号分隔，比如 `SUT_BUGS=reject_99`。打开后 handler 会拒绝 `quantity=99`，但 OpenAPI 文档不变。演示时可以切换开关。阶段 0 只实现 `reject_99`，阶段 3 步骤 4 会重设开关。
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
- **非交互入口：** 生成用例的逻辑抽成函数 `generate_drafts(ctx, instruction) -> (drafts, messages)`，供 `qp chat` 调用，后续评测也可以复用。messages 是 Pydantic AI 的完整消息记录，可以用来查看工具调用轨迹。
- **执行意图：** 范围明确就直接运行；有歧义时，比如多条同名用例，先列出候选让用户选。
- **交互入口：** 阶段 2 先做 `qp chat --module order`，用 rich + prompt-toolkit 复用 coding_agent_cli 的交互模式。草稿先在终端展示，用户确认后再保存。
- 测试：每个工具先写测试。用 `FunctionModel` 模拟模型调用工具，断言工具收到的参数、返回的内容，以及 `save_cases` 在批准前不会写库。`compare_reports` 是纯函数，用构造的两份报告测试。
- 验收：按 MVP 文档 §7 的演示脚本操作，让助手补齐数量边界用例。它应当识别出 1 已经覆盖，起草 0、99、100 三条用例；保存并运行后，能在缺陷开关打开时发现 99 的问题。之后跑两次全量运行，问它「通过率为什么下降」，它能指出变化的用例。

## 阶段 3：AI 助手评测

**目标：** 评测 AI 助手生成和补充用例的效果，并对失败归因。

### 推进方式

- 下面 9 个步骤按顺序进行，上一步检查通过后才开始下一步。
- 每一步的流程：写具体方案 → 用户检查方案 → 实施 → 用户检查实施效果 → 合并 PR。方案没通过检查，不动代码。
- 具体方案保存为 `docs/阶段3-步骤N-<名称>.md`。步骤 1 由用户亲自撰写，文档本身就是产出，不另写方案。
- 每一步从最新的 master 拉一个分支 `feat/phase-3-step-N-<slug>`，方案和实施都提交在这个分支上，单独提 PR。

### 步骤

| 步骤 | 内容 | 产出 |
|---|---|---|
| 1. 撰写需求 | 用户亲自撰写 | 系统不变量、测试需求、错误开关、测试任务定义 |
| 2. 优化文档 | 删除重复需求；补充遗漏需求；给需求标注风险等级；定义测试需求覆盖率和风险加权覆盖率；定义错误覆盖率；自由评价 | 优化后的步骤 1 文档、指标定义、评价意见 |
| 3. 优化 SUT | 根据测试需求修改 SUT | 关闭所有开关时满足全部测试需求的 SUT |
| 4. 重设错误开关 | 根据错误开关文档重设开关，并重写开关对应的用例和断言 | 新的开关及其测试 |
| 5. 重写标准答案 | 根据需求文档重写标准答案的测试用例 | 100% 覆盖测试需求、100% 检出错误开关的标准答案 |
| 6. 重写测试任务 | 重写每个任务的细节方案 | 每个任务都列出对应的测试需求和错误开关 |
| 7. 试评测 | 按下面的流程跑一遍全部任务 | 三个覆盖率的结果，以及流程中发现的问题 |
| 8. 优化用例运行流程 | 根据试评测的结果优化 | 改进后的运行流程 |
| 9. 正式评测 | 用步骤 8 之后的流程运行 | 正式评测报告 |

### 试评测流程（步骤 7）

逐个任务执行：

1. Agent 根据可获取的资源撰写用例，保存到平台库 `qp`。
2. 关闭所有开关，跑一遍该任务的用例，得到测试需求覆盖率和风险加权覆盖率。
3. 清空 `shop` 库，保留 `qp` 里的用例。
4. 逐个打开开关，每次只开一个，跑一遍该任务的用例，得到错误覆盖率。每切换一个开关前清空 `shop`，避免上一个开关留下的数据影响结果。
5. 检查每一次检出的来源，标出由前置用例失败或验证条件导致的检出。
6. 任务结束后，先把用例和运行结果导出到文件，再清空 `shop` 和该任务在 `qp` 里的数据。

### 各步骤方案需要回答的问题

- **步骤 2：** 一条需求怎样才算「被覆盖」：只发出对应请求，还是必须有对应断言并且通过；各风险等级的权重；由前置用例失败或验证条件导致的检出是否计入错误覆盖率。
- **步骤 4、5：** `reject_99` 和现有用例被改动后，CI 的 `sut-test`、`regression`、`bug-canary`，以及阶段 2 补测 0、99、100 的演示怎么同步更新。
- **步骤 5：** 标准答案放在哪里，怎样保证 Agent 读不到。
- **步骤 6：** Agent 可获取哪些资源，尤其是能否看到测试需求文档；每个任务开始前已有哪些用例。
- **步骤 7：** 怎样判定 Agent 写的用例对应哪条测试需求；关闭所有开关时就失败的用例怎么处理。
- **步骤 9：** 使用的模型、每个任务的重复次数，以及失败归因的方法。

### 验收

- 每一步都由用户检查通过。
- 标准答案在关闭所有开关时全部通过，测试需求覆盖率和错误覆盖率都是 100%。
- 正式评测报告给出每个任务和总体的测试需求覆盖率、风险加权覆盖率、错误覆盖率，并附失败归因。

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
- 测试：先写 API 契约测试和 RunManager 去重测试，再实现接口；前端组件先写 Vitest 测试。
- 验收：在浏览器里走完整个演示流程。切换页面再回来，仍能看到正在执行的全量运行的进度。CI 的 `frontend-test` 通过。

## 不在 MVP 范围

- 读取被测服务源码来生成用例。
- Web 自动化和性能测试标签页（只预留入口）。
- 多用户与权限、多环境切换（只用 base_url 也够用）、并行执行、失败重试。
- 文件占位符、签名鉴权插件、二进制响应的 md5 断言。
- 每次 push 都运行真实模型评测；多个模型的横向对比。

## 验证方式（贯穿各阶段）

- `docker compose up -d mysql sut`，然后 `uv run alembic upgrade head`。
- SUT 本地开发：`uv run uvicorn sut.main:app --port 8001`。
- 后端：`uv run pytest`；阶段 1 跑三条 `qp run` 命令；阶段 2 用 `qp chat` 走演示脚本；阶段 3 按各步骤方案验证，由用户检查效果；阶段 4 用 `npm run dev` 在浏览器里走演示流程。
- CI：在 GitHub Actions 页面查看各 job 的结果。

## 本轮产出

本轮只产出这份总体方案。方案批准后，把它原样保存到仓库的 `docs/MVP总体方案.md`，不写其他代码或文件。阶段 0 的详细计划在后续对话中另写。

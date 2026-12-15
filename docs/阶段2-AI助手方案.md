# 阶段 2 详细方案：AI 助手（`backend/qp/agent/`）

## Context

阶段 1 已经交付：MySQL 数据模型、自写执行引擎 `runner.run`、YAML 与 OpenAPI 导入、`qp` CLI（run / report / import / export），以及 CI 的 `backend-test`、`regression`、`bug-canary`。按总体方案（`docs/MVP总体方案.md`），阶段 2 要在这一层上加一个 AI 助手，覆盖三件事：
- **生成用例**：读取 OpenAPI 和已有用例，起草结构化的用例草稿。用户批准后才写库。
- **执行用例**：理解「跑一下 order 模块」这类意图，调用 `runner.run`。
- **解读报告**：由代码做确定性 diff，AI 只负责解释「通过率为什么下降」。

后续阶段的依赖：
- 阶段 3 的评测直接调用 `generate_drafts`，并复用草稿校验、`apply_drafts` 和消息轨迹。
- 阶段 4 的对话接口复用 `ChatSession`、事件回调和延迟审批（deferred tools）。

所以阶段 2 要定下这些契约：草稿模型、保存语义、工具集、两个入口函数，以及 diff 结构。

本方案沿用的阶段 1 做法：TDD、每个功能点一个提交、DB 测试用外层事务回滚、不需要 API key 的测试全部进 CI。

### 本方案新定的决定（与总体方案有出入的地方在此说明）

- **草稿生成只走一条路径。** `qp chat` 不让对话模型直接写草稿，而是通过工具 `draft_cases` 调用 `generate_drafts`（Pydantic AI 的 agent delegation）。这样 chat 和阶段 3 评测走的是同一份逻辑，总体方案也是这么要求的。
- **`save_cases` 的参数改成 `batch_id + keys`，不再传完整草稿。** 草稿生成后存在会话里，`save_cases` 只引用它们。有两个好处：模型不会在转抄时改动草稿内容；用户审批时看到的就是已经校验过的那一份。
- **保存只写数据库，不回写 `cases/*.yaml`。** 需要同步到文件时，用阶段 1 的 `qp export --module order -o ../cases/order.yaml`。
- **模型与 key（已和你确认）：** 默认模型是 `deepseek-flash`，可以用 `QP_AI_MODEL` 或 `--model` 覆盖；API key 读环境变量 `DEEPSEEK_API_KEY`。
- **新增两个小命令**，都只是现有函数的薄封装：
  - `qp draft`：非交互地调用 `generate_drafts`，用于真实模型冒烟，也是阶段 3 的前身。
  - `qp report diff`：用终端展示 `compare_reports` 的结果。

## 1. 工程结构与依赖

```
backend/qp/
  config.py              # 新增 ai_model、deepseek_api_key
  reports.py             # 新：load_run / recent_reports（从 cli.read_report 抽出）
  agent/
    model.py             # build_model(name)
    drafts.py            # CaseDraft、DraftSet、plan_order、validate_drafts、apply_drafts
    compare.py           # ReportDiff、compare（纯函数）
    deps.py              # AssistantDeps、DraftBatch
    tools.py             # 工具函数，分组为 READ_TOOLS / RUN_TOOLS
    prompts.py           # 生成器和对话 agent 的 instructions
    generate.py          # generator_agent、generate_drafts
    chat.py              # chat_agent、draft_cases / save_cases、ChatSession
  output/assistant.py    # rich 渲染：草稿表、工具调用行、diff
backend/tests/
  unit/test_drafts.py  unit/test_compare.py  unit/test_model_config.py
  db/test_apply_drafts.py  db/test_agent_tools.py  db/test_generate.py  db/test_chat_session.py
  e2e/test_assistant_live.py
  agent_helpers.py       # FunctionModel 脚本化工具：按顺序发出工具调用，记录 ToolReturnPart
```

- **依赖：** 新增 `pydantic-ai-slim[openai]`（版本同参考仓库，>=2.77,<3）和 `prompt-toolkit`。不装完整的 `pydantic-ai`，避免引入 logfire、mcp 等用不到的依赖。
- **配置**（`Settings`）：
  - `ai_model`：环境变量 `QP_AI_MODEL`，**默认 `deepseek-flash`**（已和你确认，与参考仓库一致；总体方案里写的 `deepseek-chat` 以此为准更新）。
  - `deepseek_api_key`：**直接读环境变量 `DEEPSEEK_API_KEY`**（`validation_alias="DEEPSEEK_API_KEY"`，不加 `QP_` 前缀），和阶段 3 `eval.yml` 的 secret 同名。
- **`build_model(name=None)`**：
  - 名字里带 `:` 时（如 `openai:gpt-…`）交给 Pydantic AI 的 `infer_model`，给以后的多模型对比留口子。
  - 否则用 `OpenAIChatModel(name, provider=DeepSeekProvider(api_key=...))`，写法同参考仓库 `agent/model.py`。
  - **缺 key 时在调用时报错**，不在 import 时报错，所以测试和 CI 不需要 key。CLI 遇到这个错误以退出码 2 结束。
- 两个 agent 定义在模块级，`model=None`，运行时再传入 `model=build_model(...)`。测试用 `agent.override(model=FunctionModel(...))`。
- `tests/conftest.py` 设置 `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False`，防止测试误调真实模型。

## 2. 草稿模型与保存语义（`qp/agent/drafts.py`）

### 模型

```python
class CaseDraft(Model):
    key: str                        # 批内引用名，如 d1、d2
    action: Literal["create", "update"]
    target_case_id: UUID | None     # update 必填，create 必须为空
    insert_after: str | None        # 仅 create：已有用例 UUID，或同批草稿的 key；None 表示模块末尾
    case: CaseSpec                  # 复用阶段 1 的用例模型；id 必须为空
    coverage: str                   # 覆盖点，如 "POST /orders quantity=0 → 422"
    basis: str                      # 预期依据，引用 OpenAPI 字段或约束，如 "OrderCreate.quantity minimum=1"
    needs_confirmation: bool = False
    confirmation_note: str | None = None   # 文档没写明的行为：说明需要确认什么，且不对这部分下断言
    is_prerequisite: bool = False   # 为本批草稿准备数据的前置用例

class CoveredPoint(Model):
    point: str                      # 如 "quantity=1 → 201"
    case_id: UUID                   # 已经覆盖它的用例

class DraftSet(Model):
    summary: str
    covered: list[CoveredPoint]     # 已覆盖、因此没有生成的点（验收要求能识别出 1 已覆盖）
    drafts: list[CaseDraft]
```

- 「输入相同、只缺断言」时用 `action=update`：草稿给出目标用例修改后的完整 `CaseSpec`，id 和 position 保持不变。

### `plan_order(existing_ids, drafts, selected_keys) -> list[str | key]`（纯函数）

- 计算插入后的最终顺序。create 草稿插在锚点之后，同一个锚点下的多条按草稿顺序排列。
- 锚点可以是同批里排在前面的草稿；锚点草稿没有被选中保存时，沿着它自己的锚点继续往上找。
- 锚点引用排在后面的草稿，或者形成环，都报错。

### `validate_drafts(draft_set, module_cases, endpoints) -> (errors, warnings)`（纯函数）

**errors**：生成器的 output validator 把它们作为 `ModelRetry` 交还给模型修正，最多重试 2 次。
- key 重复。
- update 缺 target，或者 target 不在模块里；create 带了 target。
- `case.id` 不为空。
- 锚点不存在。
- `method + path` 在服务的未删除 endpoint 里找不到。
- `plan_order` 报错。

**warnings**：不阻止保存，在草稿卡片上显示，并记入结果，供阶段 3 归因使用。
- **重复**：草稿和已有用例输入相同。`same_input(a, b)` 比较 method、path、path_params、query、headers、body 的原文（不渲染变量）。阶段 3 的「重复率」也复用这个函数。
- **依赖缺失**：按最终顺序模拟变量的可用性，可用变量只有 `run_id` 和前面用例 `extract` 声明的变量。草稿引用了一个前面没有提供的变量就告警。占位符的提取复用 `qp/engine/render.py` 的正则，在那里暴露一个 `placeholders(value)`。
- **变量覆盖**：草稿 extract 的变量和已有变量同名，且后面的已有用例引用了它。例如 quantity=99 的草稿也提取 `order_id`，后面的「取消订单」就会改到错误的订单上。

依赖缺失只告警、不重试，是因为阶段 2 先不过度约束模型。要不要把它升级为 retry，留给阶段 3 根据归因数据决定。

### `apply_drafts(session, module_id, draft_set, keys=None) -> SaveResult{created: {key: uuid}, updated: [uuid]}`

- 在调用方的事务里执行，先 `SELECT ... FOR UPDATE` 锁住模块的用例。
- **用当前库里的状态重新跑一遍 `validate_drafts` 的 errors**，因为用户审批期间用例可能已被修改。有错误就整体不写入。
- create 生成 uuid4；update 用草稿的 `case` 覆盖目标用例的字段。最后按 `plan_order` 的结果把 position 重新编号为 0..n-1，和阶段 1 导入的规则一致。
- 阶段 3 在临时模块里写入「已有用例 + 草稿」时也调用这个函数。

## 3. 工具（`qp/agent/tools.py`）

工具函数的签名统一为 `async def f(ctx: RunContext[AssistantDeps], ...)`。参数不合法时（模块不存在、UUID 不属于模块）抛 `ModelRetry` 并说明原因。返回值是精简的 dict 或 list，控制 token 用量。

`AssistantDeps`（`deps.py`）：
- `session_factory`、`service`、`module`、`selected_case_ids`、`base_url`（覆盖地址）、`http_client`（测试时注入，配合 respx）。
- `batches: dict[str, DraftBatch]`：草稿批次，每批包含 DraftSet、warnings 和生成器的消息轨迹。

| 工具 | 分组 | 返回 |
|---|---|---|
| `list_modules()` | READ | 当前服务的模块名和用例数 |
| `list_cases(module=None, title_contains=None)` | READ | 按 position 排列的完整 CaseSpec（不含 notes），外加 `position`、`provides`（extract 的变量）、`requires`（引用的变量）。`title_contains` 用来查同名用例、给出候选 |
| `get_case(case_id)` | READ | 单条用例 |
| `list_endpoints()` | READ | method、path、tag、summary（不含已删除的 endpoint） |
| `get_endpoint_spec(method, path)` | READ | 阶段 1 已经展开过 `$ref` 的 operation |
| `run_cases(scope, module=None, case_id=None)` | RUN | 调用 `runner.run`（`base_url` 取自 deps）。返回 run_id、汇总行，以及未通过用例的列表：标题、状态、第一条失败断言、缺失变量和错误。不返回响应体 |
| `get_run_result(run_id, case_id=None)` | RUN | 整次运行，或单条用例的请求、断言结果和响应。响应体截断到 2 KB |
| `list_reports(module=None, limit=5)` | RUN | 复用 `qp/reports.py` |
| `compare_reports(module=None, a=None, b=None)` | RUN | 见第 6 节；不给 a、b 时比较最近两次报告 |

- `run_cases` 不需要审批：总体方案规定「范围明确就直接运行」。
- 「有歧义先列候选」靠这两点实现：`run_cases` 的 `case_id` 只接受 UUID；`list_cases(title_contains=...)` 返回所有候选，instructions 要求候选不止一条时先问用户。

## 4. 生成：`generate_drafts`（`qp/agent/generate.py`）

```python
async def generate_drafts(ctx: GenerationContext, instruction: str, *,
                          model=None, previous: DraftSet | None = None,
                          feedback: str | None = None) -> DraftResult
# GenerationContext: session_factory, service, module, selected_case_ids
# DraftResult: drafts: DraftSet, warnings: list[str], messages: list[ModelMessage], usage
```

- `generator_agent`：`output_type=DraftSet`，只挂 READ_TOOLS（不能运行，也不能保存），`retries=2`。
- `UsageLimits(request_limit=15)` 防止模型反复调用工具不收敛。
- **`@output_validator`**：读取模块用例和 endpoint 后执行 `validate_drafts`，有 errors 就抛 `ModelRetry`，消息里列出每一条错误。warnings 附到 DraftResult 上。
- `previous` 和 `feedback` 用于修改已有草稿：用户拒绝并给出意见后，带上原草稿重新生成。
- `messages = result.all_messages()`，可以用 `ModelMessagesTypeAdapter` 序列化。阶段 3 靠它查看工具调用轨迹做归因。
- **生成器 instructions 的要点**（`prompts.py`）：
  - 起草前必须先调用 `list_cases` 和 `get_endpoint_spec`。
  - 只断言 OpenAPI 写明的行为（约束、响应码、字段）。文档没有规定的，标 `needs_confirmation` 并写明原因，不对这部分下断言。
  - 已覆盖的点写进 `covered`，不要重复生成。输入相同、只缺断言时用 update。
  - 唯一性数据用 `{{run_id}}`。尽量复用已有变量，缺什么就加前置用例并标 `is_prerequisite`。
  - **注意副作用：** 新增的用例会创建资源时，放在不影响后续断言的位置（例如不要插到「订单列表 total=1」之前），或者补一条清理用例；不要提取与已有变量同名的变量。
  - `basis` 要引用具体的 schema 字段或约束。
- 动态 instructions 注入服务名、模块名和选中用例的标题。

## 5. 对话：`chat_agent` 与 `ChatSession`（`qp/agent/chat.py`）

- `chat_agent`：`output_type=[str, DeferredToolRequests]`，挂 READ_TOOLS、RUN_TOOLS，以及下面两个工具：
  - `draft_cases(instruction, revise_batch=None, feedback=None)`：调用 `generate_drafts`（传入 `usage=ctx.usage`，用量计入同一次运行），把结果存成新的批次（`b1`、`b2`…）。返回给对话模型的是批次号、每条草稿的 key、标题、覆盖点和 warnings，以及 covered 列表。
  - `save_cases(batch_id, keys=None)`：**`requires_approval=True`**。批准后在一个事务里调用 `apply_drafts`，返回新建、修改的 UUID。
- **对话 instructions 的要点：**
  - 用户要生成用例时，先调 `draft_cases`，向用户概述草稿，再调 `save_cases` 请求保存。`save_cases` 返回之前，不能说已经保存。
  - 运行范围明确就直接 `run_cases`；有歧义就列出候选让用户选。
  - 解释通过率变化时，必须先调 `compare_reports`，只依据 diff 的内容作答。
- **`ChatSession`**：负责对话逻辑，不碰终端输入输出，阶段 4 的 SSE 接口直接复用。
  - `send(text, on_event) -> Turn`：保存历史；用 `event_stream_handler` 把工具调用和结果事件交给 `on_event`。
  - 运行结果是 `DeferredToolRequests` 时，Turn 带上待审批项，审批项里附有对应批次的草稿。
  - `resolve(decisions) -> Turn`：把审批结果组装成 `DeferredToolResults` 后继续运行。三种结果：
    - `True`：全部保存。
    - `ToolApproved(override_args={"batch_id": ..., "keys": [...]})`：只保存选中的草稿。
    - `ToolDenied(message=用户意见)`：不保存，把意见交还模型。

## 6. 报告 diff（`qp/agent/compare.py`、`qp/reports.py`）

- `qp/reports.py`：把 `cli.read_report` 里的查询抽成 `load_run(factory, run_id)` 和 `recent_reports(factory, module_id, n)`。`cli` 的 `report list/show` 改成调用它们，行为不变。
- `compare(a: RunSummary, b: RunSummary) -> ReportDiff`，纯函数，用 `case_id` 配对：

| 字段 | 内容 |
|---|---|
| `a`、`b` | run id、时间、base_url、各项计数、通过率；外加 `pass_rate_delta` |
| `changed` | 两次状态不同的用例：标题、两边状态，b 中失败的断言（预期/实际）、错误和缺失变量 |
| `skip_roots` | b 中因缺变量被跳过的用例 → 往前找最近一条在 `case_snapshot.extract` 里声明了该变量的用例，给出它的标题和状态；找不到就写「没有上游用例提供」 |
| `added` / `removed` | 只出现在 b，或只出现在 a 的用例 |
| `modified` | 同一个 id，但 `case_snapshot` 的请求或断言变了。用来区分「用例改了」和「系统行为变了」 |
| `still_failing` | 两次都没有通过的用例 |

- 两次运行属于不同模块时报错。
- `qp report diff [A B] --module M [--service S]`：不给 A、B 时比较最近两次报告，渲染在 `output/assistant.py`。

## 7. CLI

| 命令 | 说明 |
|---|---|
| `qp chat --module M [--service S] [--case UUID ...] [--base-url URL] [--model NAME] [--transcript PATH]` | 交互式助手 |
| `qp draft --module M "指令" [--service S] [--case UUID ...] [--model NAME] [--json PATH]` | 非交互生成，只打印草稿，不保存；`--json` 写出 DraftResult（含消息轨迹） |
| `qp report diff [A B] --module M` | 见第 6 节 |

`qp chat` 的交互方式：
- 用 prompt-toolkit 的 `PromptSession.prompt_async` 读取输入，交互模式参考 coding_agent_cli 的 `ui/`。
- 工具调用逐行打印，如 `◆ get_endpoint_spec(POST /orders)`；最终回复按 Markdown 渲染。
- **审批界面：** 用表格列出草稿：key、动作、标题、请求摘要、断言、覆盖点、依据；`needs_confirmation` 用 ⚠ 标出，warnings 显示为黄色。然后让用户选：
  - `a` 全部保存
  - `s` 输入要保存的 key
  - `r` 拒绝，并输入修改意见
- 命令：`/exit`、`/clear`（清空历史和草稿批次）。
- `--transcript`：退出时写出完整消息记录和所有草稿批次，用于演示留档和排查。
- 缺 `DEEPSEEK_API_KEY`、模块不存在时以退出码 2 结束。为了能测试 REPL 循环，输入函数可以注入。

## 8. 测试设计（每组先写测试，确认红了，再实现）

**夹具：** `agent_helpers.script(steps)` 用 `FunctionModel` 依次发出预设的工具调用和最终输出，并记录每次请求收到的 `ToolReturnPart` 和 `RetryPromptPart`，用来断言工具收到的参数和返回的内容。HTTP 用 respx 模拟。

| 文件 | 覆盖 |
|---|---|
| unit/test_drafts | CaseDraft 的字段约束（update 与 target、create 与 insert_after、`case.id` 必须为空）；`plan_order`：插到锚点后、同锚点保序、链式锚点、未选中锚点向上回退、None 插到末尾、前向引用和环报错；`validate_drafts` 每种 error；三种 warning：重复、依赖缺失（同批前置用例提供的变量算可用）、变量覆盖 |
| unit/test_compare | 参数化构造两份 RunSummary：状态变化、新增和删除、snapshot 被修改、跳过找到根因或找不到、通过率差值、两份完全相同时 diff 为空、不同模块报错 |
| unit/test_model_config | 缺 key 时调用才报错；带 `:` 的名字交给 infer_model；默认取 `QP_AI_MODEL` |
| db/test_apply_drafts | position 重新编号；update 保留 id 和 position；只保存选中的草稿；目标用例在审批期间被删除时整体不写入；并发场景下的行锁 |
| db/test_agent_tools | 每个工具：`list_cases` 的 provides/requires 和 `title_contains` 多候选；模块不存在、UUID 不属于模块时触发 retry；`get_endpoint_spec` 返回展开后的定义；`run_cases` 写入 test_run 并返回精简汇总（respx 模拟 SUT）；`get_run_result` 截断；`compare_reports` 默认比较最近两次报告 |
| db/test_generate | `generate_drafts` 返回 DraftSet、warnings 和含工具调用的 messages；第一次输出锚点不存在 → 收到 retry 提示 → 第二次合法；超出 request_limit 时抛出可识别的异常；生成器不能调用 run 或 save 类工具 |
| db/test_chat_session | `draft_cases` → `save_cases` 产出 DeferredToolRequests，**批准前库里没有变化**；全部批准后写入；`override_args` 只保存部分草稿；拒绝时模型收到用户意见、库不变；`on_event` 收到工具调用事件 |
| db/test_cli | `qp report diff`；`qp draft --json`（monkeypatch 成 FunctionModel）；`qp chat` 注入输入，走一遍「生成 → 批准 → /exit」；缺 key 时退出码 2 |
| e2e/test_assistant_live | 真实 SUT + 种子用例 + 脚本化 FunctionModel：起草 quantity 0/99/100 并插到「删除后查单」之后、「删除账号」之前；保存后在无缺陷 SUT 上跑 order 模块全部通过；与保存前的报告 diff，`added` 正好是这 3 条 |

## 9. CI

- 不新增 job。`backend-test` 跑 unit 和 db 测试，不需要 `DEEPSEEK_API_KEY`，conftest 已经禁止真实请求。
- `regression` 里的 `pytest -m e2e` 会自动带上 `test_assistant_live`。
- 真实模型只在本地手动演示时使用（第 11 节验收）。CI 中用真实模型做评测是阶段 3 `eval.yml` 的事。

## 10. 实施顺序（TDD，每步一个提交）

0. 开工前先拉开发分支：`git switch master && git pull`，然后 `git switch -c feat/phase-2-ai-assistant`。下面每一步都提交在这个分支上；全部完成、CI 通过后提 PR 合回 master。
1. 依赖、配置、`build_model`、conftest 禁止真实请求、`agent_helpers`；把本方案提交为 `docs/阶段2-AI助手方案.md`。
2. 草稿模型、`plan_order`、`validate_drafts`，以及 `render.placeholders`（都是纯函数）。
3. `apply_drafts`。
4. 抽出 `qp/reports.py`（cli 改为调用它，原有测试保持通过）。
5. `compare` 和 `qp report diff`。
6. 只读工具：list_modules、list_cases、get_case、list_endpoints、get_endpoint_spec。
7. 运行类工具：run_cases、get_run_result、list_reports、compare_reports。
8. 生成器 agent、prompts、`generate_drafts`、output validator、`qp draft`。
9. 对话 agent、`draft_cases` / `save_cases`（审批）、`ChatSession`。
10. `qp chat` 的 REPL、rich 渲染、`--transcript`。
11. e2e 测试、`backend/README.md` 增加「AI 助手」一节（配置 key、命令、演示脚本），然后用真实模型走一遍演示并记录结果。

## 11. 验收（对应总体方案）

- `cd backend && uv run pytest` 全部通过，`ruff check`、`ruff format --check` 无告警；不设置 `DEEPSEEK_API_KEY` 也能全部通过。
- **真实模型演示**：`docker compose up -d --wait mysql sut`，导入种子用例，设置 `DEEPSEEK_API_KEY`，然后 `qp chat --module order`：
  1. 输入「补测 quantity 的边界值」。助手调用 `list_cases` 和 `get_endpoint_spec`，指出 quantity=1 已由「下单 quantity=1」覆盖，起草 0（422）、99（201）、100（422）三条。草稿的位置不破坏「订单列表 total=1」的断言，也不覆盖 `order_id`。
  2. 选择 `a` 批准保存。`qp run --module order` 在无缺陷的 SUT 上全部通过（证明草稿没有误报，也没有破坏已有用例）。
  3. 用 `SUT_BUGS=reject_99` 重启 SUT，在对话中说「再跑一次 order 模块」：quantity=99 那条失败。
  4. 问「通过率为什么下降」：助手调用 `compare_reports`，指出 99 那条由 pass 变为 fail，`status_eq` 预期 201、实际 400（阶段 0 的 `reject_99` 业务错误），并且没有其他变化。
  5. 用 `--transcript` 保存这次对话；`qp report diff --module order` 输出同样的结论。
- `qp draft --module order "补测 quantity 边界" --json drafts.json` 产出草稿和消息轨迹，供阶段 3 参考。
- push 后 `backend-test`、`regression`（含新的 e2e）、`bug-canary`、`sut-test` 都通过，PR 合入 master。

## 本轮产出

本轮只产出这份阶段 2 详细方案。批准后把它保存到 `docs/阶段2-AI助手方案.md`，不写代码。实现在后续对话中进行。

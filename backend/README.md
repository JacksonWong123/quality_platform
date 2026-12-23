# API 自动化框架

`qp` 根据 YAML 定义的步骤执行 HTTP 请求。MySQL 保存服务目录、用例、运行开始时的快照和每一步结果。每个模块都可以单独运行。

## 启动并执行第一份报告

在仓库根目录启动阶段 0 的 SUT 和 MySQL，再进入 `backend/`。需要 Docker Compose、uv 和 Python 3.12。

```sh
docker compose up -d --wait --build mysql sut
cd backend
uv sync --frozen
uv run alembic upgrade head
uv run qp service add --name shop --base-url http://127.0.0.1:8001 \
  --openapi-url http://127.0.0.1:8001/openapi.json
uv run qp service list
uv run qp import ../cases/account.yaml ../cases/order.yaml ../ci/canary.yaml
uv run qp run --module account
uv run qp run --module order --junit reports/order.xml
uv run qp report list --module order
uv run qp report show --module order
```

默认平台库为 `mysql+asyncmy://qp:qp@127.0.0.1:3306/qp`，可通过 `QP_DATABASE_URL` 覆盖。HTTP 超时由 `QP_HTTP_TIMEOUT` 设置，单位秒，默认 10。从仓库根目录执行 CLI 时使用 `uv run --project backend qp ...`，文件路径相对当前工作目录解析。

## 运行范围和退出码

```sh
# 单条注册，只预置 run_id
uv run qp run --case 3b44be71-6dee-4a85-8b3b-e7d238de7258
# 从下单开始，依赖登录变量的用例会跳过
uv run qp run --module order --from 6c0ccfef-70d4-4ce1-b99c-b461dab9505d
# 指向另一个 SUT，实际地址会保存在报告里
uv run qp run --module order --base-url http://127.0.0.1:8002
uv run qp report show 1
```

退出码 0 表示所有用例通过，1 表示有断言失败、必需提取失败或用例跳过，2 表示用例执行出错或命令出错。通过率以所有选中用例为分母。单条运行时缺少变量会报错。每次运行独立生成 12 位十六进制 `run_id`，同次运行的用例共享提取值。

用例中的字符串可以写两种定长占位符，执行时渲染：

- `{{text:N}}`：N 取 1–10000，渲染成恰好 N 个字母数字。每 10 个字符一组，组末是累计长度，例如 `aaaaaaaa10aaaaaaaa20`。
- `{{email:N}}`：N 取 18–320（要放下完整的 12 位 `run_id`），渲染成恰好 N 个字符、格式合法的 email，本地部分以 `run_id` 开头，所以每次运行都不同。超过 254 时只因过长而不合法，可用来测上限越界。`text:`、`email:` 写法不对或 N 超出范围时，生成阶段要求模型重写，执行阶段按缺少变量跳过，不会原样发送。

两种占位符都能与字面量或变量拼接，例如 `x'{{text:198}}`。断言写同一个占位符时，渲染结果与请求一致。超出范围的 N 按缺少变量处理。AI 助手起草的请求和断言里不能有 100 个以上的手写字符，测长度边界必须使用占位符；标题、说明等文字不受限制。

每条结果提交后才通知 `on_progress(result)`，回调可以同步或异步。

`report list` 仅列整模块报告，可传 `--limit`。`report show RUN_ID` 能回放任意范围的运行，显示原始用例快照。设置 `GITHUB_STEP_SUMMARY` 后，`run` 追加汇总和未通过用例。

**演示库保存完整请求头、请求体、提取变量和断言结果，可能含明文 token 和密码。** 响应体记录最多 64 KiB，超出时记录截断标记，断言和提取仍使用完整响应。

## 管理服务和用例

```sh
uv run qp service add --name shop --base-url http://127.0.0.1:8001 \
  --openapi-file tests/fixtures/shop_openapi.json --header 'Accept=application/json'
uv run qp import ../cases/order.yaml --dry-run
uv run qp export --module order --service shop -o /tmp/order.yaml
```

重复同步同名服务会更新服务地址、公共请求头、接口和模块。已移除的接口保留删除标记。多个服务有同名模块时，导出、运行和查看报告都用 `--service` 指定服务。

每个 YAML 文件单独提交。导入按 UUID 更新、按文件顺序排列，已有的其他用例按原顺序放在末尾。`--prune` 删除文件未列出的用例。`--dry-run` 预览差异。缺少 UUID 时会在提交后回写源文件，可通过 `--no-write-back` 关闭。重复导入应使用带 UUID 的文件。

```yaml
service: shop
module: order
cases:
  - title: 查看订单
    method: GET
    path: /orders/{id}
    path_params: {id: "{{order_id}}"}
    headers: {Authorization: "Bearer {{token}}"}
    assertions:
      - {type: status_eq, expected: 200}
      - {type: json_eq, path: data.id, expected: "{{order_id}}"}
      - {type: json_exists, path: data.remark}
      - {type: json_not_exists, path: data.password}
    extract:
      - {var: product, path: data.product, required: true}
```

用例支持 GET、POST、PUT、PATCH、DELETE。`path_params` 必须与路径中的占位符一一对应。`query` 支持标量和标量列表，空值省略。请求头按名称忽略大小写合并，用例头的值为 `null` 时移除该头。提供 `body` 即发送 JSON；显式 `body_type: json` 可发送 JSON `null`。独占字符串的 `{{var}}` 保留原类型，嵌入文本时执行字符串插值。JSON 路径支持 `data.items[-1].id`、`["a.b"]` 和表示整份响应的空字符串。全部断言通过后才提取，必需路径缺失会使该条用例的全部提取失效。

## 验证

```sh
uv run ruff check
uv run ruff format --check
uv run pytest tests/unit
uv run pytest
QP_E2E_SUT_URL=http://127.0.0.1:8001 uv run pytest -m e2e
```

DB 测试会重建 `QP_TEST_DATABASE_URL` 指定库的所有表，默认使用本地 `qp_test`。请使用以 `_test` 结尾的专属测试库。真实 SUT 测试会注册临时账号。

在仓库根目录按以下顺序验证缺陷开关并恢复 SUT。正常模式的 canary 应当四条全部通过。

```sh
SUT_BUGS=reject_99 docker compose up -d --wait --force-recreate --no-deps sut
code=0
uv run --project backend qp run --module canary --junit /tmp/canary.xml || code=$?
test "$code" -eq 1 && python3 ci/check_canary.py /tmp/canary.xml
SUT_BUGS= docker compose up -d --wait --force-recreate --no-deps sut
```

CI 的 `backend-test` 检查格式并运行单元与数据库测试。`regression` 在正常 SUT 上运行三个模块和端到端测试，上传 `regression-junit`。`bug-canary` 检查开启缺陷后仅有 quantity=99 下单失败。

## AI 助手

先按上文启动服务、迁移平台库并导入订单模块。真实模型使用环境变量 `DEEPSEEK_API_KEY`，默认模型为 `deepseek-flash`。可通过 `QP_AI_MODEL` 或单次命令的 `--model` 指定模型。带供应商前缀的名称（如 `openai:gpt-4o`）使用该供应商的凭据。

```sh
cd backend  # 从仓库根目录执行
uv run qp draft --service shop --module order '补测 quantity 的边界值' --json /tmp/drafts.json
uv run qp chat --service shop --module order --transcript /tmp/order-chat.json
```

`draft` 输出草稿、告警、模型用量及消息轨迹。两条命令都支持重复传入 `--case UUID` 选中用例。聊天时输入「补测 quantity 的边界值」，核对已覆盖的 quantity=1、新草稿的断言和插入位置。审批界面输入 `a` 保存本次请求中的全部草稿，`s` 按 key 选择，`r` 拒绝并给出修改意见。批准的内容保存在数据库中，可用 `qp export` 导出。输入 `/clear` 开始新会话，`/exit` 退出。轨迹包含模型读取的用例和工具结果，请按其中数据的权限保存。

**演示流程**

1. 批准草稿后，在对话里输入「运行 order 模块」，或另开终端运行 `uv run qp run --module order`。记录正常模式报告。
2. 在仓库根目录执行 `SUT_BUGS=reject_99 docker compose up -d --wait --force-recreate --no-deps sut`。在对话里输入「再跑一次 order 模块」，然后问「通过率为什么下降」。
3. 输入 `/exit` 保存 transcript。在 `backend/` 运行 `uv run qp report diff --module order` 核对最近两份报告。也可用 `uv run qp report diff A B --module order` 指定两次运行。
4. 在仓库根目录执行 `SUT_BUGS= docker compose up -d --wait --force-recreate --no-deps sut` 恢复正常模式。

**已验证的回归基线**　脚本化 FunctionModel 通过同一个审批入口新增 0、99、100 三条边界用例，真实 SUT 从 12/12 通过变为 15/15 通过。开启 `reject_99` 后为 14/15，仅 quantity=99 从 pass 变为 fail，`status_eq` 预期 201，实际为 400。0 和 100 的 schema 校验仍返回 422。复现正常路径用 `QP_E2E_SUT_URL=http://127.0.0.1:8001 uv run pytest -m e2e`，同时设置 `QP_E2E_FAULT_URL` 指向开启缺陷的第二个实例可验证失败归因。

**2026-12-15 真实模型演示**　使用 `deepseek-flash` 和原始 12 条订单用例。独立运行 `qp draft` 得到 7 条草稿。聊天中输入「补测 quantity 的边界值」后，首批 11 条草稿也涵盖了类型校验、PATCH 和清理场景。拒绝该批后库中仍有 12 条用例。明确限定为 POST /orders 的 0、99、100 三个整数边界后，第二批恰好 3 条，审批后插入「删除后查单」与「删除账号」之间。模型正确指出 quantity=1 已有覆盖，以及软删除账号会保留已有订单。

正常模式报告 2 为 15/15 通过。在相同地址开启 `reject_99` 后，聊天助手运行同一模块，报告 3 为 14/15 通过。助手在运行后调用了 `compare_reports`，回答「通过率为什么下降」时复用了该结果。明确要求重新比较报告 2 和 3 后，助手再次调用工具。两次解读均与 `qp report diff 2 3 --module order` 一致，唯一下降来自 quantity=99 的 `status_eq`，预期 201，实际 400。

## AI 助手评测

在仓库根目录执行 `docker compose up -d --wait --build mysql sut`，然后进入 `backend/`。评测会为每个任务分别创建种子工作区和样本工作区，向同一份 OpenAPI 同步各自的服务。每种配置重启一次 SUT，每条用例通过 HTTP 执行。结果来自执行器记录的请求、响应和断言。

```sh
uv run qp eval check
uv run qp eval run --model reference --only order-qty-boundary --repeat 1 --bugs reject_99,accept_100,create_qty_zero_ok
uv run qp eval run --model reference --repeat 1 --out ../evals/results/reference
uv run qp eval run --model reference --repeat 1 --tasks ../evals/holdout --out ../evals/results/reference-holdout
uv run qp eval run --model deepseek-flash --only order-qty-boundary,account-email --repeat 1
uv run qp eval report ../evals/results/reference
uv run qp eval review ../evals/results/reference
uv run qp eval audit ../evals/results/comparison --by <抽查人> --kind human --n 20 --seed 123
uv run qp eval compare ../evals/results/baseline ../evals/results/comparison
```

报告第一节是「可信度」：有效样本数、生成失败（区分模型和框架原因）、未判定的点、参考答案自检、匹配器抽查和已确认的非模型条目，最后给出「可用于对比」「待人工抽查」或「不可用」。框架原因的生成失败、未判定的点超过 3 个、参考答案自检未通过、模型运行的匹配结果不足 20 条、抽查不是人工完成、运行或重评分时工作区有未提交改动，都会判为不可用。模型运行至少要有 20 条人工抽查才算可用，参考答案运行不需要抽查。抽查用 `--by` 写姓名、`--kind human|agent` 声明身份；写成 AI 助手的名字却声明 human 会被拒绝。AI 助手的抽查另存，报告里单列、不计入，人工仍可抽查同样的条目。

`evals/tasks` 是主任务集，`evals/holdout` 是留出任务，不参与调提示词，用 `--tasks ../evals/holdout` 单独运行、单独对比。改提示词前后各跑一次；新提示词提交之前，只看留出结果的「可信度」一节，不看逐点结果和归因。留出任务选自已知的薄弱场景，衡量的是这些方向上的迁移，不是对任意任务的泛化。场景覆盖表的「去重后命中」把不同任务里请求和预期都相同的点算作一个场景，任何一个任务命中就算命中。

运行和重评分在读取任务前记录提交号和工作区状态，结束时再核对一次；仓库里除输出（`evals/baselines`、`evals/labels.yaml`）、本次命令写出的目录、文档和被忽略文件外有任何改动或未跟踪文件，都记为未提交改动。任务文件、种子和 `bugs.yaml` 加载时各读一次，整次运行都用这一份。重评分先把来源结果复制到临时目录再评分，来源不是 HEAD 里原样提交的、或要从数据库恢复执行记录，也判不可用；`--tasks` 指定的任务目录和种子不是 HEAD 里原样提交的，记为未提交改动。这些检查不防运行期间改了又改回的文件。manifest 记录评分版本 `scorer_version`，`report`、`compare` 和 `labels` 只读当前版本的结果，旧版本须先重评分。评分代码的指纹由 `tests/unit/test_eval_scorer_version.py` 固定，覆盖评分模块和它们导入的全部 `qp` 模块，只排除 `qp/eval/results.py` 的 `NOT_SCORING` 里写明理由的在线运行模块；改动评分代码时须判断是否加版本号。「可信度」一节还有一行「占位符断言（模型草稿）」，记录请求和 `json_eq` 都用占位符的草稿：命中的覆盖点要求该字段才算已验证，另列未通过、未执行和覆盖点不要求该字段的条数；只作记录、不影响结论。之后依次是场景覆盖、缺陷检出、草稿质量、成本、归因和样本明细。

`compare` 要求两边的任务定义相同，否则报错，提示先用当前任务重评分两边；`--allow-task-diff` 只输出警告。每个点按 3 次重复里的命中次数比较，变化不少于 2 次才列为变化，变化 1 次归入噪声范围。任一边可信度为不可用时，结果开头会标明不可用于结论。

`QP_EVAL_DATABASE_URL` 默认连接本地 MySQL 的 `qp_eval`，启动时迁移，`--fresh` 清空该评测库的平台数据。已有 MySQL 数据卷需要具备仓库初始化 SQL 中的 `qp_eval` 库及授权。`--sut external --bugs none` 可对正在运行的无缺陷练习 SUT 做覆盖评测。真实模型使用阶段 2 的模型配置。评测期间应独占 SUT。

Compose 模式每轮开始前清空并重建独立的 SUT 库 `shop_eval`，一轮内所有开关和复跑共用数据，最后恢复开发库 `shop`。`QP_EVAL_SUT_DATABASE_URL` 默认是 `mysql+asyncmy://qp:qp@127.0.0.1:3306/shop_eval`，必须指向独立的 `_eval` 库。已有卷在仓库根目录执行一次以下命令补建库和授权。external 模式不会清库，需要自行准备干净的数据。

```sh
docker compose exec -T mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < docker/mysql/init/01-databases.sql
```

### 重评分和人工复核

在 `backend/` 中执行以下命令，输入目录须为完整的一轮结果，输出目录须为空。新版结果包含 `executions.jsonl`，存放无缺陷首轮和复跑记录。重评分使用当前任务和匹配器，复用原有检出，不调用模型或执行用例。`bugs.yaml` 变化时，从运行记录的提交读出当时的开关目录（须与记录的哈希一致），逐个比较开关定义，`note` 只是说明，不算定义变化。有开关定义变了时拒绝重评分；加 `--stale-bugs` 后照常重评分，这些开关记在 `stale_bugs`，报告里标为已失效，不计入草稿新增检出，`compare` 两边都排除。`report`、`compare` 和 `labels` 只读当前格式（`samples.jsonl` 的 `schema_version` 为 2），旧结果须先重评分。重评分会分配新的运行 ID，并在 `rescored.from_id` 记下来源。运行之后改过的参考答案不会被重新执行，这些任务列在 `stale_references` 中，不参与参考答案自检，由 CI 的 `eval-reference` 验证。

v1 已用旧开关完成重评分并[归档](../evals/baselines/deepseek-flash-v1/report.md)。v2 起，`status_unvalidated` 对所有整数按 ENUM 序号处理，`order-status/status-2` 同步接受任意整数。重评 v1 需要加 `--stale-bugs`，`status_unvalidated` 记为已失效。

以下两段是旧指标下的记录；v2 受框架问题影响，已由 v2b 取代，见 [评测可靠性方案](../docs/阶段3B-评测可靠性方案.md)。

**v1 → v2（每任务三次）。** 两版各有一条草稿用整数 1 测 status，评分定义放宽后命中从 0/3 变为 1/3。v2 运行后，三个跨账号订单待确认点的 `allow` 又放宽为允许检查 `error` 及其子路径存在。同一批 v2 草稿重评后，待确认准确率从 8/15 升至 11/15（v1 为 9/15），稳定命中从 38/76 升至 41/76（v1 为 46/76）。检出矩阵在这次重评前后相同。

v1 因订单备注长度写错产生 6 条误报、9 条跳过，v2 两项均为 0。v2 仍有 3 条误报和 1 条跳过来自长度正确但格式无效的邮箱，另有 3 个样本因说明文字触发长字符串校验而生成失败。总误报从 11 降到 4，文档覆盖从 156/180 降到 144/180，模型请求从 242 增至 341，token 从 217 万增至 425 万。

```sh
src=../evals/results/deepseek-flash-v2
dest=${src}-rescored
uv run qp eval rescore "$src" --out "$dest"
```

直接复核原始运行时使用下面的 `dest`。复核重评分结果时沿用上一步的 `dest`，先用 `labels migrate` 把来源运行的标注带过来：能对应上的旧条目（同 ID，或原先按草稿拆开的 `weak`、`hedged` 等并入对应点的 `miss`）映射到新类别，带上原备注，全部标为待确认；对应不上的旧条目只在终端列出。

```sh
uv run qp eval labels migrate "$dest" --out "$dest/review.yaml"
```

```sh
dest=../evals/results/deepseek-flash-v2
uv run qp eval labels export "$dest" --out "$dest/review.yaml"
# 已有建议时可原地刷新证据，保留类别、理由、来源和确认状态
uv run qp eval labels export "$dest" --out "$dest/review.yaml" --merge "$dest/review.yaml"
# 逐条复核后再导入，并独立抽查匹配器
uv run qp eval labels import "$dest" "$dest/review.yaml"
uv run qp eval audit "$dest" --by <抽查人> --kind human --n 20 --seed 123
```

导出只包含未确认项，已有文件不会被覆盖。对照 `trace` 检查草稿和执行依据，在 `category` 和 `note` 中填写类别与理由，保留建议来源 `suggested_by`。类别分两层。责任在模型的有：未想到隐含场景、没用好上下文、过度保守（能推出预期却只标待确认）、编造预期、用例写错（结构、依赖、数据准备）；责任不在模型的有：评测规则误判（任务定义或匹配器）、框架或工具问题（生成校验、工具、SUT 数据）。旧标注的类别显示时自动映射到新类别。导入会先校验运行 ID、条目 ID 和类别，仅把 `confirmed: true` 的项目写入 `evals/labels.yaml` 并更新报告。独立抽查结果单独计入一致率，`--by` 记下抽查人。

模型认证、配额、模型不存在或 HTTP 401、402、403 错误会中止整轮评测。进行中的生成结束后恢复 SUT，退出码为 2。目录中保留轨迹，不生成清单和报告。重新运行时使用新的空目录。

### 任务与计分

任务 YAML 中的 `seed` 相对任务文件解析。`points` 定义待覆盖请求，`covered` 记录已有覆盖，`reference` 保存用于自检的 CaseDraft 列表。标题锚点 `@title:标题` 在各工作区解析为新的 UUID。文档写明的场景用 `documented`，可推断的场景用 `implied`，待确认场景用 `unspecified` 并列出允许的状态无关断言。参考答案和模型输出使用同一匹配器。

每次运行在 `evals/results/` 下生成清单、逐样本 JSONL、种子结果、轨迹和 Markdown 报告。人工复核写入 `evals/labels.yaml`，选定的结果可复制到 `evals/baselines/`。每个点每次重复只有一个结果，取相关草稿中最好的：命中、预期错误、断言不足、未标待确认、未判定、未执行（草稿被跳过或出错）、未起草。每个没命中的点只出一条归因条目；跳过的草稿并到它所依赖的失败草稿下；生成失败只出一条。检出只计同一条用例在无缺陷配置通过、切换开关后断言失败的记录，且这条用例请求的是开关影响的接口：`bugs.yaml` 的 `endpoints`，加上能看到开关效果的 `observed_at`（例如改单没保存，要靠之后的查单发现）。其他接口上的失败记为「间接检出」，写在说明列，不计入草稿新增。所有开关跑完后会再做一次无缺陷运行；第一次通过、这次不通过的用例记为「不可重复执行」（通常是用了固定数据，第二次运行就冲突），不参与检出，归因预分类为「用例写错」，参考答案模式下出现即返回 1。「草稿新增」按任务比较：任务加入草稿后检出、而它自己的种子没有检出才算；核心指标「草稿新增检出」是种子都没检出的开关中，草稿检出的「开关 × 重复」比例。「非目标任务」只看草稿用例的检出。`bugs.yaml` 的 `note` 显示在说明列，用来说明按规则检不出的开关。目录中 `implemented: false` 的条目保留为未运行，完整参考验收对此返回 1。参数、服务或数据库错误返回 2。

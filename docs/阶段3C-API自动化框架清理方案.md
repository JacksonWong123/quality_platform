# 阶段 3C 详细方案：API 自动化框架可靠性与清理（`backend/qp/` 执行框架）

> 本方案批准后原样保存为 `docs/阶段3C-API自动化框架清理方案.md`，并在 `docs/MVP总体方案.md` 的阶段 3 一节加上链接。**批准后只落这两处文档，不改代码、不提交**；实施另行开始，条件见第 4 节。
>
> 3C 是独立方案，改的是[阶段 1](阶段1-API自动化框架方案.md) 交付的执行框架，不改 3A、3B 的任务、评分规则和提示词。

## Context

目标是确认 `qp` 执行框架的结果可信，删掉垃圾代码，让代码好读、好改。

**范围**：`backend/qp` 的 `engine/`、`io/`、`output/`、`db/`、`cli.py`、`reports.py`，以及对应的测试和 README。`agent/`、`eval/` 只跟着改 import 和共用函数，不动提示词和评分规则。

**检查结论**

- 底子是好的：341 条单元测试全过，ruff 无告警，没有发现无人使用的函数或类。数据库测试和 e2e 这轮没跑，因为当时正有评测在用 MySQL 和 SUT。
- 主要风险是**结果会误报**：下表 8 个问题，前 5 个会让人看到错误的通过、错误的对比，或测错接口。
- slop 不在死代码，而在**重复查询、放错位置的模块、过长的导入函数和混杂的 README**。所以预计净删的代码不多，收益主要在结构。

## 已确认的决定（2026-12-23）

- 只做执行框架，不清理 `agent/` 和 `eval/`。
- 空模块的运行退出码改为 2；无断言的用例仍记 pass，只加提示。
- 参考项目只借鉴做法，不引入代码和技术栈。

## 1. 可靠性问题

R1、R3–R7 已用内存脚本复现；R2、R8 由代码确认。

| # | 现状 | 改法 |
|---|---|---|
| R1 | 运行中按 Ctrl-C，数据库里的记录永远停在 `running`。`runner.run` 只捕获 `Exception`，漏了 `CancelledError` | 同时捕获 `asyncio.CancelledError`，写入 `status=error`、`error=运行被中断` 后继续抛出。其他异常记成 `类型: 信息` |
| R2 | `report diff` 默认取最近两次报告，不看状态。没跑完的运行会被当成「用例被移除、通过率下降」 | 默认只取 `finished` 的报告；显式指定未完成的运行则报错。`report list` 仍列出全部 |
| R3 | 空模块退出码是 0，CI 会显示绿色 | `RunSummary.exit_code` 在 `total == 0` 时返回 2，汇总写明「模块没有用例」。`runner.run` 本身不报错 |
| R4 | 没有断言的用例收到 HTTP 500 也是 pass | 仍记 pass。导入时告警；`qp run` 汇总和 GitHub 汇总单列「无断言 N 条，未验证响应」 |
| R5 | 路径参数为 `..` 时，`/orders/{id}` 实际请求了根路径；`.` 变成 `/orders` | `build_request` 填完路径后，若有整段为 `.` 或 `..` 就抛 `ValueError`，用例记 error |
| R6 | `path` 写成 `/orders?status=1` 又有 `query` 时，`status=1` 被悄悄丢掉 | 在 `CaseSpec.check_request` 里拒绝含 `?`、`#` 的 path，提示写到 `query` |
| R7 | 响应含 `NaN` 或孤立代理字符时，用例记 error，已收到的响应也没保存 | `send` 用 `parse_constant` 拒绝 `NaN`，并把编码检查放进同一个 `try`；失败就按非 JSON 处理，保存原文 |
| R8 | OpenAPI 写在路径级的 `parameters` 被丢掉，助手看到的接口定义不完整 | `sync_service` 把它并入每个 operation，同名同位置时以 operation 为准 |

顺带两处小改：
- `cli.dispatch` 遇到 `TypeError`、`AttributeError`、`LookupError` 这类程序错误时打印 traceback，退出码仍为 2。现在只剩一句 `错误: 'x'`，无法定位。
- 框架内的 `read_text`、`write_text` 都写明 `encoding="utf-8"`。

**R6 不要改 `path` 字段的 `pattern`**：它在发给模型的 JSON schema 里，改了会影响 3B 前后两轮评测的可比性。

## 2. 清理 slop

| # | 问题 | 改法 |
|---|---|---|
| S1 | 「未删除的接口」条件写了 4 遍；`find_module` 放在 YAML 模块里，却被 cli、agent、eval 共用 | 新建 `qp/db/queries.py`，收 `find_module`、`active_endpoints`、`endpoint_pairs`、`module_rows`，删掉各处副本 |
| S2 | 报告对比与 AI 无关，却放在 `qp/agent/compare.py`，还造成 `agent` 与 `output` 互相依赖 | 并入 `qp/reports.py`；`show_diff` 移到 `output/console.py`；`INPUT_FIELDS` 移到 `engine/models.py`。删除 `agent/compare.py`，不留转发文件 |
| S3 | `import_file` 80 行，复杂度 18，混着解析、补 UUID、校验、写库、回写 | 拆成 `assign_ids`（补 UUID、查重）和 `sync_cases`（写库、排序、统计），`import_file` 只管流程和事务 |
| S4 | `cli.py` 里「开会话、查模块、取 id」写了 4 遍；`Option = typer.Option` 夹在函数中间 | 提一个 `module_id(factory, name, service)`；别名删掉，直接用 `typer.Option` |
| S5 | 测试文件互相 import（`add_shop`、`steps`、`batch`、`draft`），多处在函数里 import，还有用条件表达式当语句的写法 | 共用函数移到 `tests/helpers.py`（由 `agent_helpers.py` 改名）；import 提到文件顶部；改成普通 `if` |
| S6 | `backend/README.md` 209 行，混着框架用法、AI 演示记录、评测手册和历史实验数据 | 只留安装、运行、用例格式、退出码、验证。评测部分移到 `evals/README.md`，演示记录移到阶段 2 文档，v1→v2 记录移到阶段 3B 文档。只搬不删，修好相对链接 |

## 3. 参考项目

两个名字分开看，忽略大小写和分隔符。

**automatic-test-platform**：同名的有 3 个，最多的只有 6 star。

| 项目 | 看到的情况 | 建议 |
|---|---|---|
| [ashert-hsueh/automatic-test-platform](https://github.com/ashert-hsueh/automatic-test-platform)，0 star，名字完全一致，FastAPI + Vue | 执行任务是占位代码：`sleep(0.5)` 后固定 `success = True`，不发请求，每条都通过。任务状态设为 `RUNNING` 后不再更新，报告也不写库。`request_config` 是不校验的 `dict`。依赖里列了 Playwright、Locust、Allure，但执行引擎目录是空的 | **引以为戒**：假通过和永远 `running` 正是 R3、R4 和 R1 要防的；保留 `CaseSpec` 的严格校验；用到时再加依赖。它的「多环境配置」只在规划书里，本项目已有 `--base-url`，不用加 |
| [linbossdegithub/Automatic_test_platform](https://github.com/linbossdegithub/Automatic_test_platform)，6 star，Python 2.7 + Django | 网页按钮用 `os.system` 调一个外部脚本，不看退出码，再显示目录里最新的 HTML。路径写死在 Windows 桌面。`login/views.py` 里混着登录、博客、地图、上传，还有注释掉的代码和到不了的 `return` | **不采用**：脚本失败时会把上一次的报告当成这一次的。本项目按 run id 存结果，没有这个问题 |

第 3 个 [Nn-y/Automatic-Test-Platform](https://github.com/Nn-y/Automatic-Test-Platform)（Java，1 star）是学生选题项目，接口测试靠 JMeter。只看了 README 和目录，技术路线不同，不采用。

**auto_test_platform**：按 star 取前 3。第 3 名并列 8 star，另一个 luxuia/AutoTestPlatform 是图像识别，与 API 无关。

| 项目 | 看到的情况 | 建议 |
|---|---|---|
| [qiangzhouf/AutotestPlatform](https://github.com/qiangzhouf/AutotestPlatform)，334 star，Python | 唯一有完整接口执行的。断言用 `str(a) == str(b)`，`1` 和 `"1"` 算相等；host 和 cookie 是类变量，50 个线程共用；场景结果写入失败只打印，任务仍标记完成 | **引以为戒**：本项目的严格比较和每次运行独立的上下文要保留；「没跑完却显示完成」正是 R1、R2 要防的 |
| 同上 | 有「场景 → 测试套 → 任务」三层，支持动态时间参数、文件上传、用例前等待 | **以后可借鉴**：一次运行多个模块（可替掉 CI 里的 shell 循环）、时间占位符。属于新功能，本次不做 |
| [huangwnebin/AutoTestPlatform](https://github.com/huangwnebin/AutoTestPlatform)，14 star，Java | README 写明测试引擎尚未开发，只有用例和项目管理 | **不采用**：执行可靠性上没有可参考的内容 |
| [chqichqi/Auto_Test_Platform](https://github.com/chqichqi/Auto_Test_Platform)，8 star，Python | Web UI 测试平台。提交了 venv、`.pyc`、日志和 `.idea`；测试文件是空模板 | **只取教训**：本仓库没有这类文件，保持即可。不引入 Allure，现有 JUnit XML 已够 CI 用 |

## 4. 实施步骤

**动工条件**：等 `feat/phase-3b-task-revision` 合回 master，且没有 `qp eval run` 在跑。评测会检查工作区，中途改代码会把那次结果判为「不可用」；README 和 `drafts.py` 也正被这个分支修改。

**开发约定**：从 master 拉分支，不直接在 master 提交。

```sh
git switch master && git pull
git switch -c feat/phase-3c-framework-cleanup
```

每步一个提交；R 类先写失败的测试，再改代码。

1. 提交本方案和总体方案里的链接。
2. R1、R2：`engine/runner.py`、`reports.py`、`agent/compare.py`。
3. R3、R4：`runner.py`、`output/console.py`、`io/cases_yaml.py`。`test_cli.py` 里两个跑空模块的测试改为预期退出码 2。
4. R5、R6、R7：`engine/http.py`、`engine/models.py`。先查本地库有没有 path 含 `?` 或 `#` 的用例；有就先改数据，否则整个模块会读不出来。
5. R8 和两处小改：`io/openapi.py`、`cli.py`。
6. S1、S2：移动代码，不改行为。
7. S3、S4。
8. S5。
9. S6，并在 README 补充 R3–R6 的新行为。

**评分指纹**：`engine/http.py`、`engine/models.py`、`io/cases_yaml.py`、`agent/drafts.py` 都算评分代码，第 3、4、6、7 步会让 `test_eval_scorer_version` 失败。预期分数不变，所以只更新 `PINNED`，不升 `SCORER_VERSION`。每次更新前先做下面的重评分核对；分数若有变化，就停下来查原因，不能直接改 `PINNED`。

## 5. 测试设计

R 类每项至少一条先失败的测试；S 类不改行为，靠现有测试保证。

| 文件 | 新增 |
|---|---|
| `db/test_runner` | 运行中取消任务后，记录为 `error` 且有 `finished_at`（R1） |
| `unit/test_compare`、`db/test_cli` | 默认对比跳过未完成的运行，显式指定时报错（R2）；空模块退出码 2（R3） |
| `db/test_cases_yaml`、`db/test_cli` | 无断言用例的导入告警和运行汇总计数（R4） |
| `unit/test_http` | 路径段为 `.`、`..` 时报错（R5）；`NaN` 和孤立代理字符按非 JSON 保存原文（R7） |
| `unit/test_case_spec` | path 含 `?`、`#` 时报错；`CaseSpec` 的 JSON schema 不变（R6） |
| `unit/test_openapi_refs` 或 `db/test_openapi_import` | 路径级参数并入，operation 同名参数优先（R8） |

## 6. 验收与验证

以下命令在 `backend/` 执行。

1. **静态检查和测试**：`uv run ruff check`、`uv run ruff format --check`、`uv run pytest`（含数据库测试）。
2. **分数不变**：用当前代码重评分已提交的基线，除运行 id 和时间外应与原结果一致。
   ```sh
   out=$(mktemp -d)/v1r
   uv run qp eval rescore ../evals/baselines/deepseek-flash-v1r --out "$out"
   diff ../evals/baselines/deepseek-flash-v1r/samples.jsonl "$out/samples.jsonl"
   ```
   动工前先在 master 上跑一次，确认 diff 本来就是空的。归档里 10,840 条用例快照没有一条触发 R5 或 R6。
3. **真实 SUT**：启动 compose，导入种子用例，`account`、`order`、`canary` 三个模块全过，再跑 `QP_E2E_SUT_URL=http://127.0.0.1:8001 uv run pytest -m e2e`。
4. **缺陷仍能检出**：以 `SUT_BUGS=reject_99` 重启 SUT，canary 退出码为 1，`ci/check_canary.py` 通过。
5. **手工确认**：
   - 运行中按 Ctrl-C，`qp report list` 显示 `error`，`qp report diff` 不选它。
   - 运行空模块，退出码为 2。
   - 导入一条无断言用例，看到告警，运行汇总里有计数。
6. **依赖方向**：`grep -rn "qp.agent" qp/output qp/reports.py qp/io qp/engine qp/db` 没有结果。
7. CI 全部任务通过后，提 PR 合回 master。

## 不在本方案内

- 拆 `render`、`chat_loop`：略超复杂度阈值，但读得懂。
- 为分层而拆 `runner.py`：`execute_case` 已不碰数据库。
- 删 `evals/baselines`：回归测试在用。
- 一次运行多个模块、时间占位符等新功能。
- `qp/eval` 的长函数和旧格式兼容代码：等 3B 的 v2b、v3 跑完再评估。

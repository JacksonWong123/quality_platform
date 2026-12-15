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

退出码 0 表示所有用例通过，1 表示有断言失败、必需提取失败或用例跳过，2 表示用例执行出错或命令出错。通过率以所有选中用例为分母。单条运行时缺少变量会报错。每次运行独立生成 12 位十六进制 `run_id`，同次运行的用例共享提取值。每条结果提交后才通知 `on_progress(result)`，回调可以同步或异步。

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

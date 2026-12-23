# 账号与订单服务

这是质量平台阶段 0 的待测系统。FastAPI 提供 4 个账号接口和 5 个订单接口，数据写入 MySQL 8.4 的 `shop` 库。所有命令都从仓库根目录开始。

## 用 Docker 启动

```sh
docker compose up -d --wait --build mysql sut
sut/scripts/smoke.sh
```

打开 [Swagger UI](http://127.0.0.1:8001/docs) 可以注册、登录并用返回的 token 调用受保护的接口。[OpenAPI JSON](http://127.0.0.1:8001/openapi.json) 可直接导入平台。冒烟脚本使用 Bash、curl、jq 和 Python 3。每次会注册一个独立账号，然后验证订单的创建、查询、修改、删除和账号删除后的 token 失效。

默认端口是 MySQL 的 3306 和 HTTP 的 8001，均绑定本机回环地址。要调整配置，可以将根目录的 `.env.example` 复制为 `.env` 再修改。若设置了其他 HTTP 端口，用 `SUT_PORT=端口 sut/scripts/smoke.sh` 运行脚本。已有服务地址也可以通过 `SUT_BASE_URL` 指定。

## 验证缺陷开关

`SUT_BUGS` 接受逗号分隔的开关名，允许两侧空白，默认全部关闭。未知名称会阻止服务启动。阶段 0 提供 `reject_99`，开启时，创建和修改订单提交整数 99 都返回 400 和 `invalid_quantity`。OpenAPI 仍声明数量范围为 1 到 99。隐藏接口 `GET /healthz` 返回生效的开关列表。

```sh
SUT_BUGS=reject_99 docker compose up -d --wait --force-recreate --no-deps sut
sut/scripts/smoke.sh reject_99

SUT_BUGS= docker compose up -d --wait --force-recreate --no-deps sut
```

## 用 uv 开发和测试

本地开发需要 Python 3.12 和 uv。可先只启动数据库，在宿主机上运行服务。

```sh
docker compose up -d --wait mysql
cd sut
uv sync --frozen
uv run ruff check
uv run ruff format --check
uv run pytest
uv run uvicorn sut.main:app --port 8001
```

服务默认使用 `mysql+asyncmy://qp:qp@127.0.0.1:3306/shop`。在 shell 中设置 `SUT_DATABASE_URL` 可以覆盖地址。Compose 容器内的数据库主机名是 `mysql`。无查询参数的本机和 Compose 默认连接允许 asyncmy 在首次认证时取回 MySQL 公钥。若数据库密码含 URL 保留字符，请在连接 URL 中使用百分号编码。

pytest 默认连接 `mysql+asyncmy://qp:qp@127.0.0.1:3306/shop_test`。端口或账号有变化时，在 shell 中设置 `SUT_TEST_DATABASE_URL`。测试会重建服务的三张表，并在每个接口测试前清空表数据。请使用专属测试库，其名称必须以 `_test` 结尾。

## 数据卷和初始化

MySQL 在空数据卷上首次启动时创建 `shop`、`shop_test`、`qp`、`qp_test` 和 `qp_eval` 五个库，并给 `qp` 用户授权。后续启动会复用命名卷 `mysql-data`，初始化 SQL 和环境变量中的初始密码只在首次建库时生效。

`docker compose down` 会停止服务并保留数据。需要从零初始化时，`docker compose down -v` 会删除该 Compose 项目的数据卷，包括上述五个库里的全部数据。再次启动后，SUT 会在 lifespan 中创建账号、token 和订单表。

## 评测用的开关

前 30 个来自阶段 3A，最后 5 个供 3B 的留出任务使用。

`GET /healthz` 的 `known` 列出可用开关及接口，`bugs` 列出当前激活的开关。

| 开关 | 接口 | 可观察结果 |
|---|---|---|
| `email_case_sensitive` | POST /accounts | 注册时区分 email 大小写 |
| `email_unvalidated` | POST /accounts | 接受无效 email |
| `reregister_deleted_email` | POST /accounts | 允许使用已删除账号的 email 再注册 |
| `accept_100` | POST /orders | 接受 quantity=100 |
| `create_qty_zero_ok` | POST /orders | 接受 quantity=0 |
| `create_qty_negative_ok` | POST /orders | 接受负数 quantity |
| `quantity_lax_type` | POST /orders | 接受字符串 quantity |
| `product_no_maxlen` | POST /orders | 超长商品名写入失败 |
| `update_qty_unchecked` | PATCH /orders/{id} | 接受非正数 quantity |
| `status_unvalidated` | PATCH /orders/{id} | 跳过订单状态校验，整数按 MySQL ENUM 序号写库。1、2 分别存为 created、cancelled（200），越界整数和非法枚举字符串返回 500，布尔值仍返回 422 |
| `patch_not_saved` | PATCH /orders/{id} | 返回修改但没有持久化 |
| `cancelled_undeletable` | DELETE /orders/{id} | 无法删除已取消订单 |
| `dup_email` | POST /accounts | 相同凭据重复注册返回 201 |
| `sqli_email` | POST /accounts | 含单引号的合法 email 返回 500 |
| `sqli_product` | POST /orders | 含单引号的商品名返回 500 |
| `reject_99` | POST /orders, PATCH /orders/{id} | 拒绝 quantity=99 |
| `login_deleted` | POST /auth/login | 已软删除的账号仍能登录 |
| `deleted_token_patch_account` | PATCH /accounts/{id} | 已删除账号的旧 token 仍能修改账号 |
| `patch_other_account` | PATCH /accounts/{id} | 能修改他人账号 |
| `deleted_token_delete_account` | DELETE /accounts/{id} | 旧 token 能再删一次，返回 204 |
| `delete_other_account` | DELETE /accounts/{id} | 能删除他人账号 |
| `deleted_token_create_order` | POST /orders | 旧 token 仍能下单 |
| `list_leak` | GET /orders | 列表混入他人最新的 1–2 条订单，total 也跟着增加 |
| `deleted_token_get_order` | GET /orders/{id} | 旧 token 仍能查单 |
| `read_others_order` | GET /orders/{id} | 返回他人的订单，状态码 200 |
| `deleted_token_patch_order` | PATCH /orders/{id} | 旧 token 仍能改单 |
| `patch_others_order` | PATCH /orders/{id} | 能修改他人的订单 |
| `auth_bypass_patch` | PATCH /orders/{id} | 不带 token 也能修改任意订单；无效 token 仍返回 401 |
| `delete_others_order` | DELETE /orders/{id} | 能删除他人的订单 |
| `deleted_token_delete_order` | DELETE /orders/{id} | 旧 token 仍能删单 |
| `password_not_saved` | PATCH /accounts/{id} | 修改密码返回 200，但密码没有更新：旧密码仍能登录，新密码不能 |
| `list_hides_cancelled` | GET /orders | 列表不返回已取消的订单，total 也不计入 |
| `rejected_patch_saved` | PATCH /orders/{id} | 本人订单的 quantity 整数越界时返回 422，响应与正常拒绝相同，但越界的值已写库，同一请求里的其他字段不写 |
| `sqli_nickname` | POST /accounts | 注册时 nickname 含单引号返回 500 |
| `auth_bypass_delete_account` | DELETE /accounts/{id} | 不带 token 也能删除任意账号；无效 token 仍返回 401 |

软删除保留 token 记录，旧 token 由鉴权时的 `deleted_at` 检查拒绝；`deleted_token_*` 只在对应接口跳过这一检查。

单引号开关在 SUT 的注册或下单处理函数触发 500，数据库访问始终使用参数绑定。`SUT_PBKDF2_ITERATIONS` 默认 600000，评测重启时使用 1000。密码记录包含迭代次数，升级前的记录仍按原来的 600000 次验证。

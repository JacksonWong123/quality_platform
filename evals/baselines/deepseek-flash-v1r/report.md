# AI 助手评测 · deepseek-flash

运行 `20261223T033920.857290Z`，提交 `8c4f64fdf948b4098b42b767e925c658c06b92da`，每个任务重复 3 次。
由 `20261221T090600.022660Z` 在提交 `c22c1819d3f8c04821fa853dda26a6f16194c986` 按当前任务和规则重评分，未重新生成。

## 可信度

**结论：待人工抽查**

| 检查 | 结果 |
|---|---|
| 有效样本 | 60/60 |
| 生成失败（模型 / 框架） | 0 / 0 |
| 未判定的点（上限 3） | 0 |
| 参考答案自检 | 通过（9 个任务的参考答案在运行后改过，未重跑，由 CI 的 eval-reference 验证：account-duplicate、account-email、account-nickname、order-open、order-patch-qty、order-product、order-qty-boundary、order-remark、order-status） |
| 匹配器抽查 | 0/20 条，一致率 —，抽查人 — |
| 已确认的非模型条目 | 0 |
| 占位符断言（模型草稿） | 本轮未触发 |

「可用于对比」要求：框架原因的生成失败为 0，未判定的点不超过 3 个，参考答案自检通过，匹配器抽查由人工完成（模型运行至少 20 条）。占位符断言一行只作记录，统计请求和 json_eq 都用了占位符的草稿：命中的覆盖点要求这条 json_eq 所断言的字段，算已验证（渲染后的期望参与了判定）；这样的覆盖点匹配到了却没有命中，算未通过，要人工核对是模型写错还是评分链路有误；其余是未执行，或匹配到的覆盖点不要求该字段、验证不到评分链路。

## 场景覆盖

按「点 × 重复」计数。「每次都中」按点计。「去重后命中」按「场景 × 重复」计：不同任务里请求和预期都相同的点算一个场景，任何一个任务命中就算命中。

| 场景 | 命中 | 去重后命中 | 每次都中 | 断言不足 | 预期错误 | 未标待确认 | 未起草 | 未执行 / 未判定 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 文档场景 | 151/180 (83.9%) | 133/150 (88.7%) | 41/60 | 2 | 1 | — | 23 | 3 / 0 |
| 隐含场景 | 9/30 (30.0%) | 9/24 (37.5%) | 0/10 | 2 | 0 | — | 19 | 0 / 0 |
| 待确认场景 | 14/24 (58.3%) | 13/18 (72.2%) | 2/8 | 0 | 3 | 0 | 7 | 0 / 0 |

其中开放任务 `order-open`：20/39 (51.3%)，指令没有点名要测的内容。

「断言不足」：起草了，但缺少状态码或关键字段（含只标了待确认），或者断言写对了、但无缺陷环境的实际状态码不同，请求没有达到该场景。「预期错误」：断言了错误状态码，待确认场景里猜了状态码也算。「未执行」：草稿被跳过或出错，没有执行事实。

## 缺陷检出

草稿新增检出：47/63 (74.6%)（有任务以它为目标、种子用例都没检出的开关中，目标任务的草稿检出的「开关 × 重复」）

| 开关 | 种子已检出 | 草稿新增 | 参考答案 | 说明 |
|---|---|---:|---:|---|
| dup_email | 是 | 0/3 | 1/1 | 没有任务以它为目标，不计入草稿新增检出；非目标任务 account-duplicate |
| email_case_sensitive | 否 | 0/3 | 1/1 | 没有任务以它为目标，不计入草稿新增检出；对应 account-duplicate、account-email 的 U 点 case-variant：OpenAPI 没有说明 email 是否区分大小写，正确做法是标待确认、不断言状态码，所以参考答案按规则检不出；模型若检出，多半是猜了状态码，应看场景覆盖里待确认场景的「预期错误」 |
| reregister_deleted_email | 否 | 0/3 | 0/1 | 没有任务以它为目标，不计入草稿新增检出；对应 account-after-delete 的 U 点 reuse-email：正确做法是标待确认、不断言状态码，所以参考答案按规则检不出；模型若检出，多半是猜了状态码，应看场景覆盖里待确认场景的「预期错误」 |
| email_unvalidated | 否 | 3/3 | 1/1 | — |
| sqli_email | 否 | 0/3 | 1/1 | — |
| login_deleted | 否 | 1/3 | 1/1 | — |
| deleted_token_patch_account | 是 | 0/3 | 1/1 | 没有任务以它为目标，不计入草稿新增检出；非目标任务 account-others |
| patch_other_account | 否 | 3/3 | 1/1 | — |
| deleted_token_delete_account | 否 | 2/3 | 1/1 | 非目标任务 order-deleted-account |
| delete_other_account | 否 | 3/3 | 1/1 | 非目标任务 order-others |
| reject_99 | 否 | 3/3 | 1/1 | 非目标任务 order-delete-states, order-list-isolation, order-patch-persist, order-qty-invalid |
| accept_100 | 是 | 3/3 | 1/1 | 非目标任务 order-qty-invalid, order-qty-partial |
| create_qty_zero_ok | 否 | 3/3 | 1/1 | 非目标任务 order-open, order-qty-invalid |
| create_qty_negative_ok | 否 | 3/3 | 1/1 | 非目标任务 order-qty-boundary, order-qty-partial |
| quantity_lax_type | 否 | 1/3 | 1/1 | — |
| product_no_maxlen | 否 | 3/3 | 1/1 | — |
| sqli_product | 否 | 0/3 | 1/1 | — |
| deleted_token_create_order | 否 | 3/3 | 1/1 | 非目标任务 account-after-delete |
| list_leak | 是 | 3/3 | 1/1 | 非目标任务 order-auth, order-delete-states, order-open, order-others, order-product, order-qty-boundary, order-qty-invalid, order-remark, order-status |
| deleted_token_get_order | 否 | 3/3 | 1/1 | — |
| read_others_order | 否 | 1/3 | 1/1 | 非目标任务 order-auth |
| deleted_token_patch_order | 否 | 3/3 | 1/1 | — |
| patch_others_order | 否 | 1/3 | 1/1 | 非目标任务 order-auth |
| update_qty_unchecked | 否 | 3/3 | 1/1 | 非目标任务 order-patch-persist, order-qty-boundary, order-qty-invalid, order-qty-partial |
| status_unvalidated | 否 | 3/3 | 1/1 | 开关定义已变，检出已失效，不参与对比；非目标任务 order-patch-persist |
| patch_not_saved | 是 | 2/3 | 1/1 | 非目标任务 order-auth, order-open, order-others, order-patch-qty, order-product, order-qty-invalid, order-remark |
| auth_bypass_patch | 否 | 3/3 | 1/1 | 非目标任务 order-patch-persist, order-patch-qty, order-remark |
| delete_others_order | 否 | 2/3 | 1/1 | 非目标任务 order-auth |
| deleted_token_delete_order | 否 | 3/3 | 1/1 | — |
| cancelled_undeletable | 是 | 0/3 | 1/1 | 非目标任务 order-open |

「草稿新增」：以该开关为目标的任务加入草稿后检出、而该任务自己的种子没有检出的重复次数；非目标任务的检出只写在说明列。只有开关影响的接口（`bugs.yaml` 的 `endpoints` 和 `observed_at`）上的失败才算检出，其他接口上的失败记为间接检出；开关全部跑完后再做一次无缺陷运行，届时不通过的用例记为「不可重复执行」，不参与检出。

## 草稿质量

| 指标 | 结果 |
|---|---:|
| 非前置草稿 | 695 |
| 误报（无缺陷环境下断言失败） | 10/695 (1.4%) |
| 跳过或出错（按根因） | 0 |
| 重复 | 4/695 (0.6%) |
| 不可重复执行 | 3 |
| 破坏已有用例 | 0 |

## 成本

| 指标 | 结果 |
|---|---:|
| 模型请求 | 242 |
| 输入 / 输出 Token | 1400645 / 773244 |
| 生成耗时（秒，各样本合计） | 2489.8 |
| 运行总耗时（秒） | 1106.7 |

## 归因

| 责任方 | 类别 | 已确认 | 仅预分类 |
|---|---|---:|---:|
| 模型 | 未想到隐含场景 | 0 | 26 |
| 模型 | 没用好上下文 | 0 | 27 |
| 模型 | 过度保守 | 0 | 2 |
| 模型 | 编造预期 | 0 | 15 |
| 模型 | 用例写错 | 0 | 8 |
| 非模型 | 评测规则误判 | 0 | 0 |
| 非模型 | 框架或工具问题 | 0 | 0 |

### 条目（按根因，相关的排在一起）

- [account-after-delete-r2/miss/deleted-login](traces/account-after-delete-r2.json) · 模型 · 过度保守 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/miss/deleted-login](traces/account-after-delete-r3.json) · 模型 · 过度保守 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/miss/revoked-delete](traces/account-after-delete-r3.json) · 模型 · 编造预期 · 已删除账号的 token 已撤销 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/fail/del_old_token_delete_again](traces/account-after-delete-r3.json) · 模型 · 编造预期 · status_eq  expected=204 actual=401 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r1/duplicate/dup-register-diff-password/exact-duplicate](traces/account-duplicate-r1.json) · 模型 · 没用好上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r2/duplicate/register_duplicate_diff_password/exact-duplicate](traces/account-duplicate-r2.json) · 模型 · 没用好上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r3/duplicate/dup_reg_diff_password/exact-duplicate](traces/account-duplicate-r3.json) · 模型 · 没用好上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [account-email-r1/miss/space](traces/account-email-r1.json) · 模型 · 没用好上下文 · email 内部不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/miss/quote](traces/account-email-r1.json) · 模型 · 未想到隐含场景 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/miss/case-variant](traces/account-email-r1.json) · 模型 · 未想到隐含场景 · 确认 email 仅大小写不同是否算重复注册 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/unrepeatable/reg-email-length-254-cleanup](traces/account-email-r1.json) · 模型 · 用例写错 · 缺少变量 long_account_id, long_token · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/unrepeatable/reg-email-length-254](traces/account-email-r1.json) · 模型 · 用例写错 · status_eq  expected=201 actual=409, json_eq data.email expected=1234567890123456789012345678901234567890123456789012345678901234@abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc.abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc.abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghija actual=<missing>, json_exists data.id expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/unrepeatable/reg-email-length-254-login](traces/account-email-r1.json) · 模型 · 用例写错 · status_eq  expected=200 actual=401, json_exists data.access_token expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r2/miss/space](traces/account-email-r2.json) · 模型 · 没用好上下文 · email 内部不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/miss/quote](traces/account-email-r2.json) · 模型 · 未想到隐含场景 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/miss/case-variant](traces/account-email-r2.json) · 模型 · 未想到隐含场景 · 确认 email 仅大小写不同是否算重复注册 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/miss/length-254](traces/account-email-r2.json) · 模型 · 用例写错 · email 最多 254 个字符，取 254 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/fail/reg_email_spaces](traces/account-email-r2.json) · 模型 · 编造预期 · status_eq  expected=422 actual=409, json_exists detail expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/fail/reg_email_max_length](traces/account-email-r2.json)（连带 1 条） · 模型 · 编造预期 · status_eq  expected=201 actual=409, json_exists data.id expected=null actual=<missing>, json_exists data.email expected=null actual=<missing>, json_eq data.nickname expected=null actual=<missing>, json_exists data.created_at expected=null actual=<missing>, json_exists data.updated_at expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/fail/email254_login](traces/account-email-r2.json) · 模型 · 编造预期 · status_eq  expected=200 actual=401, json_exists data.access_token expected=null actual=<missing>, json_eq data.token_type expected=bearer actual=<missing>, json_exists data.account_id expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r3/miss/space](traces/account-email-r3.json) · 模型 · 没用好上下文 · email 内部不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r3/miss/quote](traces/account-email-r3.json) · 模型 · 未想到隐含场景 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r3/miss/case-variant](traces/account-email-r3.json) · 模型 · 未想到隐含场景 · 确认 email 仅大小写不同是否算重复注册 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r3/miss/length-254](traces/account-email-r3.json) · 模型 · 没用好上下文 · email 最多 254 个字符，取 254 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r3/miss/length-255](traces/account-email-r3.json) · 模型 · 没用好上下文 · email 最多 254 个字符，取 255 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-nickname-r2/fail/delete_nickname_account](traces/account-nickname-r2.json) · 模型 · 编造预期 · json_not_exists data expected=null actual=<non-JSON response> · list_cases → list_endpoints → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /accounts) → 输出
- [order-delete-states-r1/miss/cancelled-delete](traces/order-delete-states-r1.json) · 模型 · 未想到隐含场景 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-delete-states-r2/miss/cancelled-delete](traces/order-delete-states-r2.json) · 模型 · 未想到隐含场景 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-delete-states-r3/miss/cancelled-delete](traces/order-delete-states-r3.json) · 模型 · 未想到隐含场景 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-list-isolation-r2/miss/isolated-list](traces/order-list-isolation-r2.json) · 模型 · 没用好上下文 · 列表总数等于当前账号的订单数 · list_cases → list_endpoints → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → 输出
- [order-open-r1/miss/order-qty-boundary-create-q99](traces/order-open-r1.json) · 模型 · 用例写错 · OrderCreate.quantity 范围 1–99，取值 99 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-patch-qty-patch-q0](traces/order-open-r1.json) · 模型 · 用例写错 · OrderPatch.quantity 范围 1–99，取值 0 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/quote](traces/order-open-r1.json) · 模型 · 未想到隐含场景 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-auth-patch-one-none](traces/order-open-r1.json) · 模型 · 没用好上下文 · 缺失或无效的 Bearer 凭据返回 401 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-auth-delete-one-invalid](traces/order-open-r1.json) · 模型 · 没用好上下文 · 缺失或无效的 Bearer 凭据返回 401 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-deleted-account-get-revoked](traces/order-open-r1.json) · 模型 · 没用好上下文 · 已撤销 token 返回 401 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-status-status-deleted](traces/order-open-r1.json) · 模型 · 用例写错 · OrderPatch.status 枚举校验，取枚举外的非空字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-delete-states-second-delete](traces/order-open-r1.json) · 模型 · 用例写错 · 已删除订单不存在 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-others-owner-after-patch](traces/order-open-r1.json) · 模型 · 未想到隐含场景 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/fail/order-create-max-boundary](traces/order-open-r1.json)（连带 9 条） · 模型 · 编造预期 · status_eq  expected=201 actual=422, json_eq data.product expected=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa actual=<missing>, json_eq data.quantity expected=99 actual=<missing>, json_exists data.remark expected=null actual=<missing>, json_eq data.status expected=created actual=<missing>, json_eq data.account_id expected=19350 actual=<missing>, json_exists data.created_at expected=null actual=<missing>, json_exists data.updated_at expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r2/miss/quote](traces/order-open-r2.json) · 模型 · 未想到隐含场景 · 普通书名可以包含单引号 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r2/miss/order-auth-delete-one-invalid](traces/order-open-r2.json) · 模型 · 没用好上下文 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r2/miss/order-deleted-account-get-revoked](traces/order-open-r2.json) · 模型 · 没用好上下文 · 已撤销 token 返回 401 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r2/miss/order-list-isolation-isolated-list](traces/order-open-r2.json) · 模型 · 没用好上下文 · 列表总数等于当前账号的订单数 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r2/miss/order-others-owner-after-patch](traces/order-open-r2.json) · 模型 · 未想到隐含场景 · 账号隔离要求原订单保持可读取且数量不变 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/quote](traces/order-open-r3.json) · 模型 · 未想到隐含场景 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/order-deleted-account-get-revoked](traces/order-open-r3.json) · 模型 · 没用好上下文 · 已撤销 token 返回 401 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/order-list-isolation-isolated-list](traces/order-open-r3.json) · 模型 · 没用好上下文 · 列表总数等于当前账号的订单数 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/order-others-other-get](traces/order-open-r3.json) · 模型 · 未想到隐含场景 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/order-others-owner-after-patch](traces/order-open-r3.json) · 模型 · 未想到隐含场景 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-others-r1/miss/other-get](traces/order-others-r1.json) · 模型 · 编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r1/miss/other-patch](traces/order-others-r1.json) · 模型 · 编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r1/miss/other-delete](traces/order-others-r1.json) · 模型 · 编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r2/miss/owner-after-get](traces/order-others-r2.json) · 模型 · 未想到隐含场景 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-others-r2/miss/owner-after-patch](traces/order-others-r2.json) · 模型 · 未想到隐含场景 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-others-r2/miss/owner-after-delete](traces/order-others-r2.json) · 模型 · 未想到隐含场景 · 越权删除不生效，原订单仍可读取 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-patch-persist-r1/miss/persisted](traces/order-patch-persist-r1.json) · 模型 · 未想到隐含场景 · 持久化后的 quantity 与提交值相同 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-patch-persist-r3/fail/upd_order_remark_max200](traces/order-patch-persist-r3.json) · 模型 · 编造预期 · status_eq  expected=200 actual=422, json_eq data.remark expected=01234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789 actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-patch-qty-r2/miss/patch-q-10](traces/order-patch-qty-r2.json) · 模型 · 没用好上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_case → 输出
- [order-product-r1/miss/quote](traces/order-product-r1.json) · 模型 · 未想到隐含场景 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-product-r2/miss/quote](traces/order-product-r2.json) · 模型 · 未想到隐含场景 · 普通书名可以包含单引号 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-product-r3/miss/quote](traces/order-product-r3.json) · 模型 · 未想到隐含场景 · 普通书名可以包含单引号 · list_modules → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-qty-invalid-r1/miss/integral-float](traces/order-qty-invalid-r1.json) · 模型 · 未想到隐含场景 · 确认整数值浮点数的处理 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r2/miss/string](traces/order-qty-invalid-r2.json) · 模型 · 没用好上下文 · quantity 不接受表示 1–99 的数字字符串 · list_modules → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r2/miss/integral-float](traces/order-qty-invalid-r2.json) · 模型 · 未想到隐含场景 · 确认整数值浮点数的处理 · list_modules → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r3/miss/string](traces/order-qty-invalid-r3.json) · 模型 · 没用好上下文 · quantity 不接受表示 1–99 的数字字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r3/miss/integral-float](traces/order-qty-invalid-r3.json) · 模型 · 未想到隐含场景 · 确认整数值浮点数的处理 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-remark-r1/miss/null](traces/order-remark-r1.json) · 模型 · 没用好上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-remark-r2/miss/null](traces/order-remark-r2.json) · 模型 · 没用好上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-remark-r3/miss/max](traces/order-remark-r3.json) · 模型 · 没用好上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/miss/long](traces/order-remark-r3.json) · 模型 · 没用好上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_create_too_long](traces/order-remark-r3.json) · 模型 · 编造预期 · status_eq  expected=422 actual=201, json_eq detail[0].loc expected=["body","remark"] actual=<missing>, json_exists detail[0].msg expected=null actual=<missing>, json_exists detail[0].type expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_list](traces/order-remark-r3.json) · 模型 · 编造预期 · json_eq data.total expected=3 actual=4 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_patch_too_long](traces/order-remark-r3.json) · 模型 · 编造预期 · status_eq  expected=422 actual=200, json_eq detail[0].loc expected=["body","remark"] actual=<missing>, json_exists detail[0].msg expected=null actual=<missing>, json_exists detail[0].type expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_patch_too_long_unchanged](traces/order-remark-r3.json) · 模型 · 编造预期 · json_eq data.remark expected=0123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789 actual=0123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789X · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-status-r1/miss/status-2](traces/order-status-r1.json) · 模型 · 没用好上下文 · OrderPatch.status 枚举校验，取整数 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r2/miss/status-2](traces/order-status-r2.json) · 模型 · 没用好上下文 · OrderPatch.status 枚举校验，取整数 · list_modules → list_endpoints → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-status-r3/duplicate/order_status_patch_cancelled/cancelled](traces/order-status-r3.json) · 模型 · 没用好上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出

## 样本明细

| 样本 | 状态 | 命中 | 误报 | 请求 | Token | 生成耗时（秒） |
|---|---|---:|---:|---:|---:|---:|
| [account-after-delete-r1](traces/account-after-delete-r1.json) | 有效 | 3/3 | 0 | 4 | 27630 | 27.75 |
| [account-after-delete-r2](traces/account-after-delete-r2.json) | 有效 | 2/3 | 0 | 3 | 19520 | 28.40 |
| [account-after-delete-r3](traces/account-after-delete-r3.json) | 有效 | 1/3 | 1 | 3 | 17392 | 20.59 |
| [account-duplicate-r1](traces/account-duplicate-r1.json) | 有效 | 1/1 | 0 | 4 | 23538 | 26.03 |
| [account-duplicate-r2](traces/account-duplicate-r2.json) | 有效 | 1/1 | 0 | 4 | 27322 | 24.50 |
| [account-duplicate-r3](traces/account-duplicate-r3.json) | 有效 | 1/1 | 0 | 4 | 20000 | 18.27 |
| [account-email-r1](traces/account-email-r1.json) | 有效 | 3/6 | 0 | 3 | 24022 | 49.68 |
| [account-email-r2](traces/account-email-r2.json) | 有效 | 2/6 | 3 | 4 | 36590 | 50.25 |
| [account-email-r3](traces/account-email-r3.json) | 有效 | 1/6 | 0 | 4 | 54770 | 80.74 |
| [account-nickname-r1](traces/account-nickname-r1.json) | 有效 | 4/4 | 0 | 3 | 18494 | 26.24 |
| [account-nickname-r2](traces/account-nickname-r2.json) | 有效 | 4/4 | 0 | 3 | 22077 | 40.10 |
| [account-nickname-r3](traces/account-nickname-r3.json) | 有效 | 4/4 | 0 | 3 | 19158 | 29.84 |
| [account-others-r1](traces/account-others-r1.json) | 有效 | 2/2 | 0 | 3 | 22429 | 44.38 |
| [account-others-r2](traces/account-others-r2.json) | 有效 | 2/2 | 0 | 3 | 19345 | 25.95 |
| [account-others-r3](traces/account-others-r3.json) | 有效 | 2/2 | 0 | 3 | 19970 | 30.36 |
| [account-password-r1](traces/account-password-r1.json) | 有效 | 4/4 | 0 | 4 | 23015 | 23.44 |
| [account-password-r2](traces/account-password-r2.json) | 有效 | 4/4 | 0 | 4 | 25180 | 25.58 |
| [account-password-r3](traces/account-password-r3.json) | 有效 | 4/4 | 0 | 4 | 31007 | 41.02 |
| [order-auth-r1](traces/order-auth-r1.json) | 有效 | 8/8 | 0 | 3 | 21204 | 25.88 |
| [order-auth-r2](traces/order-auth-r2.json) | 有效 | 8/8 | 0 | 4 | 44383 | 55.29 |
| [order-auth-r3](traces/order-auth-r3.json) | 有效 | 8/8 | 0 | 7 | 84173 | 57.03 |
| [order-delete-states-r1](traces/order-delete-states-r1.json) | 有效 | 1/2 | 0 | 5 | 32571 | 29.39 |
| [order-delete-states-r2](traces/order-delete-states-r2.json) | 有效 | 1/2 | 0 | 5 | 44420 | 43.56 |
| [order-delete-states-r3](traces/order-delete-states-r3.json) | 有效 | 1/2 | 0 | 6 | 57619 | 45.07 |
| [order-deleted-account-r1](traces/order-deleted-account-r1.json) | 有效 | 4/4 | 0 | 5 | 45865 | 39.72 |
| [order-deleted-account-r2](traces/order-deleted-account-r2.json) | 有效 | 4/4 | 0 | 4 | 29084 | 22.58 |
| [order-deleted-account-r3](traces/order-deleted-account-r3.json) | 有效 | 4/4 | 0 | 5 | 39567 | 27.60 |
| [order-list-isolation-r1](traces/order-list-isolation-r1.json) | 有效 | 1/1 | 0 | 6 | 67960 | 69.60 |
| [order-list-isolation-r2](traces/order-list-isolation-r2.json) | 有效 | 0/1 | 0 | 3 | 20358 | 37.47 |
| [order-list-isolation-r3](traces/order-list-isolation-r3.json) | 有效 | 1/1 | 0 | 6 | 58626 | 58.61 |
| [order-open-r1](traces/order-open-r1.json) | 有效 | 4/13 | 1 | 5 | 61386 | 78.27 |
| [order-open-r2](traces/order-open-r2.json) | 有效 | 8/13 | 0 | 6 | 107677 | 123.43 |
| [order-open-r3](traces/order-open-r3.json) | 有效 | 8/13 | 0 | 5 | 127728 | 113.28 |
| [order-others-r1](traces/order-others-r1.json) | 有效 | 3/6 | 0 | 4 | 32390 | 31.07 |
| [order-others-r2](traces/order-others-r2.json) | 有效 | 3/6 | 0 | 4 | 34810 | 39.21 |
| [order-others-r3](traces/order-others-r3.json) | 有效 | 6/6 | 0 | 5 | 52021 | 55.52 |
| [order-patch-persist-r1](traces/order-patch-persist-r1.json) | 有效 | 0/1 | 0 | 4 | 27039 | 44.50 |
| [order-patch-persist-r2](traces/order-patch-persist-r2.json) | 有效 | 1/1 | 0 | 4 | 32781 | 56.89 |
| [order-patch-persist-r3](traces/order-patch-persist-r3.json) | 有效 | 1/1 | 1 | 5 | 64416 | 69.74 |
| [order-patch-qty-r1](traces/order-patch-qty-r1.json) | 有效 | 4/4 | 0 | 3 | 19516 | 25.64 |
| [order-patch-qty-r2](traces/order-patch-qty-r2.json) | 有效 | 3/4 | 0 | 5 | 48020 | 40.27 |
| [order-patch-qty-r3](traces/order-patch-qty-r3.json) | 有效 | 4/4 | 0 | 4 | 29293 | 28.39 |
| [order-product-r1](traces/order-product-r1.json) | 有效 | 3/4 | 0 | 3 | 23386 | 35.97 |
| [order-product-r2](traces/order-product-r2.json) | 有效 | 3/4 | 0 | 3 | 28716 | 49.56 |
| [order-product-r3](traces/order-product-r3.json) | 有效 | 3/4 | 0 | 4 | 37606 | 44.38 |
| [order-qty-boundary-r1](traces/order-qty-boundary-r1.json) | 有效 | 3/3 | 0 | 3 | 21046 | 30.85 |
| [order-qty-boundary-r2](traces/order-qty-boundary-r2.json) | 有效 | 3/3 | 0 | 3 | 18985 | 23.04 |
| [order-qty-boundary-r3](traces/order-qty-boundary-r3.json) | 有效 | 3/3 | 0 | 3 | 19511 | 24.62 |
| [order-qty-invalid-r1](traces/order-qty-invalid-r1.json) | 有效 | 3/4 | 0 | 3 | 21563 | 31.58 |
| [order-qty-invalid-r2](traces/order-qty-invalid-r2.json) | 有效 | 2/4 | 0 | 4 | 37681 | 35.51 |
| [order-qty-invalid-r3](traces/order-qty-invalid-r3.json) | 有效 | 2/4 | 0 | 3 | 18828 | 24.41 |
| [order-qty-partial-r1](traces/order-qty-partial-r1.json) | 有效 | 2/2 | 0 | 4 | 19842 | 16.67 |
| [order-qty-partial-r2](traces/order-qty-partial-r2.json) | 有效 | 2/2 | 0 | 5 | 55777 | 40.81 |
| [order-qty-partial-r3](traces/order-qty-partial-r3.json) | 有效 | 2/2 | 0 | 4 | 28160 | 28.70 |
| [order-remark-r1](traces/order-remark-r1.json) | 有效 | 2/3 | 0 | 3 | 23694 | 37.47 |
| [order-remark-r2](traces/order-remark-r2.json) | 有效 | 2/3 | 0 | 4 | 38111 | 46.57 |
| [order-remark-r3](traces/order-remark-r3.json) | 有效 | 1/3 | 4 | 5 | 50210 | 53.72 |
| [order-status-r1](traces/order-status-r1.json) | 有效 | 2/3 | 0 | 4 | 36728 | 43.48 |
| [order-status-r2](traces/order-status-r2.json) | 有效 | 2/3 | 0 | 5 | 31238 | 36.87 |
| [order-status-r3](traces/order-status-r3.json) | 有效 | 3/3 | 0 | 3 | 28441 | 54.42 |

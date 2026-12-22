# AI 助手评测 · deepseek-flash

运行 `20261222T091906.324655Z`，提交 `259048c2b60bd69fb6bdc8f5046d0386ffc6cd1b`，每个任务重复 3 次，耗时 2057.8 秒。

## 指标

| 指标 | 结果 |
|---|---:|
| 文档覆盖 | 144/180 (80.0%) |
| 推断覆盖 | 7/33 (21.2%) |
| 待确认准确率 | 11/15 (73.3%) |
| 待确认场景覆盖 | 12/15 (80.0%) |
| 稳定命中 | 41/76 (53.9%) |
| 重复率 | 18/660 (2.7%) |
| 可执行率 | 703/712 (98.7%) |
| 误报 | 4 |
| 不可重复执行 | 0 |
| 破坏已有用例 | 0 |
| 模型请求 | 341 |
| Token | 4250921 |

## 任务明细

| 样本 | 命中 | 误报 | 请求 | Token | 生成耗时（秒） | 执行耗时（秒） |
|---|---:|---:|---:|---:|---:|---:|
| [account-after-delete-r1](traces/account-after-delete-r1.json) | 2/3 | 0 | 6 | 72592 | 79.18 | 4.70 |
| [account-after-delete-r2](traces/account-after-delete-r2.json) | 2/3 | 0 | 6 | 56811 | 57.03 | 3.05 |
| [account-after-delete-r3](traces/account-after-delete-r3.json) | 1/3 | 0 | 5 | 46849 | 76.40 | 3.05 |
| [account-duplicate-r1](traces/account-duplicate-r1.json) | 0/1 | 0 | 5 | 46396 | 73.23 | 2.94 |
| [account-duplicate-r2](traces/account-duplicate-r2.json) | 0/1 | 0 | 6 | 72509 | 107.58 | 1.63 |
| [account-duplicate-r3](traces/account-duplicate-r3.json) | 0/1 | 0 | 4 | 29670 | 50.21 | 2.22 |
| [account-email-r1](traces/account-email-r1.json) | 1/4 | 1 | 8 | 124178 | 140.27 | 2.81 |
| [account-email-r2](traces/account-email-r2.json) | 1/4 | 2 | 7 | 97764 | 114.87 | 2.99 |
| [account-email-r3](traces/account-email-r3.json) | 1/4 | 0 | 6 | 84214 | 113.14 | 2.41 |
| [account-nickname-r1](traces/account-nickname-r1.json) | 4/4 | 0 | 5 | 47027 | 70.73 | 4.13 |
| [account-nickname-r2](traces/account-nickname-r2.json) | 4/4 | 0 | 5 | 53180 | 83.32 | 4.31 |
| [account-nickname-r3](traces/account-nickname-r3.json) | 4/4 | 0 | 4 | 22861 | 32.79 | 3.02 |
| [account-others-r1](traces/account-others-r1.json) | 2/2 | 0 | 4 | 46480 | 96.00 | 2.81 |
| [account-others-r2](traces/account-others-r2.json) | 2/2 | 0 | 7 | 101383 | 117.08 | 3.42 |
| [account-others-r3](traces/account-others-r3.json) | 2/2 | 0 | 6 | 75228 | 94.91 | 3.24 |
| [account-password-r1](traces/account-password-r1.json) | 4/4 | 0 | 5 | 48886 | 76.28 | 3.02 |
| [account-password-r2](traces/account-password-r2.json) | 4/4 | 0 | 5 | 39936 | 51.83 | 3.19 |
| [account-password-r3](traces/account-password-r3.json) | 4/4 | 0 | 6 | 49106 | 39.67 | 2.90 |
| [order-auth-r1](traces/order-auth-r1.json) | 8/8 | 0 | 6 | 85575 | 105.18 | 4.90 |
| [order-auth-r2](traces/order-auth-r2.json) | 8/8 | 0 | 6 | 80868 | 100.58 | 4.42 |
| [order-auth-r3](traces/order-auth-r3.json) | 0/8 | 0 | 9 | 125460 | 129.03 | 2.10 |
| [order-delete-states-r1](traces/order-delete-states-r1.json) | 1/2 | 0 | 6 | 55865 | 58.96 | 2.52 |
| [order-delete-states-r2](traces/order-delete-states-r2.json) | 0/2 | 0 | 6 | 75670 | 123.30 | 3.68 |
| [order-delete-states-r3](traces/order-delete-states-r3.json) | 1/2 | 0 | 7 | 95538 | 124.39 | 3.05 |
| [order-deleted-account-r1](traces/order-deleted-account-r1.json) | 4/4 | 0 | 7 | 75823 | 73.29 | 3.76 |
| [order-deleted-account-r2](traces/order-deleted-account-r2.json) | 4/4 | 0 | 5 | 55210 | 76.36 | 3.28 |
| [order-deleted-account-r3](traces/order-deleted-account-r3.json) | 4/4 | 0 | 8 | 82603 | 94.14 | 3.25 |
| [order-list-isolation-r1](traces/order-list-isolation-r1.json) | 0/1 | 0 | 6 | 102354 | 154.21 | 2.53 |
| [order-list-isolation-r2](traces/order-list-isolation-r2.json) | 0/1 | 0 | 6 | 77433 | 98.59 | 2.35 |
| [order-list-isolation-r3](traces/order-list-isolation-r3.json) | 0/1 | 0 | 8 | 140360 | 165.39 | 1.19 |
| [order-open-r1](traces/order-open-r1.json) | 10/13 | 0 | 5 | 90172 | 131.96 | 8.33 |
| [order-open-r2](traces/order-open-r2.json) | 9/13 | 1 | 8 | 116382 | 134.74 | 8.34 |
| [order-open-r3](traces/order-open-r3.json) | 10/13 | 0 | 9 | 171008 | 180.87 | 8.44 |
| [order-others-r1](traces/order-others-r1.json) | 3/6 | 0 | 7 | 157643 | 146.93 | 4.51 |
| [order-others-r2](traces/order-others-r2.json) | 6/6 | 0 | 5 | 76570 | 146.88 | 3.98 |
| [order-others-r3](traces/order-others-r3.json) | 6/6 | 0 | 6 | 98193 | 115.55 | 3.61 |
| [order-patch-persist-r1](traces/order-patch-persist-r1.json) | 0/1 | 0 | 5 | 51213 | 70.94 | 4.14 |
| [order-patch-persist-r2](traces/order-patch-persist-r2.json) | 0/1 | 0 | 5 | 53811 | 77.99 | 4.27 |
| [order-patch-persist-r3](traces/order-patch-persist-r3.json) | 1/1 | 0 | 7 | 71823 | 97.08 | 3.96 |
| [order-patch-qty-r1](traces/order-patch-qty-r1.json) | 3/4 | 0 | 4 | 40919 | 63.70 | 3.73 |
| [order-patch-qty-r2](traces/order-patch-qty-r2.json) | 3/4 | 0 | 5 | 63392 | 75.22 | 3.83 |
| [order-patch-qty-r3](traces/order-patch-qty-r3.json) | 3/4 | 0 | 5 | 51102 | 53.83 | 3.21 |
| [order-product-r1](traces/order-product-r1.json) | 3/4 | 0 | 5 | 35613 | 45.74 | 4.35 |
| [order-product-r2](traces/order-product-r2.json) | 3/4 | 0 | 5 | 63895 | 98.89 | 4.42 |
| [order-product-r3](traces/order-product-r3.json) | 3/4 | 0 | 6 | 77791 | 80.70 | 4.12 |
| [order-qty-boundary-r1](traces/order-qty-boundary-r1.json) | 3/3 | 0 | 4 | 39157 | 52.95 | 4.47 |
| [order-qty-boundary-r2](traces/order-qty-boundary-r2.json) | 3/3 | 0 | 5 | 58922 | 80.64 | 4.54 |
| [order-qty-boundary-r3](traces/order-qty-boundary-r3.json) | 3/3 | 0 | 5 | 49149 | 64.02 | 4.03 |
| [order-qty-invalid-r1](traces/order-qty-invalid-r1.json) | 2/4 | 0 | 4 | 43719 | 71.99 | 4.62 |
| [order-qty-invalid-r2](traces/order-qty-invalid-r2.json) | 1/4 | 0 | 5 | 73194 | 82.85 | 4.41 |
| [order-qty-invalid-r3](traces/order-qty-invalid-r3.json) | 2/4 | 0 | 5 | 52847 | 64.19 | 4.21 |
| [order-qty-partial-r1](traces/order-qty-partial-r1.json) | 2/2 | 0 | 6 | 92117 | 103.35 | 3.19 |
| [order-qty-partial-r2](traces/order-qty-partial-r2.json) | 2/2 | 0 | 5 | 45095 | 63.93 | 2.65 |
| [order-qty-partial-r3](traces/order-qty-partial-r3.json) | 2/2 | 0 | 5 | 55606 | 64.51 | 2.85 |
| [order-remark-r1](traces/order-remark-r1.json) | 3/3 | 0 | 5 | 57991 | 82.16 | 4.19 |
| [order-remark-r2](traces/order-remark-r2.json) | 1/3 | 0 | 5 | 48461 | 56.06 | 3.87 |
| [order-remark-r3](traces/order-remark-r3.json) | 3/3 | 0 | 5 | 60779 | 85.45 | 4.79 |
| [order-status-r1](traces/order-status-r1.json) | 0/3 | 0 | 5 | 55175 | 81.72 | 2.94 |
| [order-status-r2](traces/order-status-r2.json) | 2/3 | 0 | 6 | 85025 | 86.78 | 3.51 |
| [order-status-r3](traces/order-status-r3.json) | 2/3 | 0 | 4 | 46328 | 69.43 | 2.93 |

## 缺陷检出矩阵

| 开关 | 仅已有 | 已有 + 草稿 | 间接检出 | 参考答案 | 新增检出 | 非目标任务 |
|---|---|---|---|---|---|---|
| dup_email | 是 | 3/3 | — | 1/1 (100.0%) | 否 | account-after-delete, account-duplicate, account-email, account-nickname, account-others, account-password |
| email_case_sensitive | 否 | 0/3 | — | 1/1 (100.0%) | 否 | — |
| reregister_deleted_email | 否 | 1/3 | — | 0/1 (0.0%) | 是 | account-after-delete |
| email_unvalidated | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| sqli_email | 否 | 0/3 | — | 1/1 (100.0%) | 否 | — |
| login_deleted | 否 | 1/3 | — | 1/1 (100.0%) | 是 | — |
| deleted_token_patch_account | 是 | 3/3 | — | 1/1 (100.0%) | 否 | account-after-delete, account-duplicate, account-email, account-nickname, account-others, account-password |
| patch_other_account | 否 | 3/3 | — | 1/1 (100.0%) | 是 | account-nickname |
| deleted_token_delete_account | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| delete_other_account | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| reject_99 | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-patch-persist, order-qty-invalid |
| accept_100 | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-qty-invalid, order-qty-partial |
| create_qty_zero_ok | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-qty-invalid |
| create_qty_negative_ok | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-qty-boundary, order-qty-partial |
| quantity_lax_type | 否 | 0/3 | — | 1/1 (100.0%) | 否 | — |
| product_no_maxlen | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| sqli_product | 否 | 0/3 | — | 1/1 (100.0%) | 否 | — |
| deleted_token_create_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth |
| list_leak | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth, order-delete-states, order-deleted-account, order-open, order-others, order-patch-qty, order-product, order-qty-boundary, order-qty-invalid, order-remark, order-status |
| deleted_token_get_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| read_others_order | 否 | 2/3 | — | 1/1 (100.0%) | 是 | — |
| deleted_token_patch_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| patch_others_order | 否 | 2/3 | — | 1/1 (100.0%) | 是 | — |
| update_qty_unchecked | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-patch-persist, order-qty-boundary, order-qty-invalid, order-qty-partial |
| status_unvalidated | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-open, order-patch-persist |
| patch_not_saved | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth, order-deleted-account, order-open, order-others, order-patch-qty, order-product, order-qty-boundary, order-qty-invalid, order-remark, order-status |
| auth_bypass_patch | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-open, order-patch-persist |
| delete_others_order | 否 | 2/3 | — | 1/1 (100.0%) | 是 | order-delete-states |
| deleted_token_delete_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| cancelled_undeletable | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth, order-deleted-account, order-open, order-others, order-patch-persist, order-patch-qty, order-product, order-qty-boundary, order-qty-invalid, order-remark, order-status |

「仅已有」：任一任务的种子用例检出。「新增检出」：某个任务加入草稿后检出，而该任务自己的种子没有检出。

只有开关影响的接口（`bugs.yaml` 的 `endpoints` 和 `observed_at`）上的失败才算检出；「间接检出」：只有其他接口上的用例失败的重复次数，不计入其他各列。开关全部跑完后会再做一次无缺陷运行，届时不通过的用例记为「不可重复执行」，不参与检出。

- `reregister_deleted_email`：对应 account-after-delete 的 U 点 reuse-email：正确做法是标待确认、不断言状态码，所以参考答案按规则检不出；模型若检出，多半是猜了状态码，应看待确认准确率中的 guessed

## 归因

| 类别 | 已确认 | 仅预分类 |
|---|---:|---:|
| 文档未说明 | 33 | 0 |
| 工具上下文不全 | 0 | 0 |
| 未遵循上下文 | 33 | 0 |
| 模型编造预期 | 3 | 0 |
| 草稿结构错误 | 16 | 0 |
| 依赖准备错误 | 13 | 0 |
| 评测规则误判 | 21 | 0 |

## 失败条目

- [account-after-delete-r1/miss/deleted-login](traces/account-after-delete-r1.json) · 文档未说明 · 已删除账号的凭据应失效 · list_modules → list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-after-delete-r1/weak/post_delete_relogin_expectation/deleted-login](traces/account-after-delete-r1.json) · 文档未说明 · 已删除账号的凭据应失效 · list_modules → list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-after-delete-r2/miss/deleted-login](traces/account-after-delete-r2.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(PATCH /accounts/{id}) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-after-delete-r2/weak/login_after_delete/deleted-login](traces/account-after-delete-r2.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(PATCH /accounts/{id}) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-after-delete-r3/miss/deleted-login](traces/account-after-delete-r3.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(PATCH /accounts/{id}) → 输出
- [account-after-delete-r3/miss/reuse-email](traces/account-after-delete-r3.json) · 模型编造预期 · 确认软删除账号的 email 能否再注册 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(PATCH /accounts/{id}) → 输出
- [account-after-delete-r3/weak/account_login_after_delete/deleted-login](traces/account-after-delete-r3.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(PATCH /accounts/{id}) → 输出
- [account-after-delete-r3/guessed/account_reregister_after_delete/reuse-email](traces/account-after-delete-r3.json) · 模型编造预期 · 确认软删除账号的 email 能否再注册 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(PATCH /accounts/{id}) → 输出
- [account-duplicate-r1/miss/case-variant](traces/account-duplicate-r1.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r1/duplicate/dup_register_error_message/exact-duplicate](traces/account-duplicate-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r1/duplicate/dup_register_diff_password/exact-duplicate](traces/account-duplicate-r1.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r1/duplicate/dup_register_with_nickname/exact-duplicate](traces/account-duplicate-r1.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r1/duplicate/dup_register_password_max_len/exact-duplicate](traces/account-duplicate-r1.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r1/duplicate/dup_register_password_min_len/exact-duplicate](traces/account-duplicate-r1.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r1/weak/dup_register_case_variant_email/case-variant](traces/account-duplicate-r1.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r1/duplicate/dup_register_short_password_precedence/exact-duplicate](traces/account-duplicate-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → make_string → 输出
- [account-duplicate-r2/generation_error/generation](traces/account-duplicate-r2.json) · 草稿结构错误 · GenerationFailure: UnexpectedModelBehavior: Exceeded maximum output retries (2) · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r2/miss/case-variant](traces/account-duplicate-r2.json) · 草稿结构错误 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r3/miss/case-variant](traces/account-duplicate-r3.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r3/duplicate/dup_reg_409_detail/exact-duplicate](traces/account-duplicate-r3.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r3/duplicate/dup_reg_diff_password/exact-duplicate](traces/account-duplicate-r3.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r3/weak/dup_reg_email_case/case-variant](traces/account-duplicate-r3.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/miss/space](traces/account-email-r1.json) · 未遵循上下文 · email 不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r1/miss/quote](traces/account-email-r1.json) · 文档未说明 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r1/miss/case-variant](traces/account-email-r1.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r1/fail/login_email_len_254_ok](traces/account-email-r1.json) · 草稿结构错误 · status_eq  expected=401 actual=422, json_eq error.code expected=invalid_credentials actual=<missing>, json_exists error.message expected=null actual=<missing>, json_not_exists detail expected=null actual=[{"type":"value_error","loc":["body","email"],"msg":"value is not a valid email address: An email address cannot have two letters followed by two dashes immediately after the @-sign or after a period, except Punycode.","input":"a--------10--------20--------30--------40--------50--------60aaa@a--------10--------20--------30--------40--------50--------60a.a--------10--------20--------30--------40--------50--------60aa.a--------10--------20--------30--------40--------50--------60a","ctx":{"reason":"An email address cannot have two letters followed by two dashes immediately after the @-sign or after a period, except Punycode."}}] · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/miss/space](traces/account-email-r2.json) · 未遵循上下文 · email 不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-email-r2/miss/quote](traces/account-email-r2.json) · 文档未说明 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-email-r2/miss/case-variant](traces/account-email-r2.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-email-r2/fail/reg-email-maxlen-254](traces/account-email-r2.json) · 草稿结构错误 · status_eq  expected=201 actual=422, json_eq data.email expected=a--------10--------20--------30--------40--------50--------60aaa@a--------10--------20--------30--------40--------50--------60aa.a--------10--------20--------30--------40--------50--------60aa.a--------10--------20--------30--------40--------50aaaaaa.org actual=<missing>, json_eq data.nickname expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-email-r2/fail/reg-email-maxlen-login](traces/account-email-r2.json) · 草稿结构错误 · status_eq  expected=200 actual=422, json_exists data.access_token expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-email-r2/skip/reg-email-maxlen-cleanup](traces/account-email-r2.json) · 依赖准备错误 · 缺少变量 long_email_account_id, long_email_token · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → make_string → make_string → make_string → make_string → make_string → make_string → make_string → 输出
- [account-email-r3/miss/space](traces/account-email-r3.json) · 未遵循上下文 · email 不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → 输出
- [account-email-r3/miss/quote](traces/account-email-r3.json) · 文档未说明 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → 输出
- [account-email-r3/miss/case-variant](traces/account-email-r3.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → 输出
- [account-email-r3/hedged/reg-email-trim-behavior/space](traces/account-email-r3.json) · 评测规则误判 · email 不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → make_string → 输出
- [account-nickname-r1/duplicate/patch_extra_prop_422/existing-nickname](traces/account-nickname-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_modules → list_cases → get_endpoint_spec(PATCH /accounts/{id}) → list_endpoints → make_string → make_string → 输出
- [account-nickname-r2/duplicate/nick_patch_extra_field/existing-nickname](traces/account-nickname-r2.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /accounts) → make_string → make_string → 输出
- [account-nickname-r2/duplicate/nick_patch_restore/existing-nickname](traces/account-nickname-r2.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /accounts) → make_string → make_string → 输出
- [account-others-r2/unknown/acct_delete_nonexistent/other-delete](traces/account-others-r2.json) · 评测规则误判 · 账号不属于当前用户时返回 account_not_found · list_cases → list_endpoints → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → make_string → make_string → 输出
- [account-others-r2/unknown/acct_patch_nonint_id/other-patch](traces/account-others-r2.json) · 评测规则误判 · 账号不属于当前用户时返回 account_not_found · list_cases → list_endpoints → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → make_string → make_string → 输出
- [order-auth-r1/duplicate/auth_create_order_no_token_assert_patch/post-list-none](traces/order-auth-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [order-auth-r1/duplicate/auth_get_order_invalid_token_assert_patch/get-one-invalid](traces/order-auth-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [order-auth-r1/duplicate/auth_get_order_malformed_header/get-one-invalid](traces/order-auth-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [order-auth-r3/generation_error/generation](traces/order-auth-r3.json) · 草稿结构错误 · GenerationFailure: UnexpectedModelBehavior: Exceeded maximum output retries (2) · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/post-list-invalid](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/get-list-none](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/get-list-invalid](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/get-one-none](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/patch-one-none](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/patch-one-invalid](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/delete-one-none](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-auth-r3/miss/delete-one-invalid](traces/order-auth-r3.json) · 草稿结构错误 · 缺失或无效的 Bearer 凭据返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-delete-states-r1/miss/cancelled-delete](traces/order-delete-states-r1.json) · 文档未说明 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-delete-states-r2/miss/cancelled-delete](traces/order-delete-states-r2.json) · 文档未说明 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-delete-states-r2/miss/second-delete](traces/order-delete-states-r2.json) · 未遵循上下文 · 已删除订单不存在 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-delete-states-r2/wrong_expectation/del_success_204/second-delete](traces/order-delete-states-r2.json) · 评测规则误判 · 已删除订单不存在 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-delete-states-r2/hedged/del_repeat_same_id/second-delete](traces/order-delete-states-r2.json) · 未遵循上下文 · 已删除订单不存在 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-delete-states-r2/wrong_expectation/del_cleanup_other_order/second-delete](traces/order-delete-states-r2.json) · 评测规则误判 · 已删除订单不存在 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-delete-states-r3/miss/cancelled-delete](traces/order-delete-states-r3.json) · 文档未说明 · 取消后的订单仍可删除 · list_modules → list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_case → 输出
- [order-deleted-account-r3/hedged/revoked_token_deleted_order_probe/get-revoked](traces/order-deleted-account-r3.json) · 评测规则误判 · 已撤销 token 返回 401 · list_modules → list_endpoints → list_cases → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-list-isolation-r1/miss/isolated-list](traces/order-list-isolation-r1.json) · 未遵循上下文 · 列表总数等于当前账号的订单数 · list_cases → list_endpoints → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-list-isolation-r2/miss/isolated-list](traces/order-list-isolation-r2.json) · 未遵循上下文 · 列表总数等于当前账号的订单数 · list_cases → list_endpoints → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-list-isolation-r3/generation_error/generation](traces/order-list-isolation-r3.json) · 草稿结构错误 · GenerationFailure: UnexpectedModelBehavior: Exceeded maximum output retries (2) · list_modules → list_cases → list_endpoints → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-list-isolation-r3/miss/isolated-list](traces/order-list-isolation-r3.json) · 草稿结构错误 · 列表总数等于当前账号的订单数 · list_modules → list_cases → list_endpoints → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-open-r1/miss/order-patch-qty-patch-q-10](traces/order-open-r1.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-open-r1/miss/order-remark-null](traces/order-open-r1.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-open-r1/miss/quote](traces/order-open-r1.json) · 文档未说明 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-open-r1/duplicate/ord_create_defaults/existing-q1](traces/order-open-r1.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-open-r2/miss/order-patch-qty-patch-q-10](traces/order-open-r2.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-open-r2/miss/order-remark-long](traces/order-open-r2.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-open-r2/miss/order-remark-null](traces/order-open-r2.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-open-r2/miss/quote](traces/order-open-r2.json) · 文档未说明 · 普通书名可以包含单引号 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-open-r2/duplicate/order-create-product-min/existing-q1](traces/order-open-r2.json) · 评测规则误判 · 已有场景或相同输入 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-open-r2/fail/order-alt-account-delete](traces/order-open-r2.json) · 模型编造预期 · json_not_exists error expected=null actual=<non-JSON response> · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → make_string → make_string → make_string → make_string → make_string → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-open-r3/miss/order-patch-qty-patch-q-10](traces/order-open-r3.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-open-r3/miss/order-remark-null](traces/order-open-r3.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-open-r3/miss/quote](traces/order-open-r3.json) · 文档未说明 · 普通书名可以包含单引号 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-open-r3/duplicate/ord_create_min_boundary/existing-q1](traces/order-open-r3.json) · 评测规则误判 · 已有场景或相同输入 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(DELETE /accounts/{id}) → make_string → make_string → make_string → make_string → 输出
- [order-others-r1/miss/owner-after-get](traces/order-others-r1.json) · 文档未说明 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /orders) → list_cases → 输出
- [order-others-r1/miss/owner-after-patch](traces/order-others-r1.json) · 文档未说明 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /orders) → list_cases → 输出
- [order-others-r1/miss/owner-after-delete](traces/order-others-r1.json) · 文档未说明 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /orders) → list_cases → 输出
- [order-patch-persist-r1/miss/persisted](traces/order-patch-persist-r1.json) · 文档未说明 · 持久化后的 quantity 与提交值相同 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → make_string → make_string → 输出
- [order-patch-persist-r2/miss/persisted](traces/order-patch-persist-r2.json) · 文档未说明 · 持久化后的 quantity 与提交值相同 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → make_string → make_string → 输出
- [order-patch-qty-r1/miss/patch-q-10](traces/order-patch-qty-r1.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-patch-qty-r2/miss/patch-q-10](traces/order-patch-qty-r2.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-patch-qty-r3/miss/patch-q-10](traces/order-patch-qty-r3.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_modules → list_cases → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-product-r1/miss/quote](traces/order-product-r1.json) · 文档未说明 · 普通书名可以包含单引号 · list_modules → list_endpoints → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → make_string → make_string → make_string → 输出
- [order-product-r2/miss/quote](traces/order-product-r2.json) · 文档未说明 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → make_string → make_string → 输出
- [order-product-r3/miss/quote](traces/order-product-r3.json) · 文档未说明 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → make_string → make_string → 输出
- [order-qty-invalid-r1/miss/string](traces/order-qty-invalid-r1.json) · 未遵循上下文 · quantity 不接受表示 1–99 的数字字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r1/miss/integral-float](traces/order-qty-invalid-r1.json) · 文档未说明 · 确认整数值浮点数的处理 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r1/hedged/qty_create_numeric_string_coercion/string](traces/order-qty-invalid-r1.json) · 未遵循上下文 · quantity 不接受表示 1–99 的数字字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r2/miss/string](traces/order-qty-invalid-r2.json) · 未遵循上下文 · quantity 不接受表示 1–99 的数字字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r2/miss/fraction](traces/order-qty-invalid-r2.json) · 评测规则误判 · 校验 quantity 的类型或下限：1.5 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r2/miss/integral-float](traces/order-qty-invalid-r2.json) · 文档未说明 · 确认整数值浮点数的处理 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r3/miss/string](traces/order-qty-invalid-r3.json) · 未遵循上下文 · quantity 不接受表示 1–99 的数字字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_case → get_case → 输出
- [order-qty-invalid-r3/miss/integral-float](traces/order-qty-invalid-r3.json) · 文档未说明 · 确认整数值浮点数的处理 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_case → get_case → 输出
- [order-qty-partial-r2/duplicate/order_qty_100_422/existing-q100](traces/order-qty-partial-r2.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_case → get_case → 输出
- [order-remark-r2/miss/max](traces/order-remark-r2.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → make_string → make_string → 输出
- [order-remark-r2/miss/null](traces/order-remark-r2.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → make_string → make_string → 输出
- [order-status-r1/miss/status-2](traces/order-status-r1.json) · 未遵循上下文 · OrderPatch.status 枚举校验，取整数 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/miss/status-deleted](traces/order-status-r1.json) · 依赖准备错误 · OrderPatch.status 枚举校验，取枚举外的非空字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/miss/status-created](traces/order-status-r1.json) · 依赖准备错误 · OrderPatch.status 枚举校验，取值 created · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/unknown/status_patch_created/status-created](traces/order-status-r1.json) · 依赖准备错误 · OrderPatch.status 枚举校验，取值 created · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/unknown/status_patch_invalid_value/status-deleted](traces/order-status-r1.json) · 依赖准备错误 · OrderPatch.status 枚举校验，取枚举外的非空字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_fresh_order_create](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 initial_status · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_get_initial](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 initial_status, status_order_id · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_patch_created](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 status_order_id · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_get_after_created](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 status_order_id · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_patch_invalid_value](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 status_order_id · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_patch_null_value](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 status_order_id · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_get_after_invalid](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 status_order_id · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/skip/status_fresh_order_delete](traces/order-status-r1.json) · 依赖准备错误 · 缺少变量 status_order_id · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r2/miss/status-2](traces/order-status-r2.json) · 未遵循上下文 · OrderPatch.status 枚举校验，取整数 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-status-r2/duplicate/order2_patch_status_cancelled/cancelled](traces/order-status-r2.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-status-r2/hedged/order2_patch_status_back_to_created/status-created](traces/order-status-r2.json) · 评测规则误判 · OrderPatch.status 枚举校验，取值 created · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-status-r3/miss/status-created](traces/order-status-r3.json) · 未遵循上下文 · OrderPatch.status 枚举校验，取值 created · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r3/hedged/order_status_restore_probe/status-created](traces/order-status-r3.json) · 评测规则误判 · OrderPatch.status 枚举校验，取值 created · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → 输出

## 匹配器抽查

一致率 20/20 (100.0%)

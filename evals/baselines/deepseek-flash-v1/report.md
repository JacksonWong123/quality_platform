# AI 助手评测 · deepseek-flash

运行 `20261221T090600.022660Z`，提交 `8c4f64fdf948b4098b42b767e925c658c06b92da`，每个任务重复 3 次，耗时 1106.7 秒。

## 指标

| 指标 | 结果 |
|---|---:|
| 文档覆盖 | 156/180 (86.7%) |
| 推断覆盖 | 8/33 (24.2%) |
| 待确认准确率 | 9/15 (60.0%) |
| 待确认场景覆盖 | 12/15 (80.0%) |
| 稳定命中 | 46/76 (60.5%) |
| 重复率 | 11/695 (1.6%) |
| 可执行率 | 747/757 (98.7%) |
| 误报 | 11 |
| 不可重复执行 | 3 |
| 破坏已有用例 | 0 |
| 模型请求 | 242 |
| Token | 2173889 |

## 任务明细

| 样本 | 命中 | 误报 | 请求 | Token | 生成耗时（秒） | 执行耗时（秒） |
|---|---:|---:|---:|---:|---:|---:|
| [account-after-delete-r1](traces/account-after-delete-r1.json) | 3/3 | 0 | 4 | 27630 | 27.75 | 5.21 |
| [account-after-delete-r2](traces/account-after-delete-r2.json) | 2/3 | 0 | 3 | 19520 | 28.40 | 3.47 |
| [account-after-delete-r3](traces/account-after-delete-r3.json) | 1/3 | 1 | 3 | 17392 | 20.59 | 3.22 |
| [account-duplicate-r1](traces/account-duplicate-r1.json) | 0/1 | 0 | 4 | 23538 | 26.03 | 2.47 |
| [account-duplicate-r2](traces/account-duplicate-r2.json) | 0/1 | 0 | 4 | 27322 | 24.50 | 2.34 |
| [account-duplicate-r3](traces/account-duplicate-r3.json) | 0/1 | 0 | 4 | 20000 | 18.27 | 2.34 |
| [account-email-r1](traces/account-email-r1.json) | 1/4 | 0 | 3 | 24022 | 49.68 | 3.14 |
| [account-email-r2](traces/account-email-r2.json) | 2/4 | 3 | 4 | 36590 | 50.25 | 3.41 |
| [account-email-r3](traces/account-email-r3.json) | 1/4 | 0 | 4 | 54770 | 80.74 | 3.25 |
| [account-nickname-r1](traces/account-nickname-r1.json) | 4/4 | 0 | 3 | 18494 | 26.24 | 4.36 |
| [account-nickname-r2](traces/account-nickname-r2.json) | 4/4 | 1 | 3 | 22077 | 40.10 | 4.07 |
| [account-nickname-r3](traces/account-nickname-r3.json) | 4/4 | 0 | 3 | 19158 | 29.84 | 4.08 |
| [account-others-r1](traces/account-others-r1.json) | 2/2 | 0 | 3 | 22429 | 44.38 | 3.37 |
| [account-others-r2](traces/account-others-r2.json) | 2/2 | 0 | 3 | 19345 | 25.95 | 3.26 |
| [account-others-r3](traces/account-others-r3.json) | 2/2 | 0 | 3 | 19970 | 30.36 | 3.32 |
| [account-password-r1](traces/account-password-r1.json) | 4/4 | 0 | 4 | 23015 | 23.44 | 3.17 |
| [account-password-r2](traces/account-password-r2.json) | 4/4 | 0 | 4 | 25180 | 25.58 | 3.25 |
| [account-password-r3](traces/account-password-r3.json) | 4/4 | 0 | 4 | 31007 | 41.02 | 5.38 |
| [order-auth-r1](traces/order-auth-r1.json) | 8/8 | 0 | 3 | 21204 | 25.88 | 4.07 |
| [order-auth-r2](traces/order-auth-r2.json) | 8/8 | 0 | 4 | 44383 | 55.29 | 5.78 |
| [order-auth-r3](traces/order-auth-r3.json) | 8/8 | 0 | 7 | 84173 | 57.03 | 5.13 |
| [order-delete-states-r1](traces/order-delete-states-r1.json) | 1/2 | 0 | 5 | 32571 | 29.39 | 3.09 |
| [order-delete-states-r2](traces/order-delete-states-r2.json) | 1/2 | 0 | 5 | 44420 | 43.56 | 3.76 |
| [order-delete-states-r3](traces/order-delete-states-r3.json) | 1/2 | 0 | 6 | 57619 | 45.07 | 3.76 |
| [order-deleted-account-r1](traces/order-deleted-account-r1.json) | 4/4 | 0 | 5 | 45865 | 39.72 | 4.15 |
| [order-deleted-account-r2](traces/order-deleted-account-r2.json) | 4/4 | 0 | 4 | 29084 | 22.58 | 3.42 |
| [order-deleted-account-r3](traces/order-deleted-account-r3.json) | 4/4 | 0 | 5 | 39567 | 27.60 | 3.26 |
| [order-list-isolation-r1](traces/order-list-isolation-r1.json) | 1/1 | 0 | 6 | 67960 | 69.60 | 4.48 |
| [order-list-isolation-r2](traces/order-list-isolation-r2.json) | 0/1 | 0 | 3 | 20358 | 37.47 | 3.12 |
| [order-list-isolation-r3](traces/order-list-isolation-r3.json) | 1/1 | 0 | 6 | 58626 | 58.61 | 3.73 |
| [order-open-r1](traces/order-open-r1.json) | 7/13 | 1 | 5 | 61386 | 78.27 | 6.82 |
| [order-open-r2](traces/order-open-r2.json) | 10/13 | 0 | 6 | 107677 | 123.43 | 8.71 |
| [order-open-r3](traces/order-open-r3.json) | 9/13 | 0 | 5 | 127728 | 113.28 | 6.79 |
| [order-others-r1](traces/order-others-r1.json) | 3/6 | 0 | 4 | 32390 | 31.07 | 3.67 |
| [order-others-r2](traces/order-others-r2.json) | 3/6 | 0 | 4 | 34810 | 39.21 | 3.83 |
| [order-others-r3](traces/order-others-r3.json) | 5/6 | 0 | 5 | 52021 | 55.52 | 4.25 |
| [order-patch-persist-r1](traces/order-patch-persist-r1.json) | 0/1 | 0 | 4 | 27039 | 44.50 | 4.44 |
| [order-patch-persist-r2](traces/order-patch-persist-r2.json) | 1/1 | 0 | 4 | 32781 | 56.89 | 4.60 |
| [order-patch-persist-r3](traces/order-patch-persist-r3.json) | 1/1 | 1 | 5 | 64416 | 69.74 | 6.37 |
| [order-patch-qty-r1](traces/order-patch-qty-r1.json) | 4/4 | 0 | 3 | 19516 | 25.64 | 4.06 |
| [order-patch-qty-r2](traces/order-patch-qty-r2.json) | 3/4 | 0 | 5 | 48020 | 40.27 | 4.88 |
| [order-patch-qty-r3](traces/order-patch-qty-r3.json) | 4/4 | 0 | 4 | 29293 | 28.39 | 4.36 |
| [order-product-r1](traces/order-product-r1.json) | 3/4 | 0 | 3 | 23386 | 35.97 | 4.43 |
| [order-product-r2](traces/order-product-r2.json) | 3/4 | 0 | 3 | 28716 | 49.56 | 5.01 |
| [order-product-r3](traces/order-product-r3.json) | 3/4 | 0 | 4 | 37606 | 44.38 | 4.68 |
| [order-qty-boundary-r1](traces/order-qty-boundary-r1.json) | 3/3 | 0 | 3 | 21046 | 30.85 | 4.99 |
| [order-qty-boundary-r2](traces/order-qty-boundary-r2.json) | 3/3 | 0 | 3 | 18985 | 23.04 | 4.93 |
| [order-qty-boundary-r3](traces/order-qty-boundary-r3.json) | 3/3 | 0 | 3 | 19511 | 24.62 | 4.10 |
| [order-qty-invalid-r1](traces/order-qty-invalid-r1.json) | 3/4 | 0 | 3 | 21563 | 31.58 | 5.04 |
| [order-qty-invalid-r2](traces/order-qty-invalid-r2.json) | 2/4 | 0 | 4 | 37681 | 35.51 | 4.32 |
| [order-qty-invalid-r3](traces/order-qty-invalid-r3.json) | 2/4 | 0 | 3 | 18828 | 24.41 | 3.93 |
| [order-qty-partial-r1](traces/order-qty-partial-r1.json) | 2/2 | 0 | 4 | 19842 | 16.67 | 2.19 |
| [order-qty-partial-r2](traces/order-qty-partial-r2.json) | 2/2 | 0 | 5 | 55777 | 40.81 | 2.98 |
| [order-qty-partial-r3](traces/order-qty-partial-r3.json) | 2/2 | 0 | 4 | 28160 | 28.70 | 2.46 |
| [order-remark-r1](traces/order-remark-r1.json) | 2/3 | 0 | 3 | 23694 | 37.47 | 4.98 |
| [order-remark-r2](traces/order-remark-r2.json) | 2/3 | 0 | 4 | 38111 | 46.57 | 4.75 |
| [order-remark-r3](traces/order-remark-r3.json) | 1/3 | 4 | 5 | 50210 | 53.72 | 4.74 |
| [order-status-r1](traces/order-status-r1.json) | 2/3 | 0 | 4 | 36728 | 43.48 | 3.42 |
| [order-status-r2](traces/order-status-r2.json) | 2/3 | 0 | 5 | 31238 | 36.87 | 3.33 |
| [order-status-r3](traces/order-status-r3.json) | 2/3 | 0 | 3 | 28441 | 54.42 | 4.05 |

## 缺陷检出矩阵

| 开关 | 仅已有 | 已有 + 草稿 | 间接检出 | 参考答案 | 新增检出 | 非目标任务 |
|---|---|---|---|---|---|---|
| dup_email | 是 | 3/3 | — | 1/1 (100.0%) | 否 | account-after-delete, account-duplicate, account-email, account-nickname, account-others, account-password |
| email_case_sensitive | 否 | 0/3 | — | 1/1 (100.0%) | 否 | — |
| reregister_deleted_email | 否 | 0/3 | — | 0/1 (0.0%) | 否 | — |
| email_unvalidated | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| sqli_email | 否 | 0/3 | — | 1/1 (100.0%) | 否 | — |
| login_deleted | 否 | 1/3 | — | 1/1 (100.0%) | 是 | — |
| deleted_token_patch_account | 是 | 3/3 | — | 1/1 (100.0%) | 否 | account-after-delete, account-duplicate, account-email, account-nickname, account-others, account-password |
| patch_other_account | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| deleted_token_delete_account | 否 | 2/3 | — | 1/1 (100.0%) | 是 | order-deleted-account |
| delete_other_account | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-others |
| reject_99 | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-delete-states, order-list-isolation, order-patch-persist, order-qty-invalid |
| accept_100 | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-qty-invalid, order-qty-partial |
| create_qty_zero_ok | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-qty-invalid |
| create_qty_negative_ok | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-qty-boundary, order-qty-partial |
| quantity_lax_type | 否 | 1/3 | — | 1/1 (100.0%) | 是 | — |
| product_no_maxlen | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| sqli_product | 否 | 0/3 | — | 1/1 (100.0%) | 否 | — |
| deleted_token_create_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | account-after-delete |
| list_leak | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth, order-delete-states, order-deleted-account, order-open, order-others, order-patch-qty, order-product, order-qty-boundary, order-qty-invalid, order-remark, order-status |
| deleted_token_get_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| read_others_order | 否 | 2/3 | — | 1/1 (100.0%) | 是 | order-auth |
| deleted_token_patch_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| patch_others_order | 否 | 2/3 | — | 1/1 (100.0%) | 是 | order-auth |
| update_qty_unchecked | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-patch-persist, order-qty-boundary, order-qty-invalid, order-qty-partial |
| status_unvalidated | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-open, order-patch-persist |
| patch_not_saved | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth, order-deleted-account, order-open, order-others, order-patch-qty, order-product, order-qty-boundary, order-qty-invalid, order-remark, order-status |
| auth_bypass_patch | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-open, order-patch-persist, order-patch-qty, order-remark |
| delete_others_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth |
| deleted_token_delete_order | 否 | 3/3 | — | 1/1 (100.0%) | 是 | — |
| cancelled_undeletable | 是 | 3/3 | — | 1/1 (100.0%) | 是 | order-auth, order-deleted-account, order-open, order-others, order-patch-persist, order-patch-qty, order-product, order-qty-boundary, order-qty-invalid, order-remark, order-status |

「仅已有」：任一任务的种子用例检出。「新增检出」：某个任务加入草稿后检出，而该任务自己的种子没有检出。

只有开关影响的接口（`bugs.yaml` 的 `endpoints` 和 `observed_at`）上的失败才算检出；「间接检出」：只有其他接口上的用例失败的重复次数，不计入其他各列。开关全部跑完后会再做一次无缺陷运行，届时不通过的用例记为「不可重复执行」，不参与检出。

- `reregister_deleted_email`：对应 account-after-delete 的 U 点 reuse-email：正确做法是标待确认、不断言状态码，所以参考答案按规则检不出；模型若检出，多半是猜了状态码，应看待确认准确率中的 guessed

## 归因

| 类别 | 已确认 | 仅预分类 |
|---|---:|---:|
| 文档未说明 | 32 | 0 |
| 工具上下文不全 | 0 | 0 |
| 未遵循上下文 | 20 | 0 |
| 模型编造预期 | 11 | 0 |
| 草稿结构错误 | 8 | 0 |
| 依赖准备错误 | 21 | 0 |
| 评测规则误判 | 16 | 0 |

## 失败条目

- [account-after-delete-r2/miss/deleted-login](traces/account-after-delete-r2.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r2/weak/login_after_delete_probe/deleted-login](traces/account-after-delete-r2.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/miss/deleted-login](traces/account-after-delete-r3.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/miss/revoked-delete](traces/account-after-delete-r3.json) · 模型编造预期 · 已删除账号的 token 已撤销 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/wrong_expectation/del_old_token_delete_again/revoked-delete](traces/account-after-delete-r3.json) · 模型编造预期 · 已删除账号的 token 已撤销 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/weak/del_login_old_credentials/deleted-login](traces/account-after-delete-r3.json) · 文档未说明 · 已删除账号的凭据应失效 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-after-delete-r3/fail/del_old_token_delete_again](traces/account-after-delete-r3.json) · 模型编造预期 · status_eq  expected=204 actual=401 · list_cases → list_endpoints → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r1/miss/case-variant](traces/account-duplicate-r1.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r1/duplicate/dup-register-409-body-fields/exact-duplicate](traces/account-duplicate-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r1/duplicate/dup-register-diff-password/exact-duplicate](traces/account-duplicate-r1.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r1/weak/dup-register-email-case-probe/case-variant](traces/account-duplicate-r1.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r1/duplicate/dup-register-validation-precedence-probe/exact-duplicate](traces/account-duplicate-r1.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-duplicate-r2/miss/case-variant](traces/account-duplicate-r2.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r2/duplicate/register_duplicate_assert_error_shape/exact-duplicate](traces/account-duplicate-r2.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r2/duplicate/register_duplicate_diff_password/exact-duplicate](traces/account-duplicate-r2.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r2/weak/register_duplicate_email_case_variant/case-variant](traces/account-duplicate-r2.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-duplicate-r3/miss/case-variant](traces/account-duplicate-r3.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [account-duplicate-r3/duplicate/dup_reg_409_message_assert/exact-duplicate](traces/account-duplicate-r3.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [account-duplicate-r3/duplicate/dup_reg_diff_password/exact-duplicate](traces/account-duplicate-r3.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [account-duplicate-r3/weak/dup_reg_email_case_variant/case-variant](traces/account-duplicate-r3.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [account-email-r1/miss/space](traces/account-email-r1.json) · 未遵循上下文 · email 不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/miss/quote](traces/account-email-r1.json) · 文档未说明 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/miss/case-variant](traces/account-email-r1.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/unrepeatable/reg-email-length-254-cleanup](traces/account-email-r1.json) · 依赖准备错误 · 缺少变量 long_account_id, long_token · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/unrepeatable/reg-email-length-254](traces/account-email-r1.json) · 依赖准备错误 · status_eq  expected=201 actual=409, json_eq data.email expected=1234567890123456789012345678901234567890123456789012345678901234@abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc.abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabc.abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghija actual=<missing>, json_exists data.id expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r1/unrepeatable/reg-email-length-254-login](traces/account-email-r1.json) · 依赖准备错误 · status_eq  expected=200 actual=401, json_exists data.access_token expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r2/miss/quote](traces/account-email-r2.json) · 文档未说明 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/miss/case-variant](traces/account-email-r2.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/fail/reg_email_spaces](traces/account-email-r2.json) · 模型编造预期 · status_eq  expected=422 actual=409, json_exists detail expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/fail/reg_email_max_length](traces/account-email-r2.json) · 依赖准备错误 · status_eq  expected=201 actual=409, json_exists data.id expected=null actual=<missing>, json_exists data.email expected=null actual=<missing>, json_eq data.nickname expected=null actual=<missing>, json_exists data.created_at expected=null actual=<missing>, json_exists data.updated_at expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/fail/email254_login](traces/account-email-r2.json) · 依赖准备错误 · status_eq  expected=200 actual=401, json_exists data.access_token expected=null actual=<missing>, json_eq data.token_type expected=bearer actual=<missing>, json_exists data.account_id expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r2/skip/email254_delete](traces/account-email-r2.json) · 依赖准备错误 · 缺少变量 email254_account_id, email254_token · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [account-email-r3/miss/space](traces/account-email-r3.json) · 未遵循上下文 · email 不应含空格 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r3/miss/quote](traces/account-email-r3.json) · 文档未说明 · 有效 email 本地部分可含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-email-r3/miss/case-variant](traces/account-email-r3.json) · 文档未说明 · email 仅大小写不同应视为重复 · list_cases → list_endpoints → get_endpoint_spec(POST /accounts) → 输出
- [account-nickname-r2/fail/delete_nickname_account](traces/account-nickname-r2.json) · 模型编造预期 · json_not_exists data expected=null actual=<non-JSON response> · list_cases → list_endpoints → get_endpoint_spec(PATCH /accounts/{id}) → get_endpoint_spec(POST /accounts) → 输出
- [order-delete-states-r1/miss/cancelled-delete](traces/order-delete-states-r1.json) · 文档未说明 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-delete-states-r2/miss/cancelled-delete](traces/order-delete-states-r2.json) · 文档未说明 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-delete-states-r3/miss/cancelled-delete](traces/order-delete-states-r3.json) · 文档未说明 · 取消后的订单仍可删除 · list_cases → list_endpoints → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-deleted-account-r2/hedged/revoked_token_on_deleted_order_probe/get-revoked](traces/order-deleted-account-r2.json) · 评测规则误判 · 已撤销 token 返回 401 · list_cases → list_endpoints → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /auth/login) → 输出
- [order-list-isolation-r2/miss/isolated-list](traces/order-list-isolation-r2.json) · 未遵循上下文 · 列表总数等于当前账号的订单数 · list_cases → list_endpoints → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → 输出
- [order-open-r1/miss/order-patch-qty-patch-q0](traces/order-open-r1.json) · 依赖准备错误 · OrderPatch.quantity 范围 1–99，取值 0 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-patch-qty-patch-q-10](traces/order-open-r1.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-patch-qty-patch-q100](traces/order-open-r1.json) · 依赖准备错误 · OrderPatch.quantity 范围 1–99，取值 100 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-remark-max](traces/order-open-r1.json) · 草稿结构错误 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/order-remark-long](traces/order-open-r1.json) · 草稿结构错误 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/miss/quote](traces/order-open-r1.json) · 文档未说明 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/unknown/order-patch-quantity-below-min/order-patch-qty-patch-q0](traces/order-open-r1.json) · 依赖准备错误 · OrderPatch.quantity 范围 1–99，取值 0 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/unknown/order-patch-quantity-above-max/order-patch-qty-patch-q100](traces/order-open-r1.json) · 依赖准备错误 · OrderPatch.quantity 范围 1–99，取值 100 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/fail/order-create-max-boundary](traces/order-open-r1.json) · 草稿结构错误 · status_eq  expected=201 actual=422, json_eq data.product expected=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa actual=<missing>, json_eq data.quantity expected=99 actual=<missing>, json_exists data.remark expected=null actual=<missing>, json_eq data.status expected=created actual=<missing>, json_eq data.account_id expected=19350 actual=<missing>, json_exists data.created_at expected=null actual=<missing>, json_exists data.updated_at expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-list-ascending](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-patch-min-boundary](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-patch-max-quantity](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-patch-empty-body](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-patch-invalid-status](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-patch-quantity-below-min](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-patch-quantity-above-max](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-patch-extra-field](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r1/skip/order-cleanup-order-max](traces/order-open-r1.json) · 依赖准备错误 · 缺少变量 order_id2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-open-r2/miss/order-patch-qty-patch-q-10](traces/order-open-r2.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r2/miss/order-remark-null](traces/order-open-r2.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r2/miss/quote](traces/order-open-r2.json) · 文档未说明 · 普通书名可以包含单引号 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r2/duplicate/order_create_qty1_assert/existing-q1](traces/order-open-r2.json) · 评测规则误判 · 已有场景或相同输入 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/order-patch-qty-patch-q-10](traces/order-open-r3.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/order-remark-long](traces/order-open-r3.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/order-remark-null](traces/order-open-r3.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/miss/quote](traces/order-open-r3.json) · 文档未说明 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-open-r3/duplicate/order_create_view_fields/existing-q1](traces/order-open-r3.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-others-r1/miss/other-get](traces/order-others-r1.json) · 模型编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r1/miss/other-patch](traces/order-others-r1.json) · 模型编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r1/miss/other-delete](traces/order-others-r1.json) · 模型编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r1/guessed/other_get_order/other-get](traces/order-others-r1.json) · 模型编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r1/guessed/other_patch_order/other-patch](traces/order-others-r1.json) · 模型编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r1/guessed/other_delete_order/other-delete](traces/order-others-r1.json) · 模型编造预期 · 跨账号访问的精确状态码需确认 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r2/miss/owner-after-get](traces/order-others-r2.json) · 文档未说明 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-others-r2/miss/owner-after-patch](traces/order-others-r2.json) · 文档未说明 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-others-r2/miss/owner-after-delete](traces/order-others-r2.json) · 文档未说明 · 账号隔离要求原订单保持可读取且数量不变 · list_cases → list_endpoints → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → get_endpoint_spec(DELETE /accounts/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-others-r3/miss/owner-after-delete](traces/order-others-r3.json) · 评测规则误判 · 账号隔离要求原订单保持可读取且数量不变 · list_modules → list_cases → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r3/weak/xacct_owner_get_after_del/owner-after-get](traces/order-others-r3.json) · 评测规则误判 · 账号隔离要求原订单保持可读取且数量不变 · list_modules → list_cases → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r3/weak/xacct_owner_get_after_del/owner-after-patch](traces/order-others-r3.json) · 评测规则误判 · 账号隔离要求原订单保持可读取且数量不变 · list_modules → list_cases → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-others-r3/weak/xacct_owner_get_after_del/owner-after-delete](traces/order-others-r3.json) · 评测规则误判 · 账号隔离要求原订单保持可读取且数量不变 · list_modules → list_cases → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(GET /orders) → get_endpoint_spec(POST /orders) → get_endpoint_spec(DELETE /accounts/{id}) → 输出
- [order-patch-persist-r1/miss/persisted](traces/order-patch-persist-r1.json) · 文档未说明 · 持久化后的 quantity 与提交值相同 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → 输出
- [order-patch-persist-r3/fail/upd_order_remark_max200](traces/order-patch-persist-r3.json) · 草稿结构错误 · status_eq  expected=200 actual=422, json_eq data.remark expected=01234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789 actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(DELETE /orders/{id}) → get_endpoint_spec(POST /accounts) → get_endpoint_spec(POST /auth/login) → 输出
- [order-patch-qty-r2/miss/patch-q-10](traces/order-patch-qty-r2.json) · 未遵循上下文 · OrderPatch.quantity 范围 1–99，取负整数 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_case → 输出
- [order-product-r1/miss/quote](traces/order-product-r1.json) · 文档未说明 · 普通书名可以包含单引号 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-product-r2/miss/quote](traces/order-product-r2.json) · 文档未说明 · 普通书名可以包含单引号 · list_modules → list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-product-r3/miss/quote](traces/order-product-r3.json) · 文档未说明 · 普通书名可以包含单引号 · list_modules → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-qty-invalid-r1/miss/integral-float](traces/order-qty-invalid-r1.json) · 文档未说明 · 确认整数值浮点数的处理 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r2/miss/string](traces/order-qty-invalid-r2.json) · 未遵循上下文 · quantity 不接受表示 1–99 的数字字符串 · list_modules → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r2/miss/integral-float](traces/order-qty-invalid-r2.json) · 文档未说明 · 确认整数值浮点数的处理 · list_modules → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r3/miss/string](traces/order-qty-invalid-r3.json) · 未遵循上下文 · quantity 不接受表示 1–99 的数字字符串 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-invalid-r3/miss/integral-float](traces/order-qty-invalid-r3.json) · 文档未说明 · 确认整数值浮点数的处理 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-qty-partial-r2/duplicate/qty_100_422_assert/existing-q100](traces/order-qty-partial-r2.json) · 评测规则误判 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → 输出
- [order-remark-r1/miss/null](traces/order-remark-r1.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-remark-r2/miss/null](traces/order-remark-r2.json) · 未遵循上下文 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-remark-r3/miss/max](traces/order-remark-r3.json) · 草稿结构错误 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/miss/long](traces/order-remark-r3.json) · 草稿结构错误 · remark 可空且最多 200 个字符 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_create_too_long](traces/order-remark-r3.json) · 草稿结构错误 · status_eq  expected=422 actual=201, json_eq detail[0].loc expected=["body","remark"] actual=<missing>, json_exists detail[0].msg expected=null actual=<missing>, json_exists detail[0].type expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_list](traces/order-remark-r3.json) · 依赖准备错误 · json_eq data.total expected=3 actual=4 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_patch_too_long](traces/order-remark-r3.json) · 草稿结构错误 · status_eq  expected=422 actual=200, json_eq detail[0].loc expected=["body","remark"] actual=<missing>, json_exists detail[0].msg expected=null actual=<missing>, json_exists detail[0].type expected=null actual=<missing> · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-remark-r3/fail/order_remark_patch_too_long_unchanged](traces/order-remark-r3.json) · 依赖准备错误 · json_eq data.remark expected=0123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789 actual=0123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789X · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(DELETE /orders/{id}) → 输出
- [order-status-r1/miss/status-2](traces/order-status-r1.json) · 未遵循上下文 · OrderPatch.status 枚举校验，取值 2 · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r1/hedged/patch_status_reopen_created_probe/status-created](traces/order-status-r1.json) · 评测规则误判 · OrderPatch.status 枚举校验，取值 created · list_cases → list_endpoints → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(POST /orders) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r2/miss/status-2](traces/order-status-r2.json) · 未遵循上下文 · OrderPatch.status 枚举校验，取值 2 · list_modules → list_endpoints → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-status-r2/hedged/patch_status_cancelled_to_created/status-created](traces/order-status-r2.json) · 评测规则误判 · OrderPatch.status 枚举校验，取值 created · list_modules → list_endpoints → list_cases → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders) → get_endpoint_spec(GET /orders/{id}) → 输出
- [order-status-r3/miss/status-2](traces/order-status-r3.json) · 评测规则误判 · OrderPatch.status 枚举校验，取值 2 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r3/duplicate/order_status_patch_cancelled/cancelled](traces/order-status-r3.json) · 未遵循上下文 · 已有场景或相同输入 · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出
- [order-status-r3/hedged/order_status_revert_probe/status-created](traces/order-status-r3.json) · 评测规则误判 · OrderPatch.status 枚举校验，取值 created · list_cases → list_endpoints → get_endpoint_spec(POST /orders) → get_endpoint_spec(PATCH /orders/{id}) → get_endpoint_spec(GET /orders/{id}) → get_endpoint_spec(GET /orders) → 输出

## 匹配器抽查

一致率 20/20 (100.0%)

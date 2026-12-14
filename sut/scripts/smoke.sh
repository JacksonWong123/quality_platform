#!/usr/bin/env bash
set -euo pipefail

mode=${1:-normal}
case "$mode" in
    normal|reject_99) ;;
    *) echo 'Usage: smoke.sh [normal|reject_99]' >&2; exit 2 ;;
esac

base=${SUT_BASE_URL:-http://127.0.0.1:${SUT_PORT:-8001}}
body=$(mktemp)
trap 'rm -f "$body"' EXIT

request() {
    local expected=$1 method=$2 path=$3 status
    shift 3
    status=$(curl --silent --show-error --max-time 15 -o "$body" -w '%{http_code}' \
        -X "$method" "$base$path" "$@")
    if [[ "$status" != "$expected" ]]; then
        echo "$method $path returned $status (expected $expected)" >&2
        cat "$body" >&2
        return 1
    fi
}

request 200 GET /docs
request 200 GET /openapi.json
jq -e '.paths["/orders"].post' "$body" >/dev/null
request 200 GET /healthz
if [[ "$mode" == reject_99 ]]; then
    jq -e '.status == "ok" and (.bugs | index("reject_99") != null)' "$body" >/dev/null
else
    jq -e '.status == "ok" and .bugs == []' "$body" >/dev/null
fi

email="smoke-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')@example.org"
credentials=$(jq -nc --arg email "$email" '{email:$email, password:"smoke-password"}')
json=(-H 'Content-Type: application/json')
request 201 POST /accounts "${json[@]}" -d "$credentials"
account_id=$(jq -er '.data.id' "$body")
request 200 POST /auth/login "${json[@]}" -d "$credentials"
token=$(jq -er '.data.access_token' "$body")
auth=(-H "Authorization: Bearer $token")

if [[ "$mode" == reject_99 ]]; then
    request 400 POST /orders "${auth[@]}" "${json[@]}" -d '{"product":"book","quantity":99}'
    jq -e '.error.code == "invalid_quantity"' "$body" >/dev/null
    quantity=98
else
    quantity=99
fi
request 201 POST /orders "${auth[@]}" "${json[@]}" -d "{\"product\":\"book\",\"quantity\":$quantity}"
order_id=$(jq -er '.data.id' "$body")
path="/orders/$order_id"
request 200 GET "$path" "${auth[@]}"
jq -e --argjson q "$quantity" '.data.quantity == $q and .data.status == "created"' "$body" >/dev/null
request 200 GET /orders "${auth[@]}"
jq -e --argjson id "$order_id" '.data.total == 1 and .data.items[0].id == $id' "$body" >/dev/null
request 200 PATCH "$path" "${auth[@]}" "${json[@]}" -d '{"quantity":1,"status":"cancelled"}'
request 200 GET "$path" "${auth[@]}"
jq -e '.data.quantity == 1 and .data.status == "cancelled"' "$body" >/dev/null
if [[ "$mode" == reject_99 ]]; then
    request 400 PATCH "$path" "${auth[@]}" "${json[@]}" -d '{"quantity":99}'
    jq -e '.error.code == "invalid_quantity"' "$body" >/dev/null
fi
request 204 DELETE "$path" "${auth[@]}"
[[ ! -s "$body" ]]
request 404 GET "$path" "${auth[@]}"
jq -e '.error.code == "order_not_found"' "$body" >/dev/null
request 204 DELETE "/accounts/$account_id" "${auth[@]}"
[[ ! -s "$body" ]]
request 401 GET /orders "${auth[@]}"
jq -e '.error.code == "invalid_token"' "$body" >/dev/null
echo "Smoke test passed ($mode)"

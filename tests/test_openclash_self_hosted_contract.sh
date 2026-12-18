#!/bin/sh
set -eu

SCRIPT="openclash_overwrite.sh"

sh -n "$SCRIPT"
grep -q 'ruby_arr_head_add_file ' "$SCRIPT"
grep -q 'myrules-proxies.yaml' "$SCRIPT"
grep -q '🏠 自建节点' "$SCRIPT"
grep -Fq '🖥 #{parts[0]} · #{parts[1]}' "$SCRIPT"
grep -q 'hysteria2 hysteria hy2' "$SCRIPT"
grep -q '"DST-PORT,123,🎯Direct"' "$SCRIPT"
grep -q "proxy-server-nameserver" "$SCRIPT"
grep -q "override-destination" "$SCRIPT"
grep -q '印度(\[^尼\]|\$)' "$SCRIPT"
grep -q '"DOMAIN-SUFFIX,snssdk.com,🎯Direct"' "$SCRIPT"
grep -q "'+\.snssdk\.com'" "$SCRIPT"

snssdk_line=$(grep -n '"DOMAIN-SUFFIX,snssdk.com,🎯Direct"' "$SCRIPT" | head -n 1 | cut -d: -f1)
tiktok_line=$(grep -n '"RULE-SET,provider_24,Tiktok"' "$SCRIPT" | head -n 1 | cut -d: -f1)
if [ "$snssdk_line" -ge "$tiktok_line" ]; then
  echo "snssdk.com direct rule must precede Tiktok rule" >&2
  exit 1
fi

if grep -Eq '^DOMAIN-SUFFIX,(snssdk|bytedapm)\.com$' blackmatrix7_TikTok.list clash/blackmatrix7_TikTok.list; then
  echo "TikTok rulesets must not contain mainland CN snssdk.com/bytedapm.com" >&2
  exit 1
fi

if grep -q '"DOMAIN-SUFFIX,github.com,🎯Direct"' "$SCRIPT"; then
  echo "github.com must not be forced direct" >&2
  exit 1
fi

# 旧版 DMIT 专用变量不应再存在；DMIT 只允许作为示例文本出现。
if grep -Eq 'DMIT_NODES_FILE|DMIT_GROUPS|DMIT_NODE_RE|DMIT_GROUP=' "$SCRIPT"; then
  echo "legacy DMIT-specific implementation found" >&2
  exit 1
fi

echo "test_openclash_self_hosted_contract.sh: PASS"

#!/bin/sh
set -eu

SCRIPT="openclash_overwrite.sh"

sh -n "$SCRIPT"
grep -q 'SELF_INDEX_FILE=' "$SCRIPT"
grep -q '🏠 自建节点' "$SCRIPT"
grep -q '🖥 ${provider} · ${machine}' "$SCRIPT"
grep -q 'hysteria2|hysteria|hy2' "$SCRIPT"
grep -q '"DST-PORT,123,🎯Direct"' "$SCRIPT"
grep -q "proxy-server-nameserver" "$SCRIPT"
grep -q "override-destination" "$SCRIPT"
grep -q '印度(\[^尼\]|\$)' "$SCRIPT"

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

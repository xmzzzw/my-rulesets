#!/bin/sh
# ============================================================
# OpenClash 覆写脚本 — my-rulesets Self-hosted V2
# ============================================================
# 自建节点命名：<Provider> | <Machine-ID> | <Protocol>
# 例：DMIT | LAX-01 | Snell；Lisa | LAX-01 | HY2
#
# 前端顺序：
#   Proxies → 应用组 → 🎯Direct → ✈️Final
#   → 🏠 自建节点 / 🏠 自建节点-自动
#   → 🖥 Provider · Machine / 对应 -自动
#   → 国家分组 / 对应 -自动
#
# 自建顶层自动组与机器自动组都直接引用真实协议节点，不嵌套 url-test。
# 自建节点从国家统计中排除，不进入 🌍 其他地区。
# ============================================================
. /usr/share/openclash/ruby.sh
. /usr/share/openclash/log.sh
. /lib/functions.sh

LOG_TIP "Start Running MyRules Custom Overwrite Scripts..."
CONFIG_FILE="$1"
RULE_BASE="https://testingcf.jsdelivr.net/gh/xmzzzw/my-rulesets@main/clash"
RULE_PATH="./rule_provider"
TEST_URL="https://www.gstatic.com/generate_204"

oneliner() {
  tr -d '\n' | sed 's/[[:space:]][[:space:]]*/ /g'
}

ruby_escape_file() {
  sed 's/\\/\\\\/g; s/"/\\"/g; s/.*/"&",/' "$1"
}

# ============ 1. 注入 rule-providers ============
RPS=$(cat << 'EOF_RPS' | oneliner
'provider_0'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_CN_3.list','path'=>'REPL_RP/provider_0.list','interval'=>86400},
'provider_1'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_GlobalScholar.list','path'=>'REPL_RP/provider_1.list','interval'=>86400},
'provider_2'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_myTVSUPER.list','path'=>'REPL_RP/provider_2.list','interval'=>86400},
'provider_3'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_Crypto.list','path'=>'REPL_RP/provider_3.list','interval'=>86400},
'provider_4'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_AI.list','path'=>'REPL_RP/provider_4.list','interval'=>86400},
'provider_5'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Google.list','path'=>'REPL_RP/provider_5.list','interval'=>86400},
'provider_6'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_YouTube.list','path'=>'REPL_RP/provider_6.list','interval'=>86400},
'provider_7'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_GameDownload.list','path'=>'REPL_RP/provider_7.list','interval'=>86400},
'provider_8'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_LocalAreaNetwork.list','path'=>'REPL_RP/provider_8.list','interval'=>86400},
'provider_9'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_ChinaCompanyIp.list','path'=>'REPL_RP/provider_9.list','interval'=>86400},
'provider_10'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/HotKids_Netflix.list','path'=>'REPL_RP/provider_10.list','interval'=>86400},
'provider_11'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Telegram.list','path'=>'REPL_RP/provider_11.list','interval'=>86400},
'provider_12'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Steam.list','path'=>'REPL_RP/provider_12.list','interval'=>86400},
'provider_13'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Epic.list','path'=>'REPL_RP/provider_13.list','interval'=>86400},
'provider_14'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Xbox.list','path'=>'REPL_RP/provider_14.list','interval'=>86400},
'provider_15'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_PlayStation.list','path'=>'REPL_RP/provider_15.list','interval'=>86400},
'provider_16'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/HotKids_HBO_Max.list','path'=>'REPL_RP/provider_16.list','interval'=>86400},
'provider_17'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_HBOUSA.list','path'=>'REPL_RP/provider_17.list','interval'=>86400},
'provider_18'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_HBOHK.list','path'=>'REPL_RP/provider_18.list','interval'=>86400},
'provider_19'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/naiixi_DisneyPlus.list','path'=>'REPL_RP/provider_19.list','interval'=>86400},
'provider_20'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Bahamut.list','path'=>'REPL_RP/provider_20.list','interval'=>86400},
'provider_21'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/HotKids_Bilibili.list','path'=>'REPL_RP/provider_21.list','interval'=>86400},
'provider_22'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Microsoft.list','path'=>'REPL_RP/provider_22.list','interval'=>86400},
'provider_23'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Apple.list','path'=>'REPL_RP/provider_23.list','interval'=>86400},
'provider_24'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_TikTok.list','path'=>'REPL_RP/provider_24.list','interval'=>86400},
'provider_25'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_ProxyLite.list','path'=>'REPL_RP/provider_25.list','interval'=>86400},
'provider_26'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Facebook.list','path'=>'REPL_RP/provider_26.list','interval'=>86400},
'provider_27'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_Proxies.list','path'=>'REPL_RP/provider_27.list','interval'=>86400},
'provider_28'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Twitter.list','path'=>'REPL_RP/provider_28.list','interval'=>86400},
'provider_29'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/naiixi_Extra_CN.list','path'=>'REPL_RP/provider_29.list','interval'=>86400},
'provider_30'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/naiixi_Extra_CN_2.list','path'=>'REPL_RP/provider_30.list','interval'=>86400},
'provider_31'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_WeChat.list','path'=>'REPL_RP/provider_31.list','interval'=>86400}
EOF_RPS
)
RPS=$(echo "$RPS" | sed "s|REPL_RB|${RULE_BASE}|g; s|REPL_RP|${RULE_PATH}|g")
ruby_merge_hash "$CONFIG_FILE" "['rule-providers']" "$RPS"

# ============ 2. 提取节点并识别 Self-hosted ============
NODE_NAMES_FILE=$(mktemp)
NORMAL_NODES_FILE=$(mktemp)
SELF_INDEX_FILE=$(mktemp)
SELF_NODES_FILE=$(mktemp)
SELF_MACHINES_FILE=$(mktemp)
ACTIVE_COUNTRIES_FILE=$(mktemp)
OTHER_NODES_FILE=$(mktemp)

ruby -ryaml -rYAML -I "/usr/share/openclash" -E UTF-8 -e '
  value = YAML.load_file(ARGV[0])
  Array(value["proxies"]).each do |p|
    n = p["name"]
    next unless n.is_a?(String) && !n.empty?
    puts n
  end
' "$CONFIG_FILE" 2>/dev/null \
  | grep -viE 'Traffic|Expire|流量|到期|剩余|套餐|官网|订阅|^Panel|^www\.|creamdata\.xyz|节点|主页' \
  > "$NODE_NAMES_FILE"

# 命名合同：
#   <Provider> | <Machine-ID> | <Protocol>
# Provider / Machine-ID: ASCII 字母数字 . _ -
# Protocol: 支持清单中的标签（Snell/HY2/Hysteria2/AnyTLS/TUIC/...）
while IFS= read -r node; do
  [ -z "$node" ] && continue
  parsed=$(printf '%s\n' "$node" | awk -F'|' '
    NF == 3 {
      provider=$1; machine=$2; proto=$3
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", provider)
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", machine)
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", proto)
      split(proto, parts, /[[:space:]]+/)
      p=tolower(parts[1])
      if (provider ~ /^[A-Za-z0-9][A-Za-z0-9._-]*$/ &&
          machine ~ /^[A-Za-z0-9][A-Za-z0-9._-]*$/ &&
          p ~ /^(ss|ssr|trojan|anytls|vmess|vless|hysteria2|hysteria|hy2|tuic|wireguard|snell|http|socks5)$/) {
        printf "%s\t%s\t%s\n", provider, machine, $0
      }
    }
  ')
  if [ -n "$parsed" ]; then
    printf '%s\n' "$parsed" >> "$SELF_INDEX_FILE"
    printf '%s\n' "$node" >> "$SELF_NODES_FILE"
  else
    printf '%s\n' "$node" >> "$NORMAL_NODES_FILE"
  fi
done < "$NODE_NAMES_FILE"

awk -F '\t' '!seen[$1 FS $2]++ { print $1 "\t" $2 }' "$SELF_INDEX_FILE" > "$SELF_MACHINES_FILE"

# ============ 3. 国家识别表 ============
cat > /tmp/myrules_country_table << 'EOF_COUNTRY'
🇭🇰 香港@(香港|🇭🇰|[^A-Za-z]HK[^A-Za-z]|Hong ?Kong)
🇸🇬 新加坡@(新加坡|🇸🇬|[^A-Za-z]SG[^A-Za-z]|Singapore)
🇯🇵 日本@(日本|🇯🇵|[^A-Za-z]JP[^A-Za-z]|Japan)
🇺🇸 美国@(美国|🇺🇸|🇺🇲|[^A-Za-z]US[^A-Za-z]|America)
🇨🇳 台湾@(台湾|🇨🇳|🇹🇼|[^A-Za-z]TW[^A-Za-z]|Taiwan)
🇰🇷 韩国@(韩国|🇰🇷|[^A-Za-z]KR[^A-Za-z]|Korea)
🇬🇧 英国@(英国|🇬🇧|[^A-Za-z]GB[^A-Za-z]|[^A-Za-z]UK[^A-Za-z]|United ?Kingdom)
🇩🇪 德国@(德国|🇩🇪|[^A-Za-z]DE[^A-Za-z]|Germany)
🇦🇺 澳大利亚@(澳大利亚|澳洲|🇦🇺|[^A-Za-z]AU[^A-Za-z]|Australia)
🇨🇦 加拿大@(加拿大|🇨🇦|[^A-Za-z]CA[^A-Za-z]|Canada)
🇫🇷 法国@(法国|🇫🇷|[^A-Za-z]FR[^A-Za-z]|France)
🇷🇺 俄罗斯@(俄罗斯|🇷🇺|[^A-Za-z]RU[^A-Za-z]|Russia)
🇳🇱 荷兰@(荷兰|🇳🇱|[^A-Za-z]NL[^A-Za-z]|Netherlands)
🇮🇳 印度@(🇮🇳|[^A-Za-z]IN[^A-Za-z]|India|印度([^尼]|$))
🇹🇷 土耳其@(土耳其|🇹🇷|[^A-Za-z]TR[^A-Za-z]|Turkey)
🇦🇪 阿联酋@(阿联酋|迪拜|🇦🇪|[^A-Za-z]AE[^A-Za-z]|Dubai)
🇮🇹 意大利@(意大利|🇮🇹|[^A-Za-z]IT[^A-Za-z]|Italy)
🇪🇸 西班牙@(西班牙|🇪🇸|[^A-Za-z]ES[^A-Za-z]|Spain)
🇧🇷 巴西@(巴西|🇧🇷|[^A-Za-z]BR[^A-Za-z]|Brazil)
🇲🇾 马来西亚@(马来西亚|🇲🇾|[^A-Za-z]MY[^A-Za-z]|Malaysia)
🇻🇳 越南@(越南|🇻🇳|[^A-Za-z]VN[^A-Za-z]|Vietnam)
🇹🇭 泰国@(泰国|🇹🇭|[^A-Za-z]TH[^A-Za-z]|Thailand)
🇵🇭 菲律宾@(菲律宾|🇵🇭|[^A-Za-z]PH[^A-Za-z]|Philippines)
🇮🇩 印尼@(印尼|印度尼西亚|🇮🇩|[^A-Za-z]ID[^A-Za-z]|Indonesia)
🇲🇽 墨西哥@(墨西哥|🇲🇽|[^A-Za-z]MX[^A-Za-z]|Mexico)
🇳🇿 新西兰@(新西兰|🇳🇿|[^A-Za-z]NZ[^A-Za-z]|New ?Zealand)
🇮🇪 爱尔兰@(爱尔兰|🇮🇪|[^A-Za-z]IE[^A-Za-z]|Ireland)
🇸🇪 瑞典@(瑞典|🇸🇪|[^A-Za-z]SE[^A-Za-z]|Sweden)
🇳🇴 挪威@(挪威|🇳🇴|[^A-Za-z]NO[^A-Za-z]|Norway)
🇫🇮 芬兰@(芬兰|🇫🇮|[^A-Za-z]FI[^A-Za-z]|Finland)
🇨🇭 瑞士@(瑞士|🇨🇭|[^A-Za-z]CH[^A-Za-z]|Switzerland)
🇵🇱 波兰@(波兰|🇵🇱|[^A-Za-z]PL[^A-Za-z]|Poland)
🇦🇷 阿根廷@(阿根廷|🇦🇷|[^A-Za-z]AR[^A-Za-z]|Argentina)
🇪🇬 埃及@(埃及|🇪🇬|[^A-Za-z]EG[^A-Za-z]|Egypt)
🇿🇦 南非@(南非|🇿🇦|[^A-Za-z]ZA[^A-Za-z]|South ?Africa)
🇺🇦 乌克兰@(乌克兰|🇺🇦|[^A-Za-z]UA[^A-Za-z]|Ukraine)
🇵🇹 葡萄牙@(葡萄牙|🇵🇹|[^A-Za-z]PT[^A-Za-z]|Portugal)
🇩🇰 丹麦@(丹麦|🇩🇰|[^A-Za-z]DK[^A-Za-z]|Denmark)
🇧🇪 比利时@(比利时|🇧🇪|[^A-Za-z]BE[^A-Za-z]|Belgium)
🇦🇹 奥地利@(奥地利|🇦🇹|[^A-Za-z]AT[^A-Za-z]|Austria)
🇭🇺 匈牙利@(匈牙利|🇭🇺|[^A-Za-z]HU[^A-Za-z]|Hungary)
🇨🇿 捷克@(捷克|🇨🇿|[^A-Za-z]CZ[^A-Za-z]|Czech)
🇬🇷 希腊@(希腊|🇬🇷|[^A-Za-z]GR[^A-Za-z]|Greece)
🇮🇱 以色列@(以色列|🇮🇱|[^A-Za-z]IL[^A-Za-z]|Israel)
🇨🇱 智利@(智利|🇨🇱|[^A-Za-z]CL[^A-Za-z]|Chile)
🇨🇴 哥伦比亚@(哥伦比亚|🇨🇴|[^A-Za-z]CO[^A-Za-z]|Colombia)
🇵🇪 秘鲁@(秘鲁|🇵🇪|[^A-Za-z]PE[^A-Za-z]|Peru)
EOF_COUNTRY

# ============ 4. 计算独立国家（仅机场节点） ============
while IFS='@' read -r name regex; do
  [ -z "$name" ] && continue
  cnt=$(grep -icE "$regex" "$NORMAL_NODES_FILE" || true)
  [ "$cnt" -ge 2 ] && printf '%s@%s@%s\n' "$cnt" "$name" "$regex"
done < /tmp/myrules_country_table \
  | sort -t'@' -k1,1 -rn > "$ACTIVE_COUNTRIES_FILE"

while IFS= read -r node; do
  [ -z "$node" ] && continue
  matched=0
  while IFS='@' read -r cnt name regex; do
    [ -z "$name" ] && continue
    if printf '%s\n' "$node" | grep -qiE "$regex"; then
      matched=1
      break
    fi
  done < "$ACTIVE_COUNTRIES_FILE"
  [ "$matched" = "0" ] && printf '%s\n' "$node" >> "$OTHER_NODES_FILE"
done < "$NORMAL_NODES_FILE"

# ============ 5. 生成 Self-hosted / 国家 / 其他地区组 ============
SELF_GROUPS=""
SELF_TOP_REF=""
SELF_APP_REF=""
AI_PREFIX=""

if [ -s "$SELF_NODES_FILE" ]; then
  SELF_REFS=$(ruby_escape_file "$SELF_NODES_FILE" | tr -d '\n')
  SELF_REFS="${SELF_REFS%,}"

  MACHINE_GROUP_REFS=""
  while IFS="$(printf '\t')" read -r provider machine; do
    [ -z "$provider" ] && continue
    group="🖥 ${provider} · ${machine}"
    auto="${group}-自动"
    MACHINE_GROUP_REFS="${MACHINE_GROUP_REFS}\"${group}\","

    MACHINE_NODE_FILE=$(mktemp)
    awk -F '\t' -v p="$provider" -v m="$machine" '$1 == p && $2 == m { print $3 }' "$SELF_INDEX_FILE" > "$MACHINE_NODE_FILE"
    MACHINE_NODE_REFS=$(ruby_escape_file "$MACHINE_NODE_FILE" | tr -d '\n')
    MACHINE_NODE_REFS="${MACHINE_NODE_REFS%,}"
    rm -f "$MACHINE_NODE_FILE"

    SELF_GROUPS="${SELF_GROUPS}{\"name\"=>\"${group}\",\"type\"=>\"select\",\"proxies\"=>[\"${auto}\",${MACHINE_NODE_REFS}]},"
    SELF_GROUPS="${SELF_GROUPS}{\"name\"=>\"${auto}\",\"type\"=>\"url-test\",\"proxies\"=>[${MACHINE_NODE_REFS}],\"url\"=>\"${TEST_URL}\",\"interval\"=>300,\"tolerance\"=>100},"
  done < "$SELF_MACHINES_FILE"

  MACHINE_GROUP_REFS="${MACHINE_GROUP_REFS%,}"
  SELF_HEAD="{\"name\"=>\"🏠 自建节点\",\"type\"=>\"select\",\"proxies\"=>[\"🏠 自建节点-自动\",${MACHINE_GROUP_REFS}]},"
  SELF_HEAD="${SELF_HEAD}{\"name\"=>\"🏠 自建节点-自动\",\"type\"=>\"url-test\",\"proxies\"=>[${SELF_REFS}],\"url\"=>\"${TEST_URL}\",\"interval\"=>300,\"tolerance\"=>100},"
  SELF_GROUPS="${SELF_HEAD}${SELF_GROUPS}"

  SELF_TOP_REF='"🏠 自建节点",'
  SELF_APP_REF='"🏠 自建节点",'
  AI_PREFIX='"🏠 自建节点",'
fi

COUNTRY_REFS=""
COUNTRY_GROUPS=""
while IFS='@' read -r cnt name regex; do
  [ -z "$name" ] && continue
  COUNTRY_FILE=$(mktemp)
  grep -iE "$regex" "$NORMAL_NODES_FILE" > "$COUNTRY_FILE" || true
  NODE_REFS=$(ruby_escape_file "$COUNTRY_FILE" | tr -d '\n')
  NODE_REFS="${NODE_REFS%,}"
  rm -f "$COUNTRY_FILE"
  [ -z "$NODE_REFS" ] && continue

  COUNTRY_REFS="${COUNTRY_REFS}\"${name}\","
  COUNTRY_GROUPS="${COUNTRY_GROUPS}{\"name\"=>\"${name}\",\"type\"=>\"select\",\"proxies\"=>[\"${name}-自动\",${NODE_REFS}]},"
  COUNTRY_GROUPS="${COUNTRY_GROUPS}{\"name\"=>\"${name}-自动\",\"type\"=>\"url-test\",\"proxies\"=>[${NODE_REFS}],\"url\"=>\"${TEST_URL}\",\"interval\"=>300,\"tolerance\"=>100},"
done < "$ACTIVE_COUNTRIES_FILE"

OTHER_GROUPS=""
if [ -s "$OTHER_NODES_FILE" ]; then
  OTHER_REFS=$(ruby_escape_file "$OTHER_NODES_FILE" | tr -d '\n')
  OTHER_REFS="${OTHER_REFS%,}"
  COUNTRY_REFS="${COUNTRY_REFS}\"🌍 其他地区\","
  OTHER_GROUPS="{\"name\"=>\"🌍 其他地区\",\"type\"=>\"select\",\"proxies\"=>[\"🌍 其他地区-自动\",${OTHER_REFS}]},"
  OTHER_GROUPS="${OTHER_GROUPS}{\"name\"=>\"🌍 其他地区-自动\",\"type\"=>\"url-test\",\"proxies\"=>[${OTHER_REFS}],\"url\"=>\"${TEST_URL}\",\"interval\"=>300,\"tolerance\"=>100},"
fi

TOP_REFS="${SELF_TOP_REF}${COUNTRY_REFS}"
APP_REFS="${SELF_APP_REF}${COUNTRY_REFS}"

# ============ 6. 组装 proxy-groups ============
GROUPS=$(cat << EOF_GROUPS | oneliner
[
{"name"=>"Proxies","type"=>"select","proxies"=>[${TOP_REFS}]},
{"name"=>"AI","type"=>"select","proxies"=>[${AI_PREFIX}"Proxies","🎯Direct",${COUNTRY_REFS}]},
{"name"=>"Netflix","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"HBO","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"DisneyPlus","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"YouTube","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Bahamut","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Bilibili","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"MyTVSuper","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Telegram","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Crypto","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Steam","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Epic","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Xbox","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"PlayStation","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Microsoft","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Scholar","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Apple","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Google","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"Tiktok","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
{"name"=>"🎯Direct","type"=>"select","proxies"=>["DIRECT","Proxies"]},
{"name"=>"✈️Final","type"=>"select","proxies"=>["Proxies","🎯Direct",${APP_REFS}]},
${SELF_GROUPS}${COUNTRY_GROUPS}${OTHER_GROUPS}
]
EOF_GROUPS
)
ruby_edit "$CONFIG_FILE" "['proxy-groups']" "$GROUPS"

# ============ 7. 重写 rules ============
# DST-PORT,123 直连防 NTP 误命中 AI 组（Vultr ASN 20473）导致时钟漂移；
# rule-providers 走 jsdelivr CDN，仅直连 jsdelivr.net 与机场域名，不再强制直连 github.com。
RULES=$(cat << 'EOF_RULES' | oneliner
[
"DST-PORT,123,🎯Direct",
"DOMAIN-SUFFIX,jsdelivr.net,🎯Direct",
"DOMAIN-SUFFIX,creamdata.xyz,🎯Direct",
"RULE-SET,provider_0,🎯Direct",
"RULE-SET,provider_1,Scholar",
"RULE-SET,provider_2,MyTVSuper",
"RULE-SET,provider_3,Crypto",
"RULE-SET,provider_4,AI",
"RULE-SET,provider_5,Google",
"RULE-SET,provider_6,YouTube",
"RULE-SET,provider_7,🎯Direct",
"RULE-SET,provider_8,🎯Direct",
"RULE-SET,provider_9,🎯Direct",
"RULE-SET,provider_10,Netflix",
"RULE-SET,provider_11,Telegram",
"RULE-SET,provider_12,Steam",
"RULE-SET,provider_13,Epic",
"RULE-SET,provider_14,Xbox",
"RULE-SET,provider_15,PlayStation",
"RULE-SET,provider_16,HBO",
"RULE-SET,provider_17,HBO",
"RULE-SET,provider_18,HBO",
"RULE-SET,provider_19,DisneyPlus",
"RULE-SET,provider_20,Bahamut",
"RULE-SET,provider_21,Bilibili",
"RULE-SET,provider_22,Microsoft",
"RULE-SET,provider_23,Apple",
"DOMAIN-SUFFIX,snssdk.com,🎯Direct",
"DOMAIN-SUFFIX,bytedapm.com,🎯Direct",
"DOMAIN-SUFFIX,douyin.com,🎯Direct",
"DOMAIN-SUFFIX,douyinpic.com,🎯Direct",
"DOMAIN-SUFFIX,douyinvod.com,🎯Direct",
"DOMAIN-SUFFIX,douyincdn.com,🎯Direct",
"DOMAIN-SUFFIX,douyinstatic.com,🎯Direct",
"DOMAIN-SUFFIX,douyinliving.com,🎯Direct",
"DOMAIN-SUFFIX,douyinact.com,🎯Direct",
"DOMAIN-SUFFIX,douyinec.com,🎯Direct",
"DOMAIN-SUFFIX,iesdouyin.com,🎯Direct",
"DOMAIN-SUFFIX,amemv.com,🎯Direct",
"DOMAIN-SUFFIX,zijieapi.com,🎯Direct",
"DOMAIN-SUFFIX,zjcdn.com,🎯Direct",
"DOMAIN-SUFFIX,byteimg.com,🎯Direct",
"DOMAIN-SUFFIX,bytetos.com,🎯Direct",
"DOMAIN-SUFFIX,bytegoofy.com,🎯Direct",
"DOMAIN-SUFFIX,bytegecko.com,🎯Direct",
"DOMAIN-SUFFIX,bytednsdoc.com,🎯Direct",
"DOMAIN-SUFFIX,bytecdntp.com,🎯Direct",
"DOMAIN-SUFFIX,bytevcloudapi.com,🎯Direct",
"DOMAIN-SUFFIX,ecombdimg.com,🎯Direct",
"DOMAIN-SUFFIX,ecombdstatic.com,🎯Direct",
"DOMAIN-SUFFIX,ecombdapi.com,🎯Direct",
"DOMAIN-SUFFIX,bdurl.net,🎯Direct",
"RULE-SET,provider_24,Tiktok",
"RULE-SET,provider_25,Proxies",
"RULE-SET,provider_26,Proxies",
"RULE-SET,provider_27,Proxies",
"RULE-SET,provider_28,Proxies",
"RULE-SET,provider_29,🎯Direct",
"RULE-SET,provider_30,🎯Direct",
"RULE-SET,provider_31,🎯Direct",
"GEOIP,CN,🎯Direct,no-resolve",
"MATCH,✈️Final"
]
EOF_RULES
)
ruby_edit "$CONFIG_FILE" "['rules']" "$RULES"

# ============ 8. 重构 DNS（去自循环 + 国内外分流）与 Sniffer 覆盖 ============
# 清除部分订阅自带的 proxy-server-nameserver: udp://127.0.0.1:7874 自循环与海外 DoH 绕路；
# 国内直连与 apple-cn 优先 DNSPod（119.29.29.29 / doh.pub），避免阿里 DNS 将 Apple CDN 调度至超时金山云节点；
# OpenClash yml_change.sh 仅追加不清除原项，故在此用单行 ruby_edit 整体覆盖。
ruby_edit "$CONFIG_FILE" "['dns']['default-nameserver']" "['119.29.29.29','223.5.5.5']"
ruby_edit "$CONFIG_FILE" "['dns']['proxy-server-nameserver']" "['119.29.29.29','223.5.5.5','https://doh.pub/dns-query','https://dns.alidns.com/dns-query']"
ruby_edit "$CONFIG_FILE" "['dns']['direct-nameserver']" "['119.29.29.29','https://doh.pub/dns-query']"
ruby_edit "$CONFIG_FILE" "['dns']['nameserver']" "['https://dns.google/dns-query','https://cloudflare-dns.com/dns-query']"
ruby_edit "$CONFIG_FILE" "['dns']['nameserver-policy']" "{'geosite:cn,private,apple-cn,google-cn'=>['119.29.29.29','https://doh.pub/dns-query'],'+.pool.ntp.org'=>['119.29.29.29','223.5.5.5'],'time.apple.com'=>['119.29.29.29','223.5.5.5'],'time-ios.apple.com'=>['119.29.29.29','223.5.5.5'],'+.tailscale.com'=>['119.29.29.29','223.5.5.5'],'+.jsdelivr.net'=>['119.29.29.29','223.5.5.5'],'+.creamdata.xyz'=>['119.29.29.29','223.5.5.5'],'dns.alidns.com'=>['223.5.5.5'],'doh.pub'=>['119.29.29.29'],'+.snssdk.com'=>['119.29.29.29','https://doh.pub/dns-query'],'+.bytedapm.com'=>['119.29.29.29','https://doh.pub/dns-query'],'+.bytevcloudapi.com'=>['119.29.29.29','https://doh.pub/dns-query']}"
ruby_edit "$CONFIG_FILE" "['sniffer']['override-destination']" "true"
ruby_edit "$CONFIG_FILE" "['sniffer']['sniff']['HTTP']['override-destination']" "true"

rm -f "$NODE_NAMES_FILE" "$NORMAL_NODES_FILE" "$SELF_INDEX_FILE" "$SELF_NODES_FILE" \
      "$SELF_MACHINES_FILE" "$ACTIVE_COUNTRIES_FILE" "$OTHER_NODES_FILE" \
      /tmp/myrules_country_table
LOG_TIP "MyRules Custom Overwrite Complete."
exit 0

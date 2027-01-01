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
CUSTOM_DIR="${MYRULES_CUSTOM_DIR:-/etc/openclash/custom}"
PRIVATE_PROXIES=""
AI_SERVICES="OpenAI Claude Gemini Grok Perplexity Coding Other"
if [ -f "$CUSTOM_DIR/myrules-ai.enabled" ]; then
  PRIVATE_PROXIES="$CUSTOM_DIR/myrules-proxies.yaml"
  if [ ! -r "$PRIVATE_PROXIES" ] || ! command -v ruby_arr_head_add_file >/dev/null; then
    LOG_TIP "MyRules ERROR: private proxy file or OpenClash file helper missing."
    exit 1
  fi
fi
RULE_BASE="https://raw.githubusercontent.com/xmzzzw/my-rulesets/main/clash"
RULE_PATH="./rule_provider"
RULE_REFRESH_SECONDS=43200
TEST_URL="https://www.gstatic.com/generate_204"

oneliner() {
  tr -d '\n' | sed 's/[[:space:]][[:space:]]*/ /g'
}

# ============ 1. 注入 rule-providers ============
RPS=$(cat << 'EOF_RPS' | oneliner
'provider_app_direct'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/AppDirect.list','path'=>'REPL_RP/provider_app_direct.list','interval'=>REPL_INTERVAL},
'provider_app_crypto'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/AppCrypto.list','path'=>'REPL_RP/provider_app_crypto.list','interval'=>REPL_INTERVAL},
'provider_douyin'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/DouyinDirect.list','path'=>'REPL_RP/provider_douyin.list','interval'=>REPL_INTERVAL},
'provider_0'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_CN_3.list','path'=>'REPL_RP/provider_0.list','interval'=>REPL_INTERVAL},
'provider_1'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_GlobalScholar.list','path'=>'REPL_RP/provider_1.list','interval'=>REPL_INTERVAL},
'provider_2'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_myTVSUPER.list','path'=>'REPL_RP/provider_2.list','interval'=>REPL_INTERVAL},
'provider_3'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_Crypto.list','path'=>'REPL_RP/provider_3.list','interval'=>REPL_INTERVAL},
REPL_AI
'provider_5'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Google.list','path'=>'REPL_RP/provider_5.list','interval'=>REPL_INTERVAL},
'provider_6'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_YouTube.list','path'=>'REPL_RP/provider_6.list','interval'=>REPL_INTERVAL},
'provider_7'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_GameDownload.list','path'=>'REPL_RP/provider_7.list','interval'=>REPL_INTERVAL},
'provider_8'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_LocalAreaNetwork.list','path'=>'REPL_RP/provider_8.list','interval'=>REPL_INTERVAL},
'provider_9'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_ChinaCompanyIp.list','path'=>'REPL_RP/provider_9.list','interval'=>REPL_INTERVAL},
'provider_10'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/HotKids_Netflix.list','path'=>'REPL_RP/provider_10.list','interval'=>REPL_INTERVAL},
'provider_11'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Telegram.list','path'=>'REPL_RP/provider_11.list','interval'=>REPL_INTERVAL},
'provider_12'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Steam.list','path'=>'REPL_RP/provider_12.list','interval'=>REPL_INTERVAL},
'provider_13'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Epic.list','path'=>'REPL_RP/provider_13.list','interval'=>REPL_INTERVAL},
'provider_14'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Xbox.list','path'=>'REPL_RP/provider_14.list','interval'=>REPL_INTERVAL},
'provider_15'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_PlayStation.list','path'=>'REPL_RP/provider_15.list','interval'=>REPL_INTERVAL},
'provider_16'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/HotKids_HBO_Max.list','path'=>'REPL_RP/provider_16.list','interval'=>REPL_INTERVAL},
'provider_17'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_HBOUSA.list','path'=>'REPL_RP/provider_17.list','interval'=>REPL_INTERVAL},
'provider_18'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_HBOHK.list','path'=>'REPL_RP/provider_18.list','interval'=>REPL_INTERVAL},
'provider_19'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/naiixi_DisneyPlus.list','path'=>'REPL_RP/provider_19.list','interval'=>REPL_INTERVAL},
'provider_20'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Bahamut.list','path'=>'REPL_RP/provider_20.list','interval'=>REPL_INTERVAL},
'provider_21'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/HotKids_Bilibili.list','path'=>'REPL_RP/provider_21.list','interval'=>REPL_INTERVAL},
'provider_22'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Microsoft.list','path'=>'REPL_RP/provider_22.list','interval'=>REPL_INTERVAL},
'provider_23'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_Apple.list','path'=>'REPL_RP/provider_23.list','interval'=>REPL_INTERVAL},
'provider_24'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_TikTok.list','path'=>'REPL_RP/provider_24.list','interval'=>REPL_INTERVAL},
'provider_25'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/ACL4SSR_ProxyLite.list','path'=>'REPL_RP/provider_25.list','interval'=>REPL_INTERVAL},
'provider_26'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Facebook.list','path'=>'REPL_RP/provider_26.list','interval'=>REPL_INTERVAL},
'provider_27'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_Proxies.list','path'=>'REPL_RP/provider_27.list','interval'=>REPL_INTERVAL},
'provider_28'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_Twitter.list','path'=>'REPL_RP/provider_28.list','interval'=>REPL_INTERVAL},
'provider_29'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/naiixi_Extra_CN.list','path'=>'REPL_RP/provider_29.list','interval'=>REPL_INTERVAL},
'provider_30'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/naiixi_Extra_CN_2.list','path'=>'REPL_RP/provider_30.list','interval'=>REPL_INTERVAL},
'provider_31'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/blackmatrix7_WeChat.list','path'=>'REPL_RP/provider_31.list','interval'=>REPL_INTERVAL}
EOF_RPS
)
AI_RPS=""
AI_RULES=""
if [ -n "$PRIVATE_PROXIES" ]; then
  for service in $AI_SERVICES; do
    AI_RPS="${AI_RPS}'ai_${service}'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/AI_${service}.list','path'=>'REPL_RP/AI_${service}.list','interval'=>REPL_INTERVAL},"
    AI_RULES="${AI_RULES}\"RULE-SET,ai_${service},AI · ${service}\","
  done
else
  AI_RPS="'provider_4'=>{'type'=>'http','behavior'=>'classical','format'=>'text','url'=>'REPL_RB/nexitallyy_Extra_AI.list','path'=>'REPL_RP/provider_4.list','interval'=>REPL_INTERVAL},"
  AI_RULES='"RULE-SET,provider_4,AI",'
fi
RPS=$(printf '%s' "$RPS" | sed "s|REPL_AI|${AI_RPS}|; s|REPL_RB|${RULE_BASE}|g; s|REPL_RP|${RULE_PATH}|g; s|REPL_INTERVAL|${RULE_REFRESH_SECONDS}|g")

# 2. Parse both YAML files in memory. Only public names, never proxy fields,
# cross the shell boundary. The OpenClash helper will read the private file
# itself when it replays the recorded calls against the runtime copy.
build_myrules_groups() {
  ruby -ryaml -E UTF-8 - "$CONFIG_FILE" "$PRIVATE_PROXIES" "$TEST_URL" "$AI_SERVICES" "$CUSTOM_DIR/myrules-ai-preferences.json" 2>/dev/null <<'RUBY'
config_file, private_file, test_url, services, preferences_path = ARGV
dedicated = !private_file.empty?
def load_nodes(file)
  text = File.read(file)
  begin
    YAML.safe_load(text, aliases: true).fetch("proxies", [])
  rescue Psych::DisallowedClass
    # A subscription can contain an unrelated timestamp or custom YAML tag.
    # Isolate only the proxies subtree without instantiating arbitrary classes.
    stream = YAML.parse_stream(text)
    raise unless stream.children.size == 1
    root = stream.children.first.root
    raise unless root.is_a?(Psych::Nodes::Mapping)
    pairs = root.children.each_slice(2).select { |key, _| key.is_a?(Psych::Nodes::Scalar) && key.value == "proxies" }
    raise unless pairs.size == 1
    root.children.replace(pairs.first)
    YAML.safe_load(stream.to_yaml, aliases: true).fetch("proxies")
  end
end
preferences_skipped = false
begin
  preferences = File.exist?(preferences_path) ? YAML.safe_load(File.read(preferences_path)) : {}
  raise unless preferences.is_a?(Hash)
rescue StandardError
  # OpenClash may continue with the vanilla subscription after a hook error.
  # A stale optional preference must not discard the entire rules overlay.
  preferences_skipped = true
  preferences = {}
end
source = load_nodes(config_file)
private_nodes = dedicated ? load_nodes(private_file) : []
raise if dedicated && (!private_nodes.is_a?(Array) || private_nodes.empty?)
raise unless source.is_a?(Array)
country_data = <<'COUNTRIES'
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
COUNTRIES
countries = country_data.lines.map do |row|
  country, pattern = row.strip.split("@", 2)
  [country, Regexp.new(pattern, Regexp::IGNORECASE)]
end
regions = Hash.new { |h, k| h[k] = [] }
other = "🌍 其他地区"
machines = Hash.new { |h, k| h[k] = {} }
tokens = %w[ss ss2022 ssr trojan anytls vmess vless vless-reality hysteria2 hysteria hy2 tuic tuic-v5 wireguard snell snell5 snell-v5 http socks5]
transports = {
  "TCP" => %w[trojan anytls vless vless-reality ss ss2022 snell snell5 snell-v5],
  "QUIC" => %w[hy2 hysteria2 tuic tuic-v5]
}
self_nodes = []
seen = {}
(private_nodes + source).each_with_index do |node, index|
  name = node.fetch("name")
  # OpenClash evaluates recorded Ruby literals. Reject multiline names,
  # interpolation and command delimiters before passing the literal to it.
  raise unless name.is_a?(String) && !name.strip.empty? && !name.match?(/[[:cntrl:]`]|#[{@$]/)
  if seen.key?(name)
    raise unless seen[name] == node
    next
  end
  seen[name] = node
  is_private = index < private_nodes.length
  if name.match?(/Traffic|Expire|流量|到期|剩余|套餐|官网|订阅|^Panel|^www\.|creamdata\.xyz|节点|主页/i)
    raise if is_private
    next
  end
  parts = name.split("|", -1).map(&:strip)
  token = parts.last.to_s.split.first.to_s.downcase
  if parts.size == 3 && parts.take(2).all? { |id| id.match?(/\A[A-Za-z0-9][A-Za-z0-9._-]*\z/) } && tokens.include?(token)
    machines["🖥 #{parts[0]} · #{parts[1]}"][name] = token
    self_nodes << name
  else
    raise if is_private
    country = countries.find { |_, matcher| matcher.match?(" #{name} ") }
    regions[country ? country.first : other] << name
  end
end
regions.keys.each do |country|
  regions[other].concat(regions.delete(country)) if country != other && regions[country].size < 2
end
# Keep matching precedence separate from the shared Surge display order.
region_order = %w[香港 日本 新加坡 美国 台湾 德国 英国 荷兰 法国 加拿大 韩国 澳大利亚 印度 俄罗斯 土耳其]
region_names = regions.keys.reject { |name| name == other }.sort_by do |name|
  [region_order.index(name.split.last) || region_order.length, name]
end
region_names << other if regions.key?(other)
self_ref = self_nodes.empty? ? [] : ["🏠 自建节点"]
groups = []
select_group = lambda do |name, members|
  raise if members.empty?
  groups << {"name" => name, "type" => "select", "proxies" => members}
end
auto_group = lambda do |name, members|
  groups << {"name" => name, "type" => "url-test", "proxies" => members,
             "url" => test_url, "interval" => 300, "tolerance" => 100}
end
routes = self_ref + region_names
routes = (region_names.empty? ? ["REJECT"] : region_names) + self_ref if dedicated
select_group.call("Proxies", routes + machines.keys)
app_choices = ["Proxies", "🎯Direct"] + self_ref + region_names + machines.keys
ai_choices = (dedicated ? machines.keys : []) + self_ref + ["Proxies", "🎯Direct"] + region_names
ai_choices += machines.keys unless dedicated
select_group.call("AI", ai_choices)
if dedicated
  services.split.each { |svc| select_group.call("AI · #{svc}", ["AI"] + ai_choices + self_nodes) }
end
%w[Netflix HBO DisneyPlus YouTube Bahamut Bilibili MyTVSuper Telegram Crypto Steam Epic Xbox PlayStation Microsoft Scholar Apple Google Tiktok].each do |name|
  select_group.call(name, app_choices.dup)
end
select_group.call("🎯Direct", ["DIRECT", "Proxies"])
select_group.call("✈️Final", app_choices.dup)
unless self_nodes.empty?
  select_group.call("🏠 自建节点", ["🏠 自建节点-自动"] + machines.keys)
  auto_group.call("🏠 自建节点-自动", self_nodes)
  machines.each do |name, members|
    tests = {"#{name}-自动" => members.keys}
    if dedicated
      transports.each do |kind, labels|
        subset = members.select { |_, token| labels.include?(token) }.keys
        tests["#{name}-#{kind} 自动"] = subset unless subset.empty?
      end
      first = members.key("trojan") || members.keys.first
      choices = tests.keys + [first] + (members.keys - [first])
    else
      choices = tests.keys + members.keys
    end
    select_group.call(name, choices)
    tests.each { |label, nodes| auto_group.call(label, nodes) }
  end
end
region_names.each do |country|
  select_group.call(country, ["#{country}-自动"] + regions[country])
  auto_group.call("#{country}-自动", regions[country])
end
raise if groups.any? { |g| seen.key?(g["name"]) }
allowed = ["AI"] + services.split.map { |service| "AI · #{service}" }
preferences.each do |name, member|
  group = groups.find { |g| g["name"] == name }
  unless allowed.include?(name) && group && group["proxies"].include?(member)
    preferences_skipped = true
    next
  end
  group["proxies"] = [member] + (group["proxies"] - [member])
end
# Apply display order after preferences. Preserve the independent initial choice.
groups.each do |group|
  options = group["proxies"]
  next unless group["type"] == "select" && options.include?("Proxies") && options.first != "Proxies"
  group["default-selected"] = options.first
  group["proxies"] = ["Proxies"] + (options - ["Proxies"])
end
print "PREF_SKIPPED:" if preferences_skipped
puts groups.inspect
RUBY
}

if ! GROUPS_RB=$(build_myrules_groups); then
  LOG_TIP "MyRules ERROR: invalid proxies, duplicate names or YAML input."
  exit 1
fi
case "$GROUPS_RB" in
  PREF_SKIPPED:*)
    GROUPS_RB=${GROUPS_RB#PREF_SKIPPED:}
    LOG_TIP "MyRules WARNING: invalid or unavailable AI preference skipped; standard choices retained."
    ;;
esac

if [ -n "$PRIVATE_PROXIES" ]; then
  ruby_arr_head_add_file "$CONFIG_FILE" "['proxies']" "$PRIVATE_PROXIES" "['proxies']"
fi
ruby_merge_hash "$CONFIG_FILE" "['rule-providers']" "$RPS"
ruby_edit "$CONFIG_FILE" "['proxy-groups']" "$GROUPS_RB"

# ============ 7. 重写 rules ============
# DST-PORT,123 直连防 NTP 误命中 AI 组（Vultr ASN 20473）导致时钟漂移；
# GitHub main 上的规则集独立刷新，保留现有下载与 DNS 引导策略。
RULES=$(cat << 'EOF_RULES' | oneliner
[
"DST-PORT,123,🎯Direct",
"DOMAIN-SUFFIX,jsdelivr.net,🎯Direct",
"DOMAIN-SUFFIX,creamdata.xyz,🎯Direct",
"RULE-SET,provider_app_direct,🎯Direct",
"RULE-SET,provider_app_crypto,Crypto",
"RULE-SET,provider_0,🎯Direct",
"RULE-SET,provider_1,Scholar",
"RULE-SET,provider_2,MyTVSuper",
"RULE-SET,provider_3,Crypto",
REPL_AI
"RULE-SET,provider_6,YouTube",
"RULE-SET,provider_5,Google",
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
"RULE-SET,provider_douyin,🎯Direct",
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
RULES=$(printf '%s' "$RULES" | sed "s|REPL_AI|${AI_RULES}|")
ruby_edit "$CONFIG_FILE" "['rules']" "$RULES"

# ============ 8. 重构 DNS（去自循环 + 国内外分流）与 Sniffer 覆盖 ============
# 清除部分订阅自带的 proxy-server-nameserver: udp://127.0.0.1:7874 自循环与海外 DoH 绕路；
# 若订阅自带机场专属私有加密 DNS（如带路径/自定义端口的 DoH，用于下发隐藏国内入口），优先保留给 proxy-server-nameserver；
# 国内直连与 apple-cn 优先 DNSPod（119.29.29.29 / doh.pub），避免阿里 DNS 将 Apple CDN 调度至超时金山云节点；
# OpenClash yml_change.sh 仅追加不清除原项，故在此用单行 ruby_edit 整体覆盖。
PRIVATE_PROXY_DNS=$(ruby -ryaml -e '
  cfg = YAML.load_file(ARGV[0]) || {}
  dns = cfg["dns"] || {}
  cands = Array(dns["proxy-server-nameserver"]) + Array(dns["nameserver"])
  pub = /\A(?:https?|tls|quic):\/\/(?:(?:dns|dot|doh)\.(?:alidns\.com|pub|google|quad9\.net|opendns\.com)|cloudflare-dns\.com|223\.[56]\.[56]\.[56]|119\.29\.29\.29|114\.114\.114\.114|1\.1\.1\.1|1\.0\.0\.1|8\.8\.[84]\.[84])(?::\d+)?(?:\/|\z)/i
  priv = cands.map(&:to_s).select { |s| s =~ /\A(?:https|tls|quic):\/\//i && s !~ /127\.0\.0\.1|localhost/i && s !~ pub }.map { |s| s.include?("#") ? s : "#{s}#DIRECT" }.uniq
  puts priv.inspect unless priv.empty?
' "$CONFIG_FILE" 2>/dev/null || true)
PRIVATE_HOSTS_POLICY=$(ruby -ryaml -e '
  cfg = YAML.load_file(ARGV[0]) || {}
  dns = cfg["dns"] || {}
  cands = Array(dns["proxy-server-nameserver"]) + Array(dns["nameserver"])
  pub = /\A(?:https?|tls|quic):\/\/(?:(?:dns|dot|doh)\.(?:alidns\.com|pub|google|quad9\.net|opendns\.com)|cloudflare-dns\.com|223\.[56]\.[56]\.[56]|119\.29\.29\.29|114\.114\.114\.114|1\.1\.1\.1|1\.0\.0\.1|8\.8\.[84]\.[84])(?::\d+)?(?:\/|\z)/i
  priv = cands.map(&:to_s).select { |s| s =~ /\A(?:https|tls|quic):\/\//i && s !~ /127\.0\.0\.1|localhost/i && s !~ pub }.map { |s| s.include?("#") ? s : "#{s}#DIRECT" }.uniq
  exit 0 if priv.empty?
  hosts = cfg["hosts"] || {}
  targets = []
  hosts.each do |k, v|
    ks = k.to_s
    next if ks.end_with?(".lan")
    targets << ks if ks.include?(".")
    Array(v).each do |t|
      ts = t.to_s
      targets << ts if ts.include?(".") && ts !~ /\A\d+(?:\.\d+){3}\z/ && !ts.include?(":")
    end
  end
  pol = {}
  targets.uniq.each { |d| pol[d] = priv }
  puts pol.inspect unless pol.empty?
' "$CONFIG_FILE" 2>/dev/null || true)
ruby_edit "$CONFIG_FILE" "['dns']['default-nameserver']" "['119.29.29.29','223.5.5.5']"
if [ -n "$PRIVATE_PROXY_DNS" ]; then
  ruby_edit "$CONFIG_FILE" "['dns']['proxy-server-nameserver']" "$PRIVATE_PROXY_DNS"
else
  ruby_edit "$CONFIG_FILE" "['dns']['proxy-server-nameserver']" "['119.29.29.29','223.5.5.5','https://doh.pub/dns-query','https://dns.alidns.com/dns-query']"
fi
ruby_edit "$CONFIG_FILE" "['dns']['direct-nameserver']" "['119.29.29.29','https://doh.pub/dns-query']"
ruby_edit "$CONFIG_FILE" "['dns']['nameserver']" "['https://dns.google/dns-query','https://cloudflare-dns.com/dns-query']"
NS_POLICY="{'geosite:cn,private,apple-cn,google-cn'=>['119.29.29.29','https://doh.pub/dns-query'],'+.pool.ntp.org'=>['119.29.29.29','223.5.5.5'],'time.apple.com'=>['119.29.29.29','223.5.5.5'],'time-ios.apple.com'=>['119.29.29.29','223.5.5.5'],'+.tailscale.com'=>['119.29.29.29','223.5.5.5'],'+.jsdelivr.net'=>['119.29.29.29','223.5.5.5'],'+.creamdata.xyz'=>['119.29.29.29','223.5.5.5'],'dns.alidns.com'=>['223.5.5.5'],'doh.pub'=>['119.29.29.29'],'+.snssdk.com'=>['119.29.29.29','https://doh.pub/dns-query'],'+.bytedapm.com'=>['119.29.29.29','https://doh.pub/dns-query'],'+.bytevcloudapi.com'=>['119.29.29.29','https://doh.pub/dns-query']}"
if [ -n "$PRIVATE_HOSTS_POLICY" ]; then
  NS_POLICY="(${NS_POLICY}).merge(${PRIVATE_HOSTS_POLICY})"
fi
ruby_edit "$CONFIG_FILE" "['dns']['nameserver-policy']" "$NS_POLICY"
PRIVATE_HOST_ALIASES=$(ruby -ryaml -e '
  cfg = YAML.load_file(ARGV[0]) || {}
  hosts = cfg["hosts"] || {}
  aliases = {}
  hosts.each do |k, v|
    ks = k.to_s
    next if ks.end_with?(".lan") || !ks.include?(".")
    target = Array(v).first.to_s
    aliases[ks] = target if target.include?(".") && target !~ /\A\d+(?:\.\d+){3}\z/ && !target.include?(":")
  end
  puts aliases.inspect unless aliases.empty?
' "$CONFIG_FILE" 2>/dev/null || true)
if [ -n "$PRIVATE_HOST_ALIASES" ]; then
  ruby_edit "$CONFIG_FILE" "['proxies']" "Value['proxies'].map { |p| a = (${PRIVATE_HOST_ALIASES})[p['server'].to_s]; a ? p.merge('server' => a) : p }"
fi
ruby_edit "$CONFIG_FILE" "['sniffer']['override-destination']" "true"
ruby_edit "$CONFIG_FILE" "['sniffer']['sniff']['HTTP']['override-destination']" "true"

LOG_TIP "MyRules Custom Overwrite Complete."
exit 0

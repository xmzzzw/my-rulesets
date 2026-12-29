# AGENTS.md — my-rulesets Agent 操作手册

## 机器直选与订阅更新

应用和自建分组保留原顺序。各处引用的地区与对应的手动组、自动组使用同一套 [Surge 地区顺序](SELF_HOSTED.md#地区显示顺序)。机场节点数量变化时，仍存在的地区保持相对位置。

所有原本含有 `Proxies` 的选择器都将它移到首位，包括普通模式的 `AI`、专用模式的 `AI` 和七个子组，以及 `🎯Direct`。其他组不新增 `Proxies`。指定的 AI 偏好紧随 `Proxies`，其余选项保持相对顺序。每台 VPS 先列全自动、TCP 自动、QUIC 自动（仅显示已有项），再按原顺序列固定协议。AI 专用模式中，首个 Trojan 仍排在固定协议最前。

Mihomo 用 `default-selected`、sing-box 用 `default` 单独指定初始选择。`🎯Direct` 默认直连，AI 专用模式默认选择首台机器，七个子组跟随 `AI`。已保存的选择可能优先生效。Surge 没有缓存时按首项选择，部署时须恢复原选择，先确认 `🎯Direct → DIRECT`，再核对 AI 和各台 VPS 的实际出口。

- [Surge Mac 安全刷新](SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。

> 本文件给 Codex / Claude Code / Cursor / 其他自动化 Agent 使用。  
> GitHub `xmzzzw/my-rulesets` 是策略规格的 source of truth。

## 0. 必须遵守的全局规则

1. **三端实现必须一致**
   - `overwrite_script.js`
   - `openclash_overwrite.sh`
   - `tools/convert.py`

2. **skills 必须同步**
   - `.claude/skills/my-rulesets-convert/SKILL.md`
   - `.claude/skills/my-rulesets-overwrite/SKILL.md`

3. **文档必须同步**
   - `README.md`
   - `SELF_HOSTED.md`
   - `USAGE.md`
   - `OVERWRITE.md`
   - `tools/README.md`

4. **修改后必须回归测试**
   - `node --check overwrite_script.js`
   - `node tests/test_self_hosted_overwrite.js`
   - `python3 -m py_compile tools/convert.py`
   - `python3 -m unittest tests/test_self_hosted_policy.py -v`
   - `sh -n openclash_overwrite.sh`
   - `sh tests/test_openclash_self_hosted_contract.sh`

5. **公开仓库禁止秘密**
   - 机场订阅 URL/token
   - VPS 密码、PSK、私钥
   - OpenClash API secret
   - 完整生产节点配置

如果只有 GitHub 连接权限，没有用户设备 SSH 权限，只能完成 GitHub 变更与离线验证；不得声称已同步本地 `~/my-rulesets/`、R2S、Windows 或手机。

---

更改 OpenAI 域名或实时地址时，运行 `tools/openai_voice.py` 同步两种原生列表并回归 `tests/test_openai_voice.py`。保留各客户端原有策略组、匹配顺序和刷新间隔。

## AI 专用模式

按 `SELF_HOSTED.md` 第 9 节维护独立分流。启用后，`Proxies` 优先机场。OpenAI、Claude、Gemini、Grok、Perplexity、Coding、Other 可各自选择机器、机场地区或指定协议。机器的自动组只测试本机真实节点，私有节点与国家组分离。独立规则替换原聚合规则，其他 provider 编号保持不变。

生成器、JS 和 OpenClash 的本地 AI 偏好入口依次为 `--ai-preferences`、`myrules-ai-preferences` 和 `myrules-ai-preferences.json`。只有单个服务需要固定协议时，在该子组直接选择真实节点，以免影响同一机器的其他使用者。

三端入口分别为 `--ai-dedicated`（可指定 `--private-proxies`）、JS 的 `myrules-ai-dedicated: true` 和 OpenClash custom 目录的 `myrules-ai.enabled` 配合私有 `myrules-proxies.yaml`。使用 `tests/render_openclash.sh` 离线演练，并执行 `python3 -m unittest discover -s tests -v`。禁止将运行配置、代理凭据或订阅地址写入仓库或日志。

# 1. Self-hosted V2 唯一合同

唯一规范文件：`SELF_HOSTED.md`。

## 1.1 节点命名

```text
<Provider> | <Machine-ID> | <Protocol>
```

示例：

```text
DMIT | LAX-01 | Snell
DMIT | LAX-01 | HY2
DMIT | LAX-02 | Snell
DMIT | LAX-02 | HY2
Lisa | LAX-01 | Snell
Lisa | LAX-01 | HY2
```

约束：

- Provider / Machine-ID：ASCII 字母数字 `._-`
- Protocol：SS/SSR/Trojan/AnyTLS/VMess/VLESS/Hysteria2/Hysteria/HY2/TUIC/WireGuard/Snell/HTTP/SOCKS5
- 必须恰好 3 段 `|`
- 一旦识别为 self-hosted，禁止进入国家组或 `🌍 其他地区`

## 1.2 前端可见结构

必须生成：

```text
🏠 自建节点            select
🏠 自建节点-自动       url-test

🖥 DMIT · LAX-01      select
🖥 DMIT · LAX-01-自动 url-test
🖥 DMIT · LAX-02      select
🖥 DMIT · LAX-02-自动 url-test
🖥 Lisa · LAX-01      select
🖥 Lisa · LAX-01-自动 url-test
```

**不要生成 Provider 独立层。**  
即不要生成 `DMIT → LAX-01 → 协议` 三层 UI；显示层压平成 `DMIT · LAX-01`。

## 1.3 自动组规则

顶层：

```text
🏠 自建节点-自动
→ 直接包含所有真实 self-hosted 协议节点
```

机器层：

```text
🖥 DMIT · LAX-01-自动
→ 直接包含该机器的真实协议节点
```

禁止：

```text
url-test → url-test → real proxy
```

自动组不嵌套自动组。

## 1.4 应用组

以下是普通模式有自建节点且未设置偏好时的选项顺序。

```text
Proxies
→ 🏠 自建节点
→ 国家组
→ 各台机器
```

```text
AI
→ Proxies
→ 🏠 自建节点
→ 🎯Direct
→ 国家组
→ 各台机器
```

普通应用组：

```text
Proxies
🎯Direct
🏠 自建节点
国家组...
各台机器...
```

`✈️Final` 与普通应用相同。`🎯Direct` 仅列 `Proxies`、`DIRECT`，初始选择保持直连。

---

# 2. 仓库主要文件

```text
overwrite_script.js
  FlClash / Clash Verge Rev / Mihomo 动态覆写

openclash_overwrite.sh
  OpenClash 自定义覆写

tools/convert.py
  Surge / Clash 完整配置生成

SELF_HOSTED.md
  Self-hosted V2 唯一规范

.claude/skills/
  Agent skill 镜像

tests/
  合成 fixture 回归测试
```

---

# 3. 国家分组固定规则

- 从节点名称识别 emoji / 国家代码 / 中文名。
- 某国家节点数 `>=2`：生成 `select + url-test`。
- 某国家节点数 `<=1`：并入 `🌍 其他地区`。
- `🌍 其他地区` 只在非空时生成。
- self-hosted 节点在国家统计前剔除。
- 伪节点（流量/到期/面板等）不进入任何策略组。

策略组顺序：

```text
Proxies
→ 19 个基础应用组（AI 第一）
→ 🎯Direct
→ ✈️Final
→ Self-hosted V2 组
→ 国家组
→ 🌍 其他地区
```

---

# 4. OpenClash 特殊约束

## 4.1 ruby_* 参数必须单行

OpenClash 的脚本处理链会按行抽取 Ruby 片段。多行参数会被截断，导致覆写看似执行但实际未生效。

因此：

```sh
oneliner() {
  tr -d '\n' | sed 's/[[:space:]][[:space:]]*/ /g'
}
```

最终传给 `ruby_edit` / `ruby_merge_hash` 的字符串必须是单行。

## 4.2 proxy-groups 整体替换

`proxy-groups` 是 Array，使用：

```sh
ruby_edit "$CONFIG_FILE" "['proxy-groups']" "$GROUPS"
```

不要对 Array 使用 `ruby_merge_hash`。

## 4.3 rule-provider 下载必须防 EOF 循环

规则最前保留：

```text
DOMAIN-SUFFIX,jsdelivr.net,🎯Direct
DOMAIN-SUFFIX,creamdata.xyz,🎯Direct
```

Surge 与 Mihomo 使用 GitHub Raw main，遵循 [自动同步](README.md#自动同步)。首次下发先验证下载，保留本地有效缓存。

## 4.4 Unicode 节点名

节点名必须用 Ruby YAML parser 提取，不能用 awk 直接解析 YAML 中的 `\U...` 转义。

---

# 5. 修改工作流

## 5.1 需求涉及策略结构

必须检查并修改：

```text
overwrite_script.js
openclash_overwrite.sh
tools/convert.py
SELF_HOSTED.md
README.md
AGENTS.md
.claude/skills/my-rulesets-convert/SKILL.md
.claude/skills/my-rulesets-overwrite/SKILL.md
tests/
```

根据影响范围同步 `USAGE.md / OVERWRITE.md / tools/README.md`。

## 5.2 验证 fixture

Self-hosted fixture 至少覆盖：

```text
DMIT | LAX-01 | Snell
DMIT | LAX-01 | HY2
DMIT | LAX-02 | Snell
DMIT | LAX-02 | HY2
Lisa | LAX-01 | Snell
Lisa | LAX-01 | HY2
```

以及：

- 香港 >=2
- 美国 >=2
- 某单节点国家
- 无 self-hosted 场景

必须验证：

- 普通模式有自建时 `Proxies` 首项为 `🏠 自建节点`，AI 专用模式优先机场
- 仅原有 `Proxies` 的选择器将其置顶，其余成员保持相对顺序，显式 AI 偏好仅次于 `Proxies`
- 机器组的全自动、TCP 自动和 QUIC 自动在固定协议前，固定协议保持原排序
- 分别核对菜单顺序、初始值与运行时选中项，特别是 `🎯Direct`、AI 总组及七个子组
- 顶层 self auto 直接引用真实节点
- 每台机器组结构正确
- self-hosted 不进入美国组/其他地区
- 无 self-hosted 时不生成空组

---

# 6. 部署

GitHub 修改完成不等于真实客户端已经更新。

## FlClash

外部获取脚本通常是快照。仓库脚本更新后需要重新获取/导入。

## Clash Verge Rev

新增自建节点时，逐份检查订阅绑定的本地脚本，并按[Clash Verge 排序验收步骤](OVERWRITE.md#新增自建节点后检查策略组顺序)重新应用当前订阅。只重载 Mihomo 可能让新机器组出现在列表末尾。若配置和内核顺序正确但界面仍错，完整退出并重启客户端，核对主列表、组内顺序和原手选。未看到代理页时，单独标明界面未验证。

## OpenClash

真实部署前：

```sh
cp /etc/openclash/custom/openclash_custom_overwrite.sh \
  /etc/openclash/custom/openclash_custom_overwrite.sh.bak-$(date +%Y%m%d-%H%M%S)
```

再同步、触发完整覆写流程、重启并验证运行配置。

没有 SSH 权限时，不执行也不声称已执行。

---

# 7. 兼容性原则

Canonical 数据模型可以知道 Provider/Machine/Protocol 三个字段，但客户端前端只暴露：

```text
🏠 自建节点
→ 🖥 Provider · Machine
→ real protocol proxy
```

这是“内部完整、前端压平”的固定原则。

以后新增 Provider（如 BWH/Vultr/AWS）不需要改代码中的 provider 白名单；只要节点符合命名合同即可自动归类。

## 分流回归

修改 Bybit 或微信规则时，优先编辑 clash/ 共享清单。组合条件同时核对 surge/ 的语法，根目录为旧版兼容。检查三种生成入口及 tests/test_dedicated.py。验证中继的协议、IP 和端口组合，并以同 IP 其他端口、同端口其他 IP 和微信域名作为反例。

## 按需核查

使用 python3 tools/audit_rules.py --online 对照公开来源。不要按上游全量覆盖。优先核查已有本地排除项和请求归属，保持 provider 原编号、YouTube 在 Google 前、所有远程规则间隔 43200 秒。发布前在隔离副本断言限定来源的网关例外、分组成员和健康检查未变。

---
name: my-rulesets-convert
description: 把机场订阅/代理配置转换成 my-rulesets 的 Surge/Clash 配置，并处理 Self-hosted V2（🏠 自建节点 → 🖥 Provider · Machine → 协议节点）、动态国家分组和 AI 分流。用户要求换机场、生成 Surge/Clash 配置、加入自建 VPS、多 VPS/多协议分组时使用。
---

# my-rulesets convert skill

## 机器直选与订阅更新

应用和自建分组保留原顺序。各处引用的地区与对应的手动组、自动组使用同一套 [Surge 地区顺序](../../../SELF_HOSTED.md#地区显示顺序)。机场节点数量变化时，仍存在的地区保持相对位置。

所有原本含有 `Proxies` 的选择器都将它移到首位，包括普通模式的 `AI`、专用模式的 `AI` 和七个子组，以及 `🎯Direct`。其他组不新增 `Proxies`。指定的 AI 偏好紧随 `Proxies`，其余选项保持相对顺序。每台 VPS 先列全自动、TCP 自动、QUIC 自动（仅显示已有项），再按原顺序列固定协议。AI 专用模式中，首个 Trojan 仍排在固定协议最前。

Mihomo 用 `default-selected`、sing-box 用 `default` 单独指定初始选择。`🎯Direct` 默认直连，AI 专用模式默认选择首台机器，七个子组跟随 `AI`。已保存的选择可能优先生效。Surge 没有缓存时按首项选择，部署时须恢复原选择，先确认 `🎯Direct → DIRECT`，再核对 AI 和各台 VPS 的实际出口。

- [Surge Mac 安全刷新](../../../SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](../../../CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](../../../OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。

## 目标

生成与 `SELF_HOSTED.md` 和三端覆写逻辑完全一致的配置。

唯一真源：

```text
GitHub: xmzzzw/my-rulesets
SELF_HOSTED.md
tools/convert.py
```

## AI 专用模式

按 `SELF_HOSTED.md` 第 9 节维护独立分流。启用后，`Proxies` 优先机场。OpenAI、Claude、Gemini、Grok、Perplexity、Coding、Other 可各自选择机器、机场地区或指定协议。机器的自动组只测试本机真实节点，私有节点与国家组分离。独立规则替换原聚合规则，其他 provider 编号保持不变。

生成器、JS 和 OpenClash 的本地 AI 偏好入口依次为 `--ai-preferences`、`myrules-ai-preferences` 和 `myrules-ai-preferences.json`。只有单个服务需要固定协议时，在该子组直接选择真实节点，以免影响同一机器的其他使用者。

三端入口分别为 `--ai-dedicated`（可指定 `--private-proxies`）、JS 的 `myrules-ai-dedicated: true` 和 OpenClash custom 目录的 `myrules-ai.enabled` 配合私有 `myrules-proxies.yaml`。使用 `tests/render_openclash.sh` 离线演练，并执行 `python3 -m unittest discover -s tests -v`。禁止将运行配置、代理凭据或订阅地址写入仓库或日志。

## Self-hosted V2 合同

真实自建节点命名：

```text
<Provider> | <Machine-ID> | <Protocol>
```

例：

```text
DMIT | LAX-01 | Snell
DMIT | LAX-01 | HY2
DMIT | LAX-02 | Snell
DMIT | LAX-02 | HY2
Lisa | LAX-01 | Snell
Lisa | LAX-01 | HY2
```

Provider / Machine-ID 只用 ASCII 字母数字 `._-`。

Protocol 支持标签：

```text
SS SSR Trojan AnyTLS VMess VLESS
Hysteria2 Hysteria HY2 TUIC WireGuard
Snell HTTP SOCKS5
```

## 必须生成的前端结构

```text
Proxies
AI
🎯Direct
✈️Final

🏠 自建节点
🏠 自建节点-自动

🖥 DMIT · LAX-01
🖥 DMIT · LAX-01-自动
🖥 DMIT · LAX-02
🖥 DMIT · LAX-02-自动
🖥 Lisa · LAX-01
🖥 Lisa · LAX-01-自动

国家组...
```

### 顶层组

```text
🏠 自建节点 = select
  🏠 自建节点-自动
  🖥 DMIT · LAX-01
  🖥 DMIT · LAX-02
  🖥 Lisa · LAX-01
```

### 顶层自动组

`🏠 自建节点-自动` 必须直接包含所有真实 self-hosted 协议节点。

禁止自动组套自动组。

### 机器组

```text
🖥 DMIT · LAX-01 = select
  🖥 DMIT · LAX-01-自动
  DMIT | LAX-01 | Snell
  DMIT | LAX-01 | HY2
```

机器自动组只包含该机器的真实协议节点。

## 国家分组

1. 先剔除 self-hosted。
2. 再按 emoji / 国家代码 / 中文名识别国家。
3. `>=2` 节点建独立国家组 + `url-test`。
4. `<=1` 并入 `🌍 其他地区`。
5. `🌍 其他地区` 为空时不生成。

## 应用组

普通模式有自建节点且未设置偏好时，成员依次为

```text
Proxies    🏠 自建节点, 国家组..., 各台机器...
AI         Proxies, 🏠 自建节点, 🎯Direct, 国家组..., 各台机器...
普通应用    Proxies, 🎯Direct, 🏠 自建节点, 国家组..., 各台机器...
🎯Direct   Proxies, DIRECT
✈️Final    Proxies, 🎯Direct, 🏠 自建节点, 国家组..., 各台机器...
```

## 执行

优先使用：

```bash
python3 ~/my-rulesets/tools/convert.py --input <文件或URL> --format surge
python3 ~/my-rulesets/tools/convert.py --input <文件或URL> --format clash
```

选项：

```text
--output
--ai-preferences
--subscription-refresh
--no-merge-single
--protocol
```

## 修改 convert.py 时的同步义务

任何 Self-hosted / 国家 / 应用组改动，必须同步：

```text
overwrite_script.js
openclash_overwrite.sh
SELF_HOSTED.md
AGENTS.md
.claude/skills/my-rulesets-overwrite/SKILL.md
tests/
```

不能只改 Python。

Surge 的 OpenAI 规则需引用 `surge/AI_OpenAI.list` 并加 `no-resolve`。使用 `tools/openai_voice.py` 同步生成两种原生语法，通用导出只读根目录域名源。

## 验证

```bash
python3 -m py_compile tools/convert.py
python3 -m unittest tests/test_self_hosted_policy.py -v
```

再用合成配置生成 Surge 与 Clash，确认策略组顺序。部署到 Clash Verge Rev 时，另按[新增节点验收步骤](../../../OVERWRITE.md#新增自建节点后检查策略组顺序)核对界面顺序与原手选。无法查看窗口时注明界面未验证。

## 安全

不要把真实 VPS IP、密码、PSK、私钥或订阅 token 提交到公开仓库。测试只用 127.0.0.x / TEST-NET 和假凭据。

## Bybit 与微信

检查 GitHub main 的共用 clash/ 和 Surge 专用 surge/ 规则源，确认每份清单更新间隔均为 43200 秒。生成 Surge 或 Mihomo 配置后，检查 Bybit 中继只匹配指定的 IP、UDP 和目的端口。保留微信专用规则与 🎯Direct 的选择，不用云厂商 ASN 标识微信。

更新列表前用 tools/audit_rules.py 核查重叠和宽范围条件。保持所有规则每 12 小时自动刷新、允许手动更新、YouTube 优先和稳定的 provider 编号。网关本地限定来源的业务规则优先于公共清单。

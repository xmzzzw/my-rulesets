# my-rulesets

## 机器直选与订阅更新

应用和自建分组保留原顺序。各处引用的地区与对应的手动组、自动组使用同一套 [Surge 地区顺序](SELF_HOSTED.md#地区显示顺序)。机场节点数量变化时，仍存在的地区保持相对位置。

所有原本含有 `Proxies` 的选择器都将它移到首位，包括普通模式的 `AI`、专用模式的 `AI` 和七个子组，以及 `🎯Direct`。其他组不新增 `Proxies`。指定的 AI 偏好紧随 `Proxies`，其余选项保持相对顺序。每台 VPS 先列全自动、TCP 自动、QUIC 自动（仅显示已有项），再按原顺序列固定协议。AI 专用模式中，首个 Trojan 仍排在固定协议最前。

Mihomo 用 `default-selected`、sing-box 用 `default` 单独指定初始选择。`🎯Direct` 默认直连，AI 专用模式默认选择首台机器，七个子组跟随 `AI`。已保存的选择可能优先生效。Surge 没有缓存时按首项选择，部署时须恢复原选择，先确认 `🎯Direct → DIRECT`，再核对 AI 和各台 VPS 的实际出口。

- [Surge Mac 安全刷新](SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。
- [Clash Verge 新机器组跑到列表末尾](OVERWRITE.md#新增自建节点后检查策略组顺序)时，检查客户端是否仍在使用旧的策略组顺序。

一套「**节点来源与规则/策略解耦**」的多平台代理分流方案。机场订阅负责动态节点，自建 VPS 负责稳定固定出口，本仓库负责统一策略、规则与客户端覆写。

> 完整使用说明：[USAGE.md](USAGE.md)  
> 覆写说明：[OVERWRITE.md](OVERWRITE.md)  
> 自建 VPS 唯一规范：[SELF_HOSTED.md](SELF_HOSTED.md)  
> Agent 操作手册：[AGENTS.md](AGENTS.md)

## AI 专用模式

启用[独立服务分流](USAGE.md#7-ai-策略)后，普通流量默认留在机场。以首台机器为 DMIT 为例，选择 `AI · OpenAI → AI → 🖥 DMIT · LAX-01 → Trojan` 即可固定协议。切换机器组内的协议会影响所有跟随者。若只想固定一项服务，可以在它的子组直接选真实节点，也可设置[本地 AI 偏好](SELF_HOSTED.md#11-可选的本地-ai-偏好)。

| 配置入口 | 启用方式 |
|---|---|
| Surge 或生成的 Mihomo 配置 | `tools/convert.py --ai-dedicated --private-proxies <本地文件>` |
| FlClash / Clash Verge Rev | 在传给脚本的本地配置中设置 `myrules-ai-dedicated: true` |
| OpenClash | 在本机 custom 目录放置开关文件和私有节点，见 [OpenClash 部署与预检](OVERWRITE.md#5-openclash) |

未开启时沿用下列分组方式。

## 核心结构

机场节点继续按国家动态分组：

```text
🇭🇰 香港
├─ 🇭🇰 香港-自动
├─ HK 01
└─ HK 02
```

Self-hosted V2 把 Provider 与机器合并为一个可见策略层：

```text
🏠 自建节点
├─ 🏠 自建节点-自动
├─ 🖥 DMIT · LAX-01
├─ 🖥 DMIT · LAX-02
└─ 🖥 Lisa · LAX-01

🖥 DMIT · LAX-01
├─ 🖥 DMIT · LAX-01-自动
├─ DMIT | LAX-01 | Snell
└─ DMIT | LAX-01 | HY2
```

客户端最终看到的顺序：

```text
Proxies               Selector
AI                    Selector
...其他应用组
🎯Direct              Selector
✈️Final               Selector

🏠 自建节点            Selector
🏠 自建节点-自动       URLTest

🖥 DMIT · LAX-01      Selector
🖥 DMIT · LAX-01-自动 URLTest
🖥 DMIT · LAX-02      Selector
🖥 DMIT · LAX-02-自动 URLTest
🖥 Lisa · LAX-01      Selector
🖥 Lisa · LAX-01-自动 URLTest

🇭🇰 香港               Selector
🇭🇰 香港-自动          URLTest
...
```

## 自建节点命名

必须使用：

```text
<Provider> | <Machine-ID> | <Protocol>
```

例如：

```text
DMIT | LAX-01 | Snell
DMIT | LAX-01 | HY2
Lisa | LAX-01 | Snell
Lisa | LAX-01 | HY2
```

符合合同的节点不会进入国家组或 `🌍 其他地区`。

详细规则见 [SELF_HOSTED.md](SELF_HOSTED.md)。

## 当前一等实现

- **FlClash / Clash Verge Rev / Mihomo**：`overwrite_script.js`
- **OpenClash**：`openclash_overwrite.sh`
- **Surge / Clash 完整配置生成**：`tools/convert.py`
- **规则集**：`clash/` 为共用源，`surge/` 只放 Surge 专用语法和 User-Agent，根目录清单供旧配置兼容
- **Agent skills**：`.claude/skills/`

覆写脚本：

```text
https://raw.githubusercontent.com/xmzzzw/my-rulesets/main/overwrite_script.js
https://raw.githubusercontent.com/xmzzzw/my-rulesets/main/openclash_overwrite.sh
```

## 核心能力

- 动态国家分组：某国家节点数 `>=2` 才建独立组；单节点国家归入 `🌍 其他地区`
- 国家与自建节点严格隔离
- 多 Provider、多机器、多协议 Self-hosted V2
- 顶层自建自动组直接测试真实协议节点，不嵌套自动组
- AI 可跟随 `Proxies`、使用自建总组或指定某台 VPS，专用模式还可按服务固定协议
- 国内 AI API（DeepSeek/智谱/Kimi/通义）继续强制直连
- Mihomo 默认 35 份规则集，AI 专用模式 41 份。Surge 另有 4 份 User-Agent 补充清单
- 公开仓库不保存任何真实凭据

## 仓库结构

```text
my-rulesets/
├── README.md
├── USAGE.md
├── OVERWRITE.md
├── SELF_HOSTED.md
├── AGENTS.md
├── overwrite_script.js
├── openclash_overwrite.sh
├── .claude/skills/
│   ├── my-rulesets-convert/SKILL.md
│   └── my-rulesets-overwrite/SKILL.md
├── tools/
│   ├── convert.py
│   └── README.md
├── tests/
├── *.list
├── clash/*.list
└── surge/*.list
```

## 安全

本仓库是公开仓库。不要提交 VPS 密码、PSK、私钥、订阅 token 或完整生产节点配置。测试必须使用合成地址和假凭据。

## Bybit 和微信分流

Surge 与 Mihomo 会优先识别本机应用和 Bybit 备用域名。网关只将已核对的中继地址与 UDP 51051、51052 的交集送往 Crypto。微信保留专用域名、网段和进程直连，不再匹配整个腾讯云 AS132203。日常维护见[自动同步](#自动同步)。

## 自动同步

首次部署新版配置后，Mihomo 和 Surge 直接读取本仓库 `main` 上的文本清单。日常调整域名只需在 GitHub 上编辑对应文件并合入 `main`。每行一条匹配条件，例如 `DOMAIN-SUFFIX,example.org`。策略由引用清单的客户端指定。请勿把策略名、订阅、节点、凭据、设备地址或控制器信息填入清单。

| 修改目标 | 生效文件 | 请求间隔 |
| --- | --- | --- |
| Crypto 域名及地址 | [Crypto](clash/nexitallyy_Extra_Crypto.list) | 12 小时 |
| 微信域名及专用网段 | [微信](clash/blackmatrix7_WeChat.list) | 12 小时 |
| 优先直连的应用 | [AppDirect](clash/AppDirect.list) | 12 小时 |
| Crypto 应用及精确 UDP 条件 | [Mihomo](clash/AppCrypto.list) 与 [Surge](surge/AppCrypto.list) 按各自语法维护 | 12 小时 |
| OpenAI 域名、Skydive 进程和实时连接 | [Mihomo](clash/AI_OpenAI.list) 与 [Surge](surge/AI_OpenAI.list) 由[同一工具](tools/README.md#更新-openai-实时连接)生成 | 12 小时 |
| 抖音直连、其他 AI 和其他业务 | [DouyinDirect](clash/DouyinDirect.list) 及 [其余列表](clash/) | 12 小时 |
| Surge 特有 User-Agent 和微信数字地址匹配 | [surge/](surge/) 的 4 份补充清单 | 12 小时 |

所有远程规则的自动刷新周期统一为 12 小时（43200 秒）。需要立即生效时，可在客户端手动刷新对应的规则资源。GitHub 缓存、操作系统调度和网络可能延迟更新。手机 VPN 关闭、休眠或离线时不保证定时执行，恢复服务后检查。测试时查看对应资源的更新时间、条数和新连接的实际命中。若发布错误，在 GitHub 回退对应提交，等待下一次拉取。列表未加载时先查客户端到 raw.githubusercontent.com 的连通性。

策略组、列表顺序、刷新周期、DNS 及本地网络例外仍由设备配置管理。修改这些结构需更新配置。客户端只加载文本条件，绝不从远端执行覆写脚本。旧快照需要迁移一次。扩展客户端的导出方式见 [CLIENTS.md](CLIENTS.md)。

## 规则审计

可按需运行[只读审计](tools/README.md#审计上游差异)。上游变化须先检查应用归属、共享网络和前置例外，再通过测试后合并。现有主动取舍包括微信去除共享 ASN、抖音与 TikTok 分开、Telegram 按[服务方公布的网段](https://core.telegram.org/resources/cidr.txt)维护。YouTube 优先于 Google，AI 专用组保持更高优先级。客户端的规则检查和节点健康测试独立配置。

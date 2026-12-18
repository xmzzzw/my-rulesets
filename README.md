# my-rulesets

## 机器直选与订阅更新

保留原有策略组、所有应用及成员顺序。Proxies、普通应用、普通模式的 AI 和 ✈️Final 在已有选项末尾追加每台 VPS。AI 专用模式保留原有七组和独立协议入口。机器组中的切换会影响所有跟随者，要单独固定某个 AI 服务时，直接在对应子组选择真实协议节点。使用本地 `--ai-preferences`、JS `myrules-ai-preferences` 或 OpenClash `myrules-ai-preferences.json` 设置特定组的初始选择。未指定的组保留原默认项。

- [Surge Mac 安全刷新](SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。

一套「**节点来源与规则/策略解耦**」的多平台代理分流方案。机场订阅负责动态节点，自建 VPS 负责稳定固定出口，本仓库负责统一策略、规则与客户端覆写。

> 完整使用说明：[USAGE.md](USAGE.md)  
> 覆写说明：[OVERWRITE.md](OVERWRITE.md)  
> 自建 VPS 唯一规范：[SELF_HOSTED.md](SELF_HOSTED.md)  
> Agent 操作手册：[AGENTS.md](AGENTS.md)

## AI 专用模式

需要固定 AI 出口时，启用[独立服务分流](USAGE.md#7-ai-策略)。默认路径为 `AI · OpenAI → AI → 🖥 DMIT · LAX-01 → Trojan`，示例中的机器取输入里排在最前的自建机器。可为单项服务指定另一种协议或机场地区。普通流量默认留在机场。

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
- **规则集**：根目录 Surge 格式 + `clash/` Mihomo 格式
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
- AI 策略优先提供 `🏠 自建节点`
- 国内 AI API（DeepSeek/智谱/Kimi/通义）继续强制直连
- 默认 32 个规则集，AI 专用模式下 38 个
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
└── clash/*.list
```

## 安全

本仓库是公开仓库。不要提交 VPS 密码、PSK、私钥、订阅 token 或完整生产节点配置。测试必须使用合成地址和假凭据。

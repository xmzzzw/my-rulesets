# Self-hosted V2 / 自建 VPS 节点规范

本文件是 `xmzzzw/my-rulesets` 的 **Self-hosted V2 唯一规范**。目标不是把内部数据模型完整暴露给客户端，而是把前端可见层级压平到最多两层策略组，保证 Surge / Mihomo 系客户端的可用性和可读性。

## 地区显示顺序

以 Surge 菜单为基准，地区在主列表、`Proxies`、应用和 AI 子组中的相对顺序一致。每个地区的手动组紧邻对应的自动组，手动组内先列自动项，再按订阅顺序列出节点。

1. 香港 → 日本 → 新加坡 → 美国 → 台湾 → 德国 → 英国 → 荷兰 → 法国 → 加拿大 → 韩国。
2. 有额外地区时，按澳大利亚 → 印度 → 俄罗斯 → 土耳其的顺序追加。其余独立地区按旗帜字符顺序排列。
3. `🌍 其他地区` 位于地区列表末尾。先保留未识别的节点，再按订阅中首次出现的顺序追加单节点地区。

地区识别优先级、独立成组条件和自建节点归属保持不变。只展示实际生成的组。显式 AI 偏好仍可将某项提前到 `Proxies` 之后。

## 1. 前端必须看到的结构

以下为默认模式，多机器时的分组顺序为：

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

这里**不生成 Provider 独立策略层**。`Provider + Machine-ID` 被压平为一个机器策略组，例如 `🖥 DMIT · LAX-01`。

新增机器按输入中首次出现的顺序排列，每台机器及其自动组相邻，全部位于地区组之前。Windows 部署时还要在代理页[核对 Clash Verge 的实际显示顺序](OVERWRITE.md#新增自建节点后检查策略组顺序)。

## 2. 节点命名合同

真实自建代理节点必须命名为：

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

- `Provider`：ASCII 字母/数字/`.`/`_`/`-`，例如 `DMIT`、`Lisa`、`BWH`。
- `Machine-ID`：ASCII 字母/数字/`.`/`_`/`-`，例如 `LAX-01`、`SJC-02`。
- `Protocol`：支持标签之一：`SS / SSR / Trojan / AnyTLS / VMess / VLESS / Hysteria2 / Hysteria / HY2 / TUIC / WireGuard / Snell / HTTP / SOCKS5`，大小写不敏感。
- 节点名必须正好由 3 个 `|` 分段组成。
- 机场节点不满足这个合同，因此继续进入国家识别。

这个合同的目的，是避免把普通机场的 `US | 美国 01`、`HK | 香港 01` 误识别成自建节点。

## 3. 分组规则

### 3.1 顶层自建组

```text
🏠 自建节点
├─ 🏠 自建节点-自动
├─ 🖥 DMIT · LAX-01
├─ 🖥 DMIT · LAX-02
└─ 🖥 Lisa · LAX-01
```

`🏠 自建节点` 是 `select`。

### 3.2 顶层自动组

```text
🏠 自建节点-自动
├─ DMIT | LAX-01 | Snell
├─ DMIT | LAX-01 | HY2
├─ DMIT | LAX-02 | Snell
├─ DMIT | LAX-02 | HY2
├─ Lisa | LAX-01 | Snell
└─ Lisa | LAX-01 | HY2
```

`🏠 自建节点-自动` 是 `url-test`，**直接引用所有真实协议节点**。

不要写成：

```text
🏠 自建节点-自动
├─ 🖥 DMIT · LAX-01-自动
└─ 🖥 Lisa · LAX-01-自动
```

也就是说：**自动组不嵌套自动组**。这样对 Surge / Mihomo / 其他客户端更稳定。

### 3.3 单台机器组

```text
🖥 DMIT · LAX-01
├─ 🖥 DMIT · LAX-01-自动
├─ DMIT | LAX-01 | Snell
└─ DMIT | LAX-01 | HY2
```

机器组是 `select`。全自动（`-自动`）始终位于固定协议前。普通模式保持固定协议的输入顺序。AI 专用模式还会显示有对应节点的 TCP 自动和 QUIC 自动，见第 9 节。

机器自动组：

```text
🖥 DMIT · LAX-01-自动
├─ DMIT | LAX-01 | Snell
└─ DMIT | LAX-01 | HY2
```

是 `url-test`，也直接引用真实协议节点。

## 4. 默认应用策略

策略组的名称和组间顺序不变。所有原本含有 `Proxies` 的选择器都将它移到首位，不给其他组新增该选项。`Proxies` 自身、国家组、自建总组和机器组不引用 `Proxies`。除第 11 节指定的偏好外，其余成员的相对顺序不变。每台机器沿用已有的选择器，按输入中的首次出现顺序排列。

普通模式有自建节点且未设置偏好时，各组显示如下。

```text
Proxies
├─ 🏠 自建节点
├─ 国家组...
└─ 🖥 各台机器...
```

普通模式的 `AI` 仍可直接选择自建总组或任一机器。

```text
AI
├─ Proxies
├─ 🏠 自建节点
├─ 🎯Direct
├─ 国家组...
└─ 🖥 各台机器...
```

其他应用策略：

```text
Google / Telegram / Crypto / ...
├─ Proxies
├─ 🎯Direct
├─ 🏠 自建节点
├─ 国家组...
└─ 🖥 各台机器...
```

`✈️Final` 与普通应用相同。`🎯Direct` 按 `Proxies`、`DIRECT` 的顺序显示。未发现自建节点时省略全部自建入口。

### 显示顺序和实际选择

Mihomo 通过 `default-selected`、sing-box 通过 `default` 保留独立初始值。`🎯Direct` 默认直连，普通模式有自建节点时 `AI` 默认选择 `🏠 自建节点`。AI 专用模式见第 9 节。客户端已保存的手动选择可能优先于这些初始值。

Surge 在没有缓存时按首项选择。部署前记录各组原选择，加载后优先恢复 `🎯Direct → DIRECT`，避免原本直连的流量经过代理。再按记录恢复机场地区、AI 总组及子组、机器内的协议选择，并用新连接核验。其他客户端见[兼容性说明](CLIENTS.md)。

## 5. 国家分组隔离

一旦节点符合 Self-hosted V2 命名合同：

- 不进入 `🇺🇸 美国`、`🇭🇰 香港` 等国家统计；
- 不进入 `🌍 其他地区`；
- 由对应机器组和自建总组管理。AI 专用模式的子组也可以直接固定真实协议节点。

即使 `Machine-ID=LAX-01`，也不会因为地理位置在美国而重复进入 `🇺🇸 美国`。

## 6. 无自建节点时

如果配置中没有任何符合合同的自建节点：

- 不生成 `🏠 自建节点`；
- 不生成机器组；
- `Proxies / AI / Final / 国家分组` 保持原来的机场-only 行为。

## 7. 当前实现覆盖

本规范必须同步到以下所有实现：

- `overwrite_script.js`：FlClash / Clash Verge Rev / Mihomo。
- `openclash_overwrite.sh`：OpenClash。
- `tools/convert.py`：Surge / Clash 配置生成。
- `.claude/skills/my-rulesets-convert/SKILL.md`。
- `.claude/skills/my-rulesets-overwrite/SKILL.md`。
- `AGENTS.md`。
- `README.md / USAGE.md / OVERWRITE.md / tools/README.md`。
- `tests/` 回归测试。

任何一端修改 Self-hosted 规则，都必须同时修改另外两端和 skills，并通过三端一致性测试。

## 8. 安全

仓库是公开的。禁止提交：

- VPS IP（如果用户希望保密）；
- 端口/用户名/密码；
- Snell PSK；
- Hysteria2 密码；
- ShadowTLS 密钥；
- WireGuard 私钥；
- 机场订阅 token；
- 任何完整真实生产节点配置。

公开仓库只保存**命名合同、分组逻辑和无秘密的合成测试 fixture**。

## 9. AI 专用模式

此模式由使用者显式开启。菜单中 `AI` 和七个子组均先列 `Proxies`。未设置偏好时，`AI` 随后列出各台机器，子组随后列出 `AI`。下表中的初始选择适用于支持独立默认值且尚无缓存的客户端。机器名称及国家分组的隔离规则不变。

| 选择器 | 初始选择 | 可手动切换 |
|---|---|---|
| `Proxies` | 首个机场国家组，只有零散节点时使用其他地区 | 其他国家组、自建总组、各台机器 |
| `AI` | 首台自建机器，无自建时跟随 Proxies | 所有机器、自建总组、Proxies、直连、国家组 |
| `AI · <服务>` | AI | AI 组内的选项、任一真实协议节点 |
| `🖥 Provider · Machine` | 本机全自动 | TCP 自动、QUIC 自动和真实节点 |
| 普通应用及 `✈️Final` | Proxies | 原有选项后追加各台机器 |

服务按 OpenAI、Claude、Gemini、Grok、Perplexity、Coding、Other 排列。独立规则 `AI_<服务>.list` 替换旧聚合规则，位于通用 Google、Microsoft、Twitter 规则之前。未开启时仍用原来的 `nexitallyy_Extra_AI.list`。

机器内依次列出全自动、TCP 自动、QUIC 自动，再列固定协议。固定协议沿用原排序，首个 Trojan 放在固定协议最前，其余保持输入顺序。没有 Trojan 时全部按输入顺序排列。已经固定协议的机器应保留原选择。

以下示例展示同一台机器的菜单。服务端版本和加密算法仍须在真实节点的配置字段里声明。

```text
🖥 DMIT · LAX-01-自动
🖥 DMIT · LAX-01-TCP 自动
🖥 DMIT · LAX-01-QUIC 自动
DMIT | LAX-01 | Trojan
DMIT | LAX-01 | AnyTLS
DMIT | LAX-01 | HY2
DMIT | LAX-01 | VLESS
DMIT | LAX-01 | SS 2022
DMIT | LAX-01 | Snell v5
DMIT | LAX-01 | TUIC v5
```

- 协议段按首个单词识别，另支持 `SS2022`、`Snell5`、`Snell-v5`、`TUIC-v5`、`VLESS-REALITY`。
- 机器内 `-TCP 自动` 只测试 Trojan、AnyTLS、SS、Snell、VLESS。这里按代理连接方式分类，SS 等协议仍可转发 UDP。
- 机器内 `-QUIC 自动` 只测试 HY2、TUIC。没有对应节点时省略空组。各自动组均直接测速真实节点。
- 节点按输入顺序确定首台机器。把预期默认机器放在私有文件首位，保持名字唯一。转换器与 OpenClash 均先合并私有文件中的节点。
- 仅有自建、缺少机场时，`Proxies` 首项为 `REJECT`，避免把非 AI 流量自动送到 VPS。客户端缓存的选择须单独核验。
- OpenClash 开关已启用但本地节点文件缺失、为空或无效时，覆写脚本在记录变更前返回失败。部署前先预检并保留旧配置。

## 10. AI 固定出口建议

`🏠 自建节点-自动` 可以跨机器切换，因此公网出口 IP 可能变化。

对于 ChatGPT / Claude / Codex 等希望稳定出口身份的业务，推荐手动选择：

```text
AI
→ 🏠 自建节点
→ 🖥 DMIT · LAX-01
→ 🖥 DMIT · LAX-01-自动
```

机器自动组只在该机器的协议间切换。各协议使用的公网地址取决于服务端出站设置，仍需按协议核验。

Skydive 沿用 `AI · OpenAI` 的当前选择。固定出口时应确认其代理支持 UDP 中继，并核对新连接实际使用的节点。清单不指定具体机器或协议。

## 11. 可选的本地 AI 偏好

以下示例让 AI 总组首选一台机器，Claude 直接固定一个协议，Gemini 使用机场日本组。

```json
{
  "AI": "🖥 DMIT · LAX-01",
  "AI · Claude": "DMIT | LAX-01 | AnyTLS",
  "AI · Gemini": "🇯🇵 日本"
}
```

键必须是已生成的 AI 组名，值必须是该组原有的完整成员名。`Proxies` 保持首位，偏好成员紧随其后，其余选项的相对顺序不变。若偏好就是 `Proxies`，只显示一次。普通模式只有 `AI` 总组。AI 专用模式还可分别设置七个子组。支持独立默认值时，偏好用作初始选择，未配置的子组默认跟随 `AI`。Surge 无缓存时需手动选中偏好。

选择机器组的应用共享该组的协议选择。选择真实协议节点的 AI 子组独立于机器组，改选 `AI` 即恢复跟随。

生成器使用 `--ai-preferences <本地 JSON>`。若偏好指向已删除的成员，生成器停止并保留上次文件。JS 和 OpenClash 在刷新时跳过不可用的偏好，保留该组的标准选项，通过可用的日志接口给出不含节点信息的提示。部署路径见 [OVERWRITE.md](OVERWRITE.md)。

## Bybit 和微信的匹配顺序

保留原有策略组及手选值。NTP 与订阅下载规则之后，按顺序引用 AppDirect、AppCrypto，随后按原编号加载业务清单。Bybit 备用域名在 Crypto 清单，中继 UDP 条件在两个平台的 AppCrypto 清单。见[自动同步](README.md#自动同步)。Crypto 仍由用户选择出口。微信进程和原有微信专用规则指向 🎯Direct。共享云的 ASN 不能单独作为应用标识。

## 规则和节点的刷新边界

所有远程规则清单统一每 12 小时（43200 秒）刷新一次。可随时手动更新。规则间隔不作用于节点探测、故障切换和机场订阅。AI 专用清单排在 YouTube 和 Google 前，后两者按此顺序执行，编号分别保留 6、5。网关本地的来源和端口例外在所有共享清单之前。

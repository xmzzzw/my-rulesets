# Self-hosted V2 / 自建 VPS 节点规范

本文件是 `xmzzzw/my-rulesets` 的 **Self-hosted V2 唯一规范**。目标不是把内部数据模型完整暴露给客户端，而是把前端可见层级压平到最多两层策略组，保证 Surge / Mihomo 系客户端的可用性和可读性。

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

机器组是 `select`。

机器自动组：

```text
🖥 DMIT · LAX-01-自动
├─ DMIT | LAX-01 | Snell
└─ DMIT | LAX-01 | HY2
```

是 `url-test`，也直接引用真实协议节点。

## 4. 默认应用策略

客户端列表维持原来的排列。每台机器沿用已有的选择器，不创建第二个同名组。给已有选项末尾追加机器名，按机器在输入中的首次出现顺序排列。只有显式配置的 AI 偏好可以改变相应组的首选项。

存在自建节点时：

```text
Proxies
├─ 🏠 自建节点
├─ 国家组...
└─ 🖥 各台机器...
```

`AI` 优先把自建节点放第一项：

```text
AI
├─ 🏠 自建节点
├─ Proxies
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

`✈️Final` 与普通应用相同。`🎯Direct` 仍只有 `DIRECT` 和 `Proxies`。未发现自建节点时省略全部自建入口。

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

此模式由使用者显式开启，覆盖第 3.3 节的机器组选项顺序及第 4 节的默认出口。机器名称及国家分组的隔离规则不变。

| 选择器 | 初始选择 | 可手动切换 |
|---|---|---|
| `Proxies` | 首个机场国家组，只有零散节点时使用其他地区 | 其他国家组、自建总组、各台机器 |
| `AI` | 首台自建机器，无自建时跟随 Proxies | 所有机器、自建总组、Proxies、直连、国家组 |
| `AI · <服务>` | AI | AI 组内的选项、任一真实协议节点 |
| `🖥 Provider · Machine` | 本机首个 Trojan，无 Trojan 时选本机首个节点 | 本机自动、TCP 自动、QUIC 自动和真实节点 |
| 普通应用及 `✈️Final` | Proxies | 原有选项后追加各台机器 |

服务按 OpenAI、Claude、Gemini、Grok、Perplexity、Coding、Other 排列。独立规则 `AI_<服务>.list` 替换旧聚合规则，位于通用 Google、Microsoft、Twitter 规则之前。未开启时仍用原来的 `nexitallyy_Extra_AI.list`。

以下是命名示例。服务端版本和加密算法仍须在真实节点的配置字段里声明。

```text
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
- 仅有自建、缺少机场时，`Proxies` 首项为 `REJECT`，避免把非 AI 流量自动送到 VPS。选择器顺序只决定首次加载的默认值，客户端缓存的选择须单独核验。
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

## 11. 可选的本地 AI 偏好

以下示例让 AI 总组首选一台机器，Claude 直接固定一个协议，Gemini 使用机场日本组。

```json
{
  "AI": "🖥 DMIT · LAX-01",
  "AI · Claude": "DMIT | LAX-01 | AnyTLS",
  "AI · Gemini": "🇯🇵 日本"
}
```

键必须是已生成的 AI 组名，值必须是该组原有的完整成员名。只将选中的成员移到该组第一项，其他选项的相对顺序不变。普通模式只有 `AI` 总组。AI 专用模式还可分别设置七个子组。未配置的子组默认跟随 AI，客户端保存的手动选择可能优先于初始值。

选择机器组的应用共享该组的协议选择。选择真实协议节点的 AI 子组独立于机器组，改选 `AI` 即恢复跟随。

生成器使用 `--ai-preferences <本地 JSON>`。若偏好指向已删除的成员，生成器停止并保留上次文件。JS 和 OpenClash 在刷新时跳过不可用的偏好，保留该组的标准选项，通过可用的日志接口给出不含节点信息的提示。部署路径见 [OVERWRITE.md](OVERWRITE.md)。

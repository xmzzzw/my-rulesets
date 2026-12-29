---
name: my-rulesets-overwrite
description: 维护 my-rulesets 的 FlClash/Clash Verge/Mihomo/OpenClash 覆写逻辑，包括 Self-hosted V2（🏠 自建节点、🖥 Provider · Machine）、动态国家分组、AI 分流、OpenClash 单行 Ruby 片段与 rule-provider EOF 排障。用户要求修改覆写、加入 VPS、多机器分组或排查 OpenClash 时使用。
---

# my-rulesets overwrite skill

## 机器直选与订阅更新

应用和自建分组保留原顺序。各处引用的地区与对应的手动组、自动组使用同一套 [Surge 地区顺序](../../../SELF_HOSTED.md#地区显示顺序)。机场节点数量变化时，仍存在的地区保持相对位置。

所有原本含有 `Proxies` 的选择器都将它移到首位，包括普通模式的 `AI`、专用模式的 `AI` 和七个子组，以及 `🎯Direct`。其他组不新增 `Proxies`。指定的 AI 偏好紧随 `Proxies`，其余选项保持相对顺序。每台 VPS 先列全自动、TCP 自动、QUIC 自动（仅显示已有项），再按原顺序列固定协议。AI 专用模式中，首个 Trojan 仍排在固定协议最前。

Mihomo 用 `default-selected`、sing-box 用 `default` 单独指定初始选择。`🎯Direct` 默认直连，AI 专用模式默认选择首台机器，七个子组跟随 `AI`。已保存的选择可能优先生效。Surge 没有缓存时按首项选择，部署时须恢复原选择，先确认 `🎯Direct → DIRECT`，再核对 AI 和各台 VPS 的实际出口。

- [Surge Mac 安全刷新](../../../SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](../../../CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](../../../OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。

## 唯一策略合同

先读：

```text
SELF_HOSTED.md
AGENTS.md
```

覆写实现：

```text
overwrite_script.js
openclash_overwrite.sh
```

这两个文件必须与 `tools/convert.py` 行为一致。

## AI 专用模式

按 `SELF_HOSTED.md` 第 9 节维护独立分流。启用后，`Proxies` 优先机场。OpenAI、Claude、Gemini、Grok、Perplexity、Coding、Other 可各自选择机器、机场地区或指定协议。机器的自动组只测试本机真实节点，私有节点与国家组分离。独立规则替换原聚合规则，其他 provider 编号保持不变。

生成器、JS 和 OpenClash 的本地 AI 偏好入口依次为 `--ai-preferences`、`myrules-ai-preferences` 和 `myrules-ai-preferences.json`。只有单个服务需要固定协议时，在该子组直接选择真实节点，以免影响同一机器的其他使用者。

三端入口分别为 `--ai-dedicated`（可指定 `--private-proxies`）、JS 的 `myrules-ai-dedicated: true` 和 OpenClash custom 目录的 `myrules-ai.enabled` 配合私有 `myrules-proxies.yaml`。使用 `tests/render_openclash.sh` 离线演练，并执行 `python3 -m unittest discover -s tests -v`。禁止将运行配置、代理凭据或订阅地址写入仓库或日志。

## Self-hosted V2

节点名：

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

不要再使用旧的：

```text
🛠 DMIT自建
🛠 DMIT自建-自动
```

作为硬编码数据模型。

新前端结构：

```text
🏠 自建节点            Selector
🏠 自建节点-自动       URLTest

🖥 DMIT · LAX-01      Selector
🖥 DMIT · LAX-01-自动 URLTest
🖥 DMIT · LAX-02      Selector
🖥 DMIT · LAX-02-自动 URLTest
🖥 Lisa · LAX-01      Selector
🖥 Lisa · LAX-01-自动 URLTest
```

Provider 不单独成为一层策略组。

## 自动组硬规则

顶层自动：

```text
🏠 自建节点-自动
→ 所有真实 self-hosted proxy
```

机器自动：

```text
🖥 Provider · Machine-自动
→ 该机器真实 proxy
```

禁止：

```text
url-test → url-test
```

这是跨客户端兼容的重要约束。

## overwrite_script.js

入口：

```javascript
function main(config, profileName) { ... }
```

流程：

1. 保留 `config.proxies`
2. 过滤伪节点
3. 用 Self-hosted 命名合同识别自建节点
4. self-hosted 从国家识别中剔除
5. 构建国家组
6. 构建应用组
7. Final 后插入 Self-hosted V2 组
8. 再插入国家组
9. 注入 35 个规则提供者，AI 专用模式下为 41 个
10. 重写 rules

FlClash 与 Clash Verge 都使用同一 JS 逻辑。先应用偏好，再把已有的 `Proxies` 提至首位。检查原初始选择已单独保留，尤其是 `🎯Direct` 的 `DIRECT`。

## OpenClash

脚本：

```text
openclash_overwrite.sh
```

### 关键坑 1：Ruby 参数必须单行

使用：

```sh
oneliner() {
  tr -d '\n' | sed 's/[[:space:]][[:space:]]*/ /g'
}
```

最终传入 `ruby_edit` / `ruby_merge_hash` 的内容不能含换行。

### 关键坑 2：proxy-groups 是 Array

用：

```sh
ruby_edit "$CONFIG_FILE" "['proxy-groups']" "$GROUPS"
```

不要用 `ruby_merge_hash` 合并 Array。

### 关键坑 3：provider EOF

OpenClash rule-provider 使用 GitHub Raw main，并把以下域名直连规则放在 MATCH 前：

```text
jsdelivr.net
creamdata.xyz
```

### 关键坑 4：emoji YAML

必须让 Ruby `YAML.safe_load` 提取节点名。不要用 awk/sed 直接解析 YAML proxy name。

## 策略组顺序

```text
Proxies
19 个基础应用组（AI 第一）
🎯Direct
✈️Final
🏠 自建节点
🏠 自建节点-自动
各机器 select/url-test
国家 select/url-test
🌍 其他地区（如非空）
```

## 修改时必须同步

```text
tools/convert.py
SELF_HOSTED.md
README.md
AGENTS.md
.claude/skills/my-rulesets-convert/SKILL.md
tests/
```

Mihomo 的 `ai_OpenAI` 保持原地址和 43200 秒周期。回归 Skydive、官方地址的 UDP 3478 和 TCP 443，同时验证其他地址、协议和端口仍走原策略。

## 验证

```bash
node --check overwrite_script.js
node tests/test_self_hosted_overwrite.js
sh -n openclash_overwrite.sh
sh tests/test_openclash_self_hosted_contract.sh
python3 -m unittest tests/test_self_hosted_policy.py -v
```

## 客户端刷新注意

- FlClash 外部获取可能是一次性快照，GitHub 更新后需要重新获取。
- Clash Verge Rev 逐份同步订阅绑定的本地脚本。新增机器后，[重新应用订阅并核对代理页](../../../OVERWRITE.md#新增自建节点后检查策略组顺序)。仅重载 Mihomo 可能使新组排到末尾，必要时完整退出并重启客户端。
- OpenClash 需要部署到软路由、触发完整覆写、重启后检查实际运行配置。
- 没有设备权限时，只能报告 GitHub 已完成，不能声称真实设备已更新。

## 安全

公开仓库禁止生产 VPS 凭据、订阅 token、OpenClash secret。只提交逻辑和合成 fixture。

## Bybit 与微信

JS 与 OpenClash 覆写须保留 Bybit 专用 UDP 组合条件、应用及域名规则。核对全部规则源的 43200 秒刷新间隔后，分别核验 Crypto 和微信直连，并抽查相邻端口不被误分流。

更新列表前用 tools/audit_rules.py 核查重叠和宽范围条件。保持所有规则每 12 小时自动刷新、允许手动更新、YouTube 优先和稳定的 provider 编号。网关本地限定来源的业务规则优先于公共清单。

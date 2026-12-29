# USAGE.md — my-rulesets 使用说明

## 机器直选与订阅更新

应用和自建分组保留原顺序。各处引用的地区与对应的手动组、自动组使用同一套 [Surge 地区顺序](SELF_HOSTED.md#地区显示顺序)。机场节点数量变化时，仍存在的地区保持相对位置。

所有原本含有 `Proxies` 的选择器都将它移到首位，包括普通模式的 `AI`、专用模式的 `AI` 和七个子组，以及 `🎯Direct`。其他组不新增 `Proxies`。指定的 AI 偏好紧随 `Proxies`，其余选项保持相对顺序。每台 VPS 先列全自动、TCP 自动、QUIC 自动（仅显示已有项），再按原顺序列固定协议。AI 专用模式中，首个 Trojan 仍排在固定协议最前。

Mihomo 用 `default-selected`、sing-box 用 `default` 单独指定初始选择。`🎯Direct` 默认直连，AI 专用模式默认选择首台机器，七个子组跟随 `AI`。已保存的选择可能优先生效。Surge 没有缓存时按首项选择，部署时须恢复原选择，先确认 `🎯Direct → DIRECT`，再核对 AI 和各台 VPS 的实际出口。

- [Surge Mac 安全刷新](SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。

## 1. 基本模式

机场节点与规则解耦：

```text
机场订阅 / 自建节点
        ↓
my-rulesets 策略
        ↓
应用规则
```

机场节点按国家分组；自建 VPS 使用 Self-hosted V2。

## 2. Self-hosted V2

节点名称：

```text
<Provider> | <Machine-ID> | <Protocol>
```

例如：

```text
DMIT | LAX-01 | Snell
DMIT | LAX-01 | HY2
DMIT | LAX-02 | Snell
DMIT | LAX-02 | HY2
Lisa | LAX-01 | Snell
Lisa | LAX-01 | HY2
```

客户端可见：

```text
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

`🏠 自建节点-自动` 直接测试所有真实 self-hosted 节点；机器自动组只测试该机器的协议节点。

完整合同见 [SELF_HOSTED.md](SELF_HOSTED.md)。

## 3. FlClash / Clash Verge Rev

使用：

```text
overwrite_script.js
```

脚本保留原始 `proxies`，重建策略组、rule-providers、rules。

Self-hosted 节点必须已经存在于传入配置的 `proxies` 中；脚本只做识别和分组，不保存你的 VPS 凭据。

在 Clash Verge Rev 中添加机器后，重新应用当前订阅，打开代理页核对新机器的位置。若新组出现在地区组之后，参见[新策略组排在末尾的处理方法](OVERWRITE.md#新增自建节点后检查策略组顺序)。

## 4. OpenClash

使用：

```text
openclash_overwrite.sh
```

路径通常为：

```text
/etc/openclash/custom/openclash_custom_overwrite.sh
```

脚本更新后要触发完整覆写，不要只依赖 Quick Start 缓存。

## 5. Surge / Clash 配置生成

```bash
python3 tools/convert.py --input <文件或URL> --format surge
python3 tools/convert.py --input <文件或URL> --format clash
```

如果输入文件中同时存在机场节点与符合命名合同的自建节点，生成器会自动创建 Self-hosted V2 策略结构。

## 6. 国家分组

- `>=2` 个节点：建立国家组 + `-自动`
- `<=1` 个节点：进入 `🌍 其他地区`
- self-hosted 节点不参与国家统计

## 7. AI 策略

### 按服务选择

在 Surge / Mihomo 生成器加 `--ai-dedicated`，在 [JS 或 OpenClash](OVERWRITE.md) 按说明开启本地选项。部署前记录各组的选中项，导入或刷新后先核验 `🎯Direct → DIRECT` 和 `Proxies` 选中的机场地区，再恢复 `AI`、七个子组和机器的实际选择。

本地偏好可用生成器的 `--ai-preferences`、JS 的 `myrules-ai-preferences` 或 OpenClash 的 `myrules-ai-preferences.json` 设置。偏好为 `Proxies` 时只显示一次。[示例和生效条件](SELF_HOSTED.md#11-可选的本地-ai-偏好)。

- 同时修改全部服务时切换 `AI`。仍选择 `AI` 的子组跟随变更。
- 单独切换 Claude 时，给 `AI · Claude` 选择机场地区或某个真实协议。恢复跟随只需重新选择 `AI`。
- OpenAI 覆盖 ChatGPT 和 Codex，Claude 覆盖 Claude Code，Gemini 覆盖 AI Studio 和 Code Assist。Coding 覆盖 GitHub Copilot、Cursor 和 OpenCode。微软消费版 Copilot 归 Other。共用域名按域名归类，同域内无法按页面功能拆分。
- 机器组可选单个协议，或使用其 TCP、QUIC 自动组。自动测速仅判断测试地址的连通性及延迟，AI 访问权限、长连接和文件上传需单独验收。
- 切换协议后用新连接验证出口。若需要固定 IPv4，请在服务端统一出站地址，并逐一验证各协议返回的公网地址。

### 兼容原有行为

未开启专用模式且存在 self-hosted 时：

```text
AI
├─ Proxies
├─ 🏠 自建节点
├─ 🎯Direct
├─ 国家组...
└─ 🖥 各台机器...
```

如果希望 AI 固定公网 IP，建议：

```text
AI
→ 🏠 自建节点
→ 🖥 DMIT · LAX-01
→ 🖥 DMIT · LAX-01-自动
```

不要选择跨机器的 `🏠 自建节点-自动` 作为固定身份出口。

### Skydive 实时连接

启用 AI 专用模式后，检查新建的 HTTPS、STUN 和备用 TCP 连接是否都选择 `AI · OpenAI`。旧版 Surge 配置须先把 OpenAI 清单切换到 `surge/AI_OpenAI.list` 并加 `no-resolve`。Mihomo 继续使用原订阅地址。普通 STUN 不应仅因端口号命中该规则。

## 8. 安全

公开仓库禁止真实密码、PSK、私钥、订阅 token。真实节点只保存在用户本地配置或受控私有环境。

## 核对 Bybit 和微信的出口

检查 Crypto 当前选择的节点是否支持 UDP，以及 🎯Direct 是否选中 DIRECT。用新连接确认 Bybit 域名和指定中继的 UDP 都进入 Crypto，微信仍直连。按[自动同步](README.md#自动同步)迁移一次后，每次改动合入 main 即可。旧配置须先升级一次才能远程更新组合条件。

## 复测重点

在客户端用新连接确认微信支付香港直连、行情 API 走 Crypto、视频流走 YouTube。专用进程和网关例外可能有更高优先级。包括微信与 Crypto 在内的所有规则每 12 小时刷新一次。可在客户端提前手动刷新外部规则资源。节点健康检查独立运行。

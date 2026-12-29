# tools/convert.py

## 机器直选与订阅更新

应用和自建分组保留原顺序。各处引用的地区与对应的手动组、自动组使用同一套 [Surge 地区顺序](../SELF_HOSTED.md#地区显示顺序)。机场节点数量变化时，仍存在的地区保持相对位置。

所有原本含有 `Proxies` 的选择器都将它移到首位，包括普通模式的 `AI`、专用模式的 `AI` 和七个子组，以及 `🎯Direct`。其他组不新增 `Proxies`。指定的 AI 偏好紧随 `Proxies`，其余选项保持相对顺序。每台 VPS 先列全自动、TCP 自动、QUIC 自动（仅显示已有项），再按原顺序列固定协议。AI 专用模式中，首个 Trojan 仍排在固定协议最前。

Mihomo 用 `default-selected`、sing-box 用 `default` 单独指定初始选择。`🎯Direct` 默认直连，AI 专用模式默认选择首台机器，七个子组跟随 `AI`。已保存的选择可能优先生效。Surge 没有缓存时按首项选择，部署时须恢复原选择，先确认 `🎯Direct → DIRECT`，再核对 AI 和各台 VPS 的实际出口。

- [Surge Mac 安全刷新](../SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](../CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](../OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。

`convert.py` 把节点配置转换成 my-rulesets 的 Surge / Clash 策略。

将生成的 Clash 配置导入 Clash Verge Rev 后，在代理页[检查新机器组的位置和原手选](../OVERWRITE.md#新增自建节点后检查策略组顺序)。

## 用法

```bash
python3 tools/convert.py --input <文件或URL> --format surge
python3 tools/convert.py --input <文件或URL> --format clash
```

常用参数：

```text
--format surge|clash|auto
--ai-dedicated
--ai-preferences <本地 JSON 文件>
--private-proxies <本地 Surge 文件>
--output <path>
--subscription-refresh
--no-merge-single
--protocol <label>
```

## 生成 AI 专用配置

```sh
python3 tools/convert.py --input "$AIRPORT" --private-proxies "$PRIVATE" --ai-dedicated --format surge --output "$PROFILE"
python3 tools/convert.py --input "$AIRPORT" --private-proxies "$PRIVATE" --ai-dedicated --format clash --output "$YAML_PROFILE"
```

用 [AI 偏好文件](../SELF_HOSTED.md#11-可选的本地-ai-偏好) 可为每个服务指定机器、机场地区或真实协议。导出 Surge 时偏好体现在菜单顺序中，首次加载或丢失缓存后需手动选中目标。

输入均为 Surge `[Proxy]` 节点行，Clash 导出需要 PyYAML。私有文件仅从本地读取，节点先于机场节点合并。请在仓库外生成并保管 0600 的输出。优先使用本地输入文件，避免在命令行参数或历史记录中保存含凭据的 URL。

可将 `--subscription-refresh` 用于远程 Surge 输入，生成一次远程 `[Proxy]` 引用并保留本地私有节点。已有地区内节点增减和改名由筛选器接收。地区结构变化后重新生成。订阅链接会写进输出文件。

七协议映射支持 TLS 证书 SHA-256 指纹、AnyTLS 复用、VLESS REALITY 密钥和流控、TUIC v5 的 UUID 及密码、Snell 版本和 SS 2022 密钥。识别标签并不保证任意高级选项均可跨客户端转换。无法表示的私有参数会中止转换，保留旧输出。WireGuard 独立段等请使用各客户端原生配置。

## Self-hosted V2

节点命名：

```text
<Provider> | <Machine-ID> | <Protocol>
```

示例：

```text
DMIT | LAX-01 | Snell
DMIT | LAX-01 | HY2
Lisa | LAX-01 | Snell
Lisa | LAX-01 | HY2
```

输出策略：

```text
🏠 自建节点
🏠 自建节点-自动
🖥 DMIT · LAX-01
🖥 DMIT · LAX-01-自动
🖥 Lisa · LAX-01
🖥 Lisa · LAX-01-自动
```

顶层和机器级 `url-test` 都直接引用真实协议节点。

## 国家逻辑

Self-hosted 节点先剔除，然后普通机场节点按国家识别：

- 国家节点 `>=2`：独立国家组
- 国家节点 `<=1`：`🌍 其他地区`

## 安全

工具不应该把真实凭据写进 GitHub。生成的真实客户端配置应留在本地并由 `.gitignore` 排除。

## Bybit 与微信规则生成

convert.py 的 live_sources 按[自动同步](../README.md#自动同步)生成引用。Mihomo 的 no-resolve 放在内层 IP-CIDR，Surge 放在 RULE-SET 上。其他客户端通过公共列表获取域名更新，导出时不套用 Surge 的组合语法。

生成的远程分流清单统一每 12 小时（43200 秒）自动刷新，支持在客户端提前手动更新。

## 更新 OpenAI 实时连接

先在根目录维护域名源 `AI_OpenAI.list`，再按需运行 `python3 tools/openai_voice.py`，从 [OpenAI 官方清单](https://openai.com/chatgpt-voice.json) 生成 Surge 和 Mihomo 两个版本。可用 `--source 文件路径` 读取本地快照，或加 `--check` 只比较内容。核对变更、运行 `python3 -m unittest tests.test_openai_voice` 后一并提交。客户端每 12 小时从 GitHub 获取发布版本。此工具不安装定时任务。

两个版本都匹配 Skydive 进程。无法识别进程时，只有清单内的单个公网 IPv4 地址配合 UDP 3478 或 TCP 443 才触发地址规则。可移植导出继续使用根目录的域名源。

## 审计上游差异

从仓库根目录运行 `python3 tools/audit_rules.py` 输出当前专用模式的重复条件、早于其他策略的匹配以及待核查的宽范围条件。加 `--online` 可核对 26 份公开上游和 Telegram 官方地址表。工具只读公开列表，不打开设备配置。比较时忽略注释、User-Agent 和行序，保留 no-resolve。上游独有项和本地独有项需要人工判断，网络失败时返回非零状态。

如需对比，可将手动检查结果保存在仓库外，用 `--previous 上次的报告.json` 标出新差异。失败时保留上次成功的报告。切勿直接导入报告中的远程内容。微信数字通配符仅在 Surge 的专用补充清单中匹配完整主机，避免把关键词当作 IP 网段。

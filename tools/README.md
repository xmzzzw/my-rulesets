# tools/convert.py

## 机器直选与订阅更新

保留原有策略组、所有应用及成员顺序。Proxies、普通应用、普通模式的 AI 和 ✈️Final 在已有选项末尾追加每台 VPS。AI 专用模式保留原有七组和独立协议入口。机器组中的切换会影响所有跟随者，要单独固定某个 AI 服务时，直接在对应子组选择真实协议节点。使用本地 `--ai-preferences`、JS `myrules-ai-preferences` 或 OpenClash `myrules-ai-preferences.json` 设置特定组的初始选择。未指定的组保留原默认项。

- [Surge Mac 安全刷新](../SURGE_REFRESH.md)提供原生动态引用和本机校验后重新生成两种方式。使用本地地址文件可避免把订阅 URL 写进命令历史。
- [扩展客户端](../CLIENTS.md)覆盖 Stash、Stash 覆写、Loon、Shadowrocket、Quantumult X 和 sing-box，列明各自的刷新边界。
- [覆写部署](../OVERWRITE.md)说明如何保留机场源、注入本机私有节点并验证订阅更新。

`convert.py` 把节点配置转换成 my-rulesets 的 Surge / Clash 策略。

## 用法

```bash
python3 tools/convert.py --input <文件或URL> --format surge
python3 tools/convert.py --input <文件或URL> --format clash
```

常用参数：

```text
--format surge|clash|auto
--ai-dedicated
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

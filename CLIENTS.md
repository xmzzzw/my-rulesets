# 其他客户端的策略生成和订阅更新

[主入口](USAGE.md)继续负责 Surge、Mihomo、FlClash、Clash Verge Rev 和 OpenClash。其他客户端用 `tools/clients.py` 读取**目标客户端原生的本地节点文件**。已有的协议、传输、证书及认证字段由原客户端处理。本工具不交换不同客户端的私有协议字段，也不访问订阅 URL。

各格式与 Stash 覆写沿用 [Surge 地区顺序](SELF_HOSTED.md#地区显示顺序)。切换订阅或更新节点后，同一地区在各菜单中的相对位置保持一致。动态引入的节点由客户端显示，Stash 的具体排序见下文。

## 使用

输入、私有节点、AI 偏好和输出均放在仓库外。用客户端或现有订阅工具将机场订阅更新到本地原生源文件。私有文件使用同一种格式，只有符合 [Self-hosted V2](SELF_HOSTED.md) 命名规范的节点。需要 Python 3.9+，Stash 还需要 PyYAML。

```sh
# 各变量均为本机路径。AIRPORT 为已解析节点，PRIVATE 为可选的私有节点。
python3 tools/clients.py --client stash-override \
    --input "$AIRPORT" --private-proxies "$PRIVATE" \
    --ai-dedicated --ai-preferences "$PREFS" --output "$OVERLAY"

# 其他客户端同样使用独立的源文件和输出文件。
python3 tools/clients.py --client sing-box --input "$BOX_AIRPORT" \
    --private-proxies "$BOX_PRIVATE" --ai-dedicated --output "$BOX_NEW"
sing-box check -c "$BOX_NEW"
```

使用时可省略 `--private-proxies`、`--ai-dedicated` 和 `--ai-preferences`。偏好文件为 JSON 对象，键为现有 AI 组名，值为该组可选成员的完整名称。例如：

```json
{
  "AI": "🖥 DMIT · LAX-01",
  "AI · Claude": "DMIT | LAX-01 | AnyTLS",
  "AI · Gemini": "🇯🇵 日本"
}
```

配置中没有指定的成员时生成失败，原输出保持不变。组间顺序不变。仅原本含有 `Proxies` 的选择器将其移到首位，包括两种模式的 `AI`、七个子组和 `🎯Direct`。AI 偏好紧随 `Proxies`，两者相同时仅显示一次。每台 VPS 先列已有的全自动、TCP 自动、QUIC 自动，再按原顺序列固定协议。专用模式中首个 Trojan 仍排在其他固定协议前。

sing-box 通过 selector 的 `default` 指定初始选择。`🎯Direct` 默认指向直连出站，AI 专用模式默认使用首台机器，子组跟随 `AI`，指定偏好时以偏好为准。Stash、Loon、Shadowrocket 和 Quantumult X 的导出只安排菜单顺序，不写入 Mihomo 的 `default-selected`。这些客户端的实际选择取决于各自的版本和缓存。导入或刷新后，先恢复 `🎯Direct` 的直连选择，再核对 AI 和机器的选中项，用新连接验证。

## 支持边界

| `--client` | 原生输入 | 输出和刷新 |
|---|---|---|
| `stash` | 含顶层 `proxies` 数组的 Stash YAML | 完整 YAML，远程 classical/text 规则集每 24 小时刷新 |
| `stash-override` | 同上 | Stash 5.1+ 本地 `.stoverride`，只前插私有节点，整体替换策略组、规则集、规则并使用规则模式。保留原订阅和 DNS |
| `loon` | 含 `[Proxy]` 的 Loon 配置 | `[Proxy Group]` 和 `[Rule]`，目标端口规则需要 Loon 3.1.7+ |
| `shadowrocket` | 含本地 `[Proxy]` 的 Shadowrocket 配置 | `[Proxy Group]` 和 `[Rule]`，使用 `DST-PORT` 和 `IP-CIDR` |
| `quantumult-x` | 含 `[server_local]` 和唯一 `tag=` 的 Quantumult X 配置 | `[policy]` 和 `[filter_local]`，使用 `static`、`url-latency-benchmark`。沿用现有测速 URL，缺少时补充 |
| `sing-box` | sing-box 1.14 的 JSON 配置，顶层 `outbounds` 含已命名的原生代理 | 生成 selector、urltest、路由和 final。保留原生代理、入站、DNS、嗅探和 DNS 劫持动作。优先复用 `geoip-cn`，缺失时添加 SagerNet 官方远程 SRS |

- 所有格式共用 `convert.build_policy_groups`，原有选择项后追加各台机器，AI 独立服务仍可选真实协议节点。自动组直接测试真实节点。无可用机场、仅有私有节点的 AI 专用配置，在 sing-box 中拒绝生成，避免把普通流量默认为自建出口。
- 使用标准原生节点格式。协议白名单见 `tools/clients.py` 中的 `PROTOCOLS`。不认识的协议、同名节点和未解析的远程配置会导致生成失败。不要用包含旧策略依赖的复杂配置当节点源。输出会替换原路由和选择器。生成器不会改写其他字段内指向旧策略的引用，应使用原生配置校验。
- INI 格式按仓库顺序内嵌规则，不映射 `PROCESS-NAME`。Quantumult X 额外略过 `DEST-PORT`，不传递 `no-resolve`。sing-box 使用仓库 `clash/` 的规则，略过 `IP-ASN`。生成时会打印略过的类型与数量。各客户端自身的规则优先级、域名解析与协议支持仍可能不同。
- 只对 sing-box 使用真实内核做过合成配置校验。其余扩展客户端的测试覆盖生成结果、排序、引用和刷新逻辑，未在 iOS、tvOS 或 macOS 客户端进行实机联通验收。

## 保留机场刷新能力

1. 不要覆盖机场源文件，也不要把包含私有节点的输出上传到第三方订阅服务。输出原子替换，权限为 0600。任何生成错误都会保留原输出，日志不包含原始私有行。
2. Stash 5.1+ 将 `.stoverride` 作为本地覆写附加到原始订阅并在其他修改策略的覆写之后启用。机场节点由 `include-all-proxies` 及地区筛选器动态纳入，地区内节点名变化后无需保留旧节点名称。Stash 自动按名称排序引入的节点。国家组数量取决于生成时的输入。新增或移除整个地区、单节点地区变成多节点、私有节点改名或节点出现多重地区标识时，应重新生成并核对分组。覆写含私有节点时只留在受控设备上。
3. 其他输出是快照。原机场订阅继续在独立的源配置中刷新。每次成功获取新节点后，再用相同参数从新源生成候选文件。内嵌规则也随重新生成更新。配置中的旧节点改名或删除后，单纯刷新客户端无法自动重新生成快照。此工具不安装定时任务。
4. 在目标客户端中先校验候选配置，再切换，保留上次可用配置。验证普通应用仍走原有国家，AI 默认与单服务选择各自生效，订阅刷新后删除的机场节点不再出现，私有节点没有重复。失败时切回旧配置。Stash 可直接停用本地覆写。

## 格式依据

- [Stash 覆写](https://stash.wiki/configuration/override)、[Stash 策略组与筛选](https://stash.wiki/proxy-protocols/proxy-groups)和[规则集](https://stash.wiki/en/rules/rule-set)
- [Loon 原生配置示例](https://nsloon.app/docs/Loon/config-example/)、[Shadowrocket 兼容配置参考](https://github.com/Fromboy/Shadowrocket/blob/master/Shadowrocket-group.conf)和 [Quantumult X 官方示例](https://github.com/crossutility/Quantumult-X/blob/master/sample.conf)
- sing-box 的 [selector](https://sing-box.sagernet.org/en/docs/configuration/outbound/selector/)、[urltest](https://sing-box.sagernet.org/en/docs/configuration/outbound/urltest/) 与 [route](https://sing-box.sagernet.org/en/docs/configuration/route/)

## Bybit 与微信的兼容边界

扩展客户端使用更新后的域名和微信规则集。Surge、Mihomo 专用的进程及中继组合规则不直接复制到这些格式，不能仅凭域名表推断无域名 UDP 的出口。

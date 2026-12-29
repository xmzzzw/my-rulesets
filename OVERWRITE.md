# OVERWRITE.md — 各客户端覆写规范

## 确认显示顺序与选中项

JS 覆写和 OpenClash 覆写共用 [Surge 地区顺序](SELF_HOSTED.md#地区显示顺序)。应用前按订阅保存每个手动组的组名和选中名称。应用后按名称逐项核对，避免把新位置当成原选择。自动测速组应保留自动模式，测速结果可以变化。

Clash Verge Rev 有两种容易混淆的排序问题。**只有组内成员顺序变化**时，检查当前订阅中该组的排序偏好，切回「默认排序」后再比较。**整个新策略组出现在主列表末尾**时，按[新增自建节点后的检查步骤](#新增自建节点后检查策略组顺序)处理。

## 1. 当前一等覆写路径

| 平台 | 实现 |
|---|---|
| FlClash | `overwrite_script.js` |
| Clash Verge Rev | `overwrite_script.js` |
| Mihomo | `overwrite_script.js` / 生成后的 YAML |
| OpenClash | `openclash_overwrite.sh` |
| Surge | `tools/convert.py --format surge` |

## 2. Self-hosted V2

覆写前真实节点命名：

```text
<Provider> | <Machine-ID> | <Protocol>
```

覆写后前端：

```text
🏠 自建节点            Selector
🏠 自建节点-自动       URLTest
🖥 DMIT · LAX-01      Selector
🖥 DMIT · LAX-01-自动 URLTest
...
```

不创建 Provider 单独层；Provider 与 Machine-ID 合并成 `🖥 Provider · Machine-ID`。

自动组直接引用真实协议节点，不嵌套自动组。

`Proxies`、普通应用、普通模式的 `AI` 和 `✈️Final` 在原有成员末尾依次增加每台机器。AI 专用模式下 `AI` 和各个 AI 子组已能直接选机器，不再追加重复项。组名、所有应用顺序、国家组和主规则优先级都沿用原配置。没有自建机器时不生成任何自建入口。详见[本地 AI 偏好](SELF_HOSTED.md#11-可选的本地-ai-偏好)。

所有已有 `Proxies` 的选择器都将它移到首位，包括普通模式的 `AI`、专用模式的 `AI` 和七个子组、`🎯Direct`。其他组不添加该选项。AI 偏好排在 `Proxies` 之后，其余选项保持相对顺序。每台 VPS 先列已有的全自动、TCP 自动、QUIC 自动，再列固定协议。AI 专用模式中首个 Trojan 仍排在其他固定协议之前。

Mihomo 覆写通过 `default-selected` 保留初始选择。`🎯Direct` 默认选 `DIRECT`，专用模式的 `AI` 默认选首台机器，子组默认跟随 `AI`。部署前记录现有选择。对于忽略此字段或优先使用缓存的客户端，在覆写和订阅刷新后核对实际选中项，尤其是直连、AI 偏好及固定协议。

## 3. FlClash

配置 → 覆写 → 脚本模式，导入：

```text
https://raw.githubusercontent.com/xmzzzw/my-rulesets/main/overwrite_script.js
```

注意：外部获取可能是快照。GitHub 更新后需重新获取。

## 4. Clash Verge Rev

订阅右键 → 脚本 profile。脚本入口：

```javascript
function main(config, profileName) { ... }
```

脚本 profile 通常为本地文件；GitHub 更新不会自动替换本地脚本。

### 新增自建节点后检查策略组顺序

在 Windows 上使用 Clash Verge Rev 2.6.0 时，我们遇到过**新机器能测速，策略组却出现在所有地区组之后**的情况。客户端生成的 YAML 和 Mihomo 实际加载的组顺序都正确。

只重载 Mihomo 时，Clash Verge 可能仍保留旧的组名列表。该版本从[客户端内存中的运行配置](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.6.0/src-tauri/src/cmd/proxy.rs#L24-L31)读取顺序，先按这份列表匹配内核中的组，再把[未匹配的组追加到末尾](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.6.0/crates/clash-verge-proxy-view/src/lib.rs#L483-L505)。

1. **更新前**，按订阅备份本地脚本，记录各手动组及 `GLOBAL` 的选中名称。保留原订阅地址和本机私有节点。
2. **重新应用订阅**。逐份检查绑定的本地脚本及其输出。在 Clash Verge 中重新应用当前订阅，对照生成的 YAML 中的 `proxy-groups` 和 Mihomo 实际加载的组。若顺序已错，先检查节点输入顺序和脚本绑定。
3. **若只有界面把新组放到末尾**，从系统托盘退出 Clash Verge，确认客户端进程已退出，再重新启动。仅关闭窗口可能只是最小化到托盘。重启可能短暂中断代理连接。
4. **在代理页核对两个位置**。例如在 `DMIT · LAX-01` 后追加 `DMIT · LAX-02`，主列表中第二台的手动组应紧跟第一台的最后一个自动组，两台都在首个地区组之前。AI 专用模式按实际协议额外生成 TCP 自动、QUIC 自动组。展开 `🏠 自建节点`，确认两台机器的顺序也一致。
5. **核对原出口**，按名称比对原手选和 `GLOBAL`，检查 `🎯Direct`、AI 子组、固定协议及新节点连通性。自动测速结果允许变化。

无法查看代理页时，单独注明「界面顺序未确认」。仅凭测速或内核结果无法确认界面顺序。

### FlClash 与 Clash Verge Rev 共用的刷新方式

保留机场的原始订阅，将脚本关联到每一份订阅。更新时让客户端每次对新下载的 `proxies` 执行覆写。只含远程 `proxy-providers` 而没有展开节点的配置需先解析出 `proxies`。只修改运行中的 YAML 会在下次更新时丢失。

支持先合并本机字段的客户端可以传入以下字段，脚本运行后会将它们移除。

- `myrules-ai-dedicated: true` 开启独立 AI 服务。
- `myrules-private-proxies` 为本地 Mihomo 节点数组，合并到机场节点之前。已在 `proxies` 中提供自建节点时可以省略。
- `myrules-ai-preferences` 为可选的本地 AI 选择映射。

程序化调用可用 `main(config, {aiDedicated: true, privateProxies, aiPreferences})`。同名且字段相同的节点只保留一份，同名但内容不同会报错。

若客户端仅提供一段本机 JS，可在本机生成包含私有节点的版本。输入为含 `proxies` 数组的 JSON 或 YAML，后者需要 PyYAML。可省略 `--ai-preferences`。将生成的 JS 作为本地脚本使用，手动更新脚本或私有节点后重新生成。

```sh
python3 tools/bundle_overwrite.py --private-proxies "$LOCAL_NODES" \
  --ai-preferences "$LOCAL_PREFS" --output "$PRIVATE_DIR/myrules-local.js"
```

此版本自动开启 AI 专用模式。每次刷新使用新机场节点、本地私有节点及本地偏好重新生成分组。若机场没有可用节点则报错。输出以 0600 写入仓库外，内含真实凭据，不得上传、云同步或粘贴至公开问题。生成前检查目标端的脚本同步和备份设置。通过客户端的原始订阅执行更新，复核更新后的成员、规则数和保存的选择。不同前端处理脚本异常的方式可能不同，保留原配置和已验证的本机脚本供回退。

## 5. OpenClash

覆写脚本：

```text
/etc/openclash/custom/openclash_custom_overwrite.sh
```

### AI 专用模式与预检

在 `/etc/openclash/custom/` 内保存两个本机文件。用 `myrules-proxies.yaml` 的顶层 `proxies` 数组保存私有 Mihomo 节点，权限设为 0600。开关 `myrules-ai.enabled` 以文件是否存在为准。先在受控副本检查，最后才在网关启用开关。

可在同目录保存 `myrules-ai-preferences.json`。若其中某个 AI 目标消失，只跳过该项并输出不含节点信息的警告。私有节点或订阅结构不合法时脚本会返回错误。部分 OpenClash 版本仍可能继续使用原始订阅，因此须核验覆写后的实际配置和运行策略。

```sh
# 参数为临时测试目录、原始订阅副本和一个尚不存在的新输出路径
MYRULES_CUSTOM_DIR="$PRIVATE_DIR" sh tests/render_openclash.sh "$INPUT" "$PREVIEW"
```

预检在独立进程模拟覆写函数，仅写新的私有文件。请将渲染结果留在仓库外。脚本预检可检查节点顺序、策略和文件结构，仍需使用实际 Mihomo 内核做配置校验。上线时确保 OpenClash 提供 `ruby_arr_head_add_file`。Ruby 读取两份本地文件的节点名，在内存中生成分组。覆写记录中只传入文件路径和策略名称，私有节点在 OpenClash 重放时合并到运行配置。

预先准备 `rule_provider/AI_<服务>.list` 的本地缓存可减少初次拉取失败的风险。下发后核对七个 `ai_<服务>` 的规则条数，确认普通应用仍走机场，并在重新拉取订阅后复测。回退时移走开关文件，恢复原脚本并从原始机场订阅重新完整覆写。切勿把已合并私有节点的运行配置覆盖回订阅源。

### 关键约束

1. `ruby_*` 参数必须单行。
2. `proxy-groups` 用 `ruby_edit` 整体替换。
3. provider 使用 GitHub Raw 的 main 分支。首次部署前检查下载连通性并保留上次有效缓存。
4. 规则前部置顶 `DST-PORT,123,🎯Direct`（防止 NTP 误命中 AI 规则集内的 Vultr ASN）及 `jsdelivr.net` / 机场域直连；**不要**把 `github.com` / `githubusercontent.com` / `raw.githubusercontent.com` 强制直连。
5. 通过覆写脚本整体替换 `dns` 字段（`default-nameserver`、`proxy-server-nameserver`、`direct-nameserver`、`nameserver`、`nameserver-policy`），消除部分订阅自带的 `udp://127.0.0.1:7874` 自循环与海外 DoH 导致国内 CDN 绕路。
6. 印度分组正则使用 `印度([^尼]|$)`，避免将「印度尼西亚」节点误吸入印度组（兼容 BusyBox `grep -E` 与 Go RE2）。
7. YAML 节点名用 Ruby parser 提取，避免 emoji `\U...` 转义失配。
8. 更新脚本后必须触发完整覆写并验证实际运行配置。
9. 抖音 / 字节国内核心域名（`snssdk.com`、`bytedapm.com`、`douyin*.com`、`amemv.com`、`zijieapi.com`、`zjcdn.com`、`byteimg.com`、`bytevcloudapi.com` 等）在 `Tiktok` 规则集之前显式直连，并同步清理 `blackmatrix7_TikTok.list` 中误收的 `snssdk.com` / `bytedapm.com`；OpenClash 旁路由建议同时在 `openclash_custom_fake_filter.list` 豁免上述域名，避免 Fake-IP 导致 QUIC 被拒与视频黑屏。

## 6. Surge

Surge 无缓存时按首项选择。加载后先恢复 `🎯Direct → DIRECT`，再按[刷新说明](SURGE_REFRESH.md)恢复 AI 和机器选中项。仅需静态快照时可用本地节点文件生成。规则集仍然远程引用。

```bash
python3 tools/convert.py --input <配置> --format surge
```

如需 Surge 原生动态引用，请将单个机场地址保存在仓库外的私有文本文件，使用以下方式生成。

```sh
python3 tools/convert.py --input "@$SOURCE_FILE" --format surge --subscription-refresh \
  --private-proxies "$LOCAL_SURGE" --ai-dedicated --output "$NEW_PROFILE"
```

机场须提供含单一 `[Proxy]` 段的完整 Surge 配置。仅包含节点行的裸列表、嵌套引用及未识别的代理格式不适用于此路径。每份输出只通过 `#!include` 引入一次机场 Proxy 段，其余本地分流结构保留。输出中包含订阅地址和私有节点，须单独保管。配置同时引用私有节点与远程段时，需确认目标 Surge 版本支持远程引用和混合内容。见 [Surge 配置分段](https://manual.nssurge.com/profile/format.html)。

已有地区组和对应测速组通过 [include-all-proxies 与 policy-regex-filter](https://manual.nssurge.com/policy-groups/policy-including.html) 动态筛选当前节点。改名、增加或删除同一地区的机场节点时，策略组不保留旧节点字面引用。自建节点和伪节点不参与机场测速。新增或删除整个地区、单节点地区达到建组阈值、更新私有节点时需重新生成。若已有“其他地区”组，新地区可在重新生成前进入该组。

Mac 上如需每次更新都重新计算地区数量、校验候选配置、保留上一版，可使用[本机完整重建](SURGE_REFRESH.md)。

### OpenAI 清单

FlClash、Clash Verge 和 OpenClash 继续引用 `clash/AI_OpenAI.list`，使用 `NETWORK` 与 `DST-PORT`。Surge 引用 `surge/AI_OpenAI.list`，使用 `PROTOCOL` 与 `DEST-PORT`，在 RULE-SET 行保留 `no-resolve,update-interval=43200`。两份列表原位更新，保持策略顺序。

## 7. 其他客户端

Stash（含本地覆写）、Loon、Shadowrocket、Quantumult X 和 sing-box 使用 [tools/clients.py](CLIENTS.md)。能力边界和刷新方式按各自格式处理。新客户端须遵守 [SELF_HOSTED.md](SELF_HOSTED.md) 的结构。

```text
内部：Provider / Machine / Protocol
前端：🏠 自建节点 → 🖥 Provider · Machine → real proxy
```

不要把内部四层模型全部暴露成客户端 UI。

## 更新 Bybit 和微信分流

旧版覆写首次迁移到 [GitHub 自动同步](README.md#自动同步) 后，普通域名变动只需修改 clash/ 的清单。检查应用进程、组合条件、Crypto 和 WeChat 四份远程规则与缓存。网关看不到 Android 包名，按目标 IPv4、UDP 和目的端口三项共同识别中继。服务更换地址后，请核对应用套接字与网关记录再扩展地址表。不要把单独的端口、整个 ASN 或通用 CDN 归给某个应用。

## 更新周期与规则顺序

保留本地网关的限定来源和端口规则、隐藏组及后备顺序。发布前对比运行配置，规则集编号 6 先于 5。所有 HTTP 规则源的自动刷新间隔均为 43200 秒，允许手动提前更新。活跃清单和应用选择均需回读。不要用通用脚本直接覆盖带本地例外或凭据的文件。

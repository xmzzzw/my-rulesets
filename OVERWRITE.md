# OVERWRITE.md — 各客户端覆写规范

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

JS 在本地覆写传入 `myrules-ai-dedicated: true` 即启用 AI 专用模式。脚本读取后移除该字段。程序化调用可用 `main(config, {aiDedicated: true})`。请在运行脚本前把私有节点与机场节点合并到 `proxies` 数组。

## 5. OpenClash

覆写脚本：

```text
/etc/openclash/custom/openclash_custom_overwrite.sh
```

### AI 专用模式与预检

在 `/etc/openclash/custom/` 内保存两个本机文件。用 `myrules-proxies.yaml` 的顶层 `proxies` 数组保存私有 Mihomo 节点，权限设为 0600。开关 `myrules-ai.enabled` 以文件是否存在为准。先在受控副本检查，最后才在网关启用开关。

```sh
# 参数为临时测试目录、原始订阅副本和一个尚不存在的新输出路径
MYRULES_CUSTOM_DIR="$PRIVATE_DIR" sh tests/render_openclash.sh "$INPUT" "$PREVIEW"
```

预检在独立进程模拟覆写函数，仅写新的私有文件。请将渲染结果留在仓库外。脚本预检可检查节点顺序、策略和文件结构，仍需使用实际 Mihomo 内核做配置校验。上线时确保 OpenClash 提供 `ruby_arr_head_add_file`。Ruby 读取两份本地文件的节点名，在内存中生成分组。覆写记录中只传入文件路径和策略名称，私有节点在 OpenClash 重放时合并到运行配置。

预先准备 `rule_provider/AI_<服务>.list` 的本地缓存可减少初次拉取失败的风险。下发后核对七个 `ai_<服务>` 的规则条数，确认普通应用仍走机场，并在重新拉取订阅后复测。回退时移走开关文件，恢复原脚本并从原始机场订阅重新完整覆写。切勿把已合并私有节点的运行配置覆盖回订阅源。

### 关键约束

1. `ruby_*` 参数必须单行。
2. `proxy-groups` 用 `ruby_edit` 整体替换。
3. provider URL 使用 jsDelivr（`testingcf.jsdelivr.net`），防止 raw GitHub EOF。
4. 规则前部置顶 `DST-PORT,123,🎯Direct`（防止 NTP 误命中 AI 规则集内的 Vultr ASN）及 `jsdelivr.net` / 机场域直连；**不要**把 `github.com` / `githubusercontent.com` / `raw.githubusercontent.com` 强制直连。
5. 通过覆写脚本整体替换 `dns` 字段（`default-nameserver`、`proxy-server-nameserver`、`direct-nameserver`、`nameserver`、`nameserver-policy`），消除部分订阅自带的 `udp://127.0.0.1:7874` 自循环与海外 DoH 导致国内 CDN 绕路。
6. 印度分组正则使用 `印度([^尼]|$)`，避免将「印度尼西亚」节点误吸入印度组（兼容 BusyBox `grep -E` 与 Go RE2）。
7. YAML 节点名用 Ruby parser 提取，避免 emoji `\U...` 转义失配。
8. 更新脚本后必须触发完整覆写并验证实际运行配置。
9. 抖音 / 字节国内核心域名（`snssdk.com`、`bytedapm.com`、`douyin*.com`、`amemv.com`、`zijieapi.com`、`zjcdn.com`、`byteimg.com`、`bytevcloudapi.com` 等）在 `Tiktok` 规则集之前显式直连，并同步清理 `blackmatrix7_TikTok.list` 中误收的 `snssdk.com` / `bytedapm.com`；OpenClash 旁路由建议同时在 `openclash_custom_fake_filter.list` 豁免上述域名，避免 Fake-IP 导致 QUIC 被拒与视频黑屏。

## 6. Surge

规则集可以继续远程引用；完整策略建议由：

```bash
python3 tools/convert.py --input <配置> --format surge
```

生成。

## 7. 其他客户端

Loon / Shadowrocket / sing-box 等客户端的策略概念可以映射，但当前仓库没有与 Surge/Mihomo 同等级的独立 renderer。新增 renderer 时必须遵守 [SELF_HOSTED.md](SELF_HOSTED.md)：

```text
内部：Provider / Machine / Protocol
前端：🏠 自建节点 → 🖥 Provider · Machine → real proxy
```

不要把内部四层模型全部暴露成客户端 UI。

# tests

Self-hosted V2 回归测试使用纯合成节点，不包含真实 IP、密码、PSK 或订阅 token。

## 测试

```bash
node --check overwrite_script.js
node tests/test_self_hosted_overwrite.js

python3 -m py_compile tools/convert.py
python3 -m unittest discover -s tests -v

sh -n openclash_overwrite.sh
sh tests/test_openclash_self_hosted_contract.sh
```

验证内容：

- 反转地区输入、改变节点数量和保留额外地区，核对主菜单、各应用和 AI 子组的顺序
- 对照 Python、JS 和 OpenClash 的单节点地区归并顺序，并检查扩展客户端与 Stash 覆写
- 通用 `<Provider> | <Machine-ID> | <Protocol>` 识别
- 多 Provider / 多机器
- `🏠 自建节点` 顶层组
- `🖥 Provider · Machine` 机器组
- 顶层/机器 `url-test` 均直接引用真实节点
- 原本含有 `Proxies` 的选择器将其置顶，AI 偏好和直连初始选择单独核对
- VPS 自动项在固定协议前，固定协议保持原顺序
- self-hosted 不泄漏进国家组或 `🌍 其他地区`
- 无 self-hosted 时保持机场-only 行为
- 七协议转换、证书指纹、错误脱敏、输出权限
- 对比 Python、JS 和 OpenClash 预检的组成员及 AI 域名优先级
- 验证私有覆写可重复应用，缺失、无效或重名节点不会产生半成品

运行整套测试需系统可用的 Python 3、Node.js 及 Ruby（带 YAML、JSON）。预检用法见 [OVERWRITE.md](../OVERWRITE.md#5-openclash)。

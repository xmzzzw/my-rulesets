#!/usr/bin/env python3
"""
my-rulesets 配置转换工具
========================

Self-hosted V2 前端策略：
- 🏠 自建节点 / 🏠 自建节点-自动
- 🖥 <Provider> · <Machine-ID> / 对应 -自动
- 国家分组 / 对应 -自动

自建节点命名必须为：<Provider> | <Machine-ID> | <Protocol>
例如：
    DMIT | LAX-01 | Snell
    DMIT | LAX-01 | HY2
    Lisa | LAX-01 | Snell

Provider / Machine-ID 只允许 ASCII 字母数字 . _ -。
Protocol 必须为支持的协议标签。自建节点不会进入国家分组。
"""

import argparse
import json
import os
import re
import tempfile
import shlex
from collections import defaultdict, OrderedDict

# Display order is independent of region matching priority and provider size.
SURGE_REGION_ORDER = '香港 日本 新加坡 美国 台湾 德国 英国 荷兰 法国 加拿大 韩国 澳大利亚 印度 俄罗斯 土耳其'.split()


def region_sort_key(region):
    label = region.partition(' ')[2]
    rank = SURGE_REGION_ORDER.index(label) if label in SURGE_REGION_ORDER else len(SURGE_REGION_ORDER)
    return rank, region


COUNTRY_MAP = {
    'HK': '🇭🇰 香港', 'SG': '🇸🇬 新加坡', 'JP': '🇯🇵 日本',
    'US': '🇺🇸 美国', 'UK': '🇬🇧 英国', 'GB': '🇬🇧 英国',
    'TW': '🇨🇳 台湾', 'DE': '🇩🇪 德国', 'AU': '🇦🇺 澳大利亚',
    'KR': '🇰🇷 韩国', 'CA': '🇨🇦 加拿大', 'NL': '🇳🇱 荷兰',
    'IN': '🇮🇳 印度', 'FR': '🇫🇷 法国', 'RU': '🇷🇺 俄罗斯',
    'TR': '🇹🇷 土耳其', 'PH': '🇵🇭 菲律宾', 'ID': '🇮🇩 印尼',
    'VN': '🇻🇳 越南', 'ES': '🇪🇸 西班牙', 'UA': '🇺🇦 乌克兰',
    'NO': '🇳🇴 挪威', 'CH': '🇨🇭 瑞士', 'SE': '🇸🇪 瑞典',
    'IE': '🇮🇪 爱尔兰', 'MY': '🇲🇾 马来西亚', 'TH': '🇹🇭 泰国',
    'AE': '🇦🇪 阿联酋', 'EG': '🇪🇬 埃及', 'BR': '🇧🇷 巴西',
    'IT': '🇮🇹 意大利', 'MX': '🇲🇽 墨西哥', 'AR': '🇦🇷 阿根廷',
    'NZ': '🇳🇿 新西兰', 'PL': '🇵🇱 波兰', 'PT': '🇵🇹 葡萄牙',
    'FI': '🇫🇮 芬兰', 'DK': '🇩🇰 丹麦', 'BE': '🇧🇪 比利时',
    'AT': '🇦🇹 奥地利', 'HU': '🇭🇺 匈牙利', 'CZ': '🇨🇿 捷克',
    'GR': '🇬🇷 希腊', 'IL': '🇮🇱 以色列', 'ZA': '🇿🇦 南非',
    'CL': '🇨🇱 智利', 'CO': '🇨🇴 哥伦比亚', 'PE': '🇵🇪 秘鲁',
}

EMOJI_MAP = {
    '🇭🇰': '香港', '🇸🇬': '新加坡', '🇯🇵': '日本', '🇺🇸': '美国',
    '🇬🇧': '英国', '🇨🇳': '台湾', '🇹🇼': '台湾', '🇩🇪': '德国',
    '🇦🇺': '澳大利亚', '🇰🇷': '韩国', '🇨🇦': '加拿大', '🇳🇱': '荷兰',
    '🇮🇳': '印度', '🇫🇷': '法国', '🇷🇺': '俄罗斯', '🇹🇷': '土耳其',
    '🇵🇭': '菲律宾', '🇮🇩': '印尼', '🇻🇳': '越南', '🇪🇸': '西班牙',
    '🇺🇦': '乌克兰', '🇳🇴': '挪威', '🇨🇭': '瑞士', '🇸🇪': '瑞典',
    '🇮🇪': '爱尔兰', '🇲🇾': '马来西亚', '🇹🇭': '泰国', '🇦🇪': '阿联酋',
    '🇪🇬': '埃及', '🇧🇷': '巴西', '🇮🇹': '意大利', '🇲🇽': '墨西哥',
    '🇦🇷': '阿根廷', '🇳🇿': '新西兰', '🇵🇱': '波兰', '🇵🇹': '葡萄牙',
    '🇫🇮': '芬兰', '🇩🇰': '丹麦', '🇧🇪': '比利时', '🇦🇹': '奥地利',
    '🇭🇺': '匈牙利', '🇨🇿': '捷克', '🇬🇷': '希腊', '🇮🇱': '以色列',
    '🇿🇦': '南非', '🇨🇱': '智利', '🇨🇴': '哥伦比亚', '🇵🇪': '秘鲁',
}

CN_NAME_MAP = {
    '香港': '🇭🇰 香港', '新加坡': '🇸🇬 新加坡', '日本': '🇯🇵 日本',
    '美国': '🇺🇸 美国', '英国': '🇬🇧 英国', '台湾': '🇨🇳 台湾',
    '德国': '🇩🇪 德国', '澳大利亚': '🇦🇺 澳大利亚', '韩国': '🇰🇷 韩国',
    '加拿大': '🇨🇦 加拿大', '荷兰': '🇳🇱 荷兰',
    '印度尼西亚': '🇮🇩 印尼', '印尼': '🇮🇩 印尼', '印度': '🇮🇳 印度',
    '法国': '🇫🇷 法国', '俄罗斯': '🇷🇺 俄罗斯', '土耳其': '🇹🇷 土耳其',
    '菲律宾': '🇵🇭 菲律宾', '越南': '🇻🇳 越南',
    '西班牙': '🇪🇸 西班牙', '乌克兰': '🇺🇦 乌克兰', '挪威': '🇳🇴 挪威',
    '瑞士': '🇨🇭 瑞士', '瑞典': '🇸🇪 瑞典', '爱尔兰': '🇮🇪 爱尔兰',
    '马来西亚': '🇲🇾 马来西亚', '泰国': '🇹🇭 泰国', '阿联酋': '🇦🇪 阿联酋',
    '埃及': '🇪🇬 埃及', '巴西': '🇧🇷 巴西', '意大利': '🇮🇹 意大利',
    '墨西哥': '🇲🇽 墨西哥', '阿根廷': '🇦🇷 阿根廷', '新西兰': '🇳🇿 新西兰',
    '波兰': '🇵🇱 波兰', '葡萄牙': '🇵🇹 葡萄牙', '芬兰': '🇫🇮 芬兰',
    '丹麦': '🇩🇰 丹麦', '比利时': '🇧🇪 比利时', '奥地利': '🇦🇹 奥地利',
    '匈牙利': '🇭🇺 匈牙利', '捷克': '🇨🇿 捷克', '希腊': '🇬🇷 希腊',
    '以色列': '🇮🇱 以色列', '南非': '🇿🇦 南非', '智利': '🇨🇱 智利',
    '哥伦比亚': '🇨🇴 哥伦比亚', '秘鲁': '🇵🇪 秘鲁',
}

PROTOCOLS = [
    'ss', 'ssr', 'trojan', 'anytls', 'vmess', 'vless', 'hysteria2',
    'hysteria', 'tuic', 'tuic-v5', 'wireguard', 'snell', 'http', 'socks5'
]
SELF_PROTOCOL_LABELS = {
    'ss', 'ssr', 'trojan', 'anytls', 'vmess', 'vless', 'hysteria2',
    'hysteria', 'hy2', 'tuic', 'tuic-v5', 'wireguard', 'snell', 'http', 'socks5',
    'ss2022', 'snell5', 'snell-v5', 'vless-reality',
}
AI_SERVICES = ('OpenAI', 'Claude', 'Gemini', 'Grok', 'Perplexity', 'Coding', 'Other')
TRANSPORTS = {
    'TCP': {'trojan', 'anytls', 'vless', 'vless-reality', 'ss', 'ss2022', 'snell', 'snell5', 'snell-v5'},
    'QUIC': {'hy2', 'hysteria2', 'tuic', 'tuic-v5'},
}
PSEUDO_NODE_RE = re.compile(
    r'Traffic|Expire|流量|到期|剩余|套餐|官网|订阅|^Panel|^www\.|creamdata\.xyz|节点|主页',
    re.I,
)
SELF_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
SELF_GROUP = '🏠 自建节点'
SELF_AUTO = '🏠 自建节点-自动'
TEST_URL = 'https://www.gstatic.com/generate_204'


def parse_self_hosted_name(name):
    """解析 <Provider> | <Machine-ID> | <Protocol>，不匹配则返回 None。"""
    if not isinstance(name, str):
        return None
    parts = [part.strip() for part in name.split('|')]
    if len(parts) != 3:
        return None
    provider, machine, protocol = parts
    if not protocol or not SELF_ID_RE.fullmatch(provider) or not SELF_ID_RE.fullmatch(machine):
        return None
    proto_token = protocol.split()[0].lower()
    if proto_token not in SELF_PROTOCOL_LABELS:
        return None
    return {
        'provider': provider,
        'machine': machine,
        'protocol': protocol,
        'token': proto_token,
        'node': name,
        'group_name': f'🖥 {provider} · {machine}',
        'auto_name': f'🖥 {provider} · {machine}-自动',
    }


def detect_country(node_name):
    for emoji, cn in EMOJI_MAP.items():
        if emoji in node_name:
            return f'{emoji} {cn}'
    for code, full in COUNTRY_MAP.items():
        if re.search(rf'\b{re.escape(code)}\b', node_name, re.I):
            return full
    for cn, full in CN_NAME_MAP.items():
        if cn in node_name:
            return full
    return '🌍 其他地区'


def detect_protocol(line):
    for proto in PROTOCOLS:
        if re.search(rf' = {re.escape(proto)}, ', line) or f'type: {proto}' in line:
            return proto
    return None


def detect_node_protocols(lines):
    protos = defaultdict(int)
    for line in lines:
        proto = detect_protocol(line)
        if proto:
            protos[proto] += 1
    return dict(protos)


def read_input(path_or_url, user_agent='ClashForWindows/0.20.39'):
    if path_or_url.startswith(('http://', 'https://')):
        import urllib.request
        req = urllib.request.Request(path_or_url, headers={'User-Agent': user_agent})
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(req, timeout=30) as response:
                return response.read().decode('utf-8', errors='replace')
        except Exception:
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read().decode('utf-8', errors='replace')
    with open(path_or_url, encoding='utf-8') as handle:
        return handle.read()


def parse_proxies(content):
    """解析 Surge 风格 [Proxy] 节点行。"""
    nodes = []
    section = None
    for line in content.splitlines():
        line = line.strip()
        if line.startswith('[') and line.endswith(']'):
            section = line.lower()
            continue
        if section not in (None, '[proxy]') or line.startswith(('#', ';', '//')):
            continue
        match = re.match(r'^(.+?)\s*=\s*([\w-]+)\s*,\s*(.+)$', line)
        if not match:
            continue
        name, proto, _ = match.groups()
        proto = proto.lower()
        if proto in PROTOCOLS:
            nodes.append({'name': name.strip(), 'proto': proto, 'line': line.strip()})
    return nodes


def is_surge_conf(content):
    return '[proxy]' in content.lower() and bool(parse_proxies(content))


def subscription_url(value):
    """Accept a single remote include only. @file keeps the URL out of argv."""
    from urllib.parse import urlsplit

    if value.startswith('@'):
        with open(value[1:], encoding='utf-8') as handle:
            value = handle.read().strip()
    if (not value.startswith(('https://', 'http://')) or
            re.search(r'[\s\x00-\x1f\x7f,"#\\]', value)):
        raise ValueError('Expected a single HTTP(S) profile URL')
    parts = urlsplit(value)
    if not parts.hostname or parts.port == 0:
        raise ValueError('Invalid remote profile URL')
    return value


def subscription_proxies(content):
    """Detached includes require a full profile with a usable [Proxy] section."""
    in_proxy = False
    sections = 0
    proxies = []
    for raw in content.lstrip('\ufeff').splitlines():
        line = raw.strip()
        if line.startswith('[') and line.endswith(']'):
            in_proxy = line.lower() == '[proxy]'
            sections += int(in_proxy)
        elif in_proxy and line:
            if line.lower().startswith('#!include'):
                raise ValueError('Nested proxy include needs full regeneration')
            if line.startswith(('#', ';', '//')) or re.fullmatch(r'DIRECT\s*=\s*direct', line, re.I):
                continue
            item = parse_proxies(line)
            if len(item) != 1 or parse_self_hosted_name(item[0]['name']):
                raise ValueError('Expected an airport proxy; keep private nodes local')
            fields = line.split(',', 3)
            if (len(fields) < 3 or not fields[1].strip() or not fields[2].strip().isdecimal()
                    or not 0 < int(fields[2]) <= 65535 or '\ufffd' in line):
                raise ValueError('Invalid subscription node')
            proxies.extend(item)
    if sections != 1 or not any(not PSEUDO_NODE_RE.search(n['name']) for n in proxies):
        raise ValueError('Missing or empty Surge [Proxy] section')
    return proxies


def load_ai_preferences(path):
    """Read a local selector -> member map. Fail before replacing any profile."""
    with open(path, encoding='utf-8') as handle:
        preferences = json.load(handle)
    if not isinstance(preferences, dict):
        raise ValueError('AI preferences must be an object')
    return preferences


def apply_ai_preferences(groups, preferences):
    if preferences is None:
        return
    if not isinstance(preferences, dict):
        raise ValueError('AI preferences must be an object')
    valid = {'AI', *(f'AI · {service}' for service in AI_SERVICES)}
    targets = {g['name']: g for g in groups if g['name'] in valid}
    for name, member in preferences.items():
        if name not in targets or member not in targets[name]['members']:
            raise ValueError('Invalid AI selector or unavailable AI preference')
        previous = targets[name]['members']
        targets[name]['members'] = [member] + [m for m in previous if m != member]


def build_policy_groups(nodes, single_node_merge=True, ai_dedicated=False, ai_preferences=None):
    """
    构建前端可见策略。
    返回 (groups, by_country, self_hosted_nodes)。
    """
    by_country = defaultdict(list)
    self_hosted_nodes = []
    machines = OrderedDict()
    names_seen = set()

    for node in nodes:
        name = node['name']
        if (not isinstance(name, str) or not name.strip() or re.search(r'[\x00-\x1f\x7f]', name)
                or name in names_seen):
            raise ValueError('Invalid or duplicate node name')
        names_seen.add(name)
        if PSEUDO_NODE_RE.search(name):
            continue

        self_info = parse_self_hosted_name(name)
        if self_info:
            self_hosted_nodes.append(name)
            key = (self_info['provider'], self_info['machine'])
            if key not in machines:
                machines[key] = {
                    'group_name': self_info['group_name'],
                    'auto_name': self_info['auto_name'],
                    'nodes': [],
                    'tokens': {},
                }
            machines[key]['nodes'].append(name)
            machines[key]['tokens'][name] = self_info['token']
            continue

        by_country[detect_country(name)].append(name)

    if single_node_merge:
        singletons = [
            country for country, names in by_country.items()
            if country != '🌍 其他地区' and len(names) <= 1
        ]
        for country in singletons:
            by_country['🌍 其他地区'].extend(by_country[country])
            del by_country[country]

    countries = sorted(
        (country for country in by_country if country != '🌍 其他地区'),
        key=region_sort_key,
    )
    if by_country.get('🌍 其他地区'):
        countries.append('🌍 其他地区')

    has_self = bool(self_hosted_nodes)
    machine_group_names = [machine['group_name'] for machine in machines.values()]
    self_ref = [SELF_GROUP] if has_self else []
    route_groups = self_ref + countries
    if ai_dedicated:
        # Never route non-AI traffic through the VPS by default, even if the subscription is empty.
        route_groups = (countries or ['REJECT']) + self_ref
    if not route_groups:
        raise ValueError('No usable nodes')
    groups = [{'name': 'Proxies', 'type': 'select', 'members': route_groups + machine_group_names}]

    app_groups = [
        'AI', 'Netflix', 'HBO', 'DisneyPlus', 'YouTube', 'Bahamut', 'Bilibili',
        'MyTVSuper', 'Telegram', 'Crypto', 'Steam', 'Epic', 'Xbox', 'PlayStation',
        'Microsoft', 'Scholar', 'Apple', 'Google', 'Tiktok',
    ]
    for app in app_groups:
        if app == 'AI' and ai_dedicated:
            members = machine_group_names + self_ref + ['Proxies', '🎯Direct'] + countries
            groups.append({'name': app, 'type': 'select', 'members': members})
            for service in AI_SERVICES:
                groups.append({'name': f'AI · {service}', 'type': 'select',
                               'members': ['AI'] + members + self_hosted_nodes})
            continue
        if app == 'AI' and has_self:
            members = [SELF_GROUP, 'Proxies', '🎯Direct'] + countries
        else:
            members = ['Proxies', '🎯Direct'] + ([SELF_GROUP] if has_self else []) + countries
        groups.append({'name': app, 'type': 'select', 'members': members + machine_group_names})

    groups.append({'name': '🎯Direct', 'type': 'select', 'members': ['DIRECT', 'Proxies']})
    groups.append({
        'name': '✈️Final',
        'type': 'select',
        'members': ['Proxies', '🎯Direct'] + self_ref + countries + machine_group_names,
    })

    if has_self:
        groups.append({
            'name': SELF_GROUP,
            'type': 'select',
            'members': [SELF_AUTO] + machine_group_names,
        })
        groups.append({
            'name': SELF_AUTO,
            'type': 'url-test',
            'members': self_hosted_nodes,
            'url': TEST_URL,
            'interval': 300,
            'tolerance': 100,
        })

        for machine in machines.values():
            nodes_in_machine = machine['nodes']
            tests = {machine['auto_name']: nodes_in_machine}
            if ai_dedicated:
                for transport, tokens in TRANSPORTS.items():
                    subset = [name for name in nodes_in_machine if machine['tokens'][name] in tokens]
                    if subset:
                        tests[f"{machine['group_name']}-{transport} 自动"] = subset
                default = next((n for n in nodes_in_machine if machine['tokens'][n] == 'trojan'),
                               nodes_in_machine[0])
                members = list(tests) + [default] + [n for n in nodes_in_machine if n != default]
            else:
                members = list(tests) + nodes_in_machine
            groups.append({'name': machine['group_name'], 'type': 'select', 'members': members})
            for auto, subset in tests.items():
                groups.append({'name': auto, 'type': 'url-test', 'members': subset,
                               'url': TEST_URL, 'interval': 300, 'tolerance': 100})

    for country in countries:
        names = by_country[country]
        auto = f'{country}-自动'
        groups.append({'name': country, 'type': 'select', 'members': [auto] + names})
        groups.append({
            'name': auto,
            'type': 'url-test',
            'members': names,
            'url': TEST_URL,
            'interval': 300,
            'tolerance': 100,
        })

    if any(g['name'] in names_seen for g in groups):
        raise ValueError('Node name collides with a policy group')
    apply_ai_preferences(groups, ai_preferences)
    # Keep the intended selection separate from menu order where supported.
    # Do this after preferences, without introducing any new policy references.
    for group in groups:
        options = group['members']
        if group['type'] == 'select' and 'Proxies' in options and options[0] != 'Proxies':
            group['default-selected'] = options[0]
            group['members'] = ['Proxies'] + [m for m in options if m != 'Proxies']
    return groups, {name: by_country[name] for name in countries}, self_hosted_nodes


RULESET_MAP = [
    ('nexitallyy_Extra_CN_3.list', '🎯Direct'),
    ('blackmatrix7_GlobalScholar.list', 'Scholar'),
    ('blackmatrix7_myTVSUPER.list', 'MyTVSuper'),
    ('nexitallyy_Extra_Crypto.list', 'Crypto'),
    ('nexitallyy_Extra_AI.list', 'AI'),
    ('blackmatrix7_Google.list', 'Google'),
    ('ACL4SSR_YouTube.list', 'YouTube'),
    ('blackmatrix7_GameDownload.list', '🎯Direct'),
    ('ACL4SSR_LocalAreaNetwork.list', '🎯Direct'),
    ('ACL4SSR_ChinaCompanyIp.list', '🎯Direct'),
    ('HotKids_Netflix.list', 'Netflix'),
    ('ACL4SSR_Telegram.list', 'Telegram'),
    ('blackmatrix7_Steam.list', 'Steam'),
    ('blackmatrix7_Epic.list', 'Epic'),
    ('blackmatrix7_Xbox.list', 'Xbox'),
    ('blackmatrix7_PlayStation.list', 'PlayStation'),
    ('HotKids_HBO_Max.list', 'HBO'),
    ('blackmatrix7_HBOUSA.list', 'HBO'),
    ('blackmatrix7_HBOHK.list', 'HBO'),
    ('naiixi_DisneyPlus.list', 'DisneyPlus'),
    ('ACL4SSR_Bahamut.list', 'Bahamut'),
    ('HotKids_Bilibili.list', 'Bilibili'),
    ('ACL4SSR_Microsoft.list', 'Microsoft'),
    ('ACL4SSR_Apple.list', 'Apple'),
    ('blackmatrix7_TikTok.list', 'Tiktok'),
    ('ACL4SSR_ProxyLite.list', 'Proxies'),
    ('blackmatrix7_Facebook.list', 'Proxies'),
    ('nexitallyy_Extra_Proxies.list', 'Proxies'),
    ('blackmatrix7_Twitter.list', 'Proxies'),
    ('naiixi_Extra_CN.list', '🎯Direct'),
    ('naiixi_Extra_CN_2.list', '🎯Direct'),
    ('blackmatrix7_WeChat.list', '🎯Direct'),
]


DOUYIN_DIRECT_DOMAINS = (
    'snssdk.com',
    'bytedapm.com',
    'douyin.com',
    'douyinpic.com',
    'douyinvod.com',
    'douyincdn.com',
    'douyinstatic.com',
    'douyinliving.com',
    'douyinact.com',
    'douyinec.com',
    'iesdouyin.com',
    'amemv.com',
    'zijieapi.com',
    'zjcdn.com',
    'byteimg.com',
    'bytetos.com',
    'bytegoofy.com',
    'bytegecko.com',
    'bytednsdoc.com',
    'bytecdntp.com',
    'bytevcloudapi.com',
    'ecombdimg.com',
    'ecombdstatic.com',
    'ecombdapi.com',
    'bdurl.net',
)


def rule_sources(ai_dedicated):
    # Preserve provider IDs and existing cache paths outside AI.
    for index, (file, policy) in enumerate(RULESET_MAP):
        if ai_dedicated and policy == 'AI':
            for service in AI_SERVICES:
                yield f'ai_{service}', f'AI_{service}.list', f'AI · {service}'
        else:
            yield f'provider_{index}', file, policy


# Keep the observed fallback domains available before a remote list refresh.
BYBIT_EXTRA_DOMAINS = (
    'jbybit.com',
    'bybitgeorgia.ge',
    'bybitx.global',
    'ng-dex.com',
    'ffbbbdc6d3c353211fe2ba39c9f744cd.com',
    'ffe390afd658c19dcbf707e0597b846d.de',
    'bybit.kz',
    'bybit.org',
)
BYBIT_RELAY_IPS = ('43.135.121.179', '43.154.61.67', '43.160.158.108')


def bybit_rules(surge=False):
    # App identity is local to the client. A router only sees the address tuple.
    apps = ('Bybit',) if surge else ('com.bybit.app', 'Bybit.exe', 'Bybit')
    wechat = ('WeChat',) if surge else ('com.tencent.mm', 'WeChat.exe', 'Weixin.exe', 'WeChat')
    yield from (f'PROCESS-NAME,{p},Crypto' for p in apps)
    yield from (f'PROCESS-NAME,{p},🎯Direct' for p in wechat)
    yield from (f'DOMAIN-SUFFIX,{domain},Crypto' for domain in BYBIT_EXTRA_DOMAINS)
    protocol, port = ('PROTOCOL', 'DEST-PORT') if surge else ('NETWORK', 'DST-PORT')
    flag = ',no-resolve'
    ips = ','.join(f'(IP-CIDR,{ip}/32{"" if surge else flag})' for ip in BYBIT_RELAY_IPS)
    yield f'AND,(({protocol},UDP),({port},51051-51052),(OR,({ips}))),Crypto' + (flag if surge else '')


def build_rules(ai_dedicated=False, *, surge_specific=True):
    base = 'https://testingcf.jsdelivr.net/gh/xmzzzw/my-rulesets@main'
    rules = [
        'DEST-PORT,123,🎯Direct',
        'DOMAIN-SUFFIX,jsdelivr.net,🎯Direct',
        'DOMAIN-SUFFIX,creamdata.xyz,🎯Direct',
    ]
    if surge_specific:
        rules.extend(bybit_rules(surge=True))
    for _, file, policy in rule_sources(ai_dedicated):
        if file == 'blackmatrix7_TikTok.list':
            rules.extend(f'DOMAIN-SUFFIX,{domain},🎯Direct' for domain in DOUYIN_DIRECT_DOMAINS)
        # This mixed set contains IP-CIDR entries before the AI domain rules.
        # Avoid requiring local DNS for an unresolved hostname at this stage.
        suffix = ',no-resolve' if ai_dedicated and file == 'nexitallyy_Extra_CN_3.list' else ''
        rules.append(f'RULE-SET,{base}/{file},{policy}{suffix},update-interval=86400')
    rules += ['GEOIP,CN,🎯Direct', 'FINAL,✈️Final']
    return rules


def to_surge(nodes, groups, rules):
    out = ['[Proxy]']
    out.extend(node['line'] for node in nodes)
    out += ['', '[Proxy Group]']

    for group in groups:
        members = ', '.join(group['members'])
        if group['type'] == 'select':
            out.append(f"{group['name']} = select, {members}")
        elif group['type'] == 'url-test':
            out.append(
                f"{group['name']} = url-test, {members}, url={group['url']}, "
                f"interval={group['interval']}, tolerance={group['tolerance']}"
            )

    out += ['', '[Rule]']
    out.extend(rules)
    return '\n'.join(out)


def surge_region_filters(regions):
    """Follow detect_country's first-match order, including ambiguous labels."""
    markers = [(emoji, f'{emoji} {cn}') for emoji, cn in EMOJI_MAP.items()]
    markers.extend((rf'\b{code}\b', country) for code, country in COUNTRY_MAP.items())
    markers.extend(CN_NAME_MAP.items())
    other = '🌍 其他地区'
    # Local [Proxy] lines are visible to include-all-proxies too.
    identity = r'[A-Za-z0-9][A-Za-z0-9._-]*\s*\|\s*'
    private = identity * 2 + '(?:' + '|'.join(sorted(SELF_PROTOCOL_LABELS)) + r')(?:\s|$)'
    prefix = rf'(?i)^(?!.*(?:{PSEUDO_NODE_RE.pattern}))(?!{private})'
    filters = {}
    for region in regions:
        # Merge adjacent positive/negative tests to keep Surge's lines short.
        # A previously unrepresented region follows the existing Other group.
        runs = []
        for token, country in markers:
            hit = (country if country in regions else other) == region
            if not runs or runs[-1][0] != hit:
                runs.append((hit, []))
            runs[-1][1].append(token)
        tail = '.*' if region == other else ''
        for accepted, tokens in reversed(runs):
            match = '.*(?:' + '|'.join(tokens) + ')'
            if accepted:
                tail = f'(?:{match}|{tail})' if tail else match
            elif tail:
                tail = f'(?!{match}){tail}'
        if not tail:
            raise ValueError('Unknown subscription region')
        filters[region] = prefix + tail
    return filters


def to_surge_subscription(private_nodes, groups, rules, regions, url):
    """Keep group names and order stable while updating the airport node lists."""
    filters = surge_region_filters(regions)
    dynamic = {}
    for region, pattern in filters.items():
        auto = f'{region}-自动'
        options = ['include-all-proxies=true',
                   'policy-regex-filter=' + json.dumps(pattern, ensure_ascii=False)]
        dynamic[region] = [auto] + options
        dynamic[auto] = options
    linked = [dict(group, members=dynamic[group['name']]) if group['name'] in dynamic else group
              for group in groups]
    return to_surge(private_nodes, linked, rules).replace(
        '[Proxy]\n', '[Proxy]\n#!include ' + subscription_url(url) + '\n', 1)


def _surge_params(line):
    # Surge permits quoted strings containing commas, e.g. alpn="h2,http/1.1".
    lexer = shlex.shlex(line, posix=True)
    lexer.commenters = ''
    lexer.whitespace = ','
    lexer.whitespace_split = True
    lexer.quotes = '"'
    parts = [part.strip() for part in lexer]
    params = {}
    for part in parts[3:]:
        key, sep, value = part.partition('=')
        if not sep:
            raise ValueError('Expected key=value')
        params[key.strip().lower()] = value.strip()
    return parts, params


def to_mihomo_proxy(node):
    """Translate Surge proxy fields without passing private lines through diagnostics."""
    parts, params = _surge_params(node['line'])
    name, proto = node['name'], node['proto']
    if len(parts) < 3 or not parts[2].isdecimal() or not 0 < int(parts[2]) <= 65535:
        raise ValueError('Invalid proxy endpoint')
    proxy = {'name': name, 'type': 'tuic' if proto == 'tuic-v5' else proto,
             'server': parts[1], 'port': int(parts[2])}

    def flag(key, default=False):
        value = params.pop(key, str(default)).lower()
        if value not in ('true', 'false'):
            raise ValueError('Expected boolean')
        return value == 'true'

    def required(key):
        if not params.get(key):
            raise ValueError('Missing proxy credential')
        return params.pop(key)

    for key in ('tfo', 'udp-relay'):
        if key in params:
            proxy['udp' if key == 'udp-relay' else key] = flag(key)
    if proto in ('trojan', 'anytls', 'ss', 'snell', 'vmess', 'vless'):
        proxy.setdefault('udp', True)

    if proto == 'ss':
        proxy['cipher'] = params.pop('encrypt-method', 'aes-256-gcm')
        proxy['password'] = required('password')
        if 'obfs' in params:
            proxy['plugin'] = 'obfs'
            proxy['plugin-opts'] = {'mode': params.pop('obfs'), 'host': params.pop('obfs-host', '')}
    elif proto == 'snell':
        proxy['psk'] = required('psk')
        proxy['version'] = int(params.pop('version', '5'))
        if 'reuse' in params:
            proxy['reuse'] = flag('reuse')
        if 'obfs' in params:
            proxy['obfs-opts'] = {'mode': params.pop('obfs'), 'host': params.pop('obfs-host', '')}
    elif proto in ('trojan', 'anytls', 'hysteria2'):
        proxy['password'] = required('password')
        if proto == 'anytls' and 'reuse' in params:
            proxy['disable-reuse'] = not flag('reuse')
        if proto == 'hysteria2':
            if 'download-bandwidth' in params:
                proxy['down'] = params.pop('download-bandwidth')
            if 'salamander-password' in params:
                proxy.update({'obfs': 'salamander', 'obfs-password': params.pop('salamander-password')})
    elif proto in ('tuic', 'tuic-v5'):
        if proto == 'tuic' and 'token' in params:
            proxy['token'] = required('token')
        else:
            proxy['uuid'] = required('uuid')
            proxy['password'] = required('password')
        for key in ('udp-relay-mode', 'congestion-controller'):
            if key in params:
                proxy[key] = params.pop(key)
    elif proto in ('vless', 'vmess'):
        proxy['uuid'] = required('username' if 'username' in params else 'uuid')
        proxy['tls'] = flag('tls')
        if proto == 'vmess':
            proxy['alterId'] = int(params.pop('alterid', '0'))
            proxy['cipher'] = params.pop('encrypt-method', 'auto')
        else:
            proxy['packet-encoding'] = 'xudp'
            for key in ('flow', 'encryption'):
                if key in params:
                    proxy[key] = params.pop(key)
            if 'reality-public-key' in params:
                proxy['tls'] = True
                proxy['client-fingerprint'] = 'chrome'
                proxy['reality-opts'] = {
                    'public-key': required('reality-public-key'),
                    'short-id': params.pop('reality-short-id', ''),
                }
    elif proto in ('http', 'socks5'):
        for key in ('username', 'password'):
            if key in params:
                proxy[key] = params.pop(key)
    else:
        # Do not emit an unauthenticated skeleton for formats requiring external sections.
        raise ValueError('No Mihomo mapping for this protocol')

    if proto in ('trojan', 'anytls', 'hysteria2', 'tuic', 'tuic-v5', 'vless', 'vmess'):
        proxy['skip-cert-verify'] = flag('skip-cert-verify')
        if 'sni' in params:
            proxy['servername' if proto in ('vless', 'vmess') else 'sni'] = params.pop('sni')
        if 'server-cert-fingerprint-sha256' in params:
            fingerprint = params.pop('server-cert-fingerprint-sha256').replace(':', '')
            if not re.fullmatch('[0-9a-fA-F]{64}', fingerprint):
                raise ValueError('Invalid certificate pin')
            proxy['fingerprint'] = fingerprint
            proxy['skip-cert-verify'] = False
        if 'server-cert-verify-name' in params:
            proxy['name-cert-verify'] = params.pop('server-cert-verify-name')
        if 'alpn' in params:
            proxy['alpn'] = [v.strip() for v in params.pop('alpn').split(',')]
        if 'client-fingerprint' in params:
            proxy['client-fingerprint'] = params.pop('client-fingerprint')
        if flag('ws'):
            proxy['network'] = 'ws'
            proxy['ws-opts'] = {'path': params.pop('ws-path', '/')}
            if 'ws-headers' in params:
                proxy['ws-opts']['headers'] = dict(
                    h.split(':', 1) for h in params.pop('ws-headers').split('|')
                )
        if flag('grpc'):
            proxy['network'] = 'grpc'
            proxy['grpc-opts'] = {'grpc-service-name': params.pop('grpc-service-name', '')}
    if params and parse_self_hosted_name(name):
        raise ValueError('Unsupported private proxy parameter')
    return proxy


def to_clash(nodes, groups, _rules):
    import yaml

    config = {
        'mixed-port': 7890,
        'allow-lan': False,
        'mode': 'rule',
        'log-level': 'warning',
        'ipv6': True,
        'dns': {
            'enable': True,
            'enhanced-mode': 'fake-ip',
            'fake-ip-range': '198.18.0.1/16',
            'fake-ip-filter': [
                '*.lan',
                '+.local',
                '+.msftconnecttest.com',
                '+.msftncsi.com',
                '+.snssdk.com',
                '+.bytedapm.com',
                '+.bytevcloudapi.com',
            ],
            'default-nameserver': ['223.5.5.5', '119.29.29.29'],
            'proxy-server-nameserver': ['223.5.5.5', '119.29.29.29', 'https://dns.alidns.com/dns-query'],
            'direct-nameserver': ['223.5.5.5', '119.29.29.29'],
            'nameserver': ['https://223.5.5.5/dns-query', 'https://doh.pub/dns-query'],
            'fallback': ['https://1.1.1.1/dns-query', 'https://dns.google/dns-query'],
            'fallback-filter': {'geoip': True, 'geoip-code': 'CN'},
        },
        'proxies': [],
        'proxy-groups': [],
        'rule-providers': {},
        'rules': [],
    }

    config['proxies'] = [to_mihomo_proxy(node) for node in nodes]

    for item in groups:
        group = {'name': item['name'], 'type': item['type'], 'proxies': item['members']}
        if 'default-selected' in item:
            group['default-selected'] = item['default-selected']
        if item['type'] == 'url-test':
            group.update({
                'url': item.get('url', TEST_URL),
                'interval': int(item.get('interval', 300)),
                'tolerance': int(item.get('tolerance', 100)),
            })
        config['proxy-groups'].append(group)

    base = 'https://testingcf.jsdelivr.net/gh/xmzzzw/my-rulesets@main/clash/'
    config['rules'].append('DST-PORT,123,🎯Direct')
    for domain in ('jsdelivr.net', 'creamdata.xyz'):
        config['rules'].append(f'DOMAIN-SUFFIX,{domain},🎯Direct')

    ai_dedicated = any(g['name'] == 'AI · OpenAI' for g in groups)
    config['rules'].extend(bybit_rules())
    for provider_id, file, policy in rule_sources(ai_dedicated):
        config['rule-providers'][provider_id] = {
            'type': 'http',
            'behavior': 'classical',
            'format': 'text',
            'url': base + file,
            'path': f'./providers/{file}',
            'interval': 86400,
        }
        if file == 'blackmatrix7_TikTok.list':
            for domain in DOUYIN_DIRECT_DOMAINS:
                config['rules'].append(f'DOMAIN-SUFFIX,{domain},🎯Direct')
        config['rules'].append(f'RULE-SET,{provider_id},{policy}')

    config['rules'] += ['GEOIP,CN,🎯Direct,no-resolve', 'MATCH,✈️Final']
    return yaml.dump(config, allow_unicode=True, sort_keys=False, default_flow_style=False)


def auto_output_name(args, protos):
    src = args.input or ''
    name = 'MyAirport'
    match = re.search(r'filename=([^&]+)', src)
    if match:
        name = match.group(1).split('.')[0].split('_')[0]
    elif src.startswith('http'):
        host = re.sub(r'^https?://', '', src).split('/')[0]
        if host:
            name = host.split('.')[0].capitalize()
    else:
        base = os.path.basename(src)
        if base and '.' in base:
            name = base.rsplit('.', 1)[0]

    proto = args.protocol or (max(protos.items(), key=lambda item: item[1])[0] if protos else 'mixed')
    fmt = args.format if args.format in ('surge', 'clash') else 'clash'
    term = 'Surge' if fmt == 'surge' else 'Clash'
    ext = 'conf' if fmt == 'surge' else 'yaml'
    name = re.sub(r'[^A-Za-z0-9._-]', '_', name)
    proto = re.sub(r'[^A-Za-z0-9._-]', '_', proto)
    return f'{name}_{proto}_{term}_MyRules.{ext}'


def main():
    parser = argparse.ArgumentParser(description='my-rulesets 配置转换工具')
    parser.add_argument('--input', required=True, help='输入文件或订阅 URL')
    parser.add_argument('--format', choices=['surge', 'clash', 'auto'], default='auto')
    parser.add_argument('--no-merge-single', action='store_true')
    parser.add_argument('--ai-dedicated', action='store_true', help='仅 AI 默认走首台自建机器，按服务独立选择协议')
    parser.add_argument('--private-proxies', help='从本地 Surge 文件合并私有节点')
    parser.add_argument('--ai-preferences', help='本地 JSON 文件，按 AI 策略组指定初始选项')
    parser.add_argument('--subscription-refresh', action='store_true')
    parser.add_argument('--output')
    parser.add_argument('--protocol')
    args = parser.parse_args()

    if args.subscription_refresh:
        if args.format == 'clash':
            raise ValueError('Subscription refresh requires Surge output')
        source_url = subscription_url(args.input)
        content = read_input(source_url, user_agent='Surge')
        nodes = subscription_proxies(content)
        args.format = 'surge'
    else:
        content = read_input(args.input)
        nodes = parse_proxies(content)
    if not nodes:
        print('未识别到节点，请检查输入格式。')
        return 2

    private_nodes = []
    if args.private_proxies:
        with open(args.private_proxies, encoding='utf-8') as handle:
            private_nodes = parse_proxies(handle.read())
        if not private_nodes or any(not parse_self_hosted_name(n['name']) for n in private_nodes):
            raise ValueError('Invalid private proxy list')
        nodes = private_nodes + nodes
    if len({n['name'] for n in nodes}) != len(nodes):
        raise ValueError('Duplicate node name')

    protos = detect_node_protocols([node['line'] for node in nodes])
    preferences = load_ai_preferences(args.ai_preferences) if args.ai_preferences else None
    groups, by_country, self_nodes = build_policy_groups(
        nodes, not args.no_merge_single, args.ai_dedicated, ai_preferences=preferences)

    print(f'✅ 识别到 {len(nodes)} 个节点，协议分布: {protos}')
    if self_nodes:
        machine_count = len({
            (parse_self_hosted_name(name)['provider'], parse_self_hosted_name(name)['machine'])
            for name in self_nodes
        })
        print(f'   🏠 自建节点: {len(self_nodes)} 个协议节点 / {machine_count} 台机器')

    for country, names in by_country.items():
        if names:
            print(f'   {country}: {len(names)}')

    if args.format == 'auto':
        args.format = 'surge' if is_surge_conf(content) else 'clash'

    rules = build_rules(args.ai_dedicated)
    if args.subscription_refresh:
        output = to_surge_subscription(private_nodes, groups, rules, by_country, source_url)
    elif args.format == 'clash':
        output = to_clash(nodes, groups, rules)
    else:
        output = to_surge(nodes, groups, rules)

    if not args.output:
        args.output = auto_output_name(args, protos)

    # A newly generated profile can contain credentials. Replace atomically with mode 0600.
    with tempfile.NamedTemporaryFile(dir=os.path.dirname(os.path.abspath(args.output)),
                                     mode='w', encoding='utf-8', delete=False) as handle:
        try:
            handle.write(output)
            handle.close()
            os.replace(handle.name, args.output)
        finally:
            if os.path.exists(handle.name):
                os.unlink(handle.name)
    print('✅ 配置已写入。')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        # URL errors and parser exceptions can contain subscription tokens or credentials.
        print(f'转换失败（{type(error).__name__}），请检查输入、协议参数、依赖和输出路径。')
        raise SystemExit(2)

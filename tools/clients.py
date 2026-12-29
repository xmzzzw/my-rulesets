#!/usr/bin/env python3
"""Build extra client profiles from resolved, local native nodes. See CLIENTS.md."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import tempfile

if __package__:
    from . import convert
else:
    import convert


ROOT = Path(__file__).resolve().parents[1]
CLIENTS = ('stash', 'stash-override', 'loon', 'shadowrocket', 'quantumult-x', 'sing-box')
# Keep each client's native credentials and transport options verbatim. Never
# reinterpret e.g. a Surge VLESS line as a Loon VLESS node.
PROTOCOLS = {
    'stash': 'ss ssr vmess vless trojan http socks5 snell hysteria hysteria2 tuic wireguard anytls',
    'loon': 'shadowsocks shadowsocksr http https socks5 vmess vless trojan anytls hysteria2 tuic wireguard',
    'shadowrocket': ('ss ssr shadowsocks shadowsocksr http https socks5 socks5-tls '
                     'vmess vless trojan snell hysteria hysteria2 tuic wireguard anytls'),
    'quantumult-x': 'shadowsocks vmess vless trojan http socks5 anytls',
    'sing-box': 'socks http shadowsocks vmess trojan hysteria vless shadowtls tuic hysteria2 anytls ssh tor naive',
}


def validate(client, name, protocol, private=False):
    if not isinstance(name, str) or not name.strip() or name != name.strip():
        raise ValueError('Invalid label')
    if name.casefold() in {'direct', 'reject', 'proxy', 'reject-drop'}:
        raise ValueError('Reserved label')
    if not protocol or protocol.lower() not in PROTOCOLS[client].split():
        raise ValueError('Unsupported native protocol')
    if private and (not convert.parse_self_hosted_name(name) or convert.PSEUDO_NODE_RE.search(name)):
        raise ValueError('Invalid private node')
    if client in ('loon', 'shadowrocket', 'quantumult-x') and re.search(r'[,;=#\[\]]', name):
        raise ValueError('Unsafe profile label')
    return name


def policies(names, dedicated, preferences):
    nodes = [{'name': n} for n in names]
    return convert.build_policy_groups(nodes, ai_dedicated=dedicated, ai_preferences=preferences)[0]


def rule_blocks(dedicated):
    """Keep the exact order, including inline overrides, of the core renderer."""
    sources = {filename: key for key, filename, _ in convert.rule_sources(dedicated)}
    # These clients expand portable rules, not Surge-specific logical syntax.
    for line in convert.build_rules(dedicated, surge_specific=False):
        parts = line.split(',')
        if parts[0] == 'RULE-SET':
            url, policy = parts[1:3]
            base, filename = url.rsplit('/', 1)
            # Portable exporters keep the original domain-only OpenAI source.
            folder = '/' if filename == 'AI_OpenAI.list' else '/clash/'
            yield sources[filename], policy, base + folder + filename
        else:
            yield None, parts[-1], ','.join(parts[:-1])


def expanded_rules(dedicated, directory):
    """Turn a repository rule into syntax-independent (kind,value,policy,flags)."""
    for provider, policy, source in rule_blocks(dedicated):
        if provider:
            folder = '' if provider == 'ai_OpenAI' else directory
            path = ROOT / folder / source.rsplit('/', 1)[1]
            lines = path.read_text(encoding='utf-8-sig').splitlines()
        else:
            lines = [source]
        for raw in lines:
            line = raw.strip()
            if not line or line.startswith(('#', ';', '//')):
                continue
            parts = line.split(',')
            if parts == ['FINAL']:
                yield 'FINAL', '', policy, []
            else:
                if len(parts) < 2 or parts[2:] not in ([], ['no-resolve']):
                    raise ValueError('Unsupported rule format')
                yield parts[0], parts[1], policy, parts[2:]


def dynamic_stash_regions(groups):
    """Stash 5.1+: resolve airport members from the refreshed subscription."""
    other = '🌍 其他地区'
    regions = {}
    for group in groups:
        if group['type'] != 'url-test' or group['name'].startswith(('🏠', '🖥')):
            continue
        country = group['name'].removesuffix('-自动')
        if country == other:
            continue
        flag, _, label = country.partition(' ')
        tokens = [flag] + ['印度([^尼]|$)' if cn == '印度' else cn
                           for cn, full in convert.CN_NAME_MAP.items() if full.endswith(' ' + label)]
        tokens += [r'(^|[^A-Za-z0-9_])' + code + r'([^A-Za-z0-9_]|$)'
                   for code, full in convert.COUNTRY_MAP.items() if full.endswith(' ' + label)]
        regions[country] = '|'.join(tokens)
    # exclude-filter also applies to statically listed members, including
    # the group's own url-test. Do not filter that helper out.
    identifier = r'[A-Za-z0-9][A-Za-z0-9._-]*'
    private = rf'^{identifier}\s*\|\s*{identifier}\s*\|\s*(' + '|'.join(sorted(convert.SELF_PROTOCOL_LABELS)) + r')(\s|$)'
    exclude = '(?i)' + convert.PSEUDO_NODE_RE.pattern + '|' + private
    for group in groups:
        country = group['name'].removesuffix('-自动')
        if country not in regions and country != other:
            continue
        group['include-all-proxies'] = True
        group['exclude-filter'] = exclude
        if country == other:
            if regions:
                group['exclude-filter'] += '|' + '|'.join(regions.values())
        else:
            group['filter'] = '(?i)' + regions[country]
        if group['type'] == 'select':
            group['proxies'] = [country + '-自动']
        else:
            del group['proxies']


def stash(source, private, dedicated, preferences, overlay):
    import yaml

    base = yaml.safe_load(source)
    side = yaml.safe_load(private) if private is not None else {'proxies': []}
    if base.get('proxy-providers') or side.get('proxy-providers'):
        raise ValueError('Resolve providers first')
    base_nodes = base['proxies']
    extra = side['proxies']
    if not base_nodes or (private is not None and not extra):
        raise ValueError('Empty proxy list')
    names = [validate('stash', item['name'], item['type'], is_private)
             for entries, is_private in ((extra, True), (base_nodes, False)) for item in entries]
    groups = policies(names, dedicated, preferences)
    providers, rules = {}, []
    for provider, policy, source_rule in rule_blocks(dedicated):
        if provider:
            providers[provider] = {'behavior': 'classical', 'format': 'text',
                                   'url': source_rule, 'interval': 86400}
            rules.append(f'RULE-SET,{provider},{policy}')
        else:
            value = source_rule.replace('DEST-PORT,', 'DST-PORT,').replace('FINAL', 'MATCH')
            rules.append(f'{value},{policy}' + (',no-resolve' if value == 'GEOIP,CN' else ''))
    profile = {} if overlay else base
    if not overlay or extra:
        # Stash prepends an override's array to the base array. Never embed
        # subscription nodes in the overlay, or they'd survive after removal.
        profile['proxies'] = extra if overlay else extra + base_nodes
    profile['proxy-groups'] = [
        {('proxies' if key == 'members' else key): value for key, value in group.items()
         if key != 'default-selected'}
        for group in groups
    ]
    if overlay:
        dynamic_stash_regions(profile['proxy-groups'])
    profile.update({'mode': 'rule', 'rules': rules, 'rule-providers': providers})
    rendered = yaml.safe_dump(profile, allow_unicode=True, sort_keys=False, width=4096)
    if overlay:
        rendered = re.sub(r'^(proxy-groups|rules|rule-providers):$', r'\1: #!replace',
                          rendered, flags=re.MULTILINE)
    return rendered


def sections(text):
    """Read without evaluating or interpolating native profile lines."""
    result, current = {'': []}, ''
    for line in text.splitlines():
        if line.lstrip().lower().startswith(('#!managed', '#!include')):
            raise ValueError('Use resolved local nodes')
        match = re.fullmatch(r'\[([^\]]+)\]', line.strip())
        if match:
            current = match[1].lower()
            if current in result:
                raise ValueError('Duplicate section')
            result[current] = []
        else:
            result[current].append(line)
    return result


def active(lines):
    return [s for s in lines if s.strip() and not s.lstrip().startswith(('#', ';', '//'))]


def ini_nodes(profile, client, private):
    qx = client == 'quantumult-x'
    for name in ('server_remote', 'filter_remote', 'remote proxy', 'remote rule'):
        if active(profile.get(name, [])):
            raise ValueError('Use resolved local nodes without remote profiles')
    lines = active(profile['server_local' if qx else 'proxy'])
    if not lines:
        raise ValueError('Empty proxy list')
    for line in lines:
        lhs, sep, rhs = line.partition('=')
        if not sep or ',' not in rhs:
            raise ValueError('Invalid native proxy')
        if qx:
            tags = re.findall(r',\s*tag\s*=\s*([^,]+)', rhs, re.IGNORECASE)
            if len(tags) != 1:
                raise ValueError('Each server needs a unique tag')
            name, protocol = tags[0].strip(), lhs.strip()
        else:
            name, protocol = lhs.strip(), rhs.split(',', 1)[0].strip()
        yield validate(client, name, protocol, private), line


def ini_groups(groups, qx):
    for group in groups:
        members = group['members']
        auto = group['type'] == 'url-test'
        if qx:
            members = [x.lower() if x in ('DIRECT', 'REJECT') else x for x in members]
            kind = 'url-latency-benchmark' if auto else 'static'
            line = f"{kind} = {group['name']}, " + ', '.join(members)
            if auto:
                line += f", check-interval={group['interval']}, tolerance={group['tolerance']}"
        else:
            line = f"{group['name']} = {group['type']}, " + ', '.join(members)
            if auto:
                line += f", url={group['url']}, interval={group['interval']}, tolerance={group['tolerance']}"
        yield line


def ini_rules(client, dedicated, omitted):
    qx_map = {'DOMAIN': 'host', 'DOMAIN-SUFFIX': 'host-suffix', 'DOMAIN-KEYWORD': 'host-keyword',
              'IP-CIDR': 'ip-cidr', 'IP-CIDR6': 'ip6-cidr', 'IP-ASN': 'ip-asn',
              'GEOIP': 'geoip', 'USER-AGENT': 'user-agent', 'FINAL': 'final'}
    for kind, value, policy, flags in expanded_rules(dedicated, ''):
        if kind == 'PROCESS-NAME' or (client == 'quantumult-x' and kind == 'DEST-PORT'):
            omitted[kind] += 1
            continue
        if client == 'quantumult-x':
            kind, flags = qx_map[kind], []
        elif client == 'shadowrocket':
            kind = {'DEST-PORT': 'DST-PORT', 'IP-CIDR6': 'IP-CIDR'}.get(kind, kind)
        yield ','.join([kind] + ([value] if value else []) + [policy] + flags)


def ini(client, source, private, dedicated, preferences, omitted):
    qx = client == 'quantumult-x'
    profile = sections(source)
    headings = {s.strip()[1:-1].lower(): s.strip() for s in source.splitlines()
                if re.fullmatch(r'\[[^\]]+\]', s.strip())}
    extra = list(ini_nodes(sections(private), client, True)) if private is not None else []
    all_nodes = extra + list(ini_nodes(profile, client, False))
    groups = policies([name for name, _ in all_nodes], dedicated, preferences)
    proxy, group, rules = (('server_local', 'policy', 'filter_local') if qx else
                           ('proxy', 'proxy group', 'rule'))
    if qx and not any(re.match(r'\s*server_check_url\s*=', s, re.I) for s in profile.get('general', [])):
        profile.setdefault('general', []).append('server_check_url = ' + convert.TEST_URL)
    profile[proxy] = [s for _, s in extra] + profile[proxy]
    profile[group] = list(ini_groups(groups, qx))
    profile[rules] = list(ini_rules(client, dedicated, omitted))
    out = []
    for key, lines in profile.items():
        if key:
            out.append(headings.get(key, '[' + (key if qx else key.title()) + ']'))
        out.extend(lines)
    return '\n'.join(out) + '\n'


def sing_rules(dedicated, omitted):
    # Each key is a distinct match family. Combining process and domain fields
    # in one sing-box rule would require BOTH and lose all domain-only hits.
    fields = {'DOMAIN': 'domain', 'DOMAIN-SUFFIX': 'domain_suffix',
              'DOMAIN-KEYWORD': 'domain_keyword', 'IP-CIDR': 'ip_cidr',
              'IP-CIDR6': 'ip_cidr', 'PROCESS-NAME': 'process_name',
              'DEST-PORT': 'port', 'GEOIP': 'rule_set'}
    result = []
    for kind, value, policy, _ in expanded_rules(dedicated, 'clash'):
        if kind == 'FINAL':
            return result, policy
        if kind == 'IP-ASN':
            omitted[kind] += 1
            continue
        field = fields[kind]
        if field == 'port':
            value = int(value)
        if field == 'rule_set':
            value = 'geoip-' + value.lower()
        if result and result[-1]['outbound'] == policy and field in result[-1]:
            result[-1][field].append(value)
        else:
            result.append({field: [value], 'action': 'route', 'outbound': policy})
    raise ValueError('Missing final rule')


def sing_box(source, private, dedicated, preferences, omitted):
    profile = json.loads(source)
    extra = json.loads(private)['outbounds'] if private is not None else []
    if private is not None and not extra:
        raise ValueError('Empty private list')
    nodes, names, direct = [], [], None
    for entries, is_private in ((extra, True), (profile['outbounds'], False)):
        before = len(nodes)
        for native in entries:
            name, protocol = native['tag'], native['type']
            if not is_private and protocol in ('selector', 'urltest'):
                continue
            if not is_private and protocol == 'direct':
                if direct is not None:
                    raise ValueError('Ambiguous direct outbound')
                direct = native
                continue
            names.append(validate('sing-box', name, protocol, is_private))
            nodes.append(native)
        if not is_private and before == len(nodes):
            raise ValueError('No resolved base outbounds')
    direct = direct or {'type': 'direct', 'tag': 'DIRECT'}
    groups = policies(names, dedicated, preferences)
    if direct['tag'] in names + [g['name'] for g in groups]:
        raise ValueError('Duplicate direct outbound tag')
    mapped = []
    for group in groups:
        if 'REJECT' in group['members']:
            # New sing-box has a reject action but no reject outbound for a selector.
            raise ValueError('No airport for the dedicated profile')
        members = [direct['tag'] if m == 'DIRECT' else m for m in group['members']]
        out = {'tag': group['name'], 'outbounds': members}
        if group['type'] == 'select':
            initial = group.get('default-selected', group['members'][0])
            out.update(type='selector', default=direct['tag'] if initial == 'DIRECT' else initial)
        else:
            out.update(type='urltest', url=group['url'], interval=f"{group['interval']}s",
                       tolerance=group['tolerance'])
        mapped.append(out)
    profile['outbounds'] = mapped + nodes + [direct]
    route = profile.setdefault('route', {})
    rules, route['final'] = sing_rules(dedicated, omitted)
    route['rules'] = [r for r in route.get('rules', []) if r.get('action') in ('sniff', 'hijack-dns')] + rules
    sets = route.setdefault('rule_set', [])
    if not any(s['tag'] == 'geoip-cn' for s in sets):
        sets.append({'tag': 'geoip-cn', 'type': 'remote', 'format': 'binary',
                     'url': 'https://raw.githubusercontent.com/SagerNet/sing-geoip/rule-set/geoip-cn.srs',
                     'http_client': {}, 'update_interval': '24h'})
    return json.dumps(profile, ensure_ascii=False, indent=2) + '\n'


def render(client, source, private=None, dedicated=False, preferences=None):
    omitted = Counter()
    if client in ('stash', 'stash-override'):
        result = stash(source, private, dedicated, preferences, client == 'stash-override')
    elif client == 'sing-box':
        result = sing_box(source, private, dedicated, preferences, omitted)
    elif client in CLIENTS:
        result = ini(client, source, private, dedicated, preferences, omitted)
    else:
        raise ValueError('Unknown client')
    return result, omitted


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--client', required=True, choices=CLIENTS)
    p.add_argument('--input', required=True, type=Path)
    p.add_argument('--private-proxies', type=Path)
    p.add_argument('--ai-preferences', type=Path)
    p.add_argument('--ai-dedicated', action='store_true')
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    output = args.output
    if output.is_symlink() or any(path and path.resolve() == output.resolve()
                                  for path in (args.input, args.private_proxies, args.ai_preferences)):
        raise ValueError('Output must be a separate file')
    preferences = convert.load_ai_preferences(args.ai_preferences) if args.ai_preferences else None
    rendered, omitted = render(args.client, args.input.read_text(encoding='utf-8-sig'),
                               args.private_proxies.read_text(encoding='utf-8-sig') if args.private_proxies else None,
                               args.ai_dedicated, preferences)
    with tempfile.NamedTemporaryFile(dir=output.parent, mode='w', encoding='utf-8', delete=False) as tmp:
        try:
            tmp.write(rendered)
            tmp.close()
            os.replace(tmp.name, output)
        finally:
            if os.path.exists(tmp.name):
                os.unlink(tmp.name)
    if omitted:
        print('客户端不映射的规则类型及条数', dict(omitted))
    print('已生成本地配置。源节点更名、增减时须用刷新后的原文件重新生成。')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Parser exceptions and native profiles can contain transport secrets.
        print(f'生成失败（{type(error).__name__}），请检查原生节点、偏好和依赖。')
        raise SystemExit(2)

#!/usr/bin/env python3
"""Build a private, local JS override for clients without a separate merge stage."""

import argparse
import json
import os
from pathlib import Path
import tempfile

if __package__:
    from . import convert
else:
    import convert

ROOT = Path(__file__).resolve().parents[1]


def private_nodes(path):
    text = path.read_text(encoding='utf-8')
    try:
        document = json.loads(text)
    except json.JSONDecodeError:
        import yaml
        document = yaml.safe_load(text)
    nodes = document['proxies']
    if not isinstance(nodes, list) or not nodes:
        raise ValueError('Expected private proxy list')
    seen = set()
    for node in nodes:
        name = node['name']
        if (not convert.parse_self_hosted_name(name) or convert.PSEUDO_NODE_RE.search(name)
                or name in seen or not node.get('type') or not node.get('server')
                or not 0 < int(node['port']) <= 65535):
            raise ValueError('Invalid private proxy')
        seen.add(name)
    return nodes


def bundle(private, output, preferences=None):
    destination = output.resolve()
    if (ROOT in destination.parents or any((p / '.git').exists() for p in destination.parents)
            or destination in {private.resolve(), preferences and preferences.resolve()}
            or output.is_symlink() or destination.suffix != '.js'):
        raise ValueError('Choose a private JS file outside all repositories')
    prefs = convert.load_ai_preferences(preferences) if preferences else {}
    allowed = {'AI', *(f'AI · {svc}' for svc in convert.AI_SERVICES)}
    if any(k not in allowed or not isinstance(v, str) or not v for k, v in prefs.items()):
        raise ValueError('Invalid AI preferences')
    local = {'privateProxies': private_nodes(private), 'aiPreferences': prefs,
             'aiDedicated': True, 'requireAirport': True}
    source = (ROOT / 'overwrite_script.js').read_text(encoding='utf-8')
    signature = 'function main(config, profileName) {'
    if source.count(signature) != 1:
        raise ValueError('Unknown JS entry point')
    # Pass structured data only, not executable JavaScript fragments or URLs.
    encoded = json.dumps(json.dumps(local, allow_nan=False, separators=(',', ':')))
    generated = source.replace(signature, signature + '\n  profileName = JSON.parse(' + encoded + ');')
    with tempfile.NamedTemporaryFile(dir=destination.parent, mode='w', encoding='utf-8',
                                     delete=False) as handle:
        try:
            handle.write('// PRIVATE: contains local proxy credentials. Never upload.\n')
            handle.write(generated)
            handle.close()
            os.replace(handle.name, destination)
        finally:
            if os.path.exists(handle.name):
                os.unlink(handle.name)


def main():
    parser = argparse.ArgumentParser(description='为本机生成含私有节点的覆写脚本，请勿上传或云同步')
    parser.add_argument('--private-proxies', type=Path, required=True)
    parser.add_argument('--ai-preferences', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        bundle(args.private_proxies, args.output, args.ai_preferences)
    except Exception as error:
        parser.exit(2, f'覆写生成失败（{type(error).__name__}）。请检查配置、依赖和本地输出路径。\n')


if __name__ == '__main__':
    main()

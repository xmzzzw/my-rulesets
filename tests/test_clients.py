"""Synthetic native inputs only. No subscription access or live reload."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools import clients, convert

try:
    import yaml
except ImportError:
    yaml = None


ROOT = Path(__file__).resolve().parents[1]
BASE = ['香港 01', '香港 02', '日本 01']
VPS = ['DMIT | LAX-01 | Trojan', 'Lisa | TYO-01 | Trojan']
MACHINE = '🖥 DMIT · LAX-01'
SECOND = '🖥 Lisa · TYO-01'
PREFS = {'AI': SECOND, 'AI · Claude': VPS[0]}


def native(target, names):
    if target == 'quantumult-x':
        return '[server_local]\n' + ''.join(
            f'trojan=192.0.2.3:443, password=test, over-tls=true, tag={name}\n' for name in names)
    if target == 'sing-box':
        return json.dumps({
            'outbounds': [dict(type='trojan', tag=name, server='192.0.2.3',
                               server_port=443, password='test') for name in names],
            'route': {'rules': [{'action': 'sniff'}]},
        })
    if target.startswith('stash'):
        return json.dumps({
            'proxies': [dict(type='trojan', name=name, server='192.0.2.3',
                             port=443, password='test') for name in names],
            'dns': {'enable': True},
        })
    return '[Proxy]\n' + ''.join(
        f'{name} = Trojan,192.0.2.3,443,"test"\n' for name in names)


def preview(client, names=BASE):
    return clients.render(client, native(client, names), native(client, VPS), True, PREFS)


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.expected = convert.build_policy_groups([{'name': n} for n in VPS + BASE],
                                                    ai_dedicated=True, ai_preferences=PREFS)[0]

    def test_region_order_in_exported_menus(self):
        names = ["新加坡 03", "新加坡 02", "新加坡 01", "日本 01", "日本 02", *BASE[:2]]
        regions = ["🇭🇰 香港", "🇯🇵 日本", "🇸🇬 新加坡"]
        tail = [name for region in regions for name in (region, region + "-自动")]
        targets = ["loon", "shadowrocket", "quantumult-x", "sing-box"]
        if yaml:
            targets.extend(["stash", "stash-override"])
        for client in targets:
            with self.subTest(client=client):
                rendered, _ = preview(client, names)
                if client.startswith("stash"):
                    groups = yaml.safe_load(rendered)["proxy-groups"]
                    labels = [g["name"] for g in groups]
                    routes = groups[0]["proxies"]
                elif client == "sing-box":
                    groups = [g for g in json.loads(rendered)["outbounds"] if "outbounds" in g]
                    labels = [g["tag"] for g in groups]
                    routes = groups[0]["outbounds"]
                else:
                    qx = client == "quantumult-x"
                    groups = clients.sections(rendered)["policy" if qx else "proxy group"]
                    pairs = [line.split(" = ", 1) for line in groups]
                    labels = [rhs.split(", ")[0] if qx else lhs for lhs, rhs in pairs]
                    routes = pairs[0][1].split(", ")[1:]
                self.assertEqual(labels[-len(tail):], tail)
                self.assertEqual(routes[:3], regions)

    def test_ini_order_rules_and_refresh(self):
        for client in ('loon', 'shadowrocket', 'quantumult-x'):
            with self.subTest(client=client):
                qx = client == 'quantumult-x'
                result, skipped = preview(client)
                data = clients.sections(result)
                lines = data['policy' if qx else 'proxy group']
                self.assertEqual(len(lines), len(self.expected))
                for line, group in zip(lines, self.expected):
                    lhs, rhs = line.split(' = ', 1)
                    first, *members = rhs.split(', ')
                    self.assertEqual(first if qx else lhs, group['name'])
                    expected = group['members']
                    if qx:
                        expected = [m.lower() if m in ('DIRECT', 'REJECT') else m for m in expected]
                    self.assertEqual(members[:len(expected)], expected)
                self.assertIn('PROCESS-NAME', skipped)
                rules = data['filter_local' if qx else 'rule']
                if qx:
                    self.assertIn('DEST-PORT', skipped)
                    self.assertTrue(any(line.startswith('ip6-cidr,') for line in rules))
                else:
                    port_kind = 'DEST-PORT' if client == 'loon' else 'DST-PORT'
                    self.assertEqual(rules[0], port_kind + ',123,🎯Direct')
                dns = 'host-suffix' if qx else 'DOMAIN-SUFFIX'
                self.assertLess(rules.index(dns + ',gemini.google.com,AI · Gemini'),
                                rules.index(dns + ',google.com,Google'))
                self.assertEqual(rules[-1], ('final' if qx else 'FINAL') + ',✈️Final')
                updated, _ = preview(client, ['日本 01', '日本 02'])
                self.assertNotIn('香港 02', updated)
                self.assertIn('日本 02', updated)
                self.assertIn(VPS[0], updated)
                self.assertIn(SECOND, updated)

    @unittest.skipUnless(yaml, 'PyYAML required for Stash tests')
    def test_stash_and_dynamic_override(self):
        full, omissions = preview('stash')
        self.assertFalse(omissions)
        profile = yaml.safe_load(full)
        self.assertTrue(profile['dns']['enable'])
        self.assertEqual([p['name'] for p in profile['proxies']], VPS + BASE)
        self.assertEqual([(g['name'], g['proxies']) for g in profile['proxy-groups']],
                         [(g['name'], g['members']) for g in self.expected])
        text, _ = preview('stash-override')
        self.assertEqual(text.count('#!replace'), 3)
        overlay = yaml.safe_load(text)
        self.assertEqual([p['name'] for p in overlay['proxies']], VPS)
        self.assertNotIn('dns', overlay)
        self.assertNotIn('香港 01', text)
        self.assertEqual(len(overlay['rule-providers']), 38)
        self.assertEqual(overlay['rules'][:2], ['DST-PORT,123,🎯Direct', 'DOMAIN-SUFFIX,jsdelivr.net,🎯Direct'])
        self.assertEqual(overlay['rules'][-1], 'MATCH,✈️Final')
        self.assertIn('RULE-SET,ai_Claude,AI · Claude', overlay['rules'])
        groups = {g['name']: g for g in overlay['proxy-groups']}
        self.assertEqual(groups['AI · Claude']['proxies'][:2], ['Proxies', VPS[0]])
        self.assertTrue(all('default-selected' not in g for g in groups.values()))
        self.assertEqual(groups['🇭🇰 香港']['proxies'], ['🇭🇰 香港-自动'])
        hk, other = groups['🇭🇰 香港-自动'], groups['🌍 其他地区-自动']
        self.assertTrue(hk['include-all-proxies'])
        self.assertNotIn('proxies', hk)
        self.assertRegex('HK 04', hk['filter'])
        self.assertRegex('HK | HK01 | Trojan', hk['exclude-filter'])
        self.assertRegex('香港 05', other['exclude-filter'])
        self.assertNotRegex('日本 01', other['exclude-filter'])
        self.assertFalse(groups[MACHINE].get('include-all-proxies'))
        minimal, _ = clients.render('stash-override', native('stash', BASE))
        self.assertNotIn('proxies', yaml.safe_load(minimal))
        self.assertNotIn('password:', minimal)
        self.assertEqual(len(yaml.safe_load(minimal)['rule-providers']), 32)

    def test_sing_box(self):
        rendered, skipped = preview('sing-box')
        cfg = json.loads(rendered)
        self.assertEqual(skipped, {'IP-ASN': 2})
        self.assertEqual([(g['tag'], g['outbounds']) for g in cfg['outbounds'] if 'outbounds' in g],
                         [(g['name'], g['members']) for g in self.expected])
        self.assertEqual(cfg['route']['rules'][0], {'action': 'sniff'})
        self.assertEqual(cfg['route']['rules'][1]['port'], [123])
        self.assertEqual(cfg['route']['rules'][-1]['rule_set'], ['geoip-cn'])
        self.assertEqual(cfg['route']['final'], '✈️Final')
        self.assertEqual(cfg['outbounds'][1]['default'], SECOND)
        selectors = {g['tag']: g for g in cfg['outbounds'] if g['type'] == 'selector'}
        self.assertEqual(selectors['AI']['outbounds'][0], 'Proxies')
        self.assertEqual(selectors['AI · Claude']['default'], VPS[0])
        self.assertEqual(selectors['🎯Direct']['default'], selectors['🎯Direct']['outbounds'][1])
        self.assertTrue(any('openai.com' in r.get('domain_suffix', [])
                            and r['outbound'] == 'AI · OpenAI' for r in cfg['route']['rules']))
        if shutil.which('sing-box'):
            with tempfile.TemporaryDirectory() as tmp:
                profile = Path(tmp) / 'config.json'
                profile.write_text(rendered)
                subprocess.run(['sing-box', 'check', '-c', profile], cwd=tmp, check=True,
                               capture_output=True, timeout=15)

    def test_refuse_missing_or_unresolved_nodes(self):
        with self.assertRaises(ValueError):
            clients.render('loon', native('loon', BASE) + '[Remote Proxy]\nexample\n')
        with self.assertRaises(ValueError):
            clients.render('quantumult-x', native('quantumult-x', BASE * 2))
        with self.assertRaises(ValueError):
            clients.render('shadowrocket', native('shadowrocket', ['香港 01, IP']))
        with self.assertRaises(ValueError):
            clients.render('sing-box', native('sing-box', VPS), dedicated=True)
        with self.assertRaises(ValueError):
            clients.render('loon', native('loon', BASE), native('loon', BASE))
        with self.assertRaises(ValueError):
            clients.render('loon', native('loon', BASE), dedicated=True, preferences=PREFS)

    def test_atomic_output_and_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / 'base', Path(tmp) / 'new'
            cmd = [sys.executable, 'tools/clients.py', '--client', 'loon', '--input', src, '--output', out]
            src.write_text(native('loon', BASE))
            subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True)
            self.assertEqual(out.stat().st_mode & 0o777, 0o600)
            good = out.read_bytes()
            src.write_text('[Proxy]\nLabel = unsupported,DO-NOT-ECHO\n')
            failure = subprocess.run(cmd, cwd=ROOT, capture_output=True)
            self.assertNotEqual(failure.returncode, 0)
            self.assertNotIn(b'DO-NOT-ECHO', failure.stdout + failure.stderr)
            self.assertEqual(out.read_bytes(), good)
            src.write_text(native('loon', BASE))
            same = subprocess.run(cmd[:-1] + [src], cwd=ROOT, capture_output=True)
            self.assertNotEqual(same.returncode, 0)
            self.assertEqual(src.read_text(), native('loon', BASE))


if __name__ == '__main__':
    unittest.main()

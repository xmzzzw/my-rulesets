import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from tools import surge_managed as sm


def airport(names):
    return '[Proxy]\n' + '\n'.join(
        n+' = trojan, demo.invalid, 443, password=demo' for n in names
    ) + '\n[Proxy Group]\nAI = select, DIRECT\n[Rule]\nFINAL,DIRECT\n'


BASE = '[General]\nloglevel = notify\n[Proxy]\n#!include https://example.org/sub\n[Rule]\nFINAL,DIRECT'
OWN = '[Proxy]\nCloud | US-01 | Trojan = trojan, 192.0.2.1, 443, password=example\n[Rule]\nIP-CIDR,192.0.2.1/32,DIRECT,no-resolve'
OPTIONS = dict(protocol='trojan', minimum=2, local='http://127.0.0.1:32190/fixture')
GOOD = airport(['HK 1','HK 2','US 2'])


class ManagedTests(unittest.TestCase):
    def test_mixed_ip_set_does_not_force_dns_before_ai(self):
        rules = sm.convert.build_rules(True)
        mixed = next(i for i, r in enumerate(rules) if '/nexitallyy_Extra_CN_3.list,' in r)
        ai = next(i for i, r in enumerate(rules) if '/AI_OpenAI.list,' in r)
        self.assertLess(mixed, ai)
        self.assertIn(',no-resolve,', rules[mixed])
        self.assertIn('/surge/AI_OpenAI.list,AI · OpenAI,no-resolve,', rules[ai])
        self.assertEqual(sum(',no-resolve,' in r for r in rules), 3)
        self.assertEqual(sum(',no-resolve,' in r for r in sm.convert.build_rules()), 1)

    def test_native_download_uses_verified_inline_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            check = mock.Mock()
            manifest = sm.stage(root, 'a', OPTIONS, GOOD, BASE, OWN, validator=check)[0]
            data = sm.managed_body(manifest, root, validator=check)
            self.assertEqual(check.call_count, 2)
            self.assertEqual(manifest.splitlines()[0], data.splitlines()[0])
            self.assertNotIn(b'#!include', data)
            self.assertNotIn(b'example.org/sub', data)
            self.assertIn(b'password=demo', data)
            self.assertIn(b'AI_Coding.list', data)
            next(root.glob('*.dconf')).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                sm.managed_body(manifest, root, validator=check)

    @mock.patch.object(sm.subprocess, 'run')
    def test_local_client_is_verified(self, run):
        client = ('127.0.0.1', 32601)
        server = 32190
        connected = mock.Mock(stdout='p100\nfn\nn127.0.0.1:32601->127.0.0.1:32190\n')
        app = mock.Mock(stdout='/Applications/Surge.app/Contents/MacOS/Surge\n')
        run.side_effect = [connected, app, connected, mock.Mock(stdout='/tmp/Surge'),
                           connected, sm.subprocess.TimeoutExpired('lsof', 4)]
        self.assertFalse(sm.surge_peer(('192.0.2.1', 32601), server))
        self.assertTrue(sm.surge_peer(client, server))
        self.assertFalse(sm.surge_peer(client, server))
        self.assertFalse(sm.surge_peer(('127.0.0.1', 32600), server))
        self.assertFalse(sm.surge_peer(client, server))

    def test_rebuild(self):
        new = airport(['HK 1', 'HK 3', 'JP 2', 'JP 3'])
        text, _, count, _ = sm.render(BASE, new, OWN, OPTIONS)
        self.assertEqual(count, 4)
        self.assertNotIn('HK 2', text)
        self.assertNotIn('US 2', text)
        self.assertIn('🇯🇵 日本 = select', text)
        self.assertIn('AI · Claude = select, Proxies, AI, 🖥 Cloud · US-01', text)
        self.assertEqual(text.count('RULE-SET,'), 45)
        self.assertNotIn('FINAL,DIRECT', text)
        self.assertNotIn('AI = select, DIRECT', text)
        self.assertNotIn('https://example.org/sub', text)
        self.assertIn('IP-CIDR,192.0.2.1/32,DIRECT,no-resolve', text)
        self.assertIn('loglevel = notify', text)
        self.assertTrue(next(l for l in text.splitlines() if l.startswith('Netflix =')).endswith('🖥 Cloud · US-01'))

    def test_bad_refresh_keeps_old(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            f = root / 'current.conf'
            old = sm.stage(root, 'local', OPTIONS, GOOD, BASE, OWN, validator=lambda _: None)[0]
            self.assertNotIn(b'password=', old)
            self.assertNotIn(b'demo.invalid', old)
            sm.atomic(f, old)
            keep = {p.name:p.read_bytes() for p in root.iterdir()}
            for raw in ['', '<html>closed</html>', 'temporarily disabled',
                        airport(['JP 9']), airport(['HK 1','HK 1']), airport(['HK 1','test | LA | HY2']),
                        GOOD.replace('trojan,', 'anytls,'), GOOD.replace('443', '0'),
                        GOOD.replace('password=demo',''), GOOD.replace('HK 1','Netflix')]:
                with self.assertRaises(ValueError):
                    sm.stage(root, 'local', OPTIONS, raw, BASE, OWN, validator=lambda _: None)
            self.assertEqual(keep, {p.name:p.read_bytes() for p in root.iterdir()})
            def broken(_):
                raise ValueError()
            with self.assertRaises(ValueError):
                sm.stage(root, 'local', OPTIONS, airport(['US 1','US 2']), BASE, OWN, validator=broken)
            for name, data in keep.items():
                self.assertEqual((root/name).read_bytes(), data)
                self.assertEqual((root/name).stat().st_mode & 0o777,0o600)
            self.assertEqual(len(list(root.glob('*.conf'))),1)

    def test_pins_change(self):
        pref={'AI · Claude':'Cloud | US-01 | Trojan'}
        cfg=dict(OPTIONS,pins={'Google':'HK 2'})
        text=sm.render(BASE,GOOD,OWN,cfg,pref)[0]
        self.assertIn('AI · Claude = select, Proxies, Cloud | US-01 | Trojan, AI',text)
        self.assertIn('HK 2',next(l for l in text.splitlines() if l.startswith('Google =')))
        text=sm.render(BASE,airport(['JP 1','JP 2']),OWN,cfg,pref)[0]
        self.assertNotIn('HK 2',text)

    @unittest.skipUnless(Path(sm.CLI).is_file(), 'Surge Mac CLI not installed')
    def test_real_checker(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = sm.stage(Path(directory), 'demo', OPTIONS, GOOD, BASE, OWN)[0]
            sm.managed_body(manifest, Path(directory))

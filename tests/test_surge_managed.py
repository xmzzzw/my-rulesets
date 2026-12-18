import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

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
    def test_rebuild(self):
        new = airport(['HK 1', 'HK 3', 'JP 2', 'JP 3'])
        text, _, count, _ = sm.render(BASE, new, OWN, OPTIONS)
        self.assertEqual(count, 4)
        self.assertNotIn('HK 2', text)
        self.assertNotIn('US 2', text)
        self.assertIn('🇯🇵 日本 = select', text)
        self.assertIn('AI · Claude = select, AI, 🖥 Cloud · US-01', text)
        self.assertEqual(text.count('RULE-SET,'), 38)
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
        self.assertIn('AI · Claude = select, Cloud | US-01 | Trojan, AI',text)
        self.assertIn('HK 2',next(l for l in text.splitlines() if l.startswith('Google =')))
        text=sm.render(BASE,airport(['JP 1','JP 2']),OWN,cfg,pref)[0]
        self.assertNotIn('HK 2',text)

    @unittest.skipUnless(Path(sm.CLI).is_file(), 'Surge Mac CLI not installed')
    def test_real_checker(self):
        with tempfile.TemporaryDirectory() as directory:
            sm.stage(Path(directory), 'demo', OPTIONS, GOOD, BASE, OWN)

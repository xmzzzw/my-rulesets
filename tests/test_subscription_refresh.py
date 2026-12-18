"""Synthetic Surge overlays. No network, running profile or real subscription is used."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import convert


URL = 'https://example.invalid/sub?param=fake&format=surge'
PRIVATE = '[Proxy]\nDemo | US | Trojan = trojan, 192.0.2.1, 443, password=fixture'
AIRPORT = '[Proxy]\n' + '\n'.join(
    name + ' = trojan, 192.0.2.2, 443, password=test'
    for name in ('香港 01', 'HK 02', 'JP 01', 'JP 02', 'US 01', 'Expire: 2050')
)
SURGE = shutil.which('surge-cli') or '/Applications/Surge.app/Contents/Applications/surge-cli'


class SubscriptionRefreshTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        root = Path(self.work.name)
        self.output = root / 'sample.conf'
        self.airport = root / 'airport.dconf'
        self.airport.write_text(AIRPORT)
        private, input_url, preferences = root / 'local.conf', root / 'source', root / 'ai.json'
        private.write_text(PRIVATE)
        input_url.write_text(URL + '\n')
        preferences.write_text(json.dumps({'AI · Gemini': '🇯🇵 日本'}))
        self.command = ['convert.py', '--input', '@' + str(input_url),
                        '--subscription-refresh', '--ai-dedicated',
                        '--private-proxies', str(private), '--output', str(self.output),
                        '--ai-preferences', str(preferences)]

    def generate(self, contents=AIRPORT):
        with patch.object(sys, 'argv', self.command), patch('builtins.print') as log, \
                patch.object(convert, 'read_input', return_value=contents) as read:
            self.assertEqual(convert.main(), 0)
            read.assert_called_once_with(URL, user_agent='Surge')
            self.assertNotIn(URL, str(log.call_args_list))
        return self.output.read_text()

    def test_overlay_does_not_pin_subscription_names(self):
        out = self.generate()
        self.assertEqual(out.count('#!include ' + URL), 1)
        self.assertEqual(out.count('192.0.2.1'), 1)
        self.assertNotIn('192.0.2.2', out)
        self.assertNotIn('HK 02', out)
        self.assertIn('AI · Gemini = select, Proxies, 🇯🇵 日本, AI,', out)
        self.assertIn('🖥 Demo · US', out)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        markers = [s for s in out.splitlines() if 'policy-regex-filter=' in s]
        self.assertEqual(len(markers), 6)
        for row in markers:
            self.assertIn('include-all-proxies=true', row)
            value = row.split('policy-regex-filter=', 1)[1]
            expr = re.compile(json.JSONDecoder().raw_decode(value)[0])
            for candidate in ('Demo | US | Trojan', 'Demo | JP | HY2', 'Traffic HK', '剩余日本'):
                self.assertFalse(expr.search(candidate))
            for expected, node in [('🇭🇰 香港', 'HK new'), ('🇯🇵 日本', '日本 99'),
                                   ('🌍 其他地区', 'US new'), ('🌍 其他地区', '未分类')]:
                self.assertEqual(bool(expr.search(node)), row.startswith(expected), row)

    def test_first_match_across_markers(self):
        markers = list(convert.EMOJI_MAP) + list(convert.COUNTRY_MAP) + list(convert.CN_NAME_MAP)
        regions = {convert.detect_country(n) for n in markers}
        filters = {k: re.compile(v) for k, v in convert.surge_region_filters(regions).items()}
        for label in markers + ['🇮🇩 印度尼西亚', 'HK 日本', 'JP HK', '🇨🇦 SG', '🇭🇰 JP']:
            self.assertEqual([k for k, r in filters.items() if r.search(label)],
                             [convert.detect_country(label)], label)

    def test_invalid_or_partial_subscriptions_leave_output_intact(self):
        good = self.generate()
        for bad in ('<html>login</html>', AIRPORT.split('\n', 1)[1], PRIVATE,
                    AIRPORT + '\n#!include external.dconf', AIRPORT + '\n[Proxy]',
                    AIRPORT + '\nmissing data', AIRPORT + '\nbad = ss, abc, 99999',
                    AIRPORT + '\nHK 02 = trojan, 192.0.2.2, 443, password=duplicate'):
            with self.assertRaises(ValueError):
                self.generate(bad)
            self.assertEqual(self.output.read_text(), good)
        for raw in ('fixture.conf', URL + ',foo', URL + '\n[Rule]', 'https:///path',
                    'http://example.invalid:65536/path', 'file:///etc/passwd'):
            with self.assertRaises(ValueError):
                convert.subscription_url(raw)
        self.command += ['--format', 'clash']
        with self.assertRaises(ValueError):
            self.generate()
        self.assertEqual(self.output.read_text(), good)

    @unittest.skipUnless(Path(SURGE).exists(), 'Surge CLI unavailable')
    def test_local_detached_update_with_surge_cli(self):
        # Substitute local fixtures for both remote sources for offline checking.
        body = self.generate().split('[Rule]')[0].replace(URL, self.airport.name)
        self.output.write_text(body + '[Rule]\nFINAL,✈️Final\n')
        for snapshot in (AIRPORT, AIRPORT.replace('HK 02', '香港 03').replace('JP 02', '日本 99')):
            self.airport.write_text(snapshot)
            result = subprocess.run([SURGE, '--check', str(self.output)], timeout=15,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()

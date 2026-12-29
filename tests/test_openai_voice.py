"""Check both production formats against the same /32s, without network access."""
import re
import unittest
from pathlib import Path

from tools import clients, convert, openai_voice as voice

ROOT = Path(__file__).resolve().parents[1]


class VoiceRules(unittest.TestCase):
    def test_service_lists(self):
        domains = (ROOT / 'AI_OpenAI.list').read_text().splitlines()
        self.assertTrue(all(d.startswith(('DOMAIN,', 'DOMAIN-SUFFIX,')) for d in domains))
        mib = (ROOT / 'clash/AI_OpenAI.list').read_text()
        raw = re.findall(r'\(IP-CIDR,([0-9.]+/32),no-resolve\)', mib)
        addresses = set(raw)
        self.assertTrue({'172.185.40.54/32', '20.168.48.117/32', '20.237.223.82/32',
                         '40.118.236.137/32'}.issubset(addresses))
        networks = voice.prefixes({'prefixes': [{'ipv4Prefix': s} for s in addresses]})
        self.assertEqual(len(raw), len(networks) * 2)
        for surge, folder in ((False, 'clash'), (True, 'surge')):
            body = (ROOT / folder / 'AI_OpenAI.list').read_text()
            self.assertEqual(body, voice.render(domains, networks, surge=surge))
            proto, port = ('PROTOCOL', 'DEST-PORT') if surge else ('NETWORK', 'DST-PORT')
            rules = [r for r in body.splitlines() if r.startswith('AND,')]
            self.assertIn('PROCESS-NAME,Skydive', body.splitlines())
            self.assertEqual('PROCESS-NAME,Skydive.exe' in body.splitlines(), not surge)
            for network, number in [('UDP', 3478), ('TCP', 443)]:
                lines = [r for r in rules if r.startswith(f'AND,(({proto},{network}),({port},{number}),')]
                found = re.findall(r'\(IP-CIDR,([0-9.]+/32)[,)]', '\n'.join(lines))
                self.assertCountEqual(found, addresses)
                for rule in lines:
                    self.assertLess(len(rule), 1024)
                    self.assertEqual(rule.count('('), rule.count(')'))
            self.assertEqual(body.count('IP-CIDR,'), 2 * len(addresses))
            self.assertEqual(body.count('no-resolve'), 0 if surge else 2 * len(addresses))

    def test_provider_order_and_portable_export(self):
        all_rules = list(convert.live_sources(True))
        self.assertIn(('ai_OpenAI', 'AI_OpenAI.list', 'AI · OpenAI'), all_rules)
        self.assertEqual(len(all_rules), 41)
        refs = convert.build_rules(True)
        spec = 'RULE-SET,' + convert.RULE_BASE + 'surge/AI_OpenAI.list,AI · OpenAI,no-resolve,update-interval=43200'
        self.assertEqual(refs.count(spec), 1)
        self.assertLess(refs.index(spec), next(i for i, r in enumerate(refs) if 'AI_Claude.list' in r))
        self.assertNotIn(spec, convert.build_rules(False))
        portable = [(k, v) for k, v, p, _ in clients.expanded_rules(True, 'clash') if p == 'AI · OpenAI']
        self.assertEqual([','.join(row) for row in portable], (ROOT / 'AI_OpenAI.list').read_text().splitlines())

    def test_reject_broadened_or_invalid_snapshots(self):
        host = {'ipv4Prefix': '172.185.40.54/32'}
        for rows in ([], [host, host], [{'ipv4Prefix': '20.0.0.0/8'}], [{'ipv4Prefix': '127.0.0.1/32'}],
                     [{'ipv4Prefix': '224.0.0.1/32'}], [{'ipv6Prefix': '::/0'}], [{'ipv4Prefix': 'invalid'}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                voice.prefixes({'prefixes': rows})

    def test_single_host_tail(self):
        nodes = voice.prefixes({'prefixes': [{'ipv4Prefix': '172.185.40.54/32'}]})
        text = voice.render([], nodes, surge=True)
        self.assertIn('AND,((PROTOCOL,UDP),(DEST-PORT,3478),(IP-CIDR,172.185.40.54/32))', text)
        self.assertNotIn('OR,', text)

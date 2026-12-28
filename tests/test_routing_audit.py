import fnmatch
from ipaddress import ip_address, ip_network
import unittest
from unittest.mock import patch

from tools import convert
from tools import audit_rules as audit


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = [(k, policy, audit.entries((audit.ROOT / 'clash' / f).read_text()))
                      for k, f, policy in convert.live_sources(True)]

    def policy(self, host):
        for _, policy, rows in self.tables:
            for row in rows:
                kind, value, *_ = row.split(',')
                if ((kind == 'DOMAIN' and host == value)
                        or (kind == 'DOMAIN-SUFFIX' and (host == value or host.endswith('.' + value)))
                        or (kind == 'DOMAIN-KEYWORD' and value in host)):
                    return policy

    def test_business_hosts(self):
        expected = {
            'Crypto': 'api.hyperliquid.xyz data-api.hyperx.trade us-east-1.mmt.gg api.gateio.ws fx-api.gateio.ws '
                      'data-api.binance.vision data-stream.binance.vision api.bybit.tr api.bybit.id api.bybit.ae api.dune.com',
            '🎯Direct': 'pay.tenpay.com www.wechatpay.com.hk www.alipay.hk www.tencent.com.hk snssdk.com',
            'YouTube': 'youtubei.googleapis.com r1.googlevideo.com www.youtube.com',
            'Google': 'accounts.google.com beacons.gvt2.com',
            'AI · Gemini': 'us-central1-aiplatform.googleapis.com europe-west4-aiplatform.googleapis.com',
            'AI · Coding': 'www.trae.ai trae-api-sg.mchost.guru',
            'Tiktok': 'capcutapi.com capcutstatic.com',
            'Steam': 'steamconnecttest.com dota2.com valve.net',
        }
        for policy, hosts in expected.items():
            for host in hosts.split():
                self.assertEqual(self.policy(host), policy, host)
        self.assertIsNone(self.policy('tracker.101.226.129.example.org'))

    def test_apple_numeric_hosts(self):
        entries = audit.entries((audit.ROOT / 'surge/blackmatrix7_WeChat.list').read_text())
        patterns = [s.split(',')[1] for s in entries if s.startswith('DOMAIN-WILDCARD,')]
        for address in ('101.226.129.7', '101.226.129.22', '101.226.129.202'):
            self.assertTrue(any(fnmatch.fnmatchcase(address, p) for p in patterns))
        for host in ('tracker.101.226.129.example.org', '101.226.129.com', '101.226.129.7.test'):
            self.assertFalse(any(fnmatch.fnmatchcase(host, p) for p in patterns))

    def test_ip_boundaries(self):
        def match(ip):
            return next((p for _, p, rows in self.tables for r in rows
                         if r.startswith('IP-CIDR') and ip_address(ip) in ip_network(r.split(',')[1], strict=False)), None)
        for ip in ('91.105.192.1', '185.76.151.1', '91.108.56.1', '2001:b28:f23c::1', '2a0a:f280::1'):
            self.assertEqual(match(ip), 'Telegram')
        for ip in ('91.108.1.1', '129.226.0.1'):
            self.assertIsNone(match(ip))
        self.assertEqual(match('129.226.107.244'), '🎯Direct')

    def test_order_and_schedule(self):
        for dedicated in (False, True):
            rows = list(convert.live_sources(dedicated))
            names = [k for k, _, _ in rows]
            self.assertLess(names.index('provider_6'), names.index('provider_5'))
            self.assertEqual([k for k, f, _ in rows if convert.refresh_interval(f) == 1800],
                             ['provider_app_direct', 'provider_app_crypto', 'provider_3', 'provider_31'])
            self.assertEqual({convert.refresh_interval(f) for _, f, _ in rows}, {1800, 21600})
            surge = convert.build_rules(dedicated)
            self.assertEqual(sum('update-interval=1800' in row for row in surge), 5)

    def test_read_only_audit(self):
        output = audit.inspect([('a', 'A', ['DOMAIN-SUFFIX,hk', 'IP-CIDR,10.0.0.0/8']),
                                ('b', 'B', ['DOMAIN,x.hk', 'IP-CIDR,10.0.1.0/24', 'DOMAIN,x.hk'])])
        self.assertEqual(len(output['duplicates']), 1)
        self.assertEqual(len(output['conflicts']), 3)
        self.assertEqual(len(output['review']), 2)
        with patch.object(audit, 'fetch', return_value=['DOMAIN,upstream.test']):
            _, diff = audit.compare(('a', 'https://example.org', ['DOMAIN,local.test']))
            self.assertEqual(diff['upstream_only'], ['DOMAIN,upstream.test'])
            self.assertEqual(diff['local_only'], ['DOMAIN,local.test'])
        with patch.object(audit, 'fetch', side_effect=TimeoutError):
            self.assertIn('error', audit.compare(('a', 'https://example.org', []))[1])

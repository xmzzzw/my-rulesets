"""Synthetic cross-client checks. No network or real client configuration used."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import convert


ROOT = Path(__file__).resolve().parents[1]
MACHINE = "🖥 DMIT · LAX-01"
PIN = "ab" * 32
UUID = "00000000-0000-4000-8000-000000000005"
SAMPLE = {
    "HY2": ("hysteria2", f"password=fixture, server-cert-fingerprint-sha256={PIN}"),
    "Trojan": ("trojan", f'password="example,only", sni=example.org, alpn="h2,http/1.1", server-cert-fingerprint-sha256={PIN}'),
    "AnyTLS": ("anytls", f"password=fixture, reuse=true, server-cert-fingerprint-sha256={PIN}"),
    "VLESS": ("vless", f"username={UUID}, sni=example.org, flow=xtls-rprx-vision, reality-public-key=example, reality-short-id=00112233"),
    "SS 2022": ("ss", "encrypt-method=2022-blake3-aes-128-gcm, password=AAECAwQFBgcICQoLDA0ODw=="),
    "Snell v5": ("snell", "version=5, psk=example, reuse=true"),
    "TUIC v5": ("tuic-v5", f"uuid={UUID}, password=fixture, alpn=h3, server-cert-fingerprint-sha256={PIN}"),
}
PRIVATE = "[Proxy]\n" + "\n".join(
    f"DMIT | LAX-01 | {label} = {kind}, 192.0.2.1, {port}, {opts}"
    for port, (label, (kind, opts)) in enumerate(SAMPLE.items(), 10420)
)
AIRPORT = "[Proxy]\n" + "\n".join(
    f"{name} = trojan, 192.0.2.2, 443, password=demo"
    for name in ("🇺🇸 US | 美国 01", "🇺🇸 US | 美国 02", "🇯🇵 JP | 日本 01", "Expire: 2099")
)


def run(args, **kwargs):
    return subprocess.run(args, cwd=ROOT, text=True, capture_output=True, **kwargs)


def preview(airport, private=None):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        source, output = work / "input.yaml", work / "new.yaml"
        source.write_text(json.dumps(airport, ensure_ascii=False))
        if private is not None:
            (work / "myrules-ai.enabled").touch()
            (work / "myrules-proxies.yaml").write_text(json.dumps(private, ensure_ascii=False))
        result = run(["sh", "tests/render_openclash.sh", source, output],
                     env={**os.environ, "MYRULES_CUSTOM_DIR": directory})
        if result.returncode:
            if output.exists():
                raise AssertionError("failed preview wrote output")
            raise ValueError(result.stderr + result.stdout)
        if (output.stat().st_mode & 0o777) != 0o600:
            raise AssertionError("non-private output")
        parsed = run(["ruby", "-ryaml", "-rjson", "-e",
                      "puts JSON.generate(YAML.safe_load(File.read(ARGV[0]), aliases: true))", output],
                     check=True)
        return json.loads(parsed.stdout)


class DedicatedTests(unittest.TestCase):
    def setUp(self):
        self.private = convert.parse_proxies(PRIVATE)
        self.airport = convert.parse_proxies(AIRPORT)
        self.nodes = self.private + self.airport
        self.proxies = [convert.to_mihomo_proxy(n) for n in self.private]
        self.source = {"proxies": [convert.to_mihomo_proxy(n) for n in self.airport]}

    def test_conversion(self):
        self.assertEqual(len(self.proxies), 7)
        hy, trojan, anytls, vless, ss, snell, tuic = self.proxies
        for p in (hy, trojan, anytls, tuic):
            self.assertEqual(p["fingerprint"], PIN)
            self.assertFalse(p["skip-cert-verify"])
        self.assertEqual(trojan["alpn"], ["h2", "http/1.1"])
        self.assertEqual(trojan["password"], "example,only")
        self.assertFalse(anytls["disable-reuse"])
        self.assertEqual(vless["uuid"], UUID)
        self.assertTrue(vless["tls"])
        self.assertEqual(vless["flow"], "xtls-rprx-vision")
        self.assertEqual(vless["servername"], "example.org")
        self.assertEqual(vless["reality-opts"], {"public-key": "example", "short-id": "00112233"})
        self.assertEqual(ss["cipher"], "2022-blake3-aes-128-gcm")
        self.assertTrue(ss["password"].endswith("=="))
        self.assertEqual(snell["version"], 5)
        self.assertTrue(snell["reuse"])
        self.assertEqual((tuic["type"], tuic["uuid"], tuic["password"]), ("tuic", UUID, "fixture"))
        self.assertTrue(convert.parse_self_hosted_name("DMIT | LAX-01 | SS2022"))
        self.assertIsNone(convert.parse_self_hosted_name("DMIT | LAX-01 | "))
        with self.assertRaises(ValueError):
            convert.to_mihomo_proxy(convert.parse_proxies(PRIVATE + ", unknown=example")[-1])

    def test_three_clients(self):
        groups, _, self_names = convert.build_policy_groups(self.nodes, ai_dedicated=True)
        members = {group["name"]: group["members"] for group in groups}
        self.assertEqual(members["Proxies"][0], "🇺🇸 美国")
        self.assertEqual(members["AI"][0], MACHINE)
        self.assertTrue(members[MACHINE][0].endswith("| Trojan"))
        self.assertEqual(members[MACHINE + "-自动"], self_names)
        self.assertEqual(members[MACHINE + "-TCP 自动"], self_names[1:-1])
        self.assertEqual(members[MACHINE + "-QUIC 自动"], [self_names[0], self_names[-1]])
        for service in convert.AI_SERVICES:
            self.assertEqual(members["AI · " + service], ["AI"] + members["AI"] + self_names)
        for group in ("🇺🇸 美国", "🌍 其他地区"):
            self.assertTrue(set(members[group]).isdisjoint(self_names))

        router = preview(self.source, {"proxies": self.proxies})
        script = """
          const fs = require('fs');
          const main = require('vm').runInNewContext(fs.readFileSync('overwrite_script.js','utf8') + '; main');
          const cfg = JSON.parse(fs.readFileSync(0, 'utf8'));
          console.log(JSON.stringify(main(cfg, {aiDedicated:true})));
        """
        js = run(["node", "-e", script], input=json.dumps({"proxies": router["proxies"]}), check=True)
        both = [router, json.loads(js.stdout)]
        self.assertEqual(both[0]["rules"], both[1]["rules"])
        self.assertEqual(both[0]["proxy-groups"], both[1]["proxy-groups"])
        for client in both:
            self.assertEqual(client["proxies"], self.proxies + self.source["proxies"])
            self.assertEqual({g["name"]: g["proxies"] for g in client["proxy-groups"]}, members)
            providers = client["rule-providers"]
            self.assertEqual(len(providers), 38)
            self.assertNotIn("provider_4", providers)
            rule_order = [r for r in client["rules"] if r.startswith("RULE-SET,")]
            for rule, (provider, filename, policy) in zip(rule_order, convert.rule_sources(True)):
                self.assertEqual(rule, f"RULE-SET,{provider},{policy}")
                self.assertTrue(providers[provider]["url"].endswith("/clash/" + filename))
        self.assertTrue(router["sniffer"]["override-destination"])
        self.assertEqual(router["dns"]["direct-nameserver"][0], "119.29.29.29")
        # Applying the same private overlay twice must not duplicate nodes.
        self.assertEqual(preview(router, {"proxies": self.proxies})["proxies"], router["proxies"])

    def test_legacy_preview_and_invalid_inputs(self):
        old = preview(self.source)
        self.assertEqual(len(old["rule-providers"]), 32)
        self.assertIn("RULE-SET,provider_4,AI", old["rules"])
        self.assertNotIn("🏠 自建节点", [g["name"] for g in old["proxy-groups"]])
        for bad in ([], [{"name": "not private", "password": "canary"}],
                    [self.proxies[0], dict(self.proxies[0], password="canary")]):
            with self.assertRaises(ValueError) as ex:
                preview(self.source, {"proxies": bad})
            self.assertNotIn("canary", str(ex.exception))

    def test_output_mode_and_redaction(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.conf"
            target = Path(directory) / "target.conf"
            private = Path(directory) / "private.conf"
            source.write_text("CANARY-DO-NOT-PRINT")
            command = [sys.executable, "tools/convert.py", "--input", source,
                       "--format", "surge", "--output", target, "--ai-dedicated"]
            invalid = run(command)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertNotIn("CANARY", invalid.stdout + invalid.stderr)
            source.write_text(AIRPORT)
            private.write_text(PRIVATE)
            target.touch(mode=0o644)
            run(command + ["--private-proxies", private], check=True)
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            out = target.read_text()
            self.assertIn("AI_OpenAI.list,AI · OpenAI", out)
            self.assertNotIn("nexitallyy_Extra_AI", out)
            self.assertIn("AI = select, " + MACHINE, out)
            self.assertIn("tuic-v5,", out)

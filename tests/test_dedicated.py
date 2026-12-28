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


def preview(airport, private=None, preferences=None):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        source, output = work / "input.yaml", work / "new.yaml"
        source.write_text(airport if isinstance(airport, str) else json.dumps(airport, ensure_ascii=False))
        if preferences is not None:
            (work / "myrules-ai-preferences.json").write_text(json.dumps(preferences, ensure_ascii=False))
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


def js_preview(source, settings=None, script_path="overwrite_script.js"):
    script = """
      const fs = require('fs');
      const main = require('vm').runInNewContext(fs.readFileSync(process.argv[1], 'utf8') + '; main');
      const [source, settings] = JSON.parse(fs.readFileSync(0, 'utf8'));
      process.stdout.write(JSON.stringify(main(source, settings)));
    """
    result = run(["node", "-e", script, script_path], input=json.dumps([source, settings]))
    if result.returncode:
        raise ValueError("JS override failed")
    return json.loads(result.stdout)


class DedicatedTests(unittest.TestCase):
    def setUp(self):
        self.private = convert.parse_proxies(PRIVATE)
        self.airport = convert.parse_proxies(AIRPORT)
        self.nodes = self.private + self.airport
        self.proxies = [convert.to_mihomo_proxy(n) for n in self.private]
        self.source = {"proxies": [convert.to_mihomo_proxy(n) for n in self.airport]}

    def test_bybit_and_wechat_routes(self):
        import yaml
        domains = ("jbybit.com", "bybitgeorgia.ge", "ng-dex.com", "bybitx.global",
                   "ffbbbdc6d3c353211fe2ba39c9f744cd.com", "ffe390afd658c19dcbf707e0597b846d.de")
        for directory in (ROOT, ROOT / "clash"):
            crypto = (directory / "nexitallyy_Extra_Crypto.list").read_text().splitlines()
            wechat = (directory / "blackmatrix7_WeChat.list").read_text().splitlines()
            for name in (*domains, "bybit.biz", "bybit.com", "bycsi.com"):
                self.assertEqual(crypto.count("DOMAIN-SUFFIX," + name), 1)
            self.assertFalse(any(line.startswith("IP-ASN,132203") for line in wechat))
            for name in ("weixin.qq.com", "wechat.com", "tenpay.com"):
                self.assertIn("DOMAIN-SUFFIX," + name, wechat)

        for dedicated in (True, False):
            groups = convert.build_policy_groups(self.nodes, ai_dedicated=dedicated)[0]
            clients = [yaml.safe_load(convert.to_clash(self.nodes, groups, []))["rules"],
                       js_preview(self.source, {"aiDedicated": dedicated})["rules"],
                       preview(self.source, {"proxies": self.proxies} if dedicated else None)["rules"]]
            self.assertEqual(clients[0], clients[1])
            self.assertEqual(clients[0], clients[2])
            for surge, rules in ((False, clients[0]), (True, convert.build_rules(dedicated))):
                refs = [r for r in rules if r.startswith("RULE-SET,")]
                self.assertEqual(len(refs), (41 if dedicated else 35) + (4 if surge else 0))
                self.assertFalse(any("51051" in r or "bybit" in r.lower() or "snssdk" in r for r in rules))
                self.assertIn("/clash/AppDirect.list,🎯Direct" if surge else "provider_app_direct,🎯Direct", refs[0])
                self.assertIn("/surge/AppCrypto.list,Crypto,no-resolve" if surge else "provider_app_crypto,Crypto", refs[1])
                if surge:
                    for ref in refs:
                        url = ref.split(",")[1]
                        self.assertTrue(url.startswith(convert.RULE_BASE))
                        path = ROOT / url[len(convert.RULE_BASE):]
                        self.assertTrue(path.is_file())
                        self.assertTrue(ref.endswith("update-interval=" + str(convert.refresh_interval(path.name))))
                    for file in convert.SURGE_UA_LISTS:
                        ua = [x for x in (ROOT / file).read_text().splitlines() if x.startswith("USER-AGENT,")]
                        extra = (ROOT / "surge" / file).read_text().splitlines()
                        self.assertEqual(ua, [x for x in extra if x.startswith("USER-AGENT,")])
                        idx = next(i for i, r in enumerate(refs) if "/surge/" + file in r)
                        self.assertEqual(refs[idx].replace("/surge/", "/clash/"), refs[idx+1])
                apps = (ROOT / ("surge" if surge else "clash") / "AppCrypto.list").read_text().splitlines()
                wx = (ROOT / "clash/AppDirect.list").read_text().splitlines()
                self.assertIn("PROCESS-NAME,WeChat", wx)
                self.assertIn("PROCESS-NAME,com.tencent.mm", wx)
                self.assertIn("PROCESS-NAME,Bybit", apps)
                if not surge:
                    self.assertIn("PROCESS-NAME,com.bybit.app", apps)
                self.assertFalse(any("132203" in r or r.startswith("IP-CIDR,43.") for r in apps + wx))
                relay, = [r for r in apps if "51051" in r]
                self.assertIn("(PROTOCOL,UDP),(DEST-PORT,51051-51052)" if surge else
                              "(NETWORK,UDP),(DST-PORT,51051-51052)", relay)
                self.assertTrue(relay.endswith("))))"))
                self.assertEqual(relay.count("IP-CIDR,"), 3)
                for ip in ("43.135.121.179", "43.154.61.67", "43.160.158.108"):
                    self.assertIn(f"(IP-CIDR,{ip}/32" + (")" if surge else ",no-resolve)"), relay)
        direct = (ROOT / "clash/DouyinDirect.list").read_text().splitlines()
        self.assertIn("DOMAIN-SUFFIX,snssdk.com", direct)
        self.assertIn("DOMAIN-SUFFIX,bytedapm.com", direct)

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
        self.assertEqual(members["AI"][:2], ["Proxies", MACHINE])
        self.assertEqual(members[MACHINE][:3], [MACHINE + suffix for suffix in
                                               ("-自动", "-TCP 自动", "-QUIC 自动")])
        self.assertEqual(members[MACHINE][3:], [self_names[1], self_names[0], *self_names[2:]])
        self.assertEqual(members["🎯Direct"], ["Proxies", "DIRECT"])
        self.assertEqual(members[MACHINE + "-自动"], self_names)
        self.assertEqual(members[MACHINE + "-TCP 自动"], self_names[1:-1])
        self.assertEqual(members[MACHINE + "-QUIC 自动"], [self_names[0], self_names[-1]])
        for service in convert.AI_SERVICES:
            self.assertEqual(members["AI · " + service], ["Proxies", "AI"] + members["AI"][1:] + self_names)
        for group in ("🇺🇸 美国", "🌍 其他地区"):
            self.assertTrue(set(members[group]).isdisjoint(self_names))

        router = preview(self.source, {"proxies": self.proxies})
        both = [router, js_preview({"proxies": router["proxies"]}, {"aiDedicated": True})]
        self.assertEqual(both[0]["rules"], both[1]["rules"])
        self.assertEqual(both[0]["proxy-groups"], both[1]["proxy-groups"])
        for client in both:
            self.assertEqual(client["proxies"], self.proxies + self.source["proxies"])
            self.assertEqual({g["name"]: g["proxies"] for g in client["proxy-groups"]}, members)
            defaults = {g["name"]: g.get("default-selected") for g in client["proxy-groups"]}
            self.assertEqual(defaults["🎯Direct"], "DIRECT")
            self.assertEqual(defaults["AI"], MACHINE)
            self.assertEqual(defaults["AI · Claude"], "AI")
            providers = client["rule-providers"]
            self.assertEqual(len(providers), 41)
            self.assertNotIn("provider_4", providers)
            rule_order = [r for r in client["rules"] if r.startswith("RULE-SET,")]
            for rule, (provider, filename, policy) in zip(rule_order, convert.live_sources(True), strict=True):
                self.assertEqual(rule, f"RULE-SET,{provider},{policy}")
                entry = providers[provider]
                self.assertEqual(entry["url"], convert.RULE_BASE + "clash/" + filename)
                self.assertEqual((entry["type"], entry["behavior"], entry["format"]), ("http", "classical", "text"))
                self.assertEqual(entry["interval"], convert.refresh_interval(filename))
                self.assertTrue((ROOT / "clash" / filename).is_file())
            self.assertEqual(sum(p["interval"] == 1800 for p in providers.values()), 4)
        self.assertTrue(router["sniffer"]["override-destination"])
        self.assertEqual(router["dns"]["direct-nameserver"][0], "119.29.29.29")
        # Applying the same private overlay twice must not duplicate nodes.
        self.assertEqual(preview(router, {"proxies": self.proxies})["proxies"], router["proxies"])

    def test_surge_region_order_survives_refresh(self):
        # Deliberately reverse the input and change both ties and node counts.
        regions = ["🇭🇰 香港", "🇯🇵 日本", "🇸🇬 新加坡", "🇺🇸 美国", "🇨🇳 台湾", "🇩🇪 德国",
                   "🇬🇧 英国", "🇳🇱 荷兰", "🇫🇷 法国", "🇨🇦 加拿大", "🇰🇷 韩国",
                   "🇦🇺 澳大利亚", "🇮🇳 印度", "🇷🇺 俄罗斯", "🇹🇷 土耳其",
                   "🇧🇷 巴西", "🇮🇪 爱尔兰", "🌍 其他地区"]
        for refreshed in (False, True):
            order = regions[:-1] if refreshed else reversed(regions[:-1])
            names = [region + suffix for region in order for suffix in (" 02", " 01")]
            names.extend(["波兰 1", "unlabelled", "泰国 1"])
            names.extend(["日本 03", "日本 04"] if refreshed else ["新加坡 03"])
            source = {"proxies": [dict(self.source["proxies"][0], name=n) for n in names]}
            nodes = self.proxies + source["proxies"]
            for dedicated in (False, True):
                with self.subTest(refresh=refreshed, dedicated=dedicated):
                    groups, by_country, _ = convert.build_policy_groups(nodes, ai_dedicated=dedicated)
                    self.assertEqual(list(by_country), regions)
                    self.assertEqual(by_country[regions[-1]], ["unlabelled", "波兰 1", "泰国 1"])
                    self.assertEqual(by_country[regions[0]], ["🇭🇰 香港 02", "🇭🇰 香港 01"])
                    expected = [(g["name"], g["members"]) for g in groups]
                    pairs = [label for r in regions for label in (r, r + "-自动")]
                    self.assertEqual([k for k, _ in expected[-len(pairs):]], pairs)
                    for name, members in expected:
                        if name in ("Proxies", "AI", "Netflix", "✈️Final") or name.startswith("AI · "):
                            self.assertEqual([x for x in members if x in regions], regions)
                    js = js_preview({"proxies": nodes}, {"aiDedicated": dedicated})
                    router = preview(source, {"proxies": self.proxies}) if dedicated else preview({"proxies": nodes})
                    for client in (js, router):
                        self.assertEqual([(g["name"], g["proxies"]) for g in client["proxy-groups"]], expected)

    def test_machine_shortcuts_append_only(self):
        apps = ("Netflix HBO DisneyPlus YouTube Bahamut Bilibili MyTVSuper Telegram Crypto "
                "Steam Epic Xbox PlayStation Microsoft Scholar Apple Google Tiktok").split()
        services = ["AI · " + svc for svc in convert.AI_SERVICES]
        machines = [MACHINE, "🖥 Lisa · TYO-01"]
        regions = ["🇺🇸 美国", "🌍 其他地区"]
        more = dict(self.proxies[1], name="Lisa | TYO-01 | Trojan")
        private = {"proxies": self.proxies + [more]}
        combined = {"proxies": private["proxies"] + self.source["proxies"]}
        for dedicated in (False, True):
            with self.subTest(dedicated=dedicated):
                groups = convert.build_policy_groups(combined["proxies"], ai_dedicated=dedicated)[0]
                expected = {group["name"]: group["members"] for group in groups}
                first = ["Proxies", "AI"] + (services if dedicated else []) + apps + ["🎯Direct", "✈️Final"]
                self.assertEqual(list(expected)[:len(first)], first)
                self.assertEqual(expected["🎯Direct"], ["Proxies", "DIRECT"])
                for name in apps + ["✈️Final"]:
                    self.assertEqual(expected[name], ["Proxies", "🎯Direct", convert.SELF_GROUP] + regions + machines)
                if dedicated:
                    self.assertEqual(expected["Proxies"], regions + [convert.SELF_GROUP] + machines)
                    self.assertEqual(expected["AI"], ["Proxies"] + machines + [convert.SELF_GROUP, "🎯Direct"] + regions)
                else:
                    self.assertEqual(expected["Proxies"], [convert.SELF_GROUP] + regions + machines)
                    self.assertEqual(expected["AI"], ["Proxies", convert.SELF_GROUP, "🎯Direct"] + regions + machines)
                for members in expected.values():
                    self.assertEqual(len(members), len(set(members)))
                    if "Proxies" in members:
                        self.assertEqual(members[0], "Proxies")
                self.assertEqual(expected[machines[1]], [machines[1] + "-自动"] +
                                 ([machines[1] + "-TCP 自动"] if dedicated else []) + [more["name"]])
                router = preview(self.source, private) if dedicated else preview(combined)
                js = js_preview(combined, {"aiDedicated": dedicated})
                for client in (router, js):
                    self.assertEqual([(g["name"], g["proxies"]) for g in client["proxy-groups"]],
                                     list(expected.items()))

    def test_local_preferences_and_stale_choice_on_refresh(self):
        original = convert.build_policy_groups(self.nodes, ai_dedicated=True)[0]
        before = {g["name"]: g["members"] for g in original}
        prefs = {"AI": "🇺🇸 美国", "AI · Claude": self.proxies[2]["name"]}
        groups = convert.build_policy_groups(self.nodes, ai_dedicated=True, ai_preferences=prefs)[0]
        expected = {g["name"]: g["members"] for g in groups}
        self.assertEqual(list(expected), list(before))
        for k, old in before.items():
            if k in prefs:
                self.assertEqual(expected[k], ["Proxies", prefs[k]] +
                                 [m for m in old if m not in ("Proxies", prefs[k])])
            else:
                self.assertEqual(expected[k], old)
        settings = {"aiDedicated": True, "aiPreferences": prefs, "privateProxies": self.proxies}
        cfg = dict(self.source, **{"myrules-ai-dedicated": True, "myrules-ai-preferences": prefs,
                                  "myrules-private-proxies": self.proxies})
        for client in (js_preview(self.source, settings), js_preview(cfg),
                       preview(self.source, {"proxies": self.proxies}, prefs)):
            self.assertEqual({g["name"]: g["proxies"] for g in client["proxy-groups"]}, expected)
            self.assertFalse(any(key.startswith("myrules-") for key in client))
            for g in client["proxy-groups"]:
                if g["name"] in prefs:
                    self.assertEqual(g["default-selected"], prefs[g["name"]])
        renamed = {"proxies": [dict(self.source["proxies"][0], name="HK 01")]}
        for client in (js_preview(renamed, settings), preview(renamed, {"proxies": self.proxies}, prefs)):
            refreshed = {g["name"]: g["proxies"] for g in client["proxy-groups"]}
            self.assertNotIn("🇺🇸 美国", refreshed)
            self.assertEqual(refreshed["AI"][:2], ["Proxies", MACHINE])
            self.assertEqual(refreshed["AI · Claude"][:2], ["Proxies", self.proxies[2]["name"]])
            self.assertEqual(len(client["rule-providers"]), 41)
        for bad in ({"YouTube": "Proxies"}, {"AI": "AI"}, {"AI · Claude": "missing"}):
            with self.assertRaises(ValueError):
                convert.build_policy_groups(self.nodes, ai_dedicated=True, ai_preferences=bad)

    def test_explicit_proxies_preference_is_not_duplicated(self):
        prefs = {"AI": "Proxies", "AI · Claude": "Proxies"}
        groups = convert.build_policy_groups(self.nodes, ai_dedicated=True, ai_preferences=prefs)[0]
        import yaml
        for client in (yaml.safe_load(convert.to_clash(self.nodes, groups, [])),
                       js_preview(self.source, {"aiDedicated": True, "aiPreferences": prefs,
                                                "privateProxies": self.proxies}),
                       preview(self.source, {"proxies": self.proxies}, prefs)):
            for g in client["proxy-groups"]:
                members = g["proxies"]
                if "Proxies" in members:
                    self.assertEqual(members[0], "Proxies")
                    self.assertEqual(members.count("Proxies"), 1)
                if g["name"] in prefs:
                    self.assertEqual(g.get("default-selected", members[0]), "Proxies")
                elif g["name"] == "🎯Direct":
                    self.assertEqual(g["default-selected"], "DIRECT")

    def test_private_bundle_refresh(self):
        with tempfile.TemporaryDirectory() as directory:
            private, output, prefs = [Path(directory, f) for f in ("private.json", "local.js", "prefs.json")]
            data = {"proxies": self.proxies}
            private.write_text(json.dumps(data))
            prefs.write_text(json.dumps({"AI · Claude": self.proxies[2]["name"]}))
            cli = [sys.executable, "tools/bundle_overwrite.py", "--private-proxies", private,
                   "--ai-preferences", prefs, "--output", output]
            run(cli, check=True)
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            first = js_preview(self.source, "airport", output)
            self.assertEqual(first["proxies"], self.proxies + self.source["proxies"])
            self.assertEqual(js_preview(first, "airport", output), first)
            second = js_preview({"proxies": [{"name": "HK 01"}, {"name": "HK 02"}]}, "airport", output)
            groups = {g["name"]: g["proxies"] for g in second["proxy-groups"]}
            self.assertNotIn("🇺🇸 美国", groups)
            self.assertEqual(groups["Proxies"][0], "🇭🇰 香港")
            self.assertEqual(groups["Netflix"][-1], MACHINE)
            self.assertEqual(groups["AI · Claude"][:2], ["Proxies", self.proxies[2]["name"]])
            self.assertEqual(first["rules"], second["rules"])
            for bad in ([], [{"name": "剩余流量"}], [dict(self.proxies[0], server="192.0.2.5")]):
                with self.assertRaises(ValueError):
                    js_preview({"proxies": bad}, "airport", output)
            original = output.read_bytes()
            private.write_text('{"proxies":[{"name":"CANARY"}]}')
            failed = run(cli)
            self.assertNotEqual(failed.returncode, 0)
            self.assertNotIn("CANARY", failed.stdout + failed.stderr)
            self.assertEqual(output.read_bytes(), original)

    def test_openclash_bare_controller_and_missing_regions(self):
        raw = "external-controller: :9090\nproxies: " + json.dumps(self.source["proxies"], ensure_ascii=False) + "\n"
        cfg = preview(raw, {"proxies": self.proxies})
        self.assertEqual(cfg["external-controller"], ":9090")
        self.assertEqual(cfg["proxy-groups"][0]["proxies"][0], "🇺🇸 美国")
        for cfg in (preview({"proxies": []}, {"proxies": self.proxies}),
                    js_preview({"proxies": self.proxies}, {"aiDedicated": True})):
            self.assertEqual(cfg["proxy-groups"][0]["proxies"], ["REJECT", convert.SELF_GROUP, MACHINE])

    def test_legacy_preview_and_invalid_inputs(self):
        old = preview(self.source)
        self.assertEqual(len(old["rule-providers"]), 35)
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
            self.assertIn("AI = select, Proxies, " + MACHINE, out)
            self.assertIn("tuic-v5,", out)

"""Check the per-service Surge and Mihomo lists without fetching any subscription."""

import re
import runpy
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = {
    "OpenAI": (
        "chatgpt.com", "ws.chatgpt.com", "codex-cloud-environments.chatgpt.com",
        "auth.openai.com", "api.openai.com", "files.oaiusercontent.com",
        "cdn.oaistatic.com", "cdn.openaimerge.com",
    ),
    "Claude": (
        "claude.ai", "api.anthropic.com", "platform.claude.com",
        "bridge.claudeusercontent.com", "assets-proxy.anthropic.com",
    ),
    "Gemini": (
        "gemini.google.com", "aistudio.google.com", "generativelanguage.googleapis.com",
        "cloudcode-pa.googleapis.com", "daily-cloudcode-pa.googleapis.com",
        "aicode.googleapis.com", "businessaicode.us.rep.googleapis.com",
    ),
    "Grok": ("grok.com", "us.api.x.ai", "auth.grokusercontent.com"),
    "Perplexity": ("api.perplexity.ai", "pplx.ai"),
    "Coding": (
        "opencode.ai", "api.githubcopilot.com", "api.business.githubcopilot.com",
        "copilot-proxy.githubusercontent.com", "api2.cursor.sh",
    ),
    "Other": ("copilot.microsoft.com", "copilot.cloud.microsoft", "chorus.sh"),
}


class AIListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = []
        for service in EXAMPLES:
            path = ROOT / "clash" / f"AI_{service}.list"
            for line in path.read_text(encoding="utf-8").splitlines():
                if service == "OpenAI" and line.startswith(("PROCESS-NAME,", "AND,")):
                    continue  # Parsed and checked separately by test_openai_voice.
                if line and not line.startswith("#"):
                    cls.rules.append((service, *line.split(",")))

    def matches(self, host):
        return [
            service for service, kind, name in self.rules
            if host == name or (kind == "DOMAIN-SUFFIX" and host.endswith("." + name))
        ]

    def test_legacy_compatibility_and_format(self):
        for service in EXAMPLES:
            path = ROOT / "clash" / f"AI_{service}.list"
            self.assertTrue((ROOT / path.name).is_file(), service)  # Legacy export path
        for service, kind, name in self.rules:
            self.assertIn(kind, ("DOMAIN", "DOMAIN-SUFFIX"), service)
            self.assertTrue(re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}", name), name)

    def test_no_duplicate_or_shadowed_rules(self):
        for service, _, name in self.rules:
            self.assertEqual(self.matches(name), [service], name)

    def test_service_endpoints(self):
        for service, hosts in EXAMPLES.items():
            for host in hosts:
                self.assertEqual(self.matches(host), [service], host)

    def test_service_precedence_over_general_rules(self):
        # Replay domain rules in the same file order as the generated profiles.
        sources = runpy.run_path(str(ROOT / "tools" / "convert.py"))["live_sources"]
        directory = ROOT / "clash"
        patterns = []
        for _, filename, policy in sources(ai_dedicated=True):
            for line in (directory / filename).read_text(encoding="utf-8").splitlines():
                if line.startswith("DOMAIN"):
                    kind, value, *_ = line.split(",")
                    patterns.append((kind, value.lower(), policy))
        for service, _, host in self.rules:
            first = next((
                policy for kind, value, policy in patterns
                if host == value
                or (kind == "DOMAIN-SUFFIX" and host.endswith("." + value))
                or (kind == "DOMAIN-KEYWORD" and value in host)
            ), None)
            self.assertEqual(first, f"AI · {service}", (directory, host))

    def test_keep_unrelated_and_shared_traffic_out(self):
        for host in (
            "accounts.google.com", "storage.googleapis.com", "oauth2.googleapis.com",
            "www.google.com", "www.youtube.com", "gemini.com", "x.com", "pbs.twimg.com",
            "github.com", "api.github.com", "raw.githubusercontent.com", "opencode.com",
            "login.microsoftonline.com", "tenant.auth0.com", "challenges.cloudflare.com",
            "static.cloudflareinsights.com", "js.intercomcdn.com", "api.statsig.com",
            "cdn.segment.io", "other.livekit.cloud", "example.azureedge.net",
            "notopenai.com", "openai.example.org", "chatgpt.com.example.org",
        ):
            self.assertEqual(self.matches(host), [], host)


if __name__ == "__main__":
    unittest.main()

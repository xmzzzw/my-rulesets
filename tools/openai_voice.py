"""Render the OpenAI service list for both native rule syntaxes, on demand."""
import argparse
import json
from ipaddress import IPv4Network
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://openai.com/chatgpt-voice.json"
BATCH = 16  # Bound line length and logical-rule fanout.
LANES = (("UDP", 3478), ("TCP", 443))


def prefixes(payload):
    rows = payload["prefixes"]
    result = []
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list of voice hosts")
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"ipv4Prefix"}:
            raise ValueError("Review changed address format before publishing")
        raw = row["ipv4Prefix"]
        net = IPv4Network(raw)
        if (str(net) != raw or net.prefixlen != 32 or not net.is_global
                or net.network_address.is_multicast):
            raise ValueError("Only individual public IPv4 hosts are supported")
        result.append(net)
    if len(result) != len(set(result)):
        raise ValueError("Duplicate voice host")
    return sorted(result)


def render(domains, networks, *, surge):
    proto, port = ("PROTOCOL", "DEST-PORT") if surge else ("NETWORK", "DST-PORT")
    flag = "" if surge else ",no-resolve"
    rules = ["PROCESS-NAME,Skydive"]
    if not surge:
        rules.append("PROCESS-NAME,Skydive.exe")
    rules.extend(domains)
    rules.append("# OpenAI Voice host snapshot from " + SOURCE)
    for i in range(0, len(networks), BATCH):
        addresses = [f"(IP-CIDR,{net}{flag})" for net in networks[i:i+BATCH]]
        condition = addresses[0] if len(addresses) == 1 else "(OR,(" + ",".join(addresses) + "))"
        for network, number in LANES:
            rules.append(f"AND,(({proto},{network}),({port},{number}),{condition})")
    return "\n".join(rules) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="local copy of the official JSON")
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    if args.source:
        data = args.source.read_bytes()
    else:
        with urlopen(SOURCE, timeout=20) as response:
            data = response.read(1_000_001)
    if len(data) > 1_000_000:
        raise ValueError("Unexpected response size")
    networks = prefixes(json.loads(data))
    source = ROOT / "AI_OpenAI.list"
    lines = source.read_text(encoding="utf-8").splitlines()
    domains = [line for line in lines if line.startswith(("DOMAIN,", "DOMAIN-SUFFIX,"))]
    if not domains or any(line and not line.startswith(("#", "DOMAIN,", "DOMAIN-SUFFIX,")) for line in lines):
        raise ValueError("Review the OpenAI list format before regenerating")
    outputs = {ROOT / folder / source.name: render(domains, networks, surge=folder == "surge")
               for folder in ("clash", "surge")}
    for file, text in outputs.items():
        if args.check:
            if file.read_bytes() != text.encode("utf-8"):
                raise SystemExit(f"Out of date: {file.name} ({file.parent.name})")
        else:
            file.write_bytes(text.encode("utf-8"))
    print(f"{len(networks)} hosts, {len(domains)} domains, {len(outputs)} native lists")


if __name__ == "__main__":
    main()

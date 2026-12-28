#!/usr/bin/env python3
"""Read-only audit for the production rules. No profiles or subscription inputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from ipaddress import ip_network
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

if __package__:
    from . import convert
else:
    import convert

ROOT = Path(__file__).resolve().parents[1]
RAW = 'https://raw.githubusercontent.com/'
TELEGRAM = 'https://core.telegram.org/resources/cidr.txt'


def source(filename):
    prefix, _, name = filename.partition('_')
    if prefix == 'ACL4SSR':
        folder = 'Clash/Ruleset/' if name in ('YouTube.list', 'Bahamut.list') else 'Clash/'
        return RAW + 'ACL4SSR/ACL4SSR/master/' + folder + name
    if prefix == 'HotKids':
        return RAW + 'HotKids/Rules/master/Surge/RULE-SET/' + name
    base = RAW + 'blackmatrix7/ios_rule_script/master/rule/Surge/'
    if filename == 'naiixi_Extra_CN_2.list':
        return base + 'China/China_All_No_Resolve.list'
    if prefix == 'blackmatrix7':
        folder = ('Game/' if name == 'GameDownload.list' else '') + name[:-5]
        return base + folder + '/' + name
    return None


def entries(text):
    return [s for line in text.splitlines()
            if (s := line.strip()) and not s.startswith(('#', ';', '//'))]


def fetch(url):
    with urlopen(url, timeout=20) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000 or not data.strip() or b'<html' in data[:512].lower():
        raise ValueError('bad resource')
    return entries(data.decode('utf-8-sig'))


@lru_cache(maxsize=None)
def network(s):
    return ip_network(s, strict=False)


def risks(line):
    kind, pattern, *_ = line.split(',')
    if kind == 'IP-ASN':
        yield 'whole ASN'
    elif kind.startswith('IP-CIDR'):
        block = network(pattern)
        if str(block.network_address) != pattern.split('/')[0] and block.version == 4:
            yield 'IPv4 host bits'
        if block.prefixlen <= (16 if block.version == 4 else 32):
            yield 'broad CIDR'
    elif kind == 'DOMAIN-SUFFIX' and '.' not in pattern:
        yield 'top level suffix'
    elif kind == 'DOMAIN-KEYWORD' and (len(pattern) <= 6 or re.fullmatch(r'[0-9.]+', pattern)):
        yield 'unbounded keyword'


def inspect(lists):
    exact, suffixes, keywords, addresses = {}, {}, [], []
    covered, flagged, duplicates = [], [], []
    for filename, policy, rows in lists:
        pending = []
        seen = set()
        for rule in rows:
            kind, value, *_ = rule.split(',')
            entry = [filename, policy, rule]
            if rule in seen or rule in exact:
                duplicates.append(entry)
            seen.add(rule)
            flagged.extend([risk, *entry] for risk in risks(rule))
            candidates = [exact.get(rule)]
            if kind in ('DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD'):
                if kind != 'DOMAIN-KEYWORD':
                    parts = value.lower().split('.')
                    candidates.extend(suffixes.get('.'.join(parts[i:])) for i in range(len(parts)))
                candidates.extend(r for k, r in keywords if k in value.lower())
            if kind.startswith('IP-CIDR'):
                ip = network(value)
                candidates.extend(r for net, r in addresses if ip.version == net.version and ip.subnet_of(net))
            first = min((r for r in candidates if r), key=lambda r: r[0], default=None)
            if first and first[1][1] != policy:
                covered.append([first[1], entry])
            pending.append((kind, value, entry))
        # Only compare to earlier lists. All entries in one provider share a policy.
        priority = len(exact)
        for kind, value, entry in pending:
            ref = (priority, entry)
            exact.setdefault(entry[2], ref)
            if kind == 'DOMAIN-SUFFIX':
                suffixes.setdefault(value.lower(), ref)
            if kind == 'DOMAIN-KEYWORD':
                keywords.append((value.lower(), ref))
            if kind.startswith('IP-CIDR'):
                addresses.append((network(value), ref))
    return dict(conflicts=covered, review=flagged, duplicates=duplicates)


def compare(job):
    name, url, rows = job
    try:
        remote = fetch(url)
        if not remote:
            raise ValueError('empty list')
        if url == TELEGRAM:
            other = {str(ip_network(s)) for s in remote}
            local = {s.split(',')[1] for s in rows if s.startswith('IP-CIDR')}
        else:
            other = {s for s in remote if not s.startswith('USER-AGENT,')}
            local = set(rows)
            if not other or any(',' not in s for s in other):
                raise ValueError('unrecognized list')
        return name, dict(url=url, upstream_only=sorted(other-local), local_only=sorted(local-other),
                          review=[[risk, s] for s in sorted(other-local) for risk in
                                  risks(s if url != TELEGRAM else 'IP-CIDR,' + s)])
    except Exception as exc:
        return name, dict(url=url, error=type(exc).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--online', action='store_true', help='compare 26 public lists and Telegram official CIDRs')
    parser.add_argument('--previous', type=Path, help='prior JSON report for tracking changes')
    args = parser.parse_args()
    lists = [(f, p, entries((ROOT / 'clash' / f).read_text(encoding='utf-8-sig')))
             for _, f, p in convert.live_sources(True)]
    report = inspect(lists)
    report['counts'] = {name: len(rows) for name, _, rows in lists}
    if args.online:
        jobs = [(name, source(name), rows) for name, _, rows in lists if source(name)]
        jobs.append(('Telegram CIDRs', TELEGRAM, next(r for n, _, r in lists if n == 'ACL4SSR_Telegram.list')))
        with ThreadPoolExecutor(max_workers=4) as pool:
            report['sources'] = dict(pool.map(compare, jobs))
    if args.previous:
        old = json.loads(args.previous.read_text(encoding='utf-8'))
        report['changed_sources'] = [k for k, v in report.get('sources', {}).items()
                                     if v != old.get('sources', {}).get(k)]
        for key in ('conflicts', 'review', 'duplicates'):
            report['new_' + key] = [x for x in report[key] if x not in old[key]]
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(any('error' in r for r in report.get('sources', {}).values()))


if __name__ == '__main__':
    sys.exit(main())

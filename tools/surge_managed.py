#!/usr/bin/env python3
"""Guarded, local Surge Mac subscription updates. No external Python packages.

The airport URL is never returned. Full profile responses are private and only
served over loopback to a verified local Surge process.
See SURGE_REFRESH.md for the store layout and recovery procedure.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

if __package__:
    from . import convert
else:
    import convert


CLI = '/Applications/Surge.app/Contents/Applications/surge-cli'
PROFILE_DIR = Path.home() / 'Library/Application Support/Surge/Profiles'
SECTION = re.compile(r'^\[([a-zA-Z][a-zA-Z0-9 _-]*)\]\s*$', re.M)
MAX_SIZE = 8 * 1024 * 1024
ALLOWED = {'General', 'Replica', 'SSID Setting', 'Host', 'URL Rewrite', 'MITM',
           'Script', 'Header Rewrite', 'Body Rewrite', 'Map Local', 'Panel',
           'Port Forwarding', 'IP Rewrite', 'DNS'}


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='wb') as f:
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def sections(content):
    raw = SECTION.split(content.replace('\r\n', '\n'))
    result = {}
    for key, body in zip(raw[1::2], raw[2::2]):
        if key in result:
            raise ValueError('Repeated profile section')
        result[key] = body.strip('\n')
    return result


def airport_nodes(raw, proto, minimum):
    """Fail closed on expired windows, HTML, incomplete and mixed responses."""
    if len(raw) > MAX_SIZE or '\x00' in raw:
        raise ValueError('Invalid payload')
    text = sections(raw).get('Proxy', '')
    lines = [s.strip() for s in text.splitlines()
             if s.strip() and not s.strip().startswith(('#', ';', '//'))]
    nodes = convert.parse_proxies('[Proxy]\n' + '\n'.join(lines))
    names = set()
    # Some providers declare an explicit 'Direct = direct' alongside their nodes.
    if len(nodes) + sum(bool(re.fullmatch(r'Direct\s*=\s*direct', s, re.I)) for s in lines) != len(lines):
        raise ValueError('Malformed node')
    for node in nodes:
        n = node['name']
        if (node['proto'] != proto or n.casefold() in names or convert.parse_self_hosted_name(n)
                or re.search(r'[\[\]="#,;\x00-\x1f]', n)
                or n.casefold() in ('direct', 'reject', 'reject-drop')):
            raise ValueError('Invalid upstream node')
        parts, params = convert._surge_params(node['line'])
        if (len(parts) < 3 or not parts[1] or not parts[2].isdigit()
                or not 0 < int(parts[2]) <= 65535 or not params.get('password')):
            raise ValueError('Incomplete upstream node')
        names.add(n.casefold())
    if sum(not convert.PSEUDO_NODE_RE.search(n) for n in names) < max(1, minimum):
        raise ValueError('Incomplete subscription')
    return nodes


def render(base, raw, private, options, prefs=None):
    source = sections(base)
    airport = airport_nodes(raw, options['protocol'], options['minimum'])
    owned = convert.parse_proxies('[Proxy]\n' + sections(private)['Proxy'])
    if not owned or not all(convert.parse_self_hosted_name(n['name']) for n in owned):
        raise ValueError('Missing private nodes')
    nodes = owned + airport
    groups, regions, _ = convert.build_policy_groups(nodes, ai_dedicated=True, ai_preferences=prefs)
    by_name = {g['name']:g for g in groups}
    if not regions or not by_name['Proxies']['members'] or by_name['Proxies']['members'][0]=='REJECT':
        raise ValueError('No airport regions')
    if set(n['name'].casefold() for n in nodes) & set(x.casefold() for x in by_name):
        raise ValueError('Reserved group name')
    # Only migrate previously selected, individual airport pins that still exist.
    available = {n for names in regions.values() for n in names}
    for group, pin in options.get('pins', {}).items():
        if group not in by_name or by_name[group]['type'] != 'select':
            raise ValueError('Invalid pin')
        if pin in available and pin not in by_name[group]['members']:
            by_name[group]['members'].append(pin)
    # Keep the existing /32 or /128 loop-prevention exception for local servers.
    guards = [r for r in sections(private).get('Rule','').splitlines()
              if re.fullmatch(r'IP-CIDR6?,[0-9a-fA-F:.]+/(?:32|128),DIRECT,no-resolve', r)]
    rules = guards + convert.build_rules(True)
    content = convert.to_surge(nodes, groups, rules)
    headers = [n for n in source if n in ALLOWED]
    parts = ['[' + n + ']\n' + source[n] for n in headers]
    if any('#!include' in body or '#!MANAGED-CONFIG' in body for body in parts):
        raise ValueError('Unsupported nested includes')
    data = '\n\n'.join([*parts, content]) + '\n'
    return data, headers + ['Proxy', 'Proxy Group', 'Rule'], len(airport), len(groups)


def check(path):
    result = subprocess.run([CLI, '--check', str(path)], capture_output=True, timeout=25)
    if result.returncode != 0:
        raise ValueError('Surge check failed')


def stage(folder, key, options, raw, origin, private, validator=check, prefs=None):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', key):
        raise ValueError('Invalid profile ID')
    body, headers, count, groups = render(origin, raw, private, options, prefs)
    digest = hashlib.sha256(body.encode()).hexdigest()[:20]
    leaf = folder / ('MR-' + key + '-' + digest + '.dconf')
    if not leaf.exists():
        atomic(leaf, body.encode())
    elif leaf.read_bytes() != body.encode():
        raise ValueError('Version mismatch')
    start = '#!MANAGED-CONFIG ' + options['local'] + ' interval=86400 strict=false\n'
    manifest = start + '\n'.join('[' + h + ']\n#!include ' + leaf.name for h in headers) + '\n'
    with tempfile.NamedTemporaryFile(dir=folder, prefix='.mr-check-', suffix='.conf', mode='w',
                                     encoding='utf-8') as f:
        f.write(manifest)
        f.flush()
        validator(Path(f.name))
    return manifest.encode(), count, groups


class SecureRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise ValueError('Insecure redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not url.startswith('https://') or any(c.isspace() for c in url):
        raise ValueError('Invalid source URL')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), SecureRedirect())
    with opener.open(urllib.request.Request(url, headers={'User-Agent':'Surge Mac/6.12.0'}),
                     timeout=15) as response:
        if response.status != 200:
            raise ValueError('Download failed')
        data = response.read(MAX_SIZE+1)
        if len(data)>MAX_SIZE:
            raise ValueError('Oversized response')
        return data.decode('utf-8-sig')


def generate(store, key, options, raw, folder=PROFILE_DIR):
    private = (folder / options['private']).read_text(encoding='utf-8')
    origin = (store / (key + '.base')).read_text(encoding='utf-8')
    preferences = store / (key + '.preferences.json')
    prefs = convert.load_ai_preferences(preferences) if preferences.exists() else None
    return stage(folder, key, options, raw, origin, private, prefs=prefs)


def surge_peer(client, port):
    """Accept a full profile request only from the local Surge process."""
    if client[0] != '127.0.0.1':
        return False
    expected = f'n127.0.0.1:{client[1]}->127.0.0.1:{port}'
    try:
        sockets = subprocess.run(
            ['/usr/sbin/lsof', '-nP', '-a', '-iTCP:' + str(port),
             '-sTCP:ESTABLISHED', '-Fpn'], check=True,
            text=True, capture_output=True, timeout=4)
        pid = None
        for line in sockets.stdout.splitlines():
            if re.fullmatch(r'p[0-9]+', line):
                pid = line[1:]
            elif line == expected and pid:
                exe = subprocess.run(
                    ['/bin/ps', '-p', pid, '-o', 'comm='], check=True,
                    text=True, capture_output=True, timeout=2)
                return exe.stdout.strip() == '/Applications/Surge.app/Contents/MacOS/Surge'
    except (OSError, UnicodeError, subprocess.SubprocessError):
        pass
    return False


def managed_body(manifest, folder=PROFILE_DIR, validator=check):
    """Surge 6.12 validates downloads without a local base for relative includes."""
    refs = set(re.findall(rb'^#!include (MR-[a-zA-Z0-9_-]+-([0-9a-f]{20})\.dconf)$',
                          manifest, re.M))
    if len(refs) != 1:
        raise ValueError('Invalid managed version')
    name, digest = refs.pop()
    data = (folder / name.decode('ascii')).read_bytes()
    if hashlib.sha256(data).hexdigest()[:20].encode() != digest:
        raise ValueError('Invalid managed content')
    body = manifest.splitlines()[0] + b'\n# Local version ' + name + b'\n' + data
    with tempfile.NamedTemporaryFile(dir=folder, prefix='.mr-check-', suffix='.conf') as f:
        f.write(body)
        f.flush()
        validator(Path(f.name))
    return body


def serve(store):
    config = json.loads((store / 'settings.json').read_text(encoding='utf-8'))
    port = config['port']
    host = '127.0.0.1:' + str(port)
    profiles = config['profiles']

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.headers.get('Host') != host or self.headers.get('Origin') is not None:
                self.send_error(403)
                return
            for key, options in profiles.items():
                if not secrets.compare_digest(('http://' + host + self.path).encode(),
                                              options['local'].encode()):
                    continue
                if not surge_peer(self.client_address, port):
                    self.send_error(403)
                    return
                status = {'at': int(time.time()), 'ok': False}
                try:
                    raw = fetch(options['source'])
                    result, count, groups = generate(store, key, options, raw)
                    result = managed_body(result)
                    status.update(ok=True, nodes=count, groups=groups)
                except Exception as exc:
                    status['failure'] = type(exc).__name__
                    status['code'] = getattr(exc, 'code', None)
                    atomic(store / (key + '.status'), json.dumps(status).encode())
                    self.send_error(503, 'No validated update')
                    return
                atomic(store / (key + '.status'), json.dumps(status).encode())
                self.send_response(200)
                self.send_header('Content-Type', 'text/plain; charset=utf-8')
                self.send_header('Cache-Control', 'private, no-store')
                self.send_header('Content-Length', str(len(result)))
                self.end_headers()
                self.wfile.write(result)
                return
            self.send_error(404)

    class LocalServer(HTTPServer):
        def get_request(self):
            conn, addr = super().get_request()
            conn.settimeout(5)
            return conn, addr

        def handle_error(self, request, client_address):
            pass

    with LocalServer(('127.0.0.1',port),Handler) as server:
        server.serve_forever()


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('--store', type=Path, required=True)
    try:
        serve(parser.parse_args().store)
    except Exception as error:
        raise SystemExit('Local refresh unavailable (' + type(error).__name__ + ')') from None

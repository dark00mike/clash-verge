#!/usr/bin/env python3
"""
End-to-end isolated verification script for Clash Verge / Mihomo Antigravity US routing schemes.
Zero side-effects on the running system Clash Verge service (uses isolated temp ports & no TUN).

Usage:
    python3 src/verify_antigravity_routing.py [yaml_file] [--generation-model MODEL | --remote-desktop-only]
Default yaml_file: version/双订阅分流-v11.yaml
"""

import argparse
import http.client
import http.server
import ipaddress
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import yaml

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CONFIG = "version/双订阅分流-v11.yaml"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
CLOUD_CODE_URL = "https://daily-cloudcode-pa.googleapis.com"
FEINIAOYUN_ANTIGRAVITY_NODES = ["美国10", "日本15"]
V7_US_AUTO_CANDIDATES = ["美国10", "🇺🇸 美国 🄳", "🇺🇸 美国 🄼"]
V10_FEINIAOYUN_US_AUTO_CANDIDATES = ["美国11", "美国08", "美国01", "美国06", "美国07"]
V10_US_AUTO_CANDIDATES = [*V10_FEINIAOYUN_US_AUTO_CANDIDATES, "🇺🇸 美国 🄳"]
ANTIGRAVITY_CANDIDATES = {
    4: ["美国06", "美国02", "美国04", "美国07", "美国08", "🇺🇸 美国 🄼", "🇺🇸 美国 🄳"],
    5: ["🇺🇸 美国 🄼"],
    6: FEINIAOYUN_ANTIGRAVITY_NODES,
    7: V7_US_AUTO_CANDIDATES,
    8: V7_US_AUTO_CANDIDATES,
    9: V7_US_AUTO_CANDIDATES,
    10: V10_US_AUTO_CANDIDATES,
    11: V10_US_AUTO_CANDIDATES,
}
V7_MANUAL_CANDIDATES = [*FEINIAOYUN_ANTIGRAVITY_NODES, "🇺🇸 美国 🄳", "🇺🇸 美国 🄼", "🇺🇸 美国 🄲"]
V10_FEINIAOYUN_CANDIDATES = [*FEINIAOYUN_ANTIGRAVITY_NODES, *V10_FEINIAOYUN_US_AUTO_CANDIDATES]
V10_MANUAL_CANDIDATES = [*V7_MANUAL_CANDIDATES, *V10_FEINIAOYUN_US_AUTO_CANDIDATES]
V10_AUTO_PROVIDERS = {"antigravity-feiniaoyun", "antigravity-miaoz-direct"}
MIHOMO_BIN = "/usr/bin/verge-mihomo"
AGY_NODE_BIN = "/home/mike/.config/Antigravity/bin/agy-node"
MIXED_PORT = 28797
CTRL_PORT = 29097


def ctrl_get(path, timeout=5):
    url = f"http://127.0.0.1:{CTRL_PORT}{path}"
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def ctrl_put(path, payload):
    url = f"http://127.0.0.1:{CTRL_PORT}{path}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="PUT", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.status


def parse_mihomo_logs(log_text):
    """Extract routing match records from Mihomo info logs."""
    records = []
    pat = re.compile(
        r'msg="\[(?P<proto>TCP|UDP)\]\s+(?P<src>.+?)\s+-->\s+(?P<dst>\S+)\s+match\s+(?P<rule>.+?)\s+using\s+(?P<chain>.+?)"'
    )
    for line in log_text.splitlines():
        m = pat.search(line)
        if m:
            records.append(m.groupdict())
    return records


def rule_match_key(rule):
    """Identify equivalent matches in the current rule types, ignoring the target."""
    kind, _, remainder = rule.partition(",")
    if kind == "MATCH":
        return (kind,)
    if kind in {"AND", "NOT", "OR"}:
        matcher, _ = remainder.rsplit(",", 1)
        return kind, matcher

    matcher, _, *modifiers = remainder.split(",")
    if kind in {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "PROCESS-NAME"}:
        matcher = matcher.lower()
    elif kind in {"IP-CIDR", "IP-CIDR6"}:
        matcher = ipaddress.ip_network(matcher, strict=False)
    return kind, matcher, *modifiers


def detect_layout(yaml_path, groups, rules=()):
    version_match = re.fullmatch(r"双订阅分流-v([2-9]|1[01])\.yaml", os.path.basename(yaml_path))
    if version_match:
        return int(version_match[1])

    selector = groups.get("Antigravity", {})
    stable = groups.get("Antigravity 美国稳态主备", {})
    auto = groups.get("Antigravity 美国自动", {})
    providers = selector.get("use", [])
    options = selector.get("proxies", [])
    if "antigravity-feiniaoyun" in providers and options == ["Antigravity 美国自动"] and not stable:
        if auto.get("interval") == 60:
            if set(auto.get("use", [])) == V10_AUTO_PROVIDERS:
                return 11 if "PROCESS-NAME,ToDesk_Session,DIRECT" in rules else 10
            return 9
        return 8
    if "antigravity-feiniaoyun" in providers and options == ["Antigravity 美国稳态主备", "Antigravity 美国自动"]:
        return 7
    if providers == ["antigravity-feiniaoyun"] and "飞鸟云美国专线" in options:
        return 6
    if "filter" in selector:
        return 5
    if "filter" in stable:
        return 4
    return None


def matches_antigravity_chain(chain, candidates):
    group, _, node = chain.partition("[")
    if group != "Antigravity" or not node.endswith("]"):
        return False
    node = node[:-1]
    return node in candidates if candidates is not None else "美国" in node


def run_agy_node_http(url, proxy_url, timeout=15):
    js = r"""
const http = require('http');
const https = require('https');
const tls = require('tls');
const { URL } = require('url');

const target = new URL(process.argv[1]);
const proxy = new URL(process.argv[2]);

if (target.protocol === 'http:') {
  const req = http.request({
    host: proxy.hostname,
    port: proxy.port,
    method: 'GET',
    path: target.href,
    headers: { Host: target.host, Connection: 'close' },
    timeout: 12000,
  }, (res) => {
    let body = '';
    res.on('data', c => body += c);
    res.on('end', () => {
      console.log(JSON.stringify({ status: res.statusCode, body }));
    });
  });
  req.on('error', e => { console.error(e.message); process.exit(2); });
  req.end();
} else {
  const port = target.port || 443;
  const creq = http.request({
    host: proxy.hostname,
    port: proxy.port,
    method: 'CONNECT',
    path: `${target.hostname}:${port}`,
    timeout: 12000,
  });
  creq.on('connect', (res, sock) => {
    if (res.statusCode !== 200) {
      console.error('CONNECT failed:', res.statusCode);
      process.exit(3);
    }
    const tlsSock = tls.connect({ socket: sock, servername: target.hostname }, () => {
      const hreq = https.request({
        host: target.hostname,
        port,
        path: target.pathname + target.search,
        method: 'GET',
        createConnection: () => tlsSock,
        headers: { Host: target.host, 'User-Agent': 'antigravity-verify/1.0', Connection: 'close' },
        timeout: 12000,
      }, (hres) => {
        let body = '';
        hres.on('data', c => body += c);
        hres.on('end', () => {
          console.log(JSON.stringify({ status: hres.statusCode, body }));
        });
      });
      hreq.on('error', e => { console.error(e.message); process.exit(4); });
      hreq.end();
    });
    tlsSock.on('error', e => { console.error(e.message); process.exit(5); });
  });
  creq.on('error', e => { console.error(e.message); process.exit(6); });
  creq.end();
}
"""
    r = subprocess.run(
        [AGY_NODE_BIN, "-e", js, url, proxy_url],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if r.returncode != 0:
        raise RuntimeError(f"agy-node failed (rc={r.returncode}): {r.stderr.strip()}")
    return json.loads(r.stdout.strip())


def run_curl(url, proxy_url, timeout=12, head_only=True, extra_args=None, retries=1, executable="curl"):
    cmd = [executable, "-q", "-sS", "--max-time", str(timeout), "--noproxy", "", "-x", proxy_url]
    if head_only:
        cmd.extend(["-I", "-o", "/dev/null", "-w", "%{http_code}"])
    else:
        cmd.extend(["-w", "\n%{http_code}"])
    if extra_args:
        cmd.extend(extra_args)
    cmd.append(url)
    for attempt in range(retries + 1):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0 or attempt == retries:
            return r.returncode, r.stdout.strip(), r.stderr.strip()
        time.sleep(0.5)


def first_doh_ipv4(body):
    try:
        reply = json.loads(body)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(reply, dict) or reply.get("Status") != 0:
        return None

    answers = reply.get("Answer")
    if not isinstance(answers, list):
        return None
    for answer in answers:
        if not isinstance(answer, dict) or answer.get("type") != 1:
            continue
        address = answer.get("data")
        if isinstance(address, str):
            try:
                return str(ipaddress.IPv4Address(address))
            except ipaddress.AddressValueError:
                continue
    return None


def resolve_google_ipv4(proxy_url):
    url = "https://dns.google/resolve?name=accounts.google.com&type=A"
    rc, output, _ = run_curl(url, proxy_url, timeout=10, head_only=False)
    body, _, status = output.rpartition("\n")
    if rc == 0 and status == "200":
        address = first_doh_ipv4(body)
        if address:
            return address

    print("  Retrying the DoH lookup through agy-node...")
    try:
        result = run_agy_node_http(url, proxy_url)
    except (OSError, RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return None
    if isinstance(result, dict) and result.get("status") == 200:
        return first_doh_ipv4(result.get("body"))
    return None


def run_agy_generation(model, proxy_url):
    """Check one live response using the user's existing agy login."""
    env = os.environ.copy()
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        env[key] = env[key.lower()] = proxy_url
    env["NO_PROXY"] = env["no_proxy"] = "127.0.0.1,localhost,::1"

    try:
        with tempfile.TemporaryDirectory(prefix="agy-verify-") as work_dir:
            result = subprocess.run(
                ["agy", "--model", model, "--mode", "plan", "--output-format", "json",
                 "--print-timeout", "20s", "--log-file", os.path.join(work_dir, "agy.log"),
                 "--print", "Reply with exactly OK. Do not use tools."],
                cwd=work_dir, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                text=True, errors="replace", timeout=25,
            )
    except subprocess.TimeoutExpired:
        return "timed out"
    except OSError:
        return "unable to launch agy"

    try:
        reply = json.loads(result.stdout)
    except json.JSONDecodeError:
        reply = None
    if isinstance(reply, dict) and result.returncode == 0 and reply.get("status") == "SUCCESS":
        answer = reply.get("response")
        return "success" if isinstance(answer, str) and answer.strip() == "OK" else "unexpected answer"

    error = reply.get("error", "") if isinstance(reply, dict) else ""
    if "user location is not supported" in f"{error}\n{result.stderr}".casefold():
        return "region rejected"
    return "generation failed"


def test_persistent_keepalive_connection(host, proxy_port, iterations=6, idle_gap=1.0):
    """Hold one single TLS tunnel over HTTP CONNECT and issue repeated keep-alive requests with idle pauses."""
    conn = http.client.HTTPSConnection("127.0.0.1", proxy_port, timeout=12, context=ssl.create_default_context())
    conn.set_tunnel(host, 443)
    statuses = []
    try:
        for i in range(iterations):
            if i > 0 and idle_gap > 0:
                time.sleep(idle_gap)
            conn.request("HEAD", "/", headers={"Host": host, "Connection": "keep-alive"})
            resp = conn.getresponse()
            resp.read()
            statuses.append(resp.status)
    finally:
        conn.close()
    return statuses


def start_local_ping_server():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"LOCAL_OK")

        def log_message(self, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, port


def verify_remote_desktop_direct(cfg, check):
    """Exercise the full rule list with local destinations and every policy group blocked."""
    processes = (
        "ToDesk", "ToDesk_Service", "ToDesk_Session", "ToDesk.exe", "ToDesk_Service.exe", "ToDesk_Session.exe",
        "sunloginclient", "sunloginclient_desktop", "oray_rundaemon",
        "SunloginClient.exe", "SunloginRemote.exe", "SunloginService.exe",
        "remmina", "gnome-remote-desktop-daemon", "anydesk", "AnyDesk.exe",
        "teamviewer", "teamviewerd", "TeamViewer.exe", "TeamViewer_Service.exe",
        "rustdesk", "rustdesk.exe", "hbbs", "hbbr",
    )
    hosts = (
        "www.todesk.com", "relay.todesk.cn", "d.sunlogin.com", "api-std.sunlogin.oray.com",
        "rc10-linux.oray.com", "phrc01.oray.com", "rc02.oray.com", "client.oray.net",
        "tk.oray.com", "auth-sl.oray.com", "sl-api.oray.com", "sl-tk.oray.com",
        "sl-log.oray.net", "slapi-embed.oray.net", "slapi.oray.net", "slp2p.oray.net",
        "slupload.oray.net", "slp2p-105-std.oray.net", "relay.net.anydesk.com",
        "router.teamviewer.com", "rs-ny.rustdesk.com",
    )
    unrelated_hosts = ("www.oray.com", "phrc01-other.oray.com", "slp2p-test-std.oray.net", "not-todesk.com")
    curl_path = shutil.which("curl")
    if curl_path is None:
        check(False, "curl is available for local remote-desktop tests")
        return

    with tempfile.TemporaryDirectory(prefix="mihomo-remote-desktop-") as work_dir:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            mixed_port = listener.getsockname()[1]

        geo_file = os.path.join(WORKSPACE, "geoip.metadb")
        if not os.path.isfile(geo_file):
            check(False, "Local geoip.metadb is available for the offline rule test")
            return
        os.symlink(geo_file, os.path.join(work_dir, "geoip.metadb"))

        core_cfg = {
            "mode": "rule",
            "bind-address": "127.0.0.1",
            "allow-lan": False,
            "mixed-port": mixed_port,
            "log-level": "info",
            "find-process-mode": cfg.get("find-process-mode", "strict"),
            "hosts": dict.fromkeys((*hosts, *unrelated_hosts), "127.0.0.1"),
            "proxy-groups": [
                {"name": group["name"], "type": "select", "proxies": ["REJECT"]}
                for group in cfg.get("proxy-groups", [])
            ],
            "rules": cfg.get("rules", []),
        }
        config_path = os.path.join(work_dir, "offline.yaml")
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(core_cfg, f, allow_unicode=True, sort_keys=False)

        server, dest_port = start_local_ping_server()
        proxy = f"http://127.0.0.1:{mixed_port}"
        log_path = os.path.join(work_dir, "offline.log")
        with open(log_path, "w", encoding="utf-8") as log:
            proc = subprocess.Popen([MIHOMO_BIN, "-d", work_dir, "-f", config_path], stdout=log, stderr=log)
            try:
                for _ in range(40):
                    if proc.poll() is not None:
                        break
                    try:
                        with socket.create_connection(("127.0.0.1", mixed_port), timeout=0.25):
                            break
                    except OSError:
                        time.sleep(0.1)
                else:
                    check(False, "Offline Mihomo did not start")
                    return
                if proc.poll() is not None:
                    check(False, "Offline Mihomo exited during startup")
                    return

                def probe(host, executable="curl"):
                    rc, output, _ = run_curl(
                        f"http://{host}:{dest_port}/ping", proxy,
                        timeout=3, head_only=False, retries=0, executable=executable,
                    )
                    return rc == 0 and output == "LOCAL_OK\n200"

                def direct_match(host, predicate):
                    for _ in range(7):
                        with open(log_path, encoding="utf-8") as current_log:
                            records = parse_mihomo_logs(current_log.read())
                        if any(
                            r["dst"] == f"{host}:{dest_port}"
                            and r["chain"] == "DIRECT" and predicate(r["rule"])
                            for r in records
                        ):
                            return True
                        time.sleep(0.05)
                    return False

                def probe_direct(host, predicate, executable="curl", label=None):
                    for attempt in range(2):
                        replied = probe(host, executable)
                        if replied and direct_match(host, predicate):
                            return True
                        reason = "HTTP 200 received without an exact DIRECT log entry" if replied else "No local HTTP 200"
                        action = "retry" if attempt == 0 else "final attempt"
                        print(f"  [{action}] {label or host}: {reason}")
                    return False

                for host in hosts:
                    check(
                        probe_direct(host, lambda rule: rule.startswith("Domain")),
                        f"Remote-desktop domain {host} uses built-in DIRECT with proxy groups blocked",
                    )

                for name in processes:
                    # Pace exits and launches so short-lived fixtures do not contend with process lookup.
                    time.sleep(0.075)
                    executable = os.path.join(work_dir, name)
                    shutil.copyfile(curl_path, executable)
                    os.chmod(executable, 0o700)
                    check(
                        probe_direct("127.0.0.1", lambda rule: rule == f"ProcessName({name})", executable, name),
                        f"Remote-desktop process {name} uses built-in DIRECT for a raw IP",
                    )

                for host in ("127.0.0.1", *unrelated_hosts):
                    check(not probe(host), f"Unrelated traffic to {host} still uses blocked policy groups")
            finally:
                server.shutdown()
                if proc.poll() is None:
                    proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def main():
    parser = argparse.ArgumentParser(description="Verify Antigravity routing through an isolated Mihomo instance.")
    parser.add_argument("yaml_file", nargs="?", default=DEFAULT_CONFIG, help=f"scheme to verify (default: {DEFAULT_CONFIG})")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--generation-model", metavar="MODEL", help="send one live request using this agy model slug")
    mode.add_argument("--remote-desktop-only", action="store_true", help="verify only the remote-desktop routes with local traffic")
    args = parser.parse_args()
    target_name = args.yaml_file
    yaml_path = target_name if os.path.isabs(target_name) else os.path.join(WORKSPACE, target_name)
    assert os.path.exists(yaml_path), f"Config not found: {yaml_path}"
    print(f"=== Testing Clash Verge Scheme: {yaml_path} ===\n")

    failures = []

    def check(cond, msg):
        if cond:
            print(f"  [PASS] {msg}")
        else:
            print(f"  [FAIL] {msg}")
            failures.append(msg)

    if args.remote_desktop_only:
        with open(yaml_path, "r", encoding="utf-8") as f:
            verify_remote_desktop_direct(yaml.safe_load(f), check)
        sys.exit(bool(failures))

    # ------------------------------------------------------------------
    # 1. Official verge-mihomo -t validation
    # ------------------------------------------------------------------
    print("[1/8] Running verge-mihomo -t config validation...")
    t_res = subprocess.run(
        [MIHOMO_BIN, "-d", WORKSPACE, "-t", "-f", yaml_path],
        capture_output=True, text=True
    )
    check(t_res.returncode == 0, f"verge-mihomo -t exited with code {t_res.returncode}")
    if t_res.returncode != 0:
        print(t_res.stdout)
        print(t_res.stderr)
        sys.exit(1)

    with open(yaml_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    has_v3_providers = "antigravity-miaoz-direct" in cfg.get("proxy-providers", {})
    groups = {group["name"]: group for group in cfg.get("proxy-groups", [])}
    selector_cfg = groups.get("Antigravity", {})
    stable_cfg = groups.get("Antigravity 美国稳态主备", {})
    auto_cfg = groups.get("Antigravity 美国自动", {})
    has_stable_group = bool(stable_cfg)
    layout = detect_layout(yaml_path, groups, cfg.get("rules", []))
    expected_candidates = ANTIGRAVITY_CANDIDATES.get(layout)
    if layout in (9, 10, 11):
        configured_providers = cfg.get("proxy-providers", {})
        health_intervals = {
            name: configured_providers.get(name, {}).get("health-check", {}).get("interval")
            for name in selector_cfg.get("use", [])
        }
        check(
            auto_cfg.get("interval") == 60
            and len(health_intervals) == 4
            and all(interval == 60 for interval in health_intervals.values()),
            f"Antigravity URL-test and its four providers refresh every 60s: {health_intervals}",
        )
        rule_keys = [rule_match_key(rule) for rule in cfg.get("rules", [])]
        check(len(rule_keys) == len(set(rule_keys)), "Route list has no repeated matching conditions")
    if layout in (10, 11):
        check(
            set(auto_cfg.get("use", [])) == V10_AUTO_PROVIDERS and auto_cfg.get("tolerance") == 150,
            "Antigravity automatic group uses only Feiniaoyun and Miaoz Direct with 150 ms tolerance",
        )

    # ------------------------------------------------------------------
    # 2. Launch isolated runtime Mihomo instance
    # ------------------------------------------------------------------
    print("\n[2/8] Launching isolated verge-mihomo runtime (no TUN, isolated ports)...")
    runtime_cfg = dict(cfg)
    runtime_cfg["mode"] = "rule"
    runtime_cfg["mixed-port"] = MIXED_PORT
    runtime_cfg["allow-lan"] = False
    runtime_cfg["log-level"] = "info"
    runtime_cfg["ipv6"] = False
    runtime_cfg["external-controller"] = f"127.0.0.1:{CTRL_PORT}"
    runtime_cfg["tun"] = {"enable": False}
    runtime_cfg["dns"] = {"enable": False}
    rules = list(runtime_cfg.get("rules", []))
    ubuntu_rule = "DOMAIN,connectivity-check.ubuntu.com,DIRECT"
    if ubuntu_rule not in rules:
        rules.insert(0, ubuntu_rule)
    runtime_cfg["rules"] = rules

    cv_dir = os.path.expanduser("~/.local/share/io.github.clash-verge-rev.clash-verge-rev")
    with tempfile.TemporaryDirectory(prefix="mihomo-verify-") as td:
        os.symlink(os.path.join(WORKSPACE, "profiles"), os.path.join(td, "profiles"))
        for geo in ("Country.mmdb", "geoip.dat", "geosite.dat", "ASN.mmdb"):
            src_geo = os.path.join(cv_dir, geo)
            if os.path.exists(src_geo):
                os.symlink(src_geo, os.path.join(td, geo))
        cfg_file = os.path.join(td, "runtime.yaml")
        log_file = os.path.join(td, "mihomo.log")
        with open(cfg_file, "w", encoding="utf-8") as f:
            yaml.safe_dump(runtime_cfg, f, allow_unicode=True, sort_keys=False)

        lf = open(log_file, "w+", encoding="utf-8")
        proc = subprocess.Popen(
            [MIHOMO_BIN, "-d", td, "-f", cfg_file],
            stdout=lf, stderr=subprocess.STDOUT,
        )
        local_srv, local_port = start_local_ping_server()
        proxy_url = f"http://127.0.0.1:{MIXED_PORT}"

        try:
            ready = False
            for _ in range(30):
                try:
                    ctrl_get("/version")
                    ready = True
                    break
                except Exception:
                    time.sleep(0.3)
            check(ready, "Isolated Mihomo API is reachable")
            if not ready:
                sys.exit(1)

            health_check_wait = 10 if expected_candidates else 7
            print(f"  Waiting {health_check_wait}s for startup US-node health checks...")
            time.sleep(health_check_wait)

            live_cfgs = ctrl_get("/configs")
            provs = ctrl_get("/providers/proxies").get("providers", {})
            proxies = ctrl_get("/proxies").get("proxies", {})
            ag_grp = proxies.get("Antigravity", {})
            ag_options = ag_grp.get("all", [])

            if has_v3_providers:
                check(
                    live_cfgs.get("keep-alive-idle") == 15
                    and live_cfgs.get("keep-alive-interval") == 15
                    and live_cfgs.get("disable-keep-alive") is False,
                    f"TCP keep-alive active: idle={live_cfgs.get('keep-alive-idle')}s interval={live_cfgs.get('keep-alive-interval')}s"
                )
                mz_d = [p["name"] for p in provs.get("antigravity-miaoz-direct", {}).get("proxies", [])]
                mz_m = [p["name"] for p in provs.get("antigravity-miaoz-transit", {}).get("proxies", [])]
                mz_c = [p["name"] for p in provs.get("antigravity-miaoz-cf", {}).get("proxies", [])]
                fn_candidates = [p["name"] for p in provs.get("antigravity-feiniaoyun", {}).get("proxies", [])]
                print(f"  antigravity-miaoz-direct ({len(mz_d)}): {mz_d}")
                print(f"  antigravity-miaoz-transit ({len(mz_m)}): {mz_m}")
                print(f"  antigravity-miaoz-cf ({len(mz_c)}): {mz_c}")
                print(f"  antigravity-feiniaoyun ({len(fn_candidates)}): {fn_candidates}")

                check(mz_d == ["🇺🇸 美国 🄳"], f"antigravity-miaoz-direct strictly contains DMIT US node: {mz_d}")
                check(mz_m == ["🇺🇸 美国 🄼"], f"antigravity-miaoz-transit strictly contains transit US node: {mz_m}")
                check(mz_c == ["🇺🇸 美国 🄲"], f"antigravity-miaoz-cf strictly isolates CF US node: {mz_c}")
                if layout in (6, 7, 8, 9, 10, 11):
                    expected_fn_candidates = (
                        V10_FEINIAOYUN_CANDIDATES if layout in (10, 11) else FEINIAOYUN_ANTIGRAVITY_NODES
                    )
                    check(sorted(fn_candidates) == sorted(expected_fn_candidates), f"Feiniaoyun provider candidates: {fn_candidates}")
                else:
                    check(fn_candidates and all("美国" in n for n in fn_candidates), f"antigravity-feiniaoyun has {len(fn_candidates)} US-only nodes")
                check(len(ag_options) == len(set(ag_options)), f"Antigravity group has zero duplicate entries (count={len(ag_options)})")

                ag_stable = proxies.get("Antigravity 美国稳态主备", {})
                ag_auto = proxies.get("Antigravity 美国自动", {})
                mz_us = proxies.get("喵子美国专线", {})
                fn_grp = proxies.get("飞鸟云美国专线", {})
                print(f"  Antigravity now={ag_grp.get('now')} | all_count={len(ag_options)}")
                if ag_stable:
                    print(f"  Antigravity 美国稳态主备 now={ag_stable.get('now')} | type={ag_stable.get('type')}")
                print(f"  Antigravity 美国自动 now={ag_auto.get('now')} | type={ag_auto.get('type')}")
                if mz_us:
                    print(f"  喵子美国专线 now={mz_us.get('now')} | type={mz_us.get('type')}")
                if fn_grp:
                    print(f"  飞鸟云美国专线 now={fn_grp.get('now')} | type={fn_grp.get('type')}")

                auto_now = ag_auto.get("now")
                check("🇺🇸 美国 🄲" not in ag_auto.get("all", []), "Cloudflare node (🇺🇸 美国 🄲) excluded from Antigravity 美国自动")
                if has_stable_group:
                    check(ag_grp.get("now") == "Antigravity 美国稳态主备", f"Antigravity defaults to sticky fallback 'Antigravity 美国稳态主备' (got: {ag_grp.get('now')})")
                    check(ag_stable.get("type") == "Fallback", f"Antigravity 美国稳态主备 is Fallback type (got: {ag_stable.get('type')})")
                    check("🇺🇸 美国 🄲" not in ag_stable.get("all", []), "Cloudflare node (🇺🇸 美国 🄲) excluded from Antigravity 美国稳态主备")
                    stable_candidates = ag_stable.get("all", [])
                    stable_now = ag_stable.get("now")
                    if expected_candidates:
                        check(stable_candidates == expected_candidates, f"Sticky fallback candidate priority: {stable_candidates}")
                        check(ag_auto.get("all") == expected_candidates, f"Automatic group candidate list: {ag_auto.get('all')}")
                        check(auto_now in expected_candidates, f"Automatic group selected an approved candidate: {auto_now}")
                        check(
                            ag_stable.get("testUrl") == OAUTH_TOKEN_URL and ag_stable.get("expectedStatus") == "404"
                            and ag_auto.get("testUrl") == CLOUD_CODE_URL,
                            f"Fallback health check: {ag_stable.get('testUrl')} HEAD {ag_stable.get('expectedStatus')} | automatic: {ag_auto.get('testUrl')}"
                        )
                        health = {
                            proxy["name"]: proxy.get("extra", {})
                            for provider_name in stable_cfg.get("use", [])
                            for proxy in provs.get(provider_name, {}).get("proxies", [])
                        }
                        missing_history = [
                            (name, url) for name in expected_candidates for url in (OAUTH_TOKEN_URL, CLOUD_CODE_URL)
                            if not health.get(name, {}).get(url, {}).get("history")
                        ]
                        oauth_alive = [
                            name for name in expected_candidates if health.get(name, {}).get(OAUTH_TOKEN_URL, {}).get("alive")
                        ]
                        check(not missing_history, f"Provider histories for OAuth and Cloud Code | missing: {missing_history}")
                        check(oauth_alive and stable_now == oauth_alive[0], f"Fallback selected {stable_now} | OAuth-healthy priority: {oauth_alive}")
                    else:
                        check(
                            stable_candidates[:1] == ["🇺🇸 美国 🄳"] and stable_now in stable_candidates,
                            f"Legacy fallback lists the DMIT node first | active: {stable_now}"
                        )
                        check("美国" in (auto_now or ""), f"Antigravity 美国自动 selected live US node: {auto_now}")
                else:
                    check("Antigravity 美国稳态主备" not in proxies, "Antigravity 美国稳态主备 group has been removed")
                    check(ag_grp.get("now") == "Antigravity 美国自动", f"Antigravity defaults to 'Antigravity 美国自动' (got: {ag_grp.get('now')})")
                    check(ag_auto.get("all") == expected_candidates, f"Automatic group candidate list: {ag_auto.get('all')}")
                    check(auto_now in expected_candidates, f"Automatic group selected an approved candidate: {auto_now}")
                    check(ag_auto.get("testUrl") == CLOUD_CODE_URL, f"Automatic health check URL: {ag_auto.get('testUrl')}")
                    health = {
                        proxy["name"]: proxy.get("extra", {})
                        for provider_name in auto_cfg.get("use", [])
                        for proxy in provs.get(provider_name, {}).get("proxies", [])
                    }
                    missing_history = [
                        name for name in expected_candidates
                        if not health.get(name, {}).get(CLOUD_CODE_URL, {}).get("history")
                    ]
                    check(not missing_history, f"Provider histories for Cloud Code | missing: {missing_history}")
                if layout == 5:
                    expected_selectors = ["Antigravity 美国稳态主备", "Antigravity 美国自动", "喵子美国专线"]
                    check(
                        ag_options == expected_selectors + expected_candidates,
                        f"Antigravity manual options: {ag_options}"
                    )
                    check(
                        "飞鸟云美国专线" not in proxies and mz_us.get("all") == expected_candidates,
                        f"Manual US line: 喵子 {mz_us.get('all')} | 飞鸟云 line present={bool(fn_grp)}"
                    )
                elif layout == 6:
                    expected_selectors = ["Antigravity 美国稳态主备", "Antigravity 美国自动", "飞鸟云美国专线"]
                    check(
                        ag_options[:len(expected_selectors)] == expected_selectors
                        and sorted(ag_options[len(expected_selectors):]) == sorted(expected_candidates),
                        f"Antigravity manual options: {ag_options}"
                    )
                    check(
                        "喵子美国专线" not in proxies and fn_grp.get("all") == expected_candidates
                        and fn_grp.get("now") in expected_candidates and fn_grp.get("testUrl") == CLOUD_CODE_URL,
                        f"Manual US line: 飞鸟云 {fn_grp.get('all')} | active: {fn_grp.get('now')} | 喵子 line present={bool(mz_us)}"
                    )
                elif layout == 7:
                    expected_selectors = ["Antigravity 美国稳态主备", "Antigravity 美国自动"]
                    check(
                        ag_options[:len(expected_selectors)] == expected_selectors
                        and sorted(ag_options[len(expected_selectors):]) == sorted(V7_MANUAL_CANDIDATES),
                        f"Antigravity manual options: {ag_options}"
                    )
                    dedicated_groups = [name for name in ("飞鸟云美国专线", "喵子美国专线") if name in proxies]
                    check(not dedicated_groups, f"Dedicated Antigravity groups present: {dedicated_groups}")
                elif layout in (8, 9, 10, 11):
                    expected_selectors = ["Antigravity 美国自动"]
                    manual_candidates = V10_MANUAL_CANDIDATES if layout in (10, 11) else V7_MANUAL_CANDIDATES
                    check(
                        ag_options[:len(expected_selectors)] == expected_selectors
                        and sorted(ag_options[len(expected_selectors):]) == sorted(manual_candidates),
                        f"Antigravity manual options: {ag_options}"
                    )
                    removed_groups = [name for name in ("Antigravity 美国稳态主备", "飞鸟云美国专线", "喵子美国专线") if name in proxies]
                    check(not removed_groups, f"Removed Antigravity groups still present: {removed_groups}")
                    if layout in (9, 10, 11):
                        for name in ("Antigravity 美国自动", "自动选择", "♻️ 自动选择"):
                            group = proxies.get(name, {})
                            check(
                                group.get("type") == "URLTest" and group.get("fixed") == "",
                                f"{name} starts in URL-test mode with no fixed node",
                            )
            else:
                ag_mz = [p["name"] for p in provs.get("antigravity-miaoz", {}).get("proxies", [])]
                ag_fn = [p["name"] for p in provs.get("antigravity-feiniaoyun", {}).get("proxies", [])]
                check(len(ag_mz) == 3 and all("美国" in n for n in ag_mz), f"antigravity-miaoz has strictly 3 US nodes: {ag_mz}")
                check(ag_fn and all("美国" in n for n in ag_fn), f"antigravity-feiniaoyun has {len(ag_fn)} US-only nodes")
                check("美国" in (proxies.get("Antigravity 美国自动", {}).get("now") or ""), "Antigravity 美国自动 selected live US node")

            check("DIRECT" not in ag_options, "Antigravity group has NO DIRECT option")
            if layout not in (6, 7, 8, 9, 10, 11):
                check(
                    not any(k in x for x in ag_options for k in ("香港", "日本", "狮城", "台湾", "英国", "德国", "印度", "土国")),
                    "Antigravity group has ZERO non-US nodes"
                )

            # Static audit of PROCESS-PATH-REGEX against all real Antigravity executables on disk
            proc_rule = next((r for r in cfg.get("rules", []) if r.startswith("PROCESS-PATH-REGEX,")), "")
            proc_pat = proc_rule.split(",", 2)[1] if proc_rule else ""
            must_match = [
                "/home/mike/.local/opt/google-antigravity/antigravity",
                "/home/mike/.local/opt/google-antigravity/resources/bin/language_server",
                "/home/mike/.local/opt/google-antigravity/chrome_crashpad_handler",
                "/home/mike/.local/bin/agy",
                "/home/mike/.local/bin/agy.1795454350022895753.old",
                "/home/mike/.config/Antigravity/bin/agy-node",
                "/home/mike/.gemini/antigravity/bin/agentapi",
                "/home/mike/.gemini/antigravity/builtin/plugins/swarm/sidecars/swarm_board/main.mjs",
                "/home/mike/.cache/antigravity-updater/pending/update",
            ]
            must_not_match = [
                "/usr/bin/curl",
                "/usr/bin/python3",
                "/usr/lib/chatgpt/ChatGPT",
                "/usr/lib/chatgpt/resources/codex",
                "/home/mike/.local/bin/agysomething",
            ]
            check(
                bool(proc_pat) and all(re.search(proc_pat, p) for p in must_match) and not any(re.search(proc_pat, p) for p in must_not_match),
                f"PROCESS-PATH-REGEX matches all {len(must_match)} Antigravity paths and rejects all {len(must_not_match)} non-Antigravity paths"
            )

            lf.flush()
            log_pos = os.path.getsize(log_file)

            def read_new_records():
                nonlocal log_pos
                time.sleep(0.25)
                lf.flush()
                with open(log_file, "r", encoding="utf-8", errors="replace") as rf:
                    rf.seek(log_pos)
                    chunk = rf.read()
                    log_pos = rf.tell()
                return parse_mihomo_logs(chunk), chunk

            # ------------------------------------------------------------------
            # 3. Process-Path Matching (agy-node) + US Exit IP Geolocation
            # ------------------------------------------------------------------
            print("\n[3/8] Testing Antigravity binary (agy-node) PROCESS-PATH-REGEX + US Exit IP Geolocation...")
            read_new_records()

            trace_res = run_agy_node_http("https://www.cloudflare.com/cdn-cgi/trace", proxy_url)
            recs_trace, _ = read_new_records()
            trace_kv = dict(line.split("=", 1) for line in trace_res["body"].splitlines() if "=" in line)
            print(f"  agy-node -> cloudflare trace: ip={trace_kv.get('ip')} loc={trace_kv.get('loc')} colo={trace_kv.get('colo')}")
            matched_trace = [r for r in recs_trace if "cloudflare.com" in r["dst"]]
            check(trace_kv.get("loc") == "US", f"agy-node actual exit IP country is US (loc={trace_kv.get('loc')}, ip={trace_kv.get('ip')})")
            check(
                any("ProcessPathRegex" in r["rule"] and matches_antigravity_chain(r["chain"], expected_candidates) for r in matched_trace),
                f"agy-node -> cloudflare.com matched ProcessPathRegex -> Antigravity (US): {matched_trace[0]['chain'] if matched_trace else 'NONE'}"
            )

            geo_res = run_agy_node_http("https://ipinfo.io/json", proxy_url)
            recs_geo, _ = read_new_records()
            geo_j = json.loads(geo_res["body"])
            print(f"  agy-node -> ipinfo.io: ip={geo_j.get('ip')} country={geo_j.get('country')} region={geo_j.get('region')} city={geo_j.get('city')} org={geo_j.get('org')}")
            matched_geo = [r for r in recs_geo if "ipinfo.io" in r["dst"]]
            check(geo_j.get("country") == "US", f"ipinfo.io confirms US exit ({geo_j.get('city')}, {geo_j.get('region')}, {geo_j.get('country')})")
            check(
                any("ProcessPathRegex" in r["rule"] and matches_antigravity_chain(r["chain"], expected_candidates) for r in matched_geo),
                f"agy-node -> ipinfo.io matched ProcessPathRegex -> Antigravity: {matched_geo[0]['chain'] if matched_geo else 'NONE'}"
            )

            # ------------------------------------------------------------------
            # 4. Antigravity Process Localhost/LAN DIRECT Bypass
            # ------------------------------------------------------------------
            print("\n[4/8] Testing Antigravity binary localhost/127.0.0.1 DIRECT bypass...")
            for host in ("127.0.0.1", "localhost"):
                res_loc = run_agy_node_http(f"http://{host}:{local_port}/ping", proxy_url)
                recs_loc, _ = read_new_records()
                matched_loc = [r for r in recs_loc if str(local_port) in r["dst"]]
                check(
                    res_loc["status"] == 200 and res_loc["body"] == "LOCAL_OK"
                    and any("DIRECT" in r["chain"] and "AND" in r["rule"] for r in matched_loc),
                    f"agy-node -> {host}:{local_port} bypassed proxy via AND -> DIRECT"
                )

            # ------------------------------------------------------------------
            # 5. Domain Rules via Non-Antigravity Process (curl = Browser OAuth / MCP / SDK)
            # ------------------------------------------------------------------
            print("\n[5/8] Testing Antigravity/CloudCode/AI/OAuth/Updater/googleapis domain rules via curl...")
            domain_cases = [
                ("https://antigravity.google", "antigravity.google"),
                ("https://daily-cloudcode-pa.googleapis.com", "daily-cloudcode-pa.googleapis.com"),
                ("https://cloudcode-pa.googleapis.com", "cloudcode-pa.googleapis.com"),
                ("https://aicode.googleapis.com", "aicode.googleapis.com"),
                ("https://generativelanguage.googleapis.com", "generativelanguage.googleapis.com"),
                ("https://us-central1-aiplatform.googleapis.com", "us-central1-aiplatform.googleapis.com"),
                ("https://us-discoveryengine.googleapis.com", "us-discoveryengine.googleapis.com"),
                ("https://antigravity-hub-auto-updater-974169037036.us-central1.run.app/manifest/", "antigravity-hub-auto-updater"),
                ("https://accounts.google.com", "accounts.google.com"),
                ("https://oauth2.googleapis.com", "oauth2.googleapis.com"),
                ("https://www.googleapis.com", "www.googleapis.com"),
                ("https://play.googleapis.com", "play.googleapis.com"),
                ("https://lh3.googleusercontent.com", "lh3.googleusercontent.com"),
                ("https://www.gstatic.com/generate_204", "www.gstatic.com"),
            ]
            for url, needle in domain_cases:
                rc, code, err = run_curl(url, proxy_url, timeout=12, head_only=True)
                recs, _ = read_new_records()
                matched = [r for r in recs if needle in r["dst"]]
                ok_route = any(matches_antigravity_chain(r["chain"], expected_candidates) for r in matched)
                ok_http = rc == 0 and code.isdigit() and int(code) in (200, 204, 301, 302, 400, 401, 403, 404)
                detail = f"{needle} -> HTTP {code} | rule={matched[0]['rule'] if matched else 'NONE'} | chain={matched[0]['chain'] if matched else 'NONE'}"
                check(ok_route and ok_http, detail)

            route_only_hosts = [
                "autopush-cloudcode-pa.googleapis.com",
                "businessaicode.us.rep.googleapis.com",
            ]
            if layout in (9, 10, 11):
                route_only_hosts.extend([
                    "gemini.google.com",
                    "notebooklm.google",
                    "notebooklm.google.com",
                    "notebook.google.com",
                    "notebooklm.cloud.google.com",
                    "discoveryengine.us.rep.googleapis.com",
                    "aiplatform.us.rep.googleapis.com",
                    "cloudaicompanion.googleapis.com",
                ])
            for host in route_only_hosts:
                rc, code, err = run_curl(f"https://{host}", proxy_url, timeout=8, head_only=True)
                recs, _ = read_new_records()
                matched = [r for r in recs if host in r["dst"]]
                ok_route = any(matches_antigravity_chain(r["chain"], expected_candidates) for r in matched)
                check(ok_route, f"Google AI endpoint {host} -> rule={matched[0]['rule'] if matched else 'NONE'} | chain={matched[0]['chain'] if matched else 'NONE'}")

            for url, content_type, expected_status in (
                (OAUTH_TOKEN_URL, "application/x-www-form-urlencoded", "400"),
                (f"{CLOUD_CODE_URL}/v1internal:loadCodeAssist", "application/json", "401"),
            ):
                rc, code, _ = run_curl(
                    url, proxy_url, head_only=False, retries=0,
                    extra_args=["--data", "", "--header", f"Content-Type: {content_type}", "--output", "/dev/null"],
                )
                recs, _ = read_new_records()
                dst = f"{urllib.parse.urlsplit(url).hostname}:443"
                route = next(
                    (r for r in recs if r["dst"] == dst and matches_antigravity_chain(r["chain"], expected_candidates)),
                    None,
                )
                check(
                    rc == 0 and code == expected_status and route is not None,
                    f"Empty POST {url} -> HTTP {code} (expected {expected_status}) | curl={rc} | chain={route['chain'] if route else 'NONE'}"
                )

            if args.generation_model:
                read_new_records()
                generation = run_agy_generation(args.generation_model, proxy_url)
                generation_routes, _ = read_new_records()
                if generation == "success" and not any(
                    "cloudcode-pa.googleapis.com" in route["dst"] and matches_antigravity_chain(route["chain"], expected_candidates)
                    for route in generation_routes
                ):
                    generation = "isolated Antigravity route unconfirmed"
                check(generation == "success", f"Antigravity generation: {generation}")

            # ------------------------------------------------------------------
            # 6. TLS SNI Sniffing Test (Raw IP Connection simulating Chrome DoH)
            # ------------------------------------------------------------------
            print("\n[6/8] Testing TLS SNI Sniffer (raw IP -> accounts.google.com)...")
            google_ip = resolve_google_ipv4(proxy_url)
            read_new_records()
            if google_ip:
                s = socket.create_connection(("127.0.0.1", MIXED_PORT), timeout=10)
                s.sendall(f"CONNECT {google_ip}:443 HTTP/1.1\r\nHost: {google_ip}:443\r\n\r\n".encode())
                s.recv(4096)
                ctx = ssl.create_default_context()
                tls_s = ctx.wrap_socket(s, server_hostname="accounts.google.com")
                tls_s.sendall(b"HEAD / HTTP/1.1\r\nHost: accounts.google.com\r\nConnection: close\r\n\r\n")
                tls_resp = tls_s.recv(512).decode(errors="replace")
                tls_s.close()
                recs_sni, _ = read_new_records()
                matched_sni = [r for r in recs_sni if "accounts.google.com" in r["dst"] or google_ip in r["dst"]]
                print(f"  Raw IP {google_ip}:443 with SNI accounts.google.com -> HTTP: {tls_resp.splitlines()[0] if tls_resp else 'empty'}")
                check(
                    any(matches_antigravity_chain(r["chain"], expected_candidates) for r in matched_sni),
                    f"TLS SNI sniffer caught raw-IP connection to {google_ip} (SNI accounts.google.com) -> Antigravity (US)"
                )
            else:
                check(False, "Could not obtain Google IP via dns.google for SNI test")

            # ------------------------------------------------------------------
            # 7. Persistent Keep-Alive Connection Stability Check (Anti-EOF)
            # ------------------------------------------------------------------
            print("\n[7/8] Testing persistent TLS keep-alive stability on daily-cloudcode-pa.googleapis.com...")
            read_new_records()
            ka_statuses = test_persistent_keepalive_connection(
                "daily-cloudcode-pa.googleapis.com", MIXED_PORT, iterations=6, idle_gap=1.0
            )
            ka_recs, _ = read_new_records()
            ka_matched = [r for r in ka_recs if "daily-cloudcode-pa.googleapis.com" in r["dst"]]
            check(
                len(ka_statuses) == 6 and all(st == 404 for st in ka_statuses)
                and len(ka_matched) == 1 and matches_antigravity_chain(ka_matched[0]["chain"], expected_candidates),
                f"Single persistent TLS tunnel completed 6/6 keep-alive requests with 0 EOF over {ka_matched[0]['chain'] if ka_matched else 'NONE'} (statuses={ka_statuses})"
            )

            # ------------------------------------------------------------------
            # 8. Non-Regression Checks (Existing Dual-Subscription & YouTube Protection)
            # ------------------------------------------------------------------
            print("\n[8/8] Testing non-regression of existing dual-subscription rules & YouTube API protection...")
            non_reg = [
                ("https://youtubei.googleapis.com", "youtubei.googleapis.com", "📺 YouTube"),
                ("https://www.youtube.com", "www.youtube.com", "📺 YouTube"),
                ("https://chatgpt.com/api/auth/session", "chatgpt.com", "🤖 ChatGPT"),
                ("https://api.github.com", "api.github.com", "🚀 代理节点"),
                ("http://connectivity-check.ubuntu.com", "connectivity-check.ubuntu.com", "DIRECT"),
                ("https://www.baidu.com", "www.baidu.com", "🎯 国内流量"),
            ]
            if layout != 11:
                non_reg.append(("https://www.todesk.com", "www.todesk.com", "🎯 国内流量"))
            if layout in (9, 10, 11):
                non_reg.append(("https://safebrowsing.googleapis.com", "safebrowsing.googleapis.com", "🚀 代理节点"))
            for url, needle, expected_group in non_reg:
                rc, code, err = run_curl(url, proxy_url, timeout=10, head_only=True)
                recs, _ = read_new_records()
                matched = [r for r in recs if needle in r["dst"]]
                ok = any(r["chain"].partition("[")[0] == expected_group for r in matched)
                check(ok, f"Non-regression {needle} -> expected '{expected_group}' | got chain={matched[0]['chain'] if matched else 'NONE'} (HTTP {code})")

            # Verify alternate / manual Antigravity selector choices.
            if layout in (8, 9, 10, 11):
                selected_auto_now = proxies.get("Antigravity 美国自动", {}).get("now")
                option_checks = [(selected_auto_now, [selected_auto_now])] if selected_auto_now else []
            else:
                alt_mode = "Antigravity 美国自动" if has_stable_group else "Antigravity 美国故障转移"
                option_checks = [(alt_mode, expected_candidates)]
                if layout == 6:
                    option_checks.extend((candidate, [candidate]) for candidate in expected_candidates)
            selector_path = "/proxies/" + urllib.parse.quote("Antigravity")
            for option, candidates in option_checks:
                ctrl_put(selector_path, {"name": option})
                ag_after = ctrl_get(selector_path)
                read_new_records()
                trace = run_agy_node_http("https://www.cloudflare.com/cdn-cgi/trace", proxy_url)
                exit_info = dict(line.split("=", 1) for line in trace["body"].splitlines() if "=" in line)
                trace_records, _ = read_new_records()
                route = next((r for r in trace_records if "cloudflare.com" in r["dst"]), None)
                check(
                    ag_after.get("now") == option and exit_info.get("loc") == "US"
                    and route is not None and matches_antigravity_chain(route["chain"], candidates),
                    f"Antigravity option {option} verified US exit: ip={exit_info.get('ip')} loc={exit_info.get('loc')} chain={route['chain'] if route else 'NONE'}"
                )
            if layout in (10, 11):
                manual_cf = "🇺🇸 美国 🄲"
                ctrl_put(selector_path, {"name": manual_cf})
                auto_after = ctrl_get("/proxies/" + urllib.parse.quote("Antigravity 美国自动"))
                check(
                    ctrl_get(selector_path).get("now") == manual_cf
                    and auto_after.get("all") == expected_candidates
                    and auto_after.get("fixed") == "",
                    "Miaoz US C can be selected manually and remains outside automatic selection",
                )
                ctrl_put(selector_path, {"name": "Antigravity 美国自动"})

        finally:
            local_srv.shutdown()
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
            lf.close()

    if layout == 11:
        print("\nTesting remote-desktop routes with proxy groups blocked and local destinations...")
        verify_remote_desktop_direct(cfg, check)

    print("\n" + "=" * 60)
    if failures:
        print(f"FAILED: {len(failures)} check(s) failed:")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    else:
        print("ALL CHECKS PASSED 100%!")
        sys.exit(0)


if __name__ == "__main__":
    main()

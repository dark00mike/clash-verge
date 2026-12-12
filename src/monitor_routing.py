#!/usr/bin/env python3
"""Record routing changes from the local Mihomo Unix socket and classify Agy errors."""

import argparse
from datetime import datetime, timedelta
import fcntl
import hashlib
import http.client
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import re
import secrets
import socket
import stat
import subprocess
import sys
import time


UNIT = "clash-routing-monitor.service"
GROUPS = (
    "Antigravity", "Antigravity 美国自动", "飞鸟云", "自动选择", "故障转移",
    "🚀 代理节点", "♻️ 自动选择", "🤖 ChatGPT", "ChatGPT 会话测速",
)
AGY_PROVIDERS = (
    "antigravity-feiniaoyun", "antigravity-miaoz-direct",
    "antigravity-miaoz-transit", "antigravity-miaoz-cf",
)
SAFE_NODE = re.compile(
    r"(?:(?:VLESS-)?美国[0-9]{2}(?:-hy2)?|(?:日本|新加坡)[0-9]{2}|台湾[0-9]{1,2}家宽|"
    r"(?:🇭🇰 香港|🇸🇬 狮城|🇨🇳 台湾|🇯🇵 日本|🇮🇳 印度|🇺🇸 美国|🇬🇧 英国|🇩🇪 德国|🇹🇷 土国)"
    r" [🄳🄼🄲](?: \| [AB])?)"
)
LOG_HEADER = re.compile(
    rb"\b([IWEF])(\d{4}) (\d{2}:\d{2}:\d{2})\.\d+\s+\d+\s+([\w./-]+\.go):\d+\] "
)
ENDPOINTS = {
    b"oauth2.googleapis.com": "oauth",
    b"daily-cloudcode-pa.googleapis.com": "cloud_code",
    b"aicode.googleapis.com": "aicode",
}
ERRORS = (
    ("region_rejected", re.compile(rb"user location is not supported|your location is not eligible")),
    ("eof", re.compile(rb"\b(?:unexpected )?eof(?:\s|$|[.,;\"]|\\[nr])")),
    ("timeout", re.compile(rb"handshake timeout|i/o timeout|deadline exceeded|timeout awaiting response headers|client\.timeout")),
    ("connection_reset", re.compile(rb"connection reset by peer|connection refused|network is unreachable")),
    ("rate_limited", re.compile(rb"http 429\b|429 too many requests")),
)
QUOTA_STATUS = re.compile(rb'^\s*"status"\s*:\s*"RESOURCE_EXHAUSTED"\s*[,}]?\s*$')


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path):
        super().__init__("localhost", timeout=2)
        self.socket_path = socket_path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(str(self.socket_path))


def read_controller(socket_path, path, key=None):
    connection = UnixHTTPConnection(socket_path)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        if response.status == 404 and key is None:
            return {}
        if response.status != 200:
            raise ValueError("controller response status")
        records = json.loads(response.read(256 * 1024))
        if key is not None:
            records = records[key]
        if not isinstance(records, dict):
            raise ValueError("controller response structure")
        return records
    finally:
        connection.close()


def private_state(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("state directory must be private and owned by the current user")


def labeler(path):
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
    with os.fdopen(os.open(path / "node-key", flags, 0o600), "r+b") as key_file:
        fcntl.flock(key_file, fcntl.LOCK_EX)
        key = key_file.read(33)
        if len(key) != 32:
            key = secrets.token_bytes(32)
            key_file.seek(0)
            key_file.write(key)
            key_file.truncate()

    def label(name):
        if not isinstance(name, str) or not name:
            return None
        if name in GROUPS or name in ("DIRECT", "REJECT", "REJECT-DROP", "PASS") or SAFE_NODE.fullmatch(name):
            return name
        return "node-" + hashlib.blake2s(name.encode(), key=key, digest_size=8).hexdigest()

    return label


def route_state(proxies, name, label):
    root = proxies.get(name)
    if root is None:
        return None
    chain = [name]
    pins = {}
    while (group := proxies.get(chain[-1])) and isinstance(group.get("now"), str):
        current = chain[-1]
        if group.get("fixed"):
            pins[label(current)] = label(group["fixed"])
        target = group["now"]
        if not target or target in chain:
            break
        chain.append(target)
    return {"chain": [label(part) for part in chain], "fixed": pins}


def source_timestamp(value):
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value).astimezone().isoformat(timespec="seconds")
        except (OverflowError, ValueError):
            pass
    return None


def health_state(providers, automatic, label):
    health = {}
    for name in AGY_PROVIDERS:
        provider = providers.get(name, {})
        for node in provider.get("proxies", ()):
            node_name = node["name"]
            test = node.get("extra", {}).get(provider.get("testUrl"), {})
            history = test.get("history", ())
            latest = history[-1] if history else {}
            delay = latest.get("delay")
            status = "unknown"
            if type(delay) is int:
                status = "healthy" if test.get("alive") and delay > 0 else "unhealthy"
            health[(name, label(node_name))] = {
                "status": status, "automatic": node_name in automatic,
                "test_time": source_timestamp(latest.get("time")),
                "delay_ms": delay if type(delay) is int and 0 < delay <= 65535 else None,
            }
    return health


def make_event(event, **fields):
    return {"time": datetime.now().astimezone().isoformat(timespec="seconds"), "event": event, **fields}


class RoutingMonitor:
    def __init__(self, socket_path, label):
        self.socket_path = socket_path
        self.label = label
        self.connected = None
        self.routes = {}
        self.health = {}

    def collect(self):
        try:
            proxies = read_controller(self.socket_path, "/proxies", "proxies")
            providers = {
                name: read_controller(self.socket_path, "/providers/proxies/" + name)
                for name in AGY_PROVIDERS
            }
            routes = {name: route_state(proxies, name, self.label) for name in GROUPS}
            automatic = proxies.get("Antigravity 美国自动", {}).get("all", ())
            health = health_state(providers, automatic, self.label)
        except (OSError, http.client.HTTPException, KeyError, ValueError, TypeError, AttributeError):
            if self.connected is not False:
                self.connected = False
                yield make_event("core_unavailable")
            return
        if self.connected is not True:
            yield make_event("core_connected" if self.connected is None else "core_recovered")
            self.connected = True
        for group, current in routes.items():
            if group not in self.routes:
                yield make_event("route_observed", group=group, current=current)
            elif current != self.routes[group]:
                yield make_event("route_changed", group=group, current=current, previous=self.routes[group])
        for key in self.health.keys() | health.keys():
            previous = self.health.get(key)
            current = health.get(key)
            if previous is None or current is None or any(
                current[field] != previous[field] for field in ("status", "automatic")
            ):
                yield make_event(
                    "agy_health", provider=key[0], node=key[1], current=current,
                    previous_status=previous["status"] if previous else None,
                )
        self.routes = routes
        self.health = health


def agy_timestamp(month_day, clock, now):
    try:
        month_day, clock = month_day.decode("ascii"), clock.decode("ascii")
        timestamp = datetime.fromisoformat(f"{now.year}-{month_day[:2]}-{month_day[2:]}T{clock}")
        timestamp = timestamp.astimezone()
        if timestamp > now + timedelta(days=1):
            timestamp = timestamp.replace(year=timestamp.year - 1)
    except ValueError:
        return None
    return timestamp.isoformat(timespec="seconds")


class AgyLineClassifier:
    def __init__(self):
        self.quota_source_time = None
        self.next_lines = 0

    def feed(self, line, now):
        header = LOG_HEADER.search(line[:160])
        if not header:
            if self.next_lines:
                self.next_lines -= 1
                if QUOTA_STATUS.fullmatch(line):
                    self.next_lines = 0
                    return "rate_limited", "cloud_code", self.quota_source_time
            return None
        self.next_lines = 0
        level, month_day, clock, source = header.groups()
        message = line[header.end():].lower()
        endpoint = next((tag for host, tag in ENDPOINTS.items() if host in message), None)
        if (
            source == b"http_helpers.go" and endpoint == "cloud_code"
            and message.startswith(b"failed to make code assist backend request")
        ):
            self.quota_source_time = agy_timestamp(month_day, clock, now)
            if self.quota_source_time:
                self.next_lines = 8
        if level == b"I":
            return None
        if b"detected location:" in message and b"permission_denied" in message:
            category = "region_rejected"
            endpoint = endpoint or "aicode"
        else:
            category = next((name for name, pattern in ERRORS if pattern.search(message)), None)
        if category and (timestamp := agy_timestamp(month_day, clock, now)):
            return category, endpoint or "agy", timestamp


class AgyErrors:
    """Read appended lines. Keep repeated error categories from filling the local log."""

    def __init__(self, path):
        self.path = path
        self.recent = {}
        self.classifier = AgyLineClassifier()
        self.offset = 0
        self.inode = None
        try:
            info = path.stat()
            self.offset = info.st_size
            self.inode = info.st_dev, info.st_ino
        except OSError:
            pass

    def read_lines(self):
        try:
            with self.path.open("rb") as source:
                info = os.fstat(source.fileno())
                inode = info.st_dev, info.st_ino
                if inode != self.inode or info.st_size < self.offset:
                    self.inode, self.offset = inode, 0
                    self.classifier = AgyLineClassifier()
                source.seek(self.offset)
                block = source.read(256 * 1024)
                end = block.rfind(b"\n")
                if end >= 0:
                    self.offset += end + 1
                elif len(block) == 256 * 1024:
                    self.offset += len(block)
        except OSError:
            return

        yield from block[:end + 1].splitlines()

    def collect(self, now, monotonic):
        for line in self.read_lines():
            result = self.classifier.feed(line, now)
            if not result:
                continue
            category, endpoint, source_time = result
            key = category, endpoint
            if key in self.recent:
                last_write, _, count = self.recent[key]
                self.recent[key] = (last_write, source_time, count + 1)
                continue
            self.recent[key] = (monotonic, source_time, 0)
            yield make_event(
                "agy_error", category=category, endpoint=endpoint, source_time=source_time,
                occurrences=1,
            )
        for key, (last_write, source_time, count) in list(self.recent.items()):
            if monotonic - last_write >= 60:
                if count:
                    yield make_event(
                        "agy_error_summary", category=key[0], endpoint=key[1],
                        last_source_time=source_time, occurrences=count,
                    )
                del self.recent[key]


def install_service(state_dir):
    config_dir = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    unit_file = config_dir / "systemd" / "user" / UNIT
    unit_file.parent.mkdir(parents=True, exist_ok=True)

    def systemd_argument(value):
        value = str(value).replace("%", "%%").replace("$", "$$").replace("\\", "\\\\").replace('"', '\\"')
        return f'"{value}"'

    command = " ".join(map(systemd_argument, (
        sys.executable, "-B", Path(__file__).resolve(), "--state-dir", state_dir.resolve(),
    )))
    unit_file.write_text(
        "[Unit]\nDescription=Local Clash routing event recorder\nStartLimitIntervalSec=0\n"
        f"\n[Service]\nExecStart={command}\nRestart=on-failure\nRestartSec=5s\nUMask=0077\n"
        "\n[Install]\nWantedBy=default.target\n",
        encoding="utf-8",
    )
    for arguments in (("daemon-reload",), ("enable", UNIT), ("restart", UNIT)):
        subprocess.run(("systemctl", "--user", *arguments), check=True)


def make_log_handler(path, max_bytes=1024 * 1024):
    return RotatingFileHandler(path, maxBytes=max_bytes, backupCount=3, encoding="utf-8")


def daemon(state_dir, monitor, agy_errors):
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
    with os.fdopen(os.open(state_dir / "monitor.lock", flags, 0o600), "r+b") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("the routing recorder is already running")
        logger = logging.getLogger("routing")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        handler = make_log_handler(state_dir / "events.jsonl")
        logger.addHandler(handler)
        try:
            while True:
                for event in monitor.collect():
                    logger.info("%s", json.dumps(event, ensure_ascii=False))
                for event in agy_errors.collect(datetime.now().astimezone(), time.monotonic()):
                    logger.info("%s", json.dumps(event, ensure_ascii=False))
                time.sleep(10)
        finally:
            handler.close()
            logger.removeHandler(handler)


def main():
    state_home = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--once", action="store_true", help="print a read-only controller snapshot")
    modes.add_argument("--install-service", action="store_true", help="enable the local user service")
    parser.add_argument("--state-dir", type=Path, default=state_home / "clash-routing-monitor")
    args = parser.parse_args()
    os.umask(0o077)
    private_state(args.state_dir)
    if args.install_service:
        install_service(args.state_dir)
        return 0
    socket_path = Path(f"/run/clash-verge-service/users/{os.getuid()}/verge-mihomo.sock")
    monitor = RoutingMonitor(socket_path, labeler(args.state_dir))
    if args.once:
        disconnected = False
        for event in monitor.collect():
            print(json.dumps(event, ensure_ascii=False))
            disconnected |= event["event"] == "core_unavailable"
        return int(disconnected)
    agy_log = Path.home() / ".config" / "Antigravity" / "logs" / "language_server.log"
    daemon(args.state_dir, monitor, AgyErrors(agy_log))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

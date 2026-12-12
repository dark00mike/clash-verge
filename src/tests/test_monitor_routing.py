from datetime import datetime
from http.server import BaseHTTPRequestHandler
import json
import logging
from pathlib import Path
import socketserver
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from src.monitor_routing import (
    AgyErrors, AgyLineClassifier, RoutingMonitor, labeler, make_log_handler, private_state,
)


class RoutingMonitorTest(unittest.TestCase):
    def test_unix_controller_fixed_routes_health_and_recovery(self):
        marker = "https://private.example/secret?token=confidential"
        provider = "antigravity-feiniaoyun"
        selected = {"now": "美国10", "fixed": ""}
        candidate = {"alive": True, "history": [{"delay": 160}]}
        proxies = {
            "Antigravity": {"now": "Antigravity 美国自动"},
            "Antigravity 美国自动": {**selected, "all": ["美国10", marker]},
            "自动选择": {"now": marker, "fixed": marker},
        }
        responses = {
            "/proxies": {"proxies": proxies},
            "/providers/proxies/" + provider: {
                "testUrl": marker,
                "proxies": [{"name": "美国10", "extra": {marker: candidate}}],
            },
        }

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path not in responses:
                    self.send_error(404)
                    return
                payload = responses[self.path]
                if payload is None:
                    self.send_error(503)
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(payload).encode())

            def log_message(self, *args):
                pass

        with TemporaryDirectory() as directory:
            state = Path(directory)
            private_state(state)
            label = labeler(state)
            endpoint = state / "core.sock"
            with socketserver.UnixStreamServer(str(endpoint), Handler) as server:
                thread = Thread(target=server.serve_forever)
                thread.start()
                try:
                    monitor = RoutingMonitor(endpoint, label)
                    observed = list(monitor.collect())
                    self.assertEqual(observed[0]["event"], "core_connected")
                    self.assertNotIn(marker, json.dumps(observed))
                    self.assertEqual(labeler(state)(marker), label(marker))
                    self.assertEqual(list(monitor.collect()), [])

                    automatic = proxies["Antigravity 美国自动"]
                    automatic["fixed"] = "美国10"
                    fixed = {e["group"]: e for e in monitor.collect() if e["event"] == "route_changed"}
                    self.assertEqual(fixed["Antigravity"]["current"]["fixed"], {"Antigravity 美国自动": "美国10"})
                    self.assertEqual(fixed["Antigravity"]["previous"]["fixed"], {})

                    automatic.update(now=marker)
                    candidate.update(alive=False, history=[{"delay": 0}])
                    failed = list(monitor.collect())
                    self.assertTrue(any(event["event"] == "route_changed" for event in failed))
                    self.assertEqual(failed[-1]["current"]["status"], "unhealthy")

                    responses["/proxies"] = None
                    self.assertEqual([e["event"] for e in monitor.collect()], ["core_unavailable"])
                    self.assertEqual(list(monitor.collect()), [])
                    responses["/proxies"] = {"proxies": proxies}
                    candidate.update(alive=True, history=[{"delay": 155}])
                    recovered = list(monitor.collect())
                    self.assertEqual([e["event"] for e in recovered], ["core_recovered", "agy_health"])
                    self.assertEqual(recovered[-1]["current"]["status"], "healthy")
                finally:
                    server.shutdown()
                    thread.join()


class AgyErrorsTest(unittest.TestCase):
    NOW = datetime.fromisoformat("2026-12-12T10:32:01").astimezone()
    PREFIX = b"INFO: Antigravity Server Stderr:"
    REGION = PREFIX + b" E1212 10:22:35.000001  13 errorreport.go:282] User location is not supported for the API use."
    EOF = PREFIX + rb' E1212 10:23:07.000001  13 errorreport.go:282] Post "https://daily-cloudcode-pa.googleapis.com/private?token=private": EOF\n'
    TIMEOUT = PREFIX + b" W1212 10:32:32.000001  13 poll.go:10] TLS handshake timeout"

    def test_classifies_prefixed_errors_and_multiline_rate_limit(self):
        classifier = AgyLineClassifier()
        self.assertEqual(classifier.feed(self.REGION, self.NOW)[:2], ("region_rejected", "agy"))
        self.assertEqual(classifier.feed(self.EOF, self.NOW)[:2], ("eof", "cloud_code"))
        self.assertEqual(classifier.feed(self.TIMEOUT, self.NOW)[:2], ("timeout", "agy"))
        aicode = self.PREFIX + b" W1212 10:22:06.000001  13 aicode_fallback.go:117] FetchConfig PERMISSION_DENIED. Detected location: CN."
        self.assertEqual(classifier.feed(aicode, self.NOW)[:2], ("region_rejected", "aicode"))

        status = b'    "status": "RESOURCE_EXHAUSTED"'
        self.assertIsNone(classifier.feed(status, self.NOW))
        opening = self.PREFIX + (
            b" I1212 10:31:22.010341  13 http_helpers.go:1080] "
            b"Failed to make code assist backend request to https://daily-cloudcode-pa.googleapis.com: {"
        )
        for line in (opening, b'  "error": {', b'    "code": 429,'):
            self.assertIsNone(classifier.feed(line, self.NOW))
        self.assertEqual(classifier.feed(status, self.NOW)[:2], ("rate_limited", "cloud_code"))
        self.assertIsNone(classifier.feed(self.PREFIX + b" I1212 10:23:48.000001  13 http_helpers.go:816] FOOeof", self.NOW))

    def test_appended_lines_rotation_and_repeat_summary_hide_contents(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "agy.log"
            path.write_bytes(self.REGION + b"\n")
            errors = AgyErrors(path)
            self.assertEqual(list(errors.collect(self.NOW, 1)), [])

            with path.open("ab") as source:
                source.write(self.EOF)
            self.assertEqual(list(errors.collect(self.NOW, 5)), [])
            with path.open("ab") as source:
                source.write(b"\n" + self.EOF + b"\n")
            found = list(errors.collect(self.NOW, 10))
            self.assertEqual([event["category"] for event in found], ["eof"])
            for secret in ("private", "token", "googleapis.com"):
                self.assertNotIn(secret, json.dumps(found))
            self.assertEqual(list(errors.collect(self.NOW, 69)), [])
            summary = list(errors.collect(self.NOW, 70))
            self.assertEqual(summary[0]["event"], "agy_error_summary")
            self.assertEqual(summary[0]["occurrences"], 1)

            path.rename(path.with_suffix(".log.1"))
            path.write_bytes(self.TIMEOUT + b"\n")
            found = list(errors.collect(self.NOW, 75))
            self.assertEqual([event["category"] for event in found], ["timeout"])


class EventLogTest(unittest.TestCase):
    def test_rotation_keeps_three_backups(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            log = logging.getLogger("rotation-test")
            log.setLevel(logging.INFO)
            log.propagate = False
            handler = make_log_handler(path, max_bytes=100)
            log.addHandler(handler)
            try:
                for index in range(50):
                    log.info(json.dumps({"event": "agy_error", "index": index}))
            finally:
                handler.close()
                log.removeHandler(handler)
            files = sorted(path.parent.iterdir())
            self.assertEqual(len(files), 4)
            self.assertLessEqual(max(file.stat().st_size for file in files), 100)
            self.assertEqual(json.loads(path.read_text().splitlines()[-1])["index"], 49)


if __name__ == "__main__":
    unittest.main()

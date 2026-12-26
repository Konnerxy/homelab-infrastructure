#!/usr/bin/env python3
"""Read-only Linux host telemetry and restricted SSH dashboard client.

Run this file without arguments on the monitored host to print one JSON sample.
On the Pi, the dashboard imports Poller; no HTTP listener or admin API needed.
"""
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time

SCHEMA = 1
MAX_BYTES = 16384
POLL_SECONDS = 10
STALE_AFTER = 35


def cpu_ticks():
    fields = [int(v) for v in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]]
    return sum(fields), fields[3] + fields[4]


def temperature():
    # Prefer package/core sensors on Intel and AMD hosts, rather than an ACPI zone.
    package, cores = [], []
    for hwmon in Path("/sys/class/hwmon").glob("hwmon*"):
        try:
            if (hwmon / "name").read_text().strip() not in {"coretemp", "k10temp", "zenpower"}:
                continue
        except OSError:
            continue
        for sensor in hwmon.glob("temp*_input"):
            try:
                value = float(sensor.read_text()) / 1000
                if not math.isfinite(value) or not -30 <= value <= 150:
                    continue
                label_path = sensor.with_name(sensor.name.replace("_input", "_label"))
                label = label_path.read_text().strip().lower() if label_path.is_file() else ""
                (package if "package" in label or label in {"tctl", "tdie"} else cores).append(value)
            except (OSError, ValueError):
                continue
    if package or cores:
        return max(package or cores)
    try:
        value = float(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
        return value if math.isfinite(value) and -30 <= value <= 150 else None
    except (OSError, ValueError):
        return None


def collect():
    before = cpu_ticks()
    time.sleep(1)
    after = cpu_ticks()
    total_delta = after[0] - before[0]
    cpu = 100 * (1 - (after[1] - before[1]) / total_delta) if total_delta > 0 else None
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, _, value = line.partition(":")
        parts = value.split()
        if parts and parts[0].isdigit():
            memory[key] = int(parts[0])
    total = memory["MemTotal"]
    available = max(0, min(total, memory["MemAvailable"]))
    disk = shutil.disk_usage("/")
    return {
        "schema_version": SCHEMA, "timestamp": time.time(),
        "cpu": None if cpu is None else max(0, min(100, cpu)),
        "ram": 100 * (total - available) / total,
        "ram_used": (total - available) / 1024,
        "ram_total": total / 1024,
        "disk": 100 * disk.used / disk.total,
        "disk_used": disk.used / 2**30,
        "disk_total": disk.total / 2**30,
        "temp": temperature(),
        "uptime": float(Path("/proc/uptime").read_text().split()[0]),
    }


def number(value, low=0, high=2**60, optional=False):
    if optional and value is None:
        return None
    if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
        raise ValueError("Invalid server metric")
    return value


def decode(raw, now=None):
    if len(raw) > MAX_BYTES:
        raise ValueError("Oversized server sample")
    sample = json.loads(raw)
    if not isinstance(sample, dict) or type(sample.get("schema_version")) is not int or sample["schema_version"] != SCHEMA:
        raise ValueError("Unsupported server telemetry schema")
    now = time.time() if now is None else now
    timestamp = number(sample["timestamp"], 1)
    if abs(now - timestamp) > STALE_AFTER:
        raise ValueError("Stale server sample or clock mismatch")
    ram_total = number(sample["ram_total"], 1)
    disk_total = number(sample["disk_total"], 0.00001)
    return {
        "cpu": number(sample["cpu"], 0, 100, optional=True),
        "ram": number(sample["ram"], 0, 100),
        "ram_used": number(sample["ram_used"], 0, ram_total),
        "ram_total": ram_total,
        "disk": number(sample["disk"], 0, 100),
        "disk_used": number(sample["disk_used"], 0, disk_total),
        "disk_total": disk_total,
        "temp": number(sample["temp"], -30, 150, optional=True),
        "uptime": number(sample["uptime"]),
    }


def fetch(config):
    target = config.get("server_ssh_target", "")
    key = config.get("server_ssh_key", "")
    if not isinstance(target, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@-]{0,253}", target):
        raise ValueError("Invalid SSH target")
    if not isinstance(key, str) or not key:
        raise ValueError("Missing SSH identity")
    identity = str(Path(key).expanduser().resolve())
    # No shell, agent forwarding, password prompt or host-key verification bypass.
    result = subprocess.run(
        ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=4",
         "-o", "StrictHostKeyChecking=yes", "-o", "IdentitiesOnly=yes",
         "-o", "ClearAllForwardings=yes", "-i", identity, target, "metrics"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        check=True, timeout=8,
    )
    return decode(result.stdout)


class Poller(threading.Thread):
    def __init__(self, config, demo=False):
        super().__init__(daemon=True)
        self.config, self.demo = config, demo
        self.done = threading.Event()
        self.lock = threading.Lock()
        self.sample = None
        self.updated = 0
        self.state = "DEMO" if demo else "WAITING"

    def snapshot(self):
        with self.lock:
            age = time.monotonic() - self.updated if self.updated else None
            if self.state == "LIVE" and (age is None or age > STALE_AFTER):
                return None, "STALE", age
            return self.sample if self.state == "LIVE" else None, self.state, age

    def run(self):
        if self.demo:
            return
        if not self.config.get("server_ssh_target") or not self.config.get("server_ssh_key"):
            with self.lock:
                self.state = "NOT SET UP"
            return
        while not self.done.is_set():
            try:
                sample = fetch(self.config)
                with self.lock:
                    self.sample, self.updated, self.state = sample, time.monotonic(), "LIVE"
            except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError, subprocess.SubprocessError):
                with self.lock:
                    self.sample, self.state = None, "UNAVAILABLE"
            self.done.wait(POLL_SECONDS)


def self_test():
    from unittest.mock import patch, Mock
    sample = collect()
    data = decode(json.dumps(sample).encode())
    assert 0 <= data["ram"] <= 100 and data["ram_total"] > 0
    for field, invalid in [("cpu", 101), ("ram", "5"), ("disk_total", 0),
                           ("timestamp", sample["timestamp"] - 90), ("temp", float("nan"))]:
        broken = dict(sample, **{field: invalid})
        try:
            decode(json.dumps(broken).encode())
        except ValueError:
            pass
        else:
            raise AssertionError(f"Accepted invalid {field}")
    with patch("subprocess.run", return_value=Mock(stdout=json.dumps(sample).encode())) as run:
        assert fetch({"server_ssh_target": "telemetry@server", "server_ssh_key": "~/.ssh/metrics"})["ram"] == data["ram"]
        args = run.call_args.args[0]
        assert "StrictHostKeyChecking=yes" in args and args[-1] == "metrics"
    for bad in ["-oProxyCommand=bad", "server; echo hi", ""]:
        try:
            fetch({"server_ssh_target": bad, "server_ssh_key": "key"})
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted invalid SSH target")
    p = Poller({})
    p.run()
    assert p.snapshot()[1] == "NOT SET UP"


if __name__ == "__main__":
    print(json.dumps(collect(), allow_nan=False, separators=(",", ":")))

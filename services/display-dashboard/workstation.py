"""Read and validate private workstation telemetry without a network listener."""
import json
import math
import os
from pathlib import Path
import re
import time

STATE = Path.home() / ".local/state/homelab/workstation.json"
MAX_BYTES = 65536
STALE_AFTER = 90
GIB = 2**30

def number(value, low=0, high=2**60):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError("Invalid metric")
    if not math.isfinite(value):
        raise ValueError("Nonfinite metric")
    return value

def name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Invalid device name")
    return value.strip()[:120]

def validate(sample):
    if not isinstance(sample, dict) or type(sample.get("schema_version")) is not int or sample["schema_version"] != 1:
        raise ValueError("Unsupported workstation schema")
    cpu, mem, gpu = sample["cpu"], sample["memory"], sample.get("gpu")
    total = number(mem["total_bytes"], 1)
    out = {
        "schema_version": 1,
        "timestamp": number(sample["timestamp"], 1),
        "cpu": {"name": name(cpu["name"]), "percent": number(cpu["percent"], 0, 100)},
        "memory": {"total_bytes": total, "used_bytes": number(mem["used_bytes"], 0, total)},
        "uptime_seconds": number(sample["uptime_seconds"]),
        "volumes": [],
    }
    out["gpu"] = None
    if gpu is not None:
        vram = number(gpu["vram_total_mib"], 1)
        out["gpu"] = {
            "name": name(gpu["name"]),
            "percent": number(gpu["percent"], 0, 100),
            "temperature_c": number(gpu["temperature_c"], -30, 150),
            "vram_total_mib": vram,
            "vram_used_mib": number(gpu["vram_used_mib"], 0, vram),
        }
    volumes = sample["volumes"]
    if not isinstance(volumes, list) or len(volumes) > 26:
        raise ValueError("Invalid volumes")
    seen = set()
    for entry in volumes:
        drive = entry["drive"]
        if not isinstance(drive, str) or not re.fullmatch(r"[A-Za-z]:", drive):
            raise ValueError("Invalid drive")
        drive = drive.upper()
        if drive in seen:
            raise ValueError("Duplicate drive")
        seen.add(drive)
        size = number(entry["total_bytes"], 1)
        out["volumes"].append({
            "drive": drive, "total_bytes": size,
            "free_bytes": number(entry["free_bytes"], 0, size),
        })
    out["volumes"].sort(key=lambda v: v["drive"])
    return out

def decode(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("Telemetry too large")
    return validate(json.loads(raw.decode("utf-8-sig")))

def receive_age(sample, mtime, now):
    if sample["timestamp"] > now + 60 or mtime > now + 60:
        raise ValueError("Clock mismatch")
    return max(0, now - sample["timestamp"], now - mtime)

def read_sample(path=STATE, now=None):
    """Return (normalized sample or None, status, seconds since sample)."""
    now = time.time() if now is None else now
    try:
        with Path(path).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
            mtime = os.fstat(stream.fileno()).st_mtime
        sample = decode(raw)
        age = receive_age(sample, mtime, now)
        if age > STALE_AFTER:
            return None, "STALE", age
        return sample, "LIVE", age
    except FileNotFoundError:
        return None, "WAITING", None
    except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError):
        return None, "INVALID", None

def self_test():
    from tempfile import TemporaryDirectory
    sample = {
        "schema_version": 1, "timestamp": 1000,
        "cpu": {"name": "Example CPU", "percent": 20},
        "memory": {"total_bytes": 32*GIB, "used_bytes": 16*GIB},
        "gpu": {"name": "Example GPU", "percent": 40, "temperature_c": 48,
                "vram_total_mib": 8192, "vram_used_mib": 2048},
        "uptime_seconds": 123, "volumes": [
            {"drive": "D:", "total_bytes": 100*GIB, "free_bytes": 20*GIB},
            {"drive": "C:", "total_bytes": 50*GIB, "free_bytes": 5*GIB},
        ],
    }
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "pc.json"
        assert read_sample(path, 1000)[1] == "WAITING"
        path.write_text(json.dumps(sample))
        os.utime(path, (1000, 1000))
        data, state, age = read_sample(path, 1010)
        assert state == "LIVE" and age == 10 and data["volumes"][0]["drive"] == "C:"
        assert read_sample(path, 1100)[1] == "STALE"
        assert read_sample(path, 900)[1] == "INVALID"
        sample["cpu"]["percent"] = 101
        path.write_text(json.dumps(sample))
        assert read_sample(path)[1] == "INVALID"
        path.write_bytes(b"x"*(MAX_BYTES+1))
        assert read_sample(path)[1] == "INVALID"
        sample["cpu"]["percent"] = 20
        sample["gpu"] = None
        assert validate(sample)["gpu"] is None

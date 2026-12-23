#!/usr/bin/env python3
"""Validate one SSH-transported sample and atomically store it privately."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from workstation import STATE, MAX_BYTES, STALE_AFTER, decode, receive_age

def main():
    try:
        sample = decode(sys.stdin.buffer.read(MAX_BYTES + 1))
        now = time.time()
        if receive_age(sample, now, now) > STALE_AFTER:
            raise ValueError("Sample expired")
        STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".workstation-", dir=STATE.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(sample, file, separators=(",", ":"))
                file.write("\n")
            os.replace(tmp, STATE)
        finally:
            Path(tmp).unlink(missing_ok=True)
        print("Workstation sample accepted")
    except (ValueError, OSError, TypeError, KeyError, OverflowError, RecursionError):
        print("Workstation sample rejected", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

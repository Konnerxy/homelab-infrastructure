#!/usr/bin/env python3
"""Lightweight native 800x480 homelab dashboard for a local Pi display."""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import re
import shutil
import threading
import time
import urllib.error
import urllib.request

import workstation
import server_metrics

WIDTH, HEIGHT = 800, 480
BG, PANEL, CARD, OUTLINE = "#10151e", "#17212e", "#1c2938", "#2a3949"
TEXT, MUTED, SUBTLE = "#edf5fd", "#a6b9c9", "#71869a"
TEAL, BLUE, YELLOW, RED = "#57e1b8", "#73b5ff", "#f4c56a", "#fb838c"
STATUS = {0: ("DOWN", RED), 1: ("UP", TEAL), 2: ("PENDING", YELLOW), 3: ("MAINT.", BLUE)}
LINE = re.compile(r'^(monitor_status|monitor_response_time)\{(.*)\}\s+(\S+)')
LABEL = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:\\.|[^"\\])*)"')
BASE = Path(__file__).resolve().parent


def parse_metrics(raw):
    """Return monitors and their latest status/latency from Prometheus text."""
    rows = {}
    for line in raw.splitlines():
        match = LINE.match(line)
        if not match:
            continue
        metric, labels_text, value = match.groups()
        try:
            pairs = [(k, json.loads('"' + v + '"')) for k, v in LABEL.findall(labels_text)]
            labels = dict(pairs)
            val = float(value)
        except (ValueError, TypeError):
            continue
        if not math.isfinite(val) or not labels.get("monitor_name"):
            continue
        key = tuple(sorted(pairs))
        row = rows.setdefault(key, {"name": labels["monitor_name"], "type": labels.get("monitor_type", ""), "status": None, "latency": None})
        if metric == "monitor_status" and val in STATUS:
            row["status"] = int(val)
        elif metric == "monitor_response_time" and val >= 0:
            row["latency"] = val
    return sorted((row for row in rows.values() if row["status"] is not None), key=lambda row: row["name"].casefold())


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_json(path):
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Config must be a JSON object")
    return data


def request_text(url, token=None):
    request = urllib.request.Request(url, headers={"Accept": "text/plain, application/json"})
    if token:
        request.add_header("Authorization", "Basic " + base64.b64encode(("metrics:" + token).encode()).decode())
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=5) as response:
        return response.read(2 * 1024 * 1024).decode("utf-8")


def hardware(previous=None):
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        name, value = line.split(":", 1)
        try:
            memory[name] = int(value.strip().split()[0])
        except (ValueError, IndexError):
            pass
    total = memory.get("MemTotal", 0)
    available = memory.get("MemAvailable", 0)
    fields = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    cpu = sum(fields), fields[3] + fields[4]
    cpu_pct = None
    if previous:
        delta = cpu[0] - previous[0]
        if delta > 0:
            cpu_pct = max(0, min(100, 100 * (1 - (cpu[1] - previous[1]) / delta)))
    disk = shutil.disk_usage("/")
    temp = None
    try:
        temp = float(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
    except (OSError, ValueError):
        pass
    seconds = float(Path("/proc/uptime").read_text().split()[0])
    return {"cpu": cpu_pct, "ram": 100 * (total - available) / total if total else None,
            "ram_used": (total - available) / 1024, "ram_total": total / 1024,
            "disk": 100 * disk.used / disk.total, "disk_used": disk.used / 2**30,
            "disk_total": disk.total / 2**30, "temp": temp, "uptime": seconds}, cpu


def duration(seconds):
    minutes = int(seconds // 60)
    return f"{minutes // 1440}d {minutes % 1440 // 60}h {minutes % 60}m"


def percent(value):
    return "--" if value is None else f"{value:.0f}%"


class Poller(threading.Thread):
    def __init__(self, config, demo=False):
        super().__init__(daemon=True)
        self.config = config
        self.demo = demo
        self.rows = []
        self.updated = 0
        self.error = "Connecting..."
        self.lock = threading.Lock()
        self.done = threading.Event()

    def snapshot(self):
        with self.lock:
            return list(self.rows), self.updated, self.error

    def run(self):
        if self.demo:
            names = ["Flint 2 Router", "Pi-hole DNS", "Pi-hole Dashboard", "Raspberry Pi SSH", "Internet Connectivity"]
            with self.lock:
                self.rows = [{"name": n, "status": 1, "latency": v} for n, v in zip(names, [1, 11, 22, 2, 14])]
                self.updated = time.time()
                self.error = ""
            return
        url, token = self.config.get("kuma_metrics_url", ""), self.config.get("kuma_api_key", "")
        if not url or not token:
            with self.lock:
                self.error = "Configure the Kuma metrics URL and key"
            return
        while not self.done.is_set():
            try:
                rows = parse_metrics(request_text(url, token))
                with self.lock:
                    self.rows = rows
                    self.updated = time.time()
                    self.error = "" if rows else "No monitor samples returned"
            except urllib.error.HTTPError as err:
                with self.lock:
                    self.error = f"Kuma returned HTTP {err.code}"
            except (OSError, ValueError, urllib.error.URLError):
                with self.lock:
                    self.error = "Kuma metrics unavailable"
            self.done.wait(30)


def self_test():
    sample = (
        'monitor_status{monitor_name="DNS",monitor_type="dns"} 1\n'
        'monitor_response_time{monitor_name="DNS",monitor_type="dns"} 12.5\n'
        'monitor_status{monitor_type="ping",monitor_name="Router \\"edge\\""} 0\n'
        'monitor_response_time{monitor_type="ping",monitor_name="Router \\"edge\\""} NaN\n'
        'monitor_status{monitor_name="Scheduled"} 3\n'
    )
    rows = parse_metrics(sample)
    assert len(rows) == 3, rows
    assert rows[0]["name"] == "DNS" and rows[0]["latency"] == 12.5 and rows[0]["status"] == 1
    assert rows[1]["name"] == 'Router "edge"' and rows[1]["status"] == 0 and rows[1]["latency"] is None
    assert rows[2]["status"] == 3
    assert parse_metrics('monitor_status{monitor_name="invalid"} NaN\n') == []
    metrics, sample = hardware()
    assert metrics["ram_total"] > 0 and metrics["disk_total"] > 0
    assert 0 <= metrics["ram"] <= 100
    workstation.self_test()
    server_metrics.self_test()
    print("Dashboard self-test passed (including workstation and server telemetry).")


def gui(args, config):
    import pygame

    pygame.display.init()
    pygame.font.init()
    flags = 0 if args.windowed else pygame.FULLSCREEN
    display = pygame.display.set_mode((WIDTH, HEIGHT) if args.windowed else (0, 0), flags)
    pygame.display.set_caption("Homelab Dashboard")
    pygame.mouse.set_visible(False)
    canvas = pygame.Surface((WIDTH, HEIGHT))
    font_cache = {}
    clock = pygame.time.Clock()

    def font(size, bold=False):
        key = size, bold
        if key not in font_cache:
            font_cache[key] = pygame.font.SysFont("dejavusans", size, bold=bold)
        return font_cache[key]

    def label(value, x, y, size=14, color=TEXT, bold=False, max_width=None, right=False):
        value = str(value)
        f = font(size, bold)
        if max_width:
            original = value
            while value and f.size(value)[0] > max_width:
                value = value[:-2] + "…" if len(value) > 2 else ""
            if not value and original:
                value = "…"
        image = f.render(value, True, pygame.Color(color))
        canvas.blit(image, (x - image.get_width() if right else x, y))

    def rounded(x, y, w, h, color=PANEL, radius=11, border=None):
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(canvas, pygame.Color(color), rect, border_radius=radius)
        if border:
            pygame.draw.rect(canvas, pygame.Color(border), rect, width=1, border_radius=radius)

    def bar(x, y, w, fraction, color=TEAL):
        rounded(x, y, w, 5, OUTLINE, 3)
        if fraction is not None and fraction > 0:
            rounded(x, y, max(1, min(w, int(w * fraction / 100))), 5, color, 3)

    def metric(x, y, heading, value, detail, fraction=None, color=TEAL):
        rounded(x, y, 159, 100, CARD, border=OUTLINE)
        label(heading, x+11, y+9, 12, MUTED, True)
        label(value, x+11, y+27, 26, TEXT, True, max_width=137)
        label(detail, x+11, y+62, 12, MUTED, max_width=137)
        bar(x+11, y+84, 137, fraction, color)

    def host_card(x, y, title, sample, state, age=None):
        """Compact host summary; both hosts fit next to the Kuma monitor list."""
        rounded(x, y, 319, 148, CARD, 9, OUTLINE)
        label(title, x+11, y+8, 16, TEXT, True)
        color = TEAL if state in {"LOCAL", "LIVE"} else YELLOW
        label(state, x+308, y+11, 11, color, True, max_width=130, right=True)

        def cell(cx, cy, heading, value, detail, fraction=None, accent=TEAL):
            label(heading, cx, cy+4, 11, MUTED, True)
            label(value, cx+144, cy, 18, TEXT, True, max_width=96, right=True)
            label(detail, cx, cy+23, 10, MUTED, max_width=144)
            if fraction is not None:
                bar(cx, cy+37, 144, fraction, accent)

        d = sample or {}
        cpu, ram, disk, temp = (d.get(k) for k in ("cpu", "ram", "disk", "temp"))
        cell(x+11, y+30, "CPU", percent(cpu), "Processor load" if sample else "", cpu)
        mem_detail = f'{d["ram_used"]/1024:.1f}/{d["ram_total"]/1024:.1f} GiB' if sample else ""
        cell(x+164, y+30, "RAM", percent(ram), mem_detail, ram, BLUE)
        disk_detail = f'{d["disk_used"]:.1f}/{d["disk_total"]:.0f} GiB' if sample else ""
        cell(x+11, y+77, "DISK", percent(disk), disk_detail, disk, BLUE)
        cell(x+164, y+77, "TEMP", "--" if temp is None else f"{temp:.0f}°C",
             "Sensor unavailable" if sample and temp is None else "")
        if sample:
            stamp = "Uptime " + duration(d["uptime"])
            if age is not None:
                stamp += f"  •  {int(age)}s ago"
        else:
            stamp = "No live server sample"
        label(stamp, x+11, y+130, 11, MUTED if sample else YELLOW, max_width=296)

    poller = Poller(config, args.demo)
    poller.start()
    server_poller = server_metrics.Poller(config, args.demo)
    server_poller.start()
    previous = None
    data = {}
    hardware_at = 0
    pc, pc_state, pc_age = None, "WAITING", None
    page = 0
    offset = 0
    running = True
    try:
        while running:
            sw, sh = display.get_size()
            scale = min(sw/WIDTH, sh/HEIGHT)
            vw, vh = round(WIDTH*scale), round(HEIGHT*scale)
            ox, oy = (sw-vw)//2, (sh-vh)//2
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)):
                    running = False
                elif event.type == pygame.KEYDOWN and event.key in (pygame.K_TAB, pygame.K_RIGHT, pygame.K_LEFT):
                    page = 1-page
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = event.pos
                    x, y = (mx-ox)/scale, (my-oy)/scale
                    if 20 <= x <= 168 and 63 <= y <= 95:
                        page = 0
                    elif 175 <= x <= 328 and 63 <= y <= 95:
                        page = 1
                    elif page == 0 and 745 <= x <= 779 and 112 <= y <= 139:
                        offset += 5
                elif event.type == pygame.FINGERDOWN:
                    x, y = (event.x*sw-ox)/scale, (event.y*sh-oy)/scale
                    if 20 <= x <= 168 and 63 <= y <= 95:
                        page = 0
                    elif 175 <= x <= 328 and 63 <= y <= 95:
                        page = 1
                    elif page == 0 and 745 <= x <= 779 and 112 <= y <= 139:
                        offset += 5
            if not data or time.monotonic() - hardware_at > 2:
                data, previous = hardware(previous)
                hardware_at = time.monotonic()
                if args.demo:
                    pc, pc_state, pc_age = None, 'DEMO', None
                else:
                    pc, pc_state, pc_age = workstation.read_sample()

            rows, updated, error = poller.snapshot()
            prodesk, prodesk_state, prodesk_age = server_poller.snapshot()
            stale = bool(error) or (not args.demo and updated and time.time()-updated > 75)
            count_up = sum(row["status"] == 1 for row in rows)
            canvas.fill(pygame.Color(BG))
            label("HOMELAB", 20, 13, 26, TEXT, True)
            label("Infrastructure overview", 21, 45, 12, MUTED)
            indicator = "DEMO" if args.demo else ("UNKNOWN" if stale or not rows else f"{count_up}/{len(rows)} UP")
            dot = TEAL if (rows and count_up == len(rows) and not stale) else YELLOW
            rounded(548, 15, 119, 34, PANEL, border=OUTLINE)
            pygame.draw.circle(canvas, pygame.Color(dot), (561,32), 5)
            label(indicator, 572, 23, 12, dot, True, max_width=89)
            label(time.strftime("%H:%M"), 779, 17, 23, TEXT, True, right=True)
            label(time.strftime("%b %d"), 779, 44, 12, MUTED, right=True)
            for x, idx, text in [(20, 0, "Overview"), (175, 1, "Workstation")]:
                rounded(x, 63, 148, 31, "#25434b" if page == idx else PANEL, 8, TEAL if page == idx else OUTLINE)
                label(text, x+12, 71, 13, TEAL if page == idx else MUTED, True)
            if page == 0:
                rounded(20, 105, 341, 330)
                host_card(31, 116, "Raspberry Pi", data, "LOCAL")
                host_card(31, 276, "HP ProDesk", prodesk, prodesk_state, prodesk_age)
                rounded(372, 105, 408, 330)
                label("Service health", 385, 118, 17, TEXT, True)
                label("Uptime Kuma", 385, 143, 12, MUTED)
                if len(rows) > 5:
                    rounded(745, 113, 28, 28, CARD)
                    label("›", 753, 116, 20, TEAL)
                if offset >= len(rows):
                    offset = 0
                if not rows:
                    label(error or "Waiting for monitor samples", 386, 184, 14, YELLOW, max_width=376)
                for i, row in enumerate(rows[offset:offset+5]):
                    y = 165 + i*51
                    rounded(383, y, 386, 46, CARD, 8)
                    st, color = ("STALE", YELLOW) if stale else STATUS.get(row["status"], ("UNKNOWN", YELLOW))
                    pygame.draw.circle(canvas, pygame.Color(color), (397,y+16), 4)
                    label(row["name"], 408, y+7, 14, TEXT, True, max_width=260)
                    latency = row.get("latency")
                    msg = "No current latency" if latency is None or stale else f"{latency:.0f} ms response"
                    label(msg, 408, y+27, 11, MUTED, max_width=235)
                    label(st, 758, y+15, 11, color, True, right=True)
            else:
                rounded(20, 105, 341, 330)
                rounded(372, 105, 408, 330)
                label("Workstation", 32, 118, 17, TEXT, True)
                label(pc["cpu"]["name"] if pc else "Windows hardware", 32, 142, 12, MUTED, max_width=311)
                status_color = TEAL if pc_state == "LIVE" else YELLOW
                label(pc_state, 350, 118, 12, status_color, True, right=True)
                label("Storage & GPU", 385, 118, 17, TEXT, True)
                if pc:
                    mem, gpu = pc["memory"], pc["gpu"]
                    ram_pct = 100 * mem["used_bytes"] / mem["total_bytes"]
                    metric(31, 164, "CPU", percent(pc["cpu"]["percent"]), "Processor load", pc["cpu"]["percent"], TEAL)
                    metric(192, 164, "MEMORY", percent(ram_pct), f'{mem["used_bytes"]/workstation.GIB:.1f}/{mem["total_bytes"]/workstation.GIB:.1f} GiB', ram_pct, BLUE)
                    if gpu:
                        vram_pct = 100 * gpu["vram_used_mib"] / gpu["vram_total_mib"]
                        metric(31, 267, "GPU", percent(gpu["percent"]), "Graphics load", gpu["percent"], TEAL)
                        metric(192, 267, "VRAM", percent(vram_pct), f'{gpu["vram_used_mib"]/1024:.1f}/{gpu["vram_total_mib"]/1024:.1f} GiB', vram_pct, BLUE)
                        label(gpu["name"], 385, 143, 12, MUTED, max_width=365)
                        label(f'{gpu["temperature_c"]:.0f}°C', 765, 118, 17, YELLOW, True, right=True)
                    else:
                        metric(31, 267, "GPU", "--", "Sensor unavailable", None, BLUE)
                        metric(192, 267, "VRAM", "--", "Sensor unavailable", None, BLUE)
                        label("GPU data unavailable", 385, 143, 12, MUTED)
                    label("System uptime", 32, 388, 12, MUTED)
                    label(duration(pc["uptime_seconds"]), 32, 405, 17, TEXT, True)
                    for i, disk in enumerate(pc["volumes"][:3]):
                        y = 168 + 73*i
                        used = 100 * (1 - disk["free_bytes"]/disk["total_bytes"])
                        rounded(383, y, 386, 65, CARD, 8)
                        label(disk["drive"], 395, y+7, 16, TEXT, True)
                        label(percent(used), 756, y+8, 15, YELLOW if used >= 90 else TEAL, True, right=True)
                        label(f'{disk["free_bytes"]/workstation.GIB:.1f} GiB free / {disk["total_bytes"]/workstation.GIB:.0f} GiB', 395, y+29, 12, MUTED)
                        bar(395, y+51, 362, used, YELLOW if used >= 90 else BLUE)
                    if not pc["volumes"]:
                        label("No volume readings", 385, 183, 14, MUTED)
                    if len(pc["volumes"]) > 3:
                        label(f'Showing 3 of {len(pc["volumes"])} volumes', 385, 393, 12, MUTED)
                    label(f'PC sample age: {int(pc_age)}s', 385, 414, 12, MUTED)
                else:
                    for x, y, title, desc in [(31, 164, "CPU", "Processor load"), (192, 164, "MEMORY", "System memory"), (31, 267, "GPU", "Graphics load"), (192, 267, "VRAM", "GPU memory")]:
                        metric(x, y, title, "--", desc, None, BLUE)
                    label("No live workstation sample", 385, 190, 16, YELLOW, True, max_width=365)
                    messages = {"WAITING": "Start the Windows collector.", "STALE": "Collector stopped or PC unavailable.", "INVALID": "Check collector data and system clocks.", "DEMO": "Live PC data hidden in demo mode."}
                    label(messages.get(pc_state, "Check the collector."), 385, 223, 13, MUTED, max_width=365)
                    if pc_age is not None:
                        label(f'Last sample: {int(pc_age)} seconds ago', 385, 250, 13, MUTED, max_width=365)
                    label("No simulated PC readings", 385, 414, 12, MUTED)
            pygame.draw.line(canvas, pygame.Color(OUTLINE), (20,446),(780,446),1)
            stamp = "Demo data" if args.demo else ("Kuma data unavailable" if stale else ("Kuma updated " + time.strftime("%H:%M:%S", time.localtime(updated)) if updated else "Waiting for data"))
            label(stamp, 20, 455, 11, YELLOW if stale else MUTED, max_width=500)
            label("Hosts 2s/10s • Kuma 30s • Esc", 780, 455, 11, SUBTLE, right=True)
            if args.preview:
                pygame.image.save(canvas,args.preview)
                return
            display.fill(pygame.Color(BG))
            if (vw, vh) == (WIDTH, HEIGHT):
                display.blit(canvas, (ox,oy))
            else:
                display.blit(pygame.transform.smoothscale(canvas,(vw,vh)),(ox,oy))
            pygame.display.flip()
            clock.tick(4)
    finally:
        poller.done.set()
        server_poller.done.set()
        pygame.quit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=BASE/"config.json")
    parser.add_argument("--demo", action="store_true", help="use clearly labeled sample monitor status")
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--preview", help="save one rendered frame for development")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    config = read_json(args.config)
    gui(args, config)


if __name__ == "__main__":
    main()


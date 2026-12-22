"""Erfasst Warteschlange und CPU-Zeit des Modell-Pods als CSV.

Beispiel (Port-Forward auf service/modell läuft):
  LLM_API_KEY=... python3 messen/signal.py --sekunden 300 > signal.csv

CPU-Werte sind CPU-Kerne und Prozent des konfigurierten CPU-Limits, nicht
Prozent aller Kerne des Rechners. Leere Felder kennzeichnen Messfehler.
"""

import argparse
import csv
import math
import os
import re
import subprocess
import sys
import time
import urllib.request


def metrics(url: str, api_key: str) -> tuple[float, float]:
    request = urllib.request.Request(
        url.rstrip("/") + "/metrics", headers={"Authorization": f"Bearer {api_key}"}
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        lines = response.read().decode("utf-8").splitlines()
    values = {}
    for line in lines:
        match = re.match(r"^(llamacpp:requests_(?:processing|deferred))(?:\{[^}]*\})?\s+(\S+)", line)
        if match:
            values[match.group(1)] = float(match.group(2))
    return values["llamacpp:requests_processing"], values["llamacpp:requests_deferred"]


def cpu_usage(namespace: str) -> int:
    result = subprocess.run(
        ["kubectl", "-n", namespace, "exec", "deployment/modell", "--", "cat", "/sys/fs/cgroup/cpu.stat"],
        check=True, capture_output=True, text=True, timeout=10,
    )
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[0] == "usage_usec":
            return int(fields[1])
    raise ValueError("usage_usec fehlt in cpu.stat")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8080")
    parser.add_argument("--namespace", default="campus")
    parser.add_argument("--sekunden", type=float, default=300)
    parser.add_argument("--intervall", type=float, default=1)
    parser.add_argument("--cpu-limit", type=float, default=4, help="CPU-Limit des Modellcontainers in Kernen")
    args = parser.parse_args()
    if not all(math.isfinite(x) and x > 0 for x in (args.sekunden, args.intervall, args.cpu_limit)):
        parser.error("Dauer, Intervall und CPU-Limit müssen positiv und endlich sein")
    key = os.environ.get("LLM_API_KEY", "")
    writer = csv.writer(sys.stdout)
    writer.writerow(["unix_zeit", "sekunden", "processing", "deferred", "usage_usec", "cpu_kerne", "cpu_limit_prozent", "fehler"])
    sys.stdout.flush()
    start = time.monotonic()
    previous = None
    while True:
        current = time.monotonic()
        if current - start >= args.sekunden:
            break
        errors = []
        processing = deferred = usage = cores = percent = ""
        try:
            processing, deferred = metrics(args.url, key)
        except Exception as exc:
            errors.append(f"metrics: {type(exc).__name__}: {exc}")
        try:
            usage = cpu_usage(args.namespace)
            cpu_time = time.monotonic()
            if previous is not None and usage >= previous[1]:
                cores = (usage - previous[1]) / 1_000_000 / (cpu_time - previous[0])
                percent = 100 * cores / args.cpu_limit
            previous = (cpu_time, usage)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            errors.append(f"cpu: {type(exc).__name__}: {exc}")
            previous = None
        writer.writerow([f"{time.time():.3f}", f"{current-start:.3f}", processing, deferred, usage,
                         f"{cores:.3f}" if cores != "" else "", f"{percent:.1f}" if percent != "" else "", "; ".join(errors)])
        sys.stdout.flush()
        next_tick = start + (math.floor((time.monotonic() - start) / args.intervall) + 1) * args.intervall
        time.sleep(max(0, next_tick - time.monotonic()))


if __name__ == "__main__":
    main()

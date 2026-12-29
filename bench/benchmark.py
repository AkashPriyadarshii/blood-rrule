"""Reproducible RFC 5545 RRULE expansion benchmark.

Compares:
  - python-dateutil (list[str] with strftime, plus list[datetime] reference)
  - blood-rrule native shared library (librrule.so via ctypes)
  - blood-rrule WebAssembly module (rrule.wasm via Node ESM)

Run:
  python3 bench/benchmark.py
"""

from __future__ import annotations

import gc
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import dateutil  # noqa: E402
from dateutil.rrule import rrulestr  # noqa: E402

import blood_rrule  # noqa: E402

PASSES = 3
WARMUP_CALLS = 20
DATE_FMT = "%Y%m%dT%H%M%SZ"

WORKLOADS: list[dict[str, Any]] = [
    {
        "name": "DAILY;COUNT=100",
        "rule": "FREQ=DAILY;COUNT=100",
        "dtstart": "20260101T090000Z",
        "max_count": 100,
        "iterations": 1000,
    },
    {
        "name": "WEEKLY;BYDAY=MO,WE,FR;COUNT=52",
        "rule": "FREQ=WEEKLY;BYDAY=MO,WE,FR;COUNT=52",
        "dtstart": "20260105T090000Z",
        "max_count": 52,
        "iterations": 500,
    },
    {
        "name": "MONTHLY;BYDAY=1FR;COUNT=36",
        "rule": "FREQ=MONTHLY;BYDAY=1FR;COUNT=36",
        "dtstart": "20260102T090000Z",
        "max_count": 36,
        "iterations": 500,
    },
    {
        "name": "MONTHLY;BYMONTHDAY=-1;COUNT=24",
        "rule": "FREQ=MONTHLY;BYMONTHDAY=-1;COUNT=24",
        "dtstart": "20260131T090000Z",
        "max_count": 24,
        "iterations": 500,
    },
]

NODE_BENCH_SCRIPT = r"""
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";

const payload = JSON.parse(process.argv[1]);
const { loadRrule } = await import(pathToFileURL(payload.loaderPath).href);
const wasmBytes = await readFile(payload.wasmPath);
const engine = await loadRrule(wasmBytes);

const results = [];
for (const w of payload.workloads) {
  const check = engine.expand(w.rule, w.dtstart, w.max_count);
  for (let i = 0; i < payload.warmup; i++) {
    engine.expand(w.rule, w.dtstart, w.max_count);
  }
  const passMs = [];
  for (let p = 0; p < payload.passes; p++) {
    const start = process.hrtime.bigint();
    for (let i = 0; i < w.iterations; i++) {
      engine.expand(w.rule, w.dtstart, w.max_count);
    }
    const elapsedNs = Number(process.hrtime.bigint() - start);
    passMs.push(elapsedNs / 1e6);
  }
  results.push({
    name: w.name,
    pass_ms: passMs,
    check_count: check.length,
    check_first: check[0] ?? null,
    check_last: check[check.length - 1] ?? null,
  });
}

process.stdout.write(JSON.stringify(results));
"""


def _run_cmd(args: list[str]) -> str:
    try:
        proc = subprocess.run(args, capture_output=True, text=True, check=True)
        return proc.stdout.strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return "unknown"


def _cpu_model() -> str:
    if sys.platform == "linux":
        out = _run_cmd(["lscpu"])
        for line in out.splitlines():
            if line.lower().startswith("model name:"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def _time_python(fn: Callable[[], Any], iterations: int, passes: int, warmup: int) -> list[float]:
    for _ in range(warmup):
        fn()
    pass_ms: list[float] = []
    gc.collect()
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        for _ in range(passes):
            start = time.perf_counter_ns()
            for _ in range(iterations):
                fn()
            elapsed_ns = time.perf_counter_ns() - start
            pass_ms.append(elapsed_ns / 1e6)
    finally:
        if gc_was_enabled:
            gc.enable()
    return pass_ms


def _summarize(pass_ms: list[float], iterations: int) -> dict[str, Any]:
    median_ms = statistics.median(pass_ms)
    ops_per_sec = iterations / (median_ms / 1000.0)
    us_per_op = (median_ms * 1000.0) / iterations
    return {
        "pass_ms": [round(v, 3) for v in pass_ms],
        "median_ms": round(median_ms, 3),
        "us_per_op": round(us_per_op, 3),
        "ops_per_sec": round(ops_per_sec, 1),
    }


def _bench_wasm(wasm_path: Path, loader_path: Path) -> dict[str, dict[str, Any]]:
    payload = json.dumps(
        {
            "wasmPath": str(wasm_path),
            "loaderPath": str(loader_path),
            "workloads": WORKLOADS,
            "passes": PASSES,
            "warmup": WARMUP_CALLS,
        }
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_BENCH_SCRIPT, payload],
        capture_output=True,
        text=True,
        check=True,
    )
    items = json.loads(proc.stdout)
    return {item["name"]: item for item in items}


def _blood_bin() -> str:
    default = Path.home() / ".local" / "bin" / "blood"
    return str(default) if default.is_file() else "blood"


def main() -> int:
    lib_path = Path(os.environ.get("BLOOD_RRULE_LIB", ROOT / "librrule.so"))
    wasm_path = ROOT / "rrule.wasm"
    loader_path = ROOT / "npm" / "index.mjs"
    if not lib_path.is_file():
        raise FileNotFoundError(f"Native library not found: {lib_path}")
    if not wasm_path.is_file():
        raise FileNotFoundError(f"WASM module not found: {wasm_path}")

    lib = blood_rrule.load_library(lib_path)
    machine = platform.machine()
    out_path = ROOT / "bench" / f"results-{machine}.json"

    wasm_raw = _bench_wasm(wasm_path, loader_path)

    workload_results: list[dict[str, Any]] = []
    for w in WORKLOADS:
        name = w["name"]
        rule = w["rule"]
        dtstart = w["dtstart"]
        max_count = w["max_count"]
        iterations = w["iterations"]
        dt_obj = datetime.strptime(dtstart, DATE_FMT).replace(tzinfo=timezone.utc)

        du_str_out = [d.strftime(DATE_FMT) for d in rrulestr(rule, dtstart=dt_obj)]
        du_dt_out = list(rrulestr(rule, dtstart=dt_obj))
        native_out = blood_rrule.expand(rule, dtstart, max_count=max_count, lib=lib)
        wasm_entry = wasm_raw[name]

        if du_str_out != native_out:
            raise AssertionError(
                f"Output mismatch on {name}: dateutil={len(du_str_out)} vs native={len(native_out)}"
            )
        if len(du_dt_out) != len(native_out):
            raise AssertionError(f"Count mismatch on {name}: dateutil_dt={len(du_dt_out)}")
        if (
            wasm_entry["check_count"] != len(native_out)
            or wasm_entry["check_first"] != native_out[0]
            or wasm_entry["check_last"] != native_out[-1]
        ):
            raise AssertionError(f"WASM output mismatch on {name}: {wasm_entry}")

        du_str_ms = _time_python(
            lambda r=rule, d=dt_obj: [x.strftime(DATE_FMT) for x in rrulestr(r, dtstart=d)],
            iterations,
            PASSES,
            WARMUP_CALLS,
        )
        du_dt_ms = _time_python(
            lambda r=rule, d=dt_obj: list(rrulestr(r, dtstart=d)),
            iterations,
            PASSES,
            WARMUP_CALLS,
        )
        native_ms = _time_python(
            lambda r=rule, ds=dtstart, mc=max_count: blood_rrule.expand(r, ds, max_count=mc, lib=lib),
            iterations,
            PASSES,
            WARMUP_CALLS,
        )

        du_str_stats = _summarize(du_str_ms, iterations)
        du_dt_stats = _summarize(du_dt_ms, iterations)
        native_stats = _summarize(native_ms, iterations)
        wasm_stats = _summarize(wasm_entry["pass_ms"], iterations)

        native_stats["speedup_vs_dateutil_str"] = round(
            du_str_stats["median_ms"] / native_stats["median_ms"], 2
        )
        native_stats["speedup_vs_dateutil_dt"] = round(
            du_dt_stats["median_ms"] / native_stats["median_ms"], 2
        )
        wasm_stats["speedup_vs_dateutil_str"] = round(
            du_str_stats["median_ms"] / wasm_stats["median_ms"], 2
        )
        wasm_stats["speedup_vs_dateutil_dt"] = round(
            du_dt_stats["median_ms"] / wasm_stats["median_ms"], 2
        )

        workload_results.append(
            {
                "name": name,
                "rule": rule,
                "dtstart": dtstart,
                "max_count": max_count,
                "iterations": iterations,
                "output_count": len(native_out),
                "output_first": native_out[0],
                "output_last": native_out[-1],
                "engines": {
                    "python_dateutil_str": du_str_stats,
                    "python_dateutil_dt": du_dt_stats,
                    "blood_rrule_native_ctypes": native_stats,
                    "blood_rrule_wasm_node": wasm_stats,
                },
            }
        )

    report: dict[str, Any] = {
        "date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "methodology": {
            "passes": PASSES,
            "statistic": "median",
            "warmup_calls": WARMUP_CALLS,
            "python_gc_disabled_during_timing": True,
            "notes": [
                "All engines verified to produce identical RFC 5545 timestamp counts and boundary values before timing.",
                "python_dateutil_str uses [d.strftime('%Y%m%dT%H%M%SZ') for d in rrulestr(rule, dtstart=dt)] to match blood-rrule list[str] output.",
                "python_dateutil_dt uses list(rrulestr(rule, dtstart=dt)) as a no-strftime reference (dtstart is pre-parsed datetime).",
                "blood_rrule_native_ctypes calls blood_rrule.expand(...) via ctypes against librrule.so (includes buffer allocation and ASCII decoding).",
                "blood_rrule_wasm_node calls engine.expand(...) via npm/index.mjs in a single warmed Node process (excludes Node startup and WASM instantiation).",
            ],
        },
        "environment": {
            "os": _run_cmd(["uname", "-srm"]),
            "arch": machine,
            "cpu_model": _cpu_model(),
            "cpu_count": os.cpu_count(),
            "python_version": platform.python_version(),
            "python_executable": sys.executable,
            "dateutil_version": getattr(dateutil, "__version__", "unknown"),
            "node_version": _run_cmd(["node", "--version"]),
            "blood_version": _run_cmd([_blood_bin(), "--version"]),
            "native_lib_path": lib_path.name,
            "native_lib_bytes": lib_path.stat().st_size,
            "wasm_path": wasm_path.name,
            "wasm_bytes": wasm_path.stat().st_size,
        },
        "workloads": workload_results,
    }

    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"blood-rrule benchmark ({report['date_utc']})")
    print(
        f"Host: {report['environment']['os']} | CPU: {report['environment']['cpu_model']} "
        f"({report['environment']['cpu_count']} cores)"
    )
    print(
        f"Versions: Python {report['environment']['python_version']}, "
        f"python-dateutil {report['environment']['dateutil_version']}, "
        f"Node {report['environment']['node_version']}, "
        f"{report['environment']['blood_version']}"
    )
    print(
        f"Artifacts: {report['environment']['native_lib_path']} ({report['environment']['native_lib_bytes']} B), "
        f"{report['environment']['wasm_path']} ({report['environment']['wasm_bytes']} B)"
    )
    print()
    header = (
        f"{'Workload':<32} {'Calls':>5}  "
        f"{'dateutil(str)':>13}  {'dateutil(dt)':>12}  "
        f"{'native(ctypes)':>14}  {'wasm(node)':>10}"
    )
    print(header)
    print("-" * len(header))
    for w in workload_results:
        e = w["engines"]
        du_s = e["python_dateutil_str"]
        du_d = e["python_dateutil_dt"]
        nat = e["blood_rrule_native_ctypes"]
        wasm = e["blood_rrule_wasm_node"]
        print(
            f"{w['name']:<32} {w['iterations']:>5}  "
            f"{du_s['median_ms']:>9.2f} ms  "
            f"{du_d['median_ms']:>8.2f} ms  "
            f"{nat['median_ms']:>6.2f} ms ({nat['speedup_vs_dateutil_str']:>4.2f}x)  "
            f"{wasm['median_ms']:>5.2f} ms ({wasm['speedup_vs_dateutil_str']:>4.2f}x)"
        )
    print()
    print(f"Wrote raw results to {out_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

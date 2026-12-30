<div align="center">

# blood-rrule

[![BloodPkg](https://bloodpkg.org/badge/akashpriyadarshii/blood-rrule.svg)](https://bloodpkg.org/pkg/akashpriyadarshii/blood-rrule/)

**Zero-dependency RFC 5545 `RRULE` engine written in pure Blood (`v0.0.26`).**

Like `dateutil.rrule` or `rrule.js`, compiled to a native C-ABI shared library (`librrule.so` / `librrule.dylib`) and WebAssembly (`rrule.wasm`) with zero runtime dependencies.

<p>
  <a href="https://github.com/AkashPriyadarshii/blood-rrule/actions/workflows/ci.yml"><img src="https://github.com/AkashPriyadarshii/blood-rrule/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://awesome-blood.pages.dev/projects/AkashPriyadarshii/blood-rrule"><img src="https://awesome-blood.pages.dev/badges/AkashPriyadarshii/blood-rrule.svg" alt="Awesome Blood Verified" /></a>
  <a href="https://bloodpkg.org/pkg/akashpriyadarshii/blood-rrule/"><img src="https://bloodpkg.org/badge/akashpriyadarshii/blood-rrule.svg" alt="BloodPkg" /></a>
  <a href="https://github.com/AkashPriyadarshii/blood-rrule/releases"><img src="https://img.shields.io/github/v/release/AkashPriyadarshii/blood-rrule?include_prereleases&style=flat-square" alt="Release" /></a>
  <a href="https://github.com/AkashPriyadarshii/blood-rrule/releases"><img src="https://img.shields.io/github/downloads/AkashPriyadarshii/blood-rrule/total?style=flat-square" alt="GitHub Downloads" /></a>
  <a href="https://github.com/AkashPriyadarshii/blood-rrule/stargazers"><img src="https://img.shields.io/github/stars/AkashPriyadarshii/blood-rrule?style=flat-square&label=stars" alt="Stars" /></a>
  <br />
  <img src="https://img.shields.io/badge/Blood-0.0.26-b91c1c?style=flat-square" alt="Blood 0.0.26" />
  <img src="https://img.shields.io/badge/Spec-RFC%205545-1d4ed8?style=flat-square" alt="RFC 5545" />
  <img src="https://img.shields.io/badge/caps-%5B%5D-0f766e?style=flat-square" alt="caps: []" />
  <img src="https://img.shields.io/badge/WASM-23%20KB%20(0%20imports)-7c3aed?style=flat-square" alt="WASM: 23 KB (0 imports)" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-374151?style=flat-square" alt="License: MIT" /></a>
</p>

<p>
  <a href="#supported-rfc-5545-parts">Spec</a> ·
  <a href="#benchmarks-measured">Benchmarks</a> ·
  <a href="#prebuilt-release-artifacts">Artifacts</a> ·
  <a href="#python-usage">Python</a> ·
  <a href="#javascript--wasm-usage">WASM</a> ·
  <a href="#automation">Automation</a> ·
  <a href="#limits-and-non-goals">Limits</a> ·
  <a href="#ecosystem">Ecosystem</a>
</p>

</div>

> [!WARNING]
> **Pre-alpha (`0.2.0`) & non-affiliation:** `blood-rrule` targets Blood `v0.0.26` and has not yet been published to PyPI or npm (download prebuilt binaries and checksums from [GitHub Releases](https://github.com/AkashPriyadarshii/blood-rrule/releases)). Verified locally on Linux `aarch64` (`librrule.so`: `99 KB`, `rrule.wasm`: `23 KB`, `0` WASM imports, `14/14` RFC 5545 vectors passing on BOTH native Python `ctypes` and Node WASM). This project is independent and not affiliated with AnomalyCo, the Blood compiler team, the IETF, `dateutil`, or `rrule.js`.

## Supported RFC 5545 Parts

| Part | Supported Values |
|---|---|
| `FREQ` | `DAILY`, `WEEKLY`, `MONTHLY`, `YEARLY` (required) |
| `INTERVAL` | Positive `i32` integer (default `1`) |
| `COUNT` | Positive `i32` integer (mutually exclusive with `UNTIL`) |
| `UNTIL` | Basic calendar date or timestamp (`YYYYMMDD`, `YYYYMMDDTHHMMSS`, `YYYYMMDDTHHMMSSZ`) |
| `BYDAY` | Weekday list (`MO`..`SU`); ordinals `-53..+53` allowed on `MONTHLY`/`YEARLY` (max 8 ordinal entries) |
| `BYMONTHDAY` | Signed day numbers (`-31..-1`, `1..31`), including `-1` for last day of month |
| `BYMONTH` | Month numbers (`1..12`) |
| `WKST` | `MO`, `TU`, `WE`, `TH`, `FR`, `SA`, `SU` (default `MO`) |

Additional invariants: duplicate keys are rejected, leap-day yearly rules (`20240229`) omit non-leap years per RFC 5545 §3.3.10, expansion caps steps at `10000` and years at `9999`, and `BYDAY` ordinals are rejected on `DAILY`/`WEEKLY`.

## Comparison Note

| | `blood-rrule` | `dateutil.rrule` / `rrule.js` |
|---|---|---|
| Runtime deps | Zero | Python/JS ecosystem |
| Targets | Native C-ABI + `rrule.wasm` | Python / JavaScript |
| Spec coverage | Core `RRULE` subset listed above | Full RFC 5545 (`RDATE`, `EXDATE`, `BYSETPOS`, `HOURLY`-`SECONDLY`, timezones) |
| Benchmarks | 12.1x-19.3x native / 10.6x-39.1x WASM vs `python-dateutil` (see below) | Mature, widely benchmarked |

Use `dateutil.rrule` or `rrule.js` when you need full RFC 5545 coverage, timezone transitions, or sub-daily frequencies today. Use `blood-rrule` when you want a small, dependency-free core engine across C-ABI, Python (`ctypes`), and WASM.

## Benchmarks (Measured)

Measured on `2026-12-29T03:45:52Z` on Linux `aarch64` (`6.1.172-android14-11-o-gf87ad508a2ff`, `Cortex-A720`, 8 cores) with Python `3.14.10`, `python-dateutil 4.0.0`, Node `v26.15.1`, `blood 0.0.26 (#be87d287, store vintage #33f2e756)`, `librrule.so` (`100720` B), and `rrule.wasm` (`23091` B).

| Workload | Calls | `dateutil` (`str`) | `dateutil` (`datetime`) | Native (`ctypes`) | WASM (Node) |
|---|---:|---:|---:|---:|---:|
| `DAILY;COUNT=100` | 1000 | 533.68 ms (1,873.8 ops/s) | 211.35 ms (4,731.5 ops/s) | 27.67 ms (36,135.2 ops/s, **19.28x**) | 13.65 ms (73,282.8 ops/s, **39.11x**) |
| `WEEKLY;BYDAY=MO,WE,FR;COUNT=52` | 500 | 131.85 ms (3,792.2 ops/s) | 55.29 ms (9,043.5 ops/s) | 7.62 ms (65,632.7 ops/s, **17.31x**) | 4.47 ms (111,868.4 ops/s, **29.50x**) |
| `MONTHLY;BYDAY=1FR;COUNT=36` | 500 | 185.71 ms (2,692.4 ops/s) | 129.39 ms (3,864.2 ops/s) | 15.31 ms (32,663.3 ops/s, **12.13x**) | 17.52 ms (28,541.7 ops/s, **10.60x**) |
| `MONTHLY;BYMONTHDAY=-1;COUNT=24` | 500 | 137.07 ms (3,647.7 ops/s) | 96.16 ms (5,199.9 ops/s) | 8.56 ms (58,440.1 ops/s, **16.02x**) | 7.83 ms (63,840.7 ops/s, **17.50x**) |

Speedups are calculated against `dateutil` (`str`) median time (`[d.strftime("%Y%m%dT%H%M%SZ") for d in rrulestr(rule, dtstart=dt)]`), which returns the same `list[str]` format as `blood-rrule`. The `dateutil` (`datetime`) column omits `strftime` formatting as a reference (`dtstart` is pre-parsed as a `datetime` for both `dateutil` runs). Each engine warms up for 20 calls, runs 3 timed passes (median reported), and disables Python GC during timed Python loops; WASM runs inside a single warmed Node process excluding startup and instantiation. All outputs are checked for matching counts and boundary timestamps before timing.

Raw JSON: [bench/results-aarch64.json](bench/results-aarch64.json).

Reproduce (requires `python-dateutil` installed in the active Python environment):

```bash
python3 bench/benchmark.py
```

## Prebuilt Release Artifacts

Every tagged `v*.*.*` release builds and attaches verified binaries via [`.github/workflows/release.yml`](.github/workflows/release.yml):

- Linux `x86_64`: `librrule.so` + `rrule.h`
- macOS `arm64`: `librrule.dylib` + `rrule.h`
- WebAssembly (`wasm32-unknown-unknown`, `0` imports): `rrule.wasm`
- Checksums: `SHA256SUMS.txt`

Download from [GitHub Releases](https://github.com/AkashPriyadarshii/blood-rrule/releases). PyPI and npm packages are not published yet.

## Build

Requires the [Blood](https://github.com/anomalyco/blood) compiler (`v0.0.26`) and `lld` (`wasm-ld`) for the WASM target:

```bash
# Native C-ABI shared library + C header
blood build rrule --release --emit cdylib --emit-header rrule.h -o librrule.so

# WebAssembly module
blood build rrule --release --target wasm32-unknown-unknown --emit cdylib -o rrule.wasm
```

## C-ABI Surface

Declared in [package.blood](package.blood) (`ffi: Ffi { symbols: ["rrule_*"] }`) and implemented in [src/lib.blood](src/lib.blood) (`namespace rrule`):

- `rrule_validate(rule: [u8]) -> i32`: returns `0` when valid, or a negative error code (`-1`..`-16`).
- `rrule_expand(rule: [u8], dtstart: [u8], max_count: i32, mut out: [u8]) -> i32`: writes newline-delimited RFC 5545 timestamps into `out`, returning bytes written or a negative error code.

## Python Usage

The wrapper in [python/blood_rrule/__init__.py](python/blood_rrule/__init__.py) loads `librrule.so` / `librrule.dylib` / `rrule.dll` (or the path in `BLOOD_RRULE_LIB`):

```python
from blood_rrule import parse, validate, expand

parsed = parse("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE,FR;COUNT=6")
assert validate("FREQ=DAILY;COUNT=3") is True
dates = expand("FREQ=DAILY;COUNT=3", "20260101T090000Z")
```

When no compiled library is present, `validate()` raises `FileNotFoundError` unless you opt into the pure-Python parser with `validate("FREQ=DAILY;COUNT=3", allow_fallback=True)`.

## JavaScript / WASM Usage

The loader in [npm/index.mjs](npm/index.mjs) requires exported `memory`, `blood_alloc`, `blood_free`, `rrule_validate`, and `rrule_expand` (it refuses to write at linear memory offset `0`):

```js
import { loadRrule } from "./npm/index.mjs";

const engine = await loadRrule(await fetch("./rrule.wasm"));
console.log(engine.validate("FREQ=MONTHLY;BYMONTHDAY=-1;COUNT=3"));
```

## Verification

```bash
python3 -m py_compile python/blood_rrule/__init__.py tests/test_python_api.py
python3 -m unittest discover -s tests -v
node --check npm/index.mjs
actionlint .github/workflows/ci.yml
```

RFC 5545 recurrence vectors live in [tests/rfc5545_vectors.json](tests/rfc5545_vectors.json).

## Automation

- **Upstream Blood tracker ([`watch-blood.yml`](.github/workflows/watch-blood.yml)):** runs daily (`03:29 UTC`). On a new `anomalyco/blood` release, it builds `librrule.so` + `rrule.wasm` and runs the Python RFC 5545 test suite. On pass, it updates [`TESTED_BLOOD_VERSION`](TESTED_BLOOD_VERSION), this badge, and `setup-blood` pins in `ci.yml`/`release.yml`, and closes any prior failure issue for that tag. On fail, it keeps the pin and opens/updates one deduped issue.
- **Artifact releases ([`release.yml`](.github/workflows/release.yml)):** pushing a `v*.*.*` tag (or dispatching `workflow_dispatch`) builds and attaches `librrule.so`, `librrule.dylib`, `rrule.h`, `rrule.wasm`, and `SHA256SUMS.txt`.
- **Dependency updates ([`dependabot.yml`](.github/dependabot.yml)):** weekly PRs for pinned GitHub Actions.

## Limits and Non-Goals

- **Subset of RFC 5545:** no `RDATE`, `EXDATE`, `BYSETPOS`, `HOURLY`/`MINUTELY`/`SECONDLY`, or VTIMEZONE DST transitions.
- **Known edge cases:** `expand_yearly` with `BYMONTHDAY` (no `BYMONTH`) locks the anchor month, and `expand_weekly` caps step arithmetic for extreme intervals.
- **Not published to PyPI/npm yet:** use prebuilt GitHub Release binaries or build from source.

## Ecosystem

- [`awesome-blood`](https://github.com/AkashPriyadarshii/awesome-blood): live `blood check` CI compatibility matrix and SVG badges ([site](https://awesome-blood.pages.dev/))
- [`setup-blood`](https://github.com/AkashPriyadarshii/setup-blood): 4-OS SHA-256-verified Blood GitHub Action ([Marketplace](https://github.com/marketplace/actions/setup-blood-verified))
- [`blood-croniter`](https://github.com/AkashPriyadarshii/blood-croniter): cron expression engine in Blood (`9.4 KB` WASM, `17.07x` faster than Python `croniter`)
- [`blood-jni-android`](https://github.com/AkashPriyadarshii/blood-jni-android): Kotlin/Android JNI bridge (`arm64-v8a`, 16 KB ELF aligned)
- [`tdlib-android`](https://github.com/AkashPriyadarshii/tdlib-android): precompiled TDLib AARs for Android (4 ABIs)

## Governance

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [SECURITY.md](SECURITY.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [NOTICE.md](NOTICE.md)
- [CHANGELOG.md](CHANGELOG.md)

## Suggested GitHub Topics

`rfc5545` `rrule` `recurrence` `blood-lang` `webassembly` `wasm` `c-abi` `ctypes` `zero-dependencies` `calendar`

## Star History

<a href="https://star-history.com/#AkashPriyadarshii/blood-rrule&Date">
  <img src="https://api.star-history.com/svg?repos=AkashPriyadarshii/blood-rrule&type=Date" alt="Star History Chart" width="100%" />
</a>

## Author & Support

**Akash Priyadarshi**, Patna, Bihar, India · [Portfolio](https://akashpriyadarshi.is-a.dev) · [GitHub](https://github.com/AkashPriyadarshii) · [LinkedIn](https://linkedin.com/in/akashpriyadarshii) · [X](https://x.com/AkashPdarshii)

<p>
  <a href="https://github.com/sponsors/AkashPriyadarshii"><img alt="GitHub Sponsors" src="https://img.shields.io/badge/GitHub%20Sponsors-ea4aaa?style=flat-square&logo=githubsponsors&logoColor=white" /></a>
  <a href="https://buymeacoffee.com/AkashPriyadarshi"><img alt="Buy Me a Coffee" src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=flat-square&logo=buy-me-a-coffee&logoColor=black" /></a>
</p>

## License

[MIT](LICENSE)

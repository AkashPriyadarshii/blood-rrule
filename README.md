<div align="center">

# blood-rrule

**Zero-dependency RFC 5545 `RRULE` engine written in pure Blood (`v0.0.26`).**

Like `dateutil.rrule` or `rrule.js`, compiled to a native C-ABI shared library (`librrule.so` / `librrule.dylib`) and WebAssembly (`rrule.wasm`) with zero runtime dependencies.

<p>
  <img src="https://img.shields.io/badge/Blood-0.0.26-b91c1c?style=flat-square" alt="Blood 0.0.26" />
  <img src="https://img.shields.io/badge/Spec-RFC%205545-1d4ed8?style=flat-square" alt="RFC 5545" />
  <img src="https://img.shields.io/badge/caps-%5B%5D-0f766e?style=flat-square" alt="caps: []" />
  <img src="https://img.shields.io/badge/WASM-23%20KB%20(0%20imports)-7c3aed?style=flat-square" alt="WASM: 23 KB (0 imports)" />
  <img src="https://img.shields.io/badge/License-MIT-374151?style=flat-square" alt="License: MIT" />
</p>

</div>

> **Pre-alpha & non-affiliation:** `blood-rrule` is pre-alpha (`0.1.0`) targeting Blood `v0.0.26`. Verified locally on Linux `aarch64` (`librrule.so`: `99 KB`, `rrule.wasm`: `23 KB`, `0` WASM imports, `14/14` RFC 5545 vectors passing on BOTH native Python `ctypes` and Node WASM). This project is independent and not affiliated with AnomalyCo, the Blood compiler team, the IETF, `dateutil`, or `rrule.js`.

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
| Spec coverage | Core `RRULE` subset listed above | Full RFC 5545 (`RDATE`, `EXDATE`, `BYSETPOS`, `HOURLY`–`SECONDLY`, timezones) |
| Benchmarks | TBD — measured in CI | Mature, widely benchmarked |

Use `dateutil.rrule` or `rrule.js` when you need full RFC 5545 coverage, timezone transitions, or sub-daily frequencies today. Use `blood-rrule` when you want a small, dependency-free core engine across C-ABI, Python (`ctypes`), and WASM.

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

## Governance

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [SECURITY.md](SECURITY.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [NOTICE.md](NOTICE.md)
- [CHANGELOG.md](CHANGELOG.md)

## Suggested GitHub Topics

`rfc5545` `rrule` `recurrence` `blood-lang` `webassembly` `wasm` `c-abi` `ctypes` `zero-dependencies` `calendar`

## License

[MIT](LICENSE)

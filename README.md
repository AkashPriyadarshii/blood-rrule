# blood-rrule

Zero-dependency RFC 5545 recurrence rule (`RRULE`) engine written in pure Blood (`v0.0.26`).

Exports both:
- A native C-ABI shared library (`librrule.so` / `librrule.dylib`) with generated `rrule.h` for Python (`ctypes`).
- A WebAssembly module (`rrule.wasm`) targeting `wasm32-unknown-unknown` for JavaScript/npm.

## Supported RFC 5545 Parts

| Part | Supported Values |
|---|---|
| `FREQ` | `DAILY`, `WEEKLY`, `MONTHLY`, `YEARLY` (required) |
| `INTERVAL` | Positive integer (default `1`) |
| `COUNT` | Positive integer |
| `UNTIL` | Basic UTC/date stamp (`YYYYMMDD` or `YYYYMMDDTHHMMSSZ`) |
| `BYDAY` | Comma-separated weekday specs with optional ordinal (`MO`, `2TU`, `-1FR`, ...) |
| `BYMONTHDAY` | Comma-separated signed day numbers (`-31..-1`, `1..31`) |
| `BYMONTH` | Comma-separated month numbers (`1..12`) |
| `WKST` | `MO`, `TU`, `WE`, `TH`, `FR`, `SA`, `SU` (default `MO`) |

## Build

Requires the [Blood](https://github.com/anomalyco/blood) compiler (`v0.0.26`):

```bash
# Native C-ABI shared library + C header
blood build rrule --release --emit cdylib --emit-header rrule.h -o librrule.so

# WebAssembly module
blood build rrule --release --target wasm32-unknown-unknown --emit cdylib -o rrule.wasm
```

## C-ABI Surface

Declared in `package.blood` (`symbols`) and implemented in `src/lib.blood`:

- `rrule_validate(rule: [u8]) -> i32` — returns `0` when valid, negative error code otherwise.
- `rrule_expand(rule: [u8], dtstart: [u8], max_count: i32, out: [u8]) -> i32` — writes newline-delimited RFC 5545 timestamps into `out`, returning bytes written or a negative error code.

## Python Usage

```python
from blood_rrule import parse, validate, expand

parsed = parse("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE,FR;COUNT=6")
assert validate("FREQ=DAILY;COUNT=3") is True
dates = expand("FREQ=DAILY;COUNT=3", "20260101T090000Z")
```

## JavaScript / WASM Usage

```js
import { loadRrule } from "./npm/index.mjs";

const engine = await loadRrule("./rrule.wasm");
console.log(engine.validate("FREQ=MONTHLY;BYMONTHDAY=15;COUNT=3"));
```

## Testing

```bash
python3 -m unittest discover -s tests -v
actionlint .github/workflows/ci.yml
```

RFC 5545 recurrence vectors live in `tests/rfc5545_vectors.json`.

## License

MIT

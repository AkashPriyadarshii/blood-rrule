# Security Policy

## Reporting a Vulnerability

Please do not open a public issue for security vulnerabilities.

Instead, report privately via GitHub Security Advisories on this repository, or email the maintainer listed on the GitHub profile `AkashPriyadarshii`.

Include:
- Affected component (`src/lib.blood`, `python/blood_rrule/__init__.py`, or `npm/index.mjs`).
- Minimal reproduction input (`rrule`, `dtstart`, `max_count`, `buf_size`).
- Expected vs. observed behavior.

## Supported Versions

`blood-rrule` is pre-alpha (`0.1.0`) targeting Blood `v0.0.26`. Only the latest commit on `main` receives fixes.

## Scope Notes

- Native C-ABI callers must pass valid UTF-8/ASCII slices and buffer lengths matching allocated memory.
- WebAssembly callers must use modules that export `blood_alloc` and `blood_free`; the loader refuses to write at linear memory offset `0`.
- Expansion loops cap iterations (`MAX_STEPS = 10000`) and years (`<= 9999`) to guard against runaway inputs.

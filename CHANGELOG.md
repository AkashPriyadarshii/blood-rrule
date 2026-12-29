# Changelog

All notable changes to `blood-rrule` are documented in this file.

## [0.1.0] - 2026-12-29

### Fixed
- Aligned `package.blood` and `src/lib.blood` with Blood `v0.0.26` syntax (`Package { ... }`, `namespace rrule`, no `let mut`, `mut out` at call sites).
- Stored and expanded `BYDAY` ordinals on `MONTHLY`/`YEARLY` rules; rejected ordinals on `DAILY`/`WEEKLY` per RFC 5545 §3.3.10.
- Stored and expanded positive and negative `BYMONTHDAY` masks (including `-1` for last day of month).
- Anchored `WEEKLY`+`BYDAY` expansion on `WKST` week buckets (default `MO`).
- Preserved `anchor_day` across `MONTHLY`/`YEARLY` advancement so `20240229` yearly omits non-leap years (`20280229`, `20320229`).
- Replaced per-day recursion with O(1) civil-day math and iterative expansion loops with overflow guards, year `<= 9999`, and duplicate-part rejection.
- Hardened `python/blood_rrule/__init__.py` with ASCII-only `re.fullmatch`, real calendar `UNTIL` validation, `i32` bounds, explicit `allow_fallback=True`, and strict ASCII error handling.
- Removed linear memory offset `0` clobber in `npm/index.mjs`; required `blood_alloc`/`blood_free`, checked `res.ok`, memory bounds, and `{ fatal: true }` UTF-8 decoding.
- Fixed `tests/rfc5545_vectors.json` (`yearly-leap-day`, `daily-until` description, `weekly-5` id).

### Added
- Governance files (`CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `NOTICE.md`, `CHANGELOG.md`, `.github/dependabot.yml`, `.github/PULL_REQUEST_TEMPLATE.md`).
- SHA-pinned CI workflow with `lint` job, `version: "0.0.26"`, `lld`/`wasm-ld` setup, and artifact uploads.

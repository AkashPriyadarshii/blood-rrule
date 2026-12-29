# Contributing to blood-rrule

Thank you for your interest in contributing.

## Local Setup

1. Install Blood `v0.0.26` (via [anomalyco/blood](https://github.com/anomalyco/blood) or `AkashPriyadarshii/setup-blood`).
2. Install Python 3.10+, Node 18+, and `actionlint` (optional for workflow checks).

## Commands

```bash
# Native shared library + C header
blood build rrule --release --emit cdylib --emit-header rrule.h -o librrule.so

# WebAssembly module (requires lld / wasm-ld)
blood build rrule --release --target wasm32-unknown-unknown --emit cdylib -o rrule.wasm

# Python syntax & offline tests
python3 -m py_compile python/blood_rrule/__init__.py tests/test_python_api.py
python3 -m unittest discover -s tests -v

# JS syntax check
node --check npm/index.mjs

# Workflow lint
actionlint .github/workflows/ci.yml
```

## Guidelines

- Keep changes minimal and zero-dependency.
- Match Blood `v0.0.26` conventions: `namespace rrule`, immutable/default-mutable `let` (no `let mut`), `@derive(Copy)` structs, non-generic infallible `@export` functions.
- Add or update test vectors in `tests/rfc5545_vectors.json` and regression tests in `tests/test_python_api.py` for every RFC 5545 behavior change.
- Cite RFC 5545 sections for rule semantics.
- Use Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `ci:`).

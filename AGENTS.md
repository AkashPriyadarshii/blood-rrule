# AGENTS.md

Project: `blood-rrule` — pure Blood RFC 5545 recurrence rule (`RRULE`) engine.
Targets: native C-ABI (`cdylib` + header for Python `ctypes`) and `wasm32-unknown-unknown` (`cdylib` for JS/npm).

## Commands
- Native build: `blood build rrule --release --emit cdylib --emit-header rrule.h -o librrule.so`
- WASM build: `blood build rrule --release --target wasm32-unknown-unknown --emit cdylib -o rrule.wasm`
- Python offline tests: `python3 -m unittest discover -s tests -v`
- Workflow lint: `actionlint .github/workflows/ci.yml`

## Blood v0.0.26 Conventions
- Package metadata and exported C-ABI `symbols` live in `package.blood`.
- `@export("name")` functions are non-generic and must not use `fails`.
- Use default-mutable `let` bindings (no `let mut`) and `@derive(Copy)` structs.
- Zero external dependencies. No placeholder stubs or speculative abstractions.

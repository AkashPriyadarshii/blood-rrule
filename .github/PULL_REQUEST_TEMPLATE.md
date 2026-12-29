## Summary

<!-- What changed and why? Reference RFC 5545 sections if changing rule semantics. -->

## Verification

- [ ] `python3 -m py_compile python/blood_rrule/__init__.py tests/test_python_api.py`
- [ ] `python3 -m unittest discover -s tests -v`
- [ ] `node --check npm/index.mjs`
- [ ] `actionlint .github/workflows/ci.yml`
- [ ] Native / WASM Blood build (if Blood `v0.0.26` is available)

## Checklist

- [ ] Zero new dependencies added.
- [ ] No fake benchmarks or unverified claims.
- [ ] Tests/vectors updated for behavior changes.

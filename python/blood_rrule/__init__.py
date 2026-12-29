"""Zero-dependency Python ctypes wrapper for the Blood RFC 5545 RRULE engine."""

from __future__ import annotations

import ctypes
import os
import re
import sys
from pathlib import Path
from typing import Any

__all__ = [
    "RRuleError",
    "parse",
    "validate",
    "expand",
    "load_library",
]

VALID_FREQS = frozenset({"DAILY", "WEEKLY", "MONTHLY", "YEARLY"})
VALID_WEEKDAYS = frozenset({"MO", "TU", "WE", "TH", "FR", "SA", "SU"})
VALID_PARTS = frozenset(
    {"FREQ", "INTERVAL", "COUNT", "UNTIL", "BYDAY", "BYMONTHDAY", "BYMONTH", "WKST"}
)

_DT_RE = re.compile(r"^\d{8}(T\d{6}Z?)?$")
_BYDAY_ITEM_RE = re.compile(r"^([+-]?(?:[1-9]|[1-4]\d|5[0-3]))?(MO|TU|WE|TH|FR|SA|SU)$")

_LIB_NAMES = {
    "linux": "librrule.so",
    "darwin": "librrule.dylib",
    "win32": "rrule.dll",
}

_ERROR_MESSAGES = {
    -1: "empty recurrence rule",
    -2: "invalid RRULE syntax",
    -3: "missing required FREQ part",
    -4: "invalid FREQ value",
    -5: "invalid INTERVAL value",
    -6: "invalid COUNT value",
    -7: "invalid UNTIL value",
    -8: "invalid BYDAY value",
    -9: "invalid BYMONTHDAY value",
    -10: "invalid BYMONTH value",
    -11: "invalid WKST value",
    -12: "unsupported RRULE part",
    -13: "COUNT and UNTIL are mutually exclusive",
    -14: "invalid dtstart value",
    -15: "output buffer too small",
}


class RRuleError(ValueError):
    """Raised when an RFC 5545 recurrence rule or call fails."""


class _BloodSlice(ctypes.Structure):
    _fields_ = [
        ("ptr", ctypes.c_void_p),
        ("len", ctypes.c_size_t),
    ]


def _make_slice(data: bytes | bytearray) -> tuple[_BloodSlice, Any]:
    buf = ctypes.create_string_buffer(bytes(data), len(data))
    return _BloodSlice(ctypes.cast(buf, ctypes.c_void_p), len(data)), buf


def _default_lib_path() -> Path | None:
    env_path = os.environ.get("BLOOD_RRULE_LIB")
    if env_path:
        candidate = Path(env_path)
        return candidate if candidate.is_file() else None
    lib_name = _LIB_NAMES.get(sys.platform, "librrule.so")
    search_dirs = [
        Path(__file__).resolve().parent,
        Path(__file__).resolve().parents[2],
    ]
    for directory in search_dirs:
        candidate = directory / lib_name
        if candidate.is_file():
            return candidate
    return None


def load_library(path: str | os.PathLike[str] | None = None) -> ctypes.CDLL:
    """Load the compiled Blood C-ABI shared library."""
    target = Path(path) if path is not None else _default_lib_path()
    if target is None or not target.is_file():
        raise FileNotFoundError(
            "Compiled blood-rrule shared library not found. "
            "Build it with `blood build rrule --release --emit cdylib` "
            "or set BLOOD_RRULE_LIB."
        )
    lib = ctypes.CDLL(str(target))
    lib.rrule_validate.argtypes = [_BloodSlice]
    lib.rrule_validate.restype = ctypes.c_int32
    lib.rrule_expand.argtypes = [_BloodSlice, _BloodSlice, ctypes.c_int32, _BloodSlice]
    lib.rrule_expand.restype = ctypes.c_int32
    return lib


def _strip_prefix(rule: str) -> str:
    if not isinstance(rule, str):
        raise RRuleError("rule must be a string")
    text = rule.strip()
    if text.startswith("RRULE:"):
        text = text[6:]
    if not text:
        raise RRuleError("empty recurrence rule")
    return text


def parse(rule: str) -> dict[str, Any]:
    """Parse and validate an RFC 5545 RRULE string into structured parts."""
    text = _strip_prefix(rule)
    parsed: dict[str, Any] = {}
    for segment in text.split(";"):
        if "=" not in segment:
            raise RRuleError(f"invalid RRULE segment: {segment!r}")
        key, value = segment.split("=", 1)
        if not key or not value:
            raise RRuleError(f"invalid RRULE segment: {segment!r}")
        if key not in VALID_PARTS:
            raise RRuleError(f"unsupported RRULE part: {key!r}")
        if key == "FREQ":
            if value not in VALID_FREQS:
                raise RRuleError(f"invalid FREQ value: {value!r}")
            parsed[key] = value
        elif key in ("INTERVAL", "COUNT"):
            if not value.isdigit() or int(value) <= 0:
                raise RRuleError(f"invalid {key} value: {value!r}")
            parsed[key] = int(value)
        elif key == "UNTIL":
            if not _DT_RE.match(value):
                raise RRuleError(f"invalid UNTIL value: {value!r}")
            parsed[key] = value
        elif key == "BYDAY":
            items = value.split(",")
            for item in items:
                if not _BYDAY_ITEM_RE.match(item):
                    raise RRuleError(f"invalid BYDAY item: {item!r}")
            parsed[key] = items
        elif key == "BYMONTHDAY":
            days: list[int] = []
            for item in value.split(","):
                if not re.fullmatch(r"[+-]?\d+", item):
                    raise RRuleError(f"invalid BYMONTHDAY item: {item!r}")
                num = int(item)
                if num == 0 or num < -31 or num > 31:
                    raise RRuleError(f"invalid BYMONTHDAY value: {item!r}")
                days.append(num)
            parsed[key] = days
        elif key == "BYMONTH":
            months: list[int] = []
            for item in value.split(","):
                if not item.isdigit():
                    raise RRuleError(f"invalid BYMONTH item: {item!r}")
                num = int(item)
                if num < 1 or num > 12:
                    raise RRuleError(f"invalid BYMONTH value: {item!r}")
                months.append(num)
            parsed[key] = months
        elif key == "WKST":
            if value not in VALID_WEEKDAYS:
                raise RRuleError(f"invalid WKST value: {value!r}")
            parsed[key] = value

    if "FREQ" not in parsed:
        raise RRuleError("missing required FREQ part")
    if "COUNT" in parsed and "UNTIL" in parsed:
        raise RRuleError("COUNT and UNTIL are mutually exclusive")
    parsed.setdefault("INTERVAL", 1)
    parsed.setdefault("WKST", "MO")
    return parsed


def validate(rule: str, *, lib: ctypes.CDLL | None = None) -> bool:
    """Validate an RFC 5545 RRULE string using the native library when available."""
    if lib is None:
        try:
            lib = load_library()
        except FileNotFoundError:
            try:
                parse(rule)
                return True
            except RRuleError:
                return False
    rule_slice, _rule_buf = _make_slice(rule.encode("ascii", errors="strict"))
    return int(lib.rrule_validate(rule_slice)) == 0


def expand(
    rule: str,
    dtstart: str,
    *,
    max_count: int = 100,
    buf_size: int = 16384,
    lib: ctypes.CDLL | None = None,
) -> list[str]:
    """Expand an RFC 5545 RRULE via the compiled Blood C-ABI shared library."""
    if max_count <= 0:
        raise RRuleError("max_count must be positive")
    if buf_size <= 0:
        raise RRuleError("buf_size must be positive")
    native = lib if lib is not None else load_library()
    rule_slice, _rule_buf = _make_slice(rule.encode("ascii", errors="strict"))
    dt_slice, _dt_buf = _make_slice(dtstart.encode("ascii", errors="strict"))
    out_buf = ctypes.create_string_buffer(buf_size)
    out_slice = _BloodSlice(ctypes.cast(out_buf, ctypes.c_void_p), buf_size)
    written = int(native.rrule_expand(rule_slice, dt_slice, max_count, out_slice))
    if written < 0:
        msg = _ERROR_MESSAGES.get(written, f"blood-rrule error {written}")
        raise RRuleError(msg)
    if written == 0:
        return []
    return out_buf.raw[:written].decode("ascii").splitlines()

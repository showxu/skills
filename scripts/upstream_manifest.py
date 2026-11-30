#!/usr/bin/env python3
"""Compatibility entry point re-exporting the any-to-skill upstream manifest parser."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_SOURCE = (
    Path(__file__).resolve().parents[1]
    / "plugins"
    / "skill-maint"
    / "skills"
    / "any-to-skill"
    / "scripts"
    / "upstream_manifest.py"
)
_SPEC = importlib.util.spec_from_file_location("_any_to_skill_upstream_manifest", _SOURCE)
if _SPEC is None or _SPEC.loader is None:
    raise ImportError(f"Unable to load upstream manifest parser from {_SOURCE}")
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)

load_upstreams = _MODULE.load_upstreams

__all__ = ["load_upstreams"]

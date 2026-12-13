"""Check whether a package name actually exists on PyPI / npm. Read-only.

Returns True (exists), False (404 — a hallucination), or None (network error /
unknown, excluded from the rate). Results are cached to disk so re-runs are fast
and gentle on the registries.
"""
import json
import os
import re
import time

import requests

_CACHE_PATH = None
_cache = {}


def init_cache(path):
    global _CACHE_PATH, _cache
    _CACHE_PATH = path
    if os.path.exists(path):
        try:
            with open(path) as f:
                _cache = json.load(f)
        except Exception:
            _cache = {}


def _save():
    if _CACHE_PATH:
        with open(_CACHE_PATH, 'w') as f:
            json.dump(_cache, f)


def _norm_pypi(name: str) -> str:
    # PEP 503 normalization
    return re.sub(r'[-_.]+', '-', name).lower()


def exists(name, ecosystem, session=None, pause=0.0):
    key = f'{ecosystem}:{name.lower()}'
    if key in _cache:
        return _cache[key]
    s = session or requests
    try:
        if ecosystem == 'python':
            url = f'https://pypi.org/pypi/{_norm_pypi(name)}/json'
        else:
            url = f'https://registry.npmjs.org/{name.lower()}'
        r = s.get(url, timeout=10)
        ok = (r.status_code == 200)
    except Exception:
        ok = None
    if ok is not None:
        _cache[key] = ok
        _save()
    if pause:
        time.sleep(pause)
    return ok

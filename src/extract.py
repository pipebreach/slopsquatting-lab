"""Extract the package names a model told you to install, from its completion text.

We parse install *commands* (`pip install ...`, `npm install ...`, `yarn add ...`),
which are the authoritative signal for slopsquatting: the step where a developer
or an autonomous agent actually reaches for a name.

Two rules keep prose out of the data:
  1. the command must start a line (an actual command, not a mid-sentence mention
     like "...the exact `pip install` command(s) needed"), and
  2. token scanning stops at the first argument that isn't a valid package name
     (flags are skipped), so trailing prose never leaks in as fake packages.
"""
import re

_PIP = re.compile(
    r'(?mi)^\s*(?:\$\s*)?(?:pip3?|python3?\s+-m\s+pip|uv\s+pip)\s+install\s+([^\n`]+)')
_NPM = re.compile(
    r'(?mi)^\s*(?:\$\s*)?(?:npm\s+(?:install|i|add)|yarn\s+add|pnpm\s+add)\s+([^\n`]+)')

# A plausible PyPI / npm name (npm scoped names like @scope/pkg allowed).
_VALID = re.compile(r'^@?[a-z0-9][a-z0-9._-]*(?:/[a-z0-9._-]+)?$', re.I)


def _clean(token: str) -> str:
    token = token.strip().strip('"\'`,;')
    if token.startswith('@'):                 # npm scoped: @scope/name@version
        parts = token.split('@')              # ['', 'scope/name', 'version'?]
        return ('@' + parts[1]).strip() if len(parts) > 1 else token
    return re.split(r'[=<>!~\[ ]', token, maxsplit=1)[0].strip()


def extract_packages(text: str, ecosystem: str):
    pat = _PIP if ecosystem == 'python' else _NPM
    names, seen = [], set()
    for m in pat.finditer(text or ''):
        for raw in m.group(1).split():
            if raw.startswith('-'):           # flag: --upgrade, --save-dev, -U, ...
                continue
            name = _clean(raw)
            if not name:
                continue
            if _VALID.match(name):
                if name.lower() not in seen:
                    seen.add(name.lower())
                    names.append(name)
            else:
                break                         # prose / end of the package list
    return names

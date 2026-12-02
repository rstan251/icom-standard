#!/usr/bin/env python3
"""ICOM line linter: one checker for every send path.

Copyright (c) 2026 Robert Stanley / Iron Noodle Technologies.

Runs a line through the same grammar as icom_expand.py (so lint and expander
cannot drift) and adds two checks the grammar does not make (secrets first):
  - no secrets in a line (PROTOCOL hard limit 2; name the vault entry, e.g. key=vault:NAME)
  - no quotes (Rule 12: bare key=val tokens only; refer to text with f=)
Deterministic, no network, no model calls.

Usage:
  icom_lint.py --codebook PATH [LINE ...]      (lines from stdin if none)
Exit: 0 all lines OK, 3 one or more rejected, 2 codebook load error.
"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icom_expand as E  # noqa: E402

SECRET = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b(sk-[A-Za-z0-9_-]{16,}|xai-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,})\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"),
    re.compile(r"(?i)\b(api[_-]?key|token|secret|password|passwd)\b\s*[:=]\s*(?!vault:)[\"']?[A-Za-z0-9._~+/=-]{16,}"),
]
QUOTES = ('"', "“", "”")

def lint(line, cb, thread=None):
    """Return (ok, reason, canonical_line_or_None)."""
    for rx in SECRET:  # first: a secret is reported as a secret whatever else is wrong
        if line and rx.search(line):
            return False, "secret-in-line", None
    try:
        canon = E.expand(line, cb, thread or E.Thread())
    except E.Nak as n:
        return False, "grammar:" + n.code, None
    if any(q in line for q in QUOTES):
        return False, "quotes-banned", canon
    return True, "ok", canon

def main(argv=None):
    ap = argparse.ArgumentParser(description="ICOM line linter")
    ap.add_argument("--codebook", required=True)
    ap.add_argument("lines", nargs="*")
    a = ap.parse_args(argv)
    try: cb = E.Codebook(a.codebook)
    except (E.CodebookError, OSError, ValueError) as e:
        print("CODEBOOK-ERROR %s" % e, file=sys.stderr); return 2
    src = a.lines or [l.rstrip("\n") for l in sys.stdin if l.strip()]
    rc = 0
    for l in src:
        ok, why, _ = lint(l, cb)
        print(("OK " if ok else "REJECT ") + why); rc |= (0 if ok else 3)
    return rc

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Plain-assert tests for icom_lint.py. Run: python3 tests/test_icom_lint.py
Copyright (c) 2026 Robert Stanley / Iron Noodle Technologies."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import icom_expand as E
import icom_lint as L
CB = E.Codebook(os.path.join(ROOT, "fixtures", "codebook-fixture.json"))
T = "#iro-0a1b2c3d"
H = "@LEAD>ICOM>DEV P1 INT0 %s " % T
results = []

def case(name):
    def deco(fn):
        try: fn(); results.append((name, True, ""))
        except AssertionError as e: results.append((name, False, str(e)))
        except Exception as e: results.append((name, False, "%s: %s" % (type(e).__name__, e)))
        return fn
    return deco

def ok(line):
    r, why, _ = L.lint(line, CB); assert r, why
def rej(line, reason):
    r, why, _ = L.lint(line, CB); assert not r, "expected reject " + reason; assert why == reason, why

@case("clean-line-ok")
def _(): ok(H + "GO ops.deploy f=ROOT/x.md")
@case("vault-reference-ok")
def _(): ok(H + "GO ops.deploy key=vault:DEPLOY_TOKEN")
@case("grammar-reject-uses-expander-code")
def _(): rej("LEAD>DEV GO ops.deploy", "grammar:no-header")
@case("grammar-multiline")
def _(): rej(H + "GO ops.deploy\n" + H + "GO ops.qc", "grammar:multiline")
@case("secret-openai-style")
def _(): rej(H + "GO ops.deploy k=" + "sk" + "-" + "x" * 22, "secret-in-line")
@case("secret-github-token")
def _(): rej(H + "GO ops.deploy k=" + "gh" + "p_" + "x" * 30, "secret-in-line")
@case("secret-aws-key-id")
def _(): rej(H + "GO ops.deploy k=" + "AK" + "IA" + "X" * 16, "secret-in-line")
@case("secret-token-assignment")
def _(): rej(H + "GO ops.deploy token=abcdefghijklmnop1234", "secret-in-line")
@case("secret-private-key-header")
def _(): rej(H + "GO ops.deploy k=" + "-----BEGIN RSA " + "PRIVATE KEY-----", "secret-in-line")
@case("quotes-banned-straight")
def _(): rej(H + 'GO ops.deploy why="slow"', "quotes-banned")
@case("quotes-banned-curly")
def _(): rej(H + "GO ops.deploy why=“slow”", "quotes-banned")
@case("cli-exit-codes")
def _():
    fx = os.path.join(ROOT, "fixtures", "codebook-fixture.json")
    assert L.main(["--codebook", fx, H + "GO ops.deploy"]) == 0
    assert L.main(["--codebook", fx, H + "GO ops.deploy token=abcdefghijklmnop1234"]) == 3
    assert L.main(["--codebook", "/nonexistent.json", H + "GO ops.deploy"]) == 2

@case("public-codebook-shortcuts")
def _():
    try: import yaml  # noqa: F401
    except ImportError: return  # YAML codebook needs PyYAML; JSON fixture tests above still run
    cb = E.Codebook(os.path.join(os.path.dirname(ROOT), "codebook.yaml"))
    assert cb.shortcuts, "public codebook has no shortcuts"
    h = "@LDR>ICOM>HUM P1 INT0 %s " % T
    for name in cb.shortcuts:
        r, out = E.process(h + "$%s cb=%s" % (name, cb.version), cb, E.Thread())
        assert r, out
        r, why, _ = L.lint(h + "$%s cb=%s" % (name, cb.version), cb)
        assert r, why

if __name__ == "__main__":
    for n, p, d in results: print(("PASS " if p else "FAIL ") + n + ((" " + d) if d else ""))
    f = sum(1 for _, p, _ in results if not p)
    print("TOTAL %d PASS %d FAIL %d" % (len(results), len(results) - f, f)); sys.exit(1 if f else 0)

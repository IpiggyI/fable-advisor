#!/usr/bin/env python3
"""Both routing-profile parsers against a hand-written table of the real profile.

The table is a literal: model[e1*, e2] is model[e1] and model[e2], a bare model
is one dial, and each cell is sorted. It is not built by either parser.
Optional argv: a profile path, defaulting to the real profile. The expected
table stays the real profile's table.
"""
import importlib.util
import json
import os
import subprocess
import sys


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO_ROOT, "plugin", "hooks", "route-gate.py")
JS = os.path.join(REPO_ROOT, "plugin", "scripts", "routing-profile.mjs")
DEFAULT_PROFILE = os.path.join(
    REPO_ROOT, "plugin", "skills", "orchestration", "routing-profile.md")
ROLES = ("explorer", "worker", "advisor")
TIERS = ("mainstay", "crux")

# Hand-written from ADR 0046, decision 2.
CLAUDE_CODE = {
    "explorer": {
        "mainstay": [
            "haiku-5-5[high]",
            "haiku-5-5[medium]",
        ],
        "crux": [
            "opus-5-5[high]",
            "opus-5-5[xhigh]",
            "sonnet-5-5[high]",
            "sonnet-5-5[medium]",
        ],
    },
    "worker": {
        "mainstay": [
            "gpt-6.3-astra[medium]",
            "sonnet-5-5[high]",
        ],
        "crux": [
            "gpt-6.3-astra[high]",
            "gpt-6.3-astra[xhigh]",
            "opus-5-5[high]",
            "opus-5-5[medium]",
            "opus-5-5[xhigh]",
        ],
    },
    "advisor": {
        "mainstay": [
            "fable-5-2[low]",
            "fable-5-2[medium]",
            "gemini-4-neon[high]",
            "gpt-6.3-astra[medium]",
            "opus-5-5[high]",
            "opus-5-5[medium]",
        ],
        "crux": [
            "fable-5-2[high]",
            "fable-5-2[xhigh]",
            "gemini-4-neon[xhigh]",
            "gpt-6.3-astra[high]",
            "gpt-6.3-astra[xhigh]",
            "opus-5-5[xhigh]",
        ],
    },
}

def profile_arg():
    if len(sys.argv) > 2:
        print("usage: test_routing_profile_parity.py [profile-path]", file=sys.stderr)
        sys.exit(2)
    if len(sys.argv) == 2:
        return sys.argv[1]
    return DEFAULT_PROFILE


def capture(fn):
    try:
        return fn(), None
    except Exception as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)


def parse_python(path):
    spec = importlib.util.spec_from_file_location("route_gate_parity", HOOK)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load %s" % HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    return module.parse_routing_profile(text)


def parse_js(path):
    result = subprocess.run(
        ["node", JS, "--dump", path],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or "exit %s" % result.returncode)
    return json.loads(result.stdout)


def assert_shape(section, expected, label):
    if not isinstance(section, dict):
        raise AssertionError("%s is not an object" % label)
    if set(section) != set(expected):
        raise AssertionError("%s roles expected %s got %s" % (
            label, sorted(expected), sorted(section)))
    for role in ROLES:
        tiers = section[role]
        if not isinstance(tiers, dict) or set(tiers) != set(TIERS):
            got = sorted(tiers) if isinstance(tiers, dict) else tiers
            raise AssertionError("%s/%s tiers expected %s got %s" % (
                label, role, list(TIERS), got))


def assert_python(table, error):
    if error is not None:
        raise AssertionError(error)
    if not isinstance(table, dict) or "claude_code" not in table:
        raise AssertionError("missing claude_code")
    assert_shape(table["claude_code"], CLAUDE_CODE, "claude_code")


def assert_js(table, error):
    if error is not None:
        raise AssertionError(error)
    if not isinstance(table, dict) or "claude_code" not in table:
        raise AssertionError("missing claude_code")
    assert_shape(table["claude_code"], CLAUDE_CODE, "claude_code")


def assert_cell(table, error, section, role, tier, expected):
    if error is not None:
        raise AssertionError("parser did not run: %s" % error)
    if not isinstance(table, dict) or not isinstance(table.get(section), dict):
        raise AssertionError("missing %s" % section)
    roles = table[section]
    if role not in roles or not isinstance(roles[role], dict) or tier not in roles[role]:
        raise AssertionError("missing %s/%s" % (role, tier))
    got = roles[role][tier]
    if got != expected:
        raise AssertionError("expected %s got %s" % (expected, got))


def cell_check(table, error, section, role, tier, expected):
    def run():
        assert_cell(table, error, section, role, tier, expected)
    return run


def add_cells(checks, label, table, error, section, expected):
    for role in ROLES:
        for tier in TIERS:
            desc = "%d: %s %s/%s" % (len(checks) + 1, label, role, tier)
            checks.append((
                desc,
                cell_check(table, error, section, role, tier, expected[role][tier]),
            ))


def assert_reuse_windows():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", r"""
import { pathToFileURL } from "node:url";
const { parseCodexReuseWindow } = await import(pathToFileURL(process.argv[2]));
const forms = ["1 hour", "2 hours", "30 minutes", "1 minute"];
console.log(JSON.stringify(forms.map((form) => parseCodexReuseWindow(
    "# Profile\n\n- codex lane: 90 hours\n\n## Session reuse windows\n\n- codex lane: " + form
))));
try {
    parseCodexReuseWindow("## Session reuse windows\n\n## Another section\n\n- codex lane: 1 hour");
    throw new Error("Accepted a window outside its section");
} catch (error) {
    if (!error.message.includes("## Session reuse windows")) throw error;
}
""", "reuse-window-test", JS],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [3_600_000, 7_200_000, 1_800_000, 60_000], result.stdout


def assert_codex_crux_routes():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", r"""
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const { parseRoutingProfile, validateRoute } = await import(pathToFileURL(process.argv[2]));
const tables = parseRoutingProfile(readFileSync(process.argv[3], "utf8"));
for (const [role, kind] of [["advisor", "low-confidence"], ["worker", "key-difficulty"]]) {
    const route = validateRoute(role, "crux", "gpt-6.3-astra[xhigh]", {kind, ref: "plan"}, tables);
    assert.equal(route.valid, true, route.message);
}
""", "codex-route-test", JS, DEFAULT_PROFILE],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


def assert_agy_routes():
    result = subprocess.run(
        ["node", "--input-type=module", "-e", r"""
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const { parseAgyReuseWindow, parseRoutingProfile, validateRoute } = await import(pathToFileURL(process.argv[2]));
const profile = readFileSync(process.argv[3], "utf8");
const tables = parseRoutingProfile(profile);
const gemini = "gemini-4-neon[high]";
const gpt = "gpt-6.3-astra[medium]";
assert.equal(parseAgyReuseWindow(profile), 3_600_000);
assert.throws(() => parseAgyReuseWindow("## Session reuse windows\n- codex lane: 1 hour"), /agy lane/);
assert.equal(validateRoute("advisor", "mainstay", gemini, undefined, tables, "agy").valid, true);
assert.equal(validateRoute("advisor", "mainstay", gemini, undefined, tables).valid, false);
assert.equal(validateRoute("advisor", "mainstay", gpt, undefined, tables, "agy").valid, false);
assert.equal(validateRoute("advisor", "mainstay", gpt, undefined, tables).valid, true);
assert.equal(validateRoute("advisor", "mainstay", "fable-5-2[low]", undefined, tables).valid, false);
assert.equal(validateRoute("advisor", "mainstay", gemini, undefined, tables, "unknown").valid, false);
tables.claude_code.worker.mainstay.push(gemini);
assert.equal(validateRoute("worker", "mainstay", gemini, undefined, tables, "agy").valid, false);
const crux = "gemini-4-neon[xhigh]";
assert.equal(validateRoute("advisor", "crux", crux, undefined, tables, "agy").valid, false);
assert.equal(validateRoute("advisor", "crux", crux, {kind: "failure", ref: "prior result"}, tables, "agy").valid, false);
assert.equal(validateRoute("advisor", "crux", crux, {kind: "low-confidence", ref: "plan"}, tables, "agy").valid, true);
""", "agy-route-test", JS, DEFAULT_PROFILE],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


def main():
    path = profile_arg()
    py_table, py_error = capture(lambda: parse_python(path))
    js_table, js_error = capture(lambda: parse_js(path))
    checks = []
    checks.append(("%d: python parser runs" % (len(checks) + 1),
                   lambda: assert_python(py_table, py_error)))
    checks.append(("%d: js parser runs" % (len(checks) + 1),
                   lambda: assert_js(js_table, js_error)))
    add_cells(checks, "python claude_code", py_table, py_error, "claude_code", CLAUDE_CODE)
    add_cells(checks, "js claude_code", js_table, js_error, "claude_code", CLAUDE_CODE)
    checks.append(("%d: codex window forms and section" % (len(checks) + 1), assert_reuse_windows))
    checks.append(("%d: codex crux xhigh basis" % (len(checks) + 1), assert_codex_crux_routes))
    checks.append(("%d: agy window, lane families and advisor basis" % (len(checks) + 1), assert_agy_routes))

    passed = 0
    failed = 0
    for desc, fn in checks:
        try:
            fn()
            print("PASS  %s" % desc)
            passed += 1
        except AssertionError as exc:
            print("FAIL  %s — %s" % (desc, exc))
            failed += 1
        except Exception as exc:
            print("FAIL  %s — unexpected %s: %s" % (desc, type(exc).__name__, exc))
            failed += 1
    total = passed + failed
    print("%d/%d passed, %d failed" % (passed, total, failed))
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check scene and agent-file defaults and runner model coverage against the candidate table."""
from pathlib import Path
import re
import shutil
import subprocess
import unittest


PLUGIN = Path(__file__).resolve().parents[1] / "plugin"
ORCHESTRATION = PLUGIN / "skills/orchestration"
GPT = ("luna", "sol", "astra")
FAMILIES = {"codex": GPT, "agy": ("gemini-",)}
NODE = shutil.which("node")
CLAUDE = ("haiku", "sonnet", "opus", "fable")


def candidates():
    profile = (ORCHESTRATION / "routing-profile.md").read_text(encoding="utf-8")
    section = profile.split("## Claude Code candidates\n", 1)[1].split("\n## ", 1)[0]
    rows = [line.strip("|").split("|") for line in section.splitlines() if line.startswith("|")]
    tiers = [cell.strip(" `") for cell in rows[0][1:]]
    table = {}
    for role, *cells in rows[2:]:
        for tier, cell in zip(tiers, cells, strict=True):
            dials = []
            for item in cell.split("›"):
                model, efforts = item.strip().removesuffix("]").split("[")
                values = [value.strip() for value in efforts.split(",")]
                default = next((v for v in values if v.endswith("*")), values[0])
                dials.append((model, default.rstrip("*")))
            table[role.strip(), tier] = dials
    return table


def known_models(lane):
    if lane == "codex":
        module = (PLUGIN / "scripts/codex-models.mjs").as_uri()
        script = f"import {{ GPT_SERIES }} from {module!r}; console.log(GPT_SERIES.join(' '))"
        return set(subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True,
                                  check=True, timeout=10).stdout.split())
    source = (PLUGIN / f"scripts/run-{lane}.mjs").read_text(encoding="utf-8")
    entries = source.split("const DEFAULT_EFFORTS = new Map(", 1)[1].split(");", 1)[0]
    return set(re.findall(r'\["([^"]+)",\s*"[^"]+"\]', entries))


class RoutingDefaults(unittest.TestCase):
    def test_scene_dials(self):
        table = candidates()
        for name in ("plan", "review", "work"):
            text = (ORCHESTRATION / f"scenes/{name}.md").read_text(encoding="utf-8")
            scene = dict(line.split(": ", 1) for line in text.split("---\n")[1].splitlines())
            family = FAMILIES[scene["lane"]]
            for tier in ("mainstay", "crux"):
                with self.subTest(scene=name, tier=tier):
                    row = table[scene["role"], tier]
                    model, effort = next(dial for dial in row if dial[0].startswith(family))
                    self.assertEqual(scene[f"{tier}_dial"], f"{model}[{effort}]")

    def test_review_scene_uses_first_advisor_candidate(self):
        table = candidates()
        text = (ORCHESTRATION / "scenes/review.md").read_text(encoding="utf-8")
        scene = dict(line.split(": ", 1) for line in text.split("---\n")[1].splitlines())
        for tier in ("mainstay", "crux"):
            model, effort = table["advisor", tier][0]
            self.assertEqual(scene[f"{tier}_dial"], f"{model}[{effort}]")

    def test_agent_files(self):
        table = candidates()
        files = sorted(path.stem for path in (PLUGIN / "agents").glob("*.md"))
        self.assertEqual(files, ["advisor", "worker"])
        for name in files:
            with self.subTest(agent=name):
                text = (PLUGIN / f"agents/{name}.md").read_text(encoding="utf-8")
                front = dict(line.split(": ", 1) for line in text.split("---\n")[1].splitlines())
                model, effort = next(dial for dial in table[name, "mainstay"] if dial[0] in CLAUDE)
                self.assertEqual(front["name"], name)
                self.assertEqual((front["model"], front["effort"]), (model, effort))

    def test_fallback_dials_are_the_other_vendor(self):
        source = (PLUGIN / "scripts/dispatch.mjs").read_text(encoding="utf-8")
        block = source.split("const FALLBACK_DIALS = {", 1)[1].split("};", 1)[0]
        dials = dict(re.findall(r'(plan|review): \["(.+?)"\]', block))
        for scene, family in (("plan", GPT), ("review", "gemini-")):
            for tier in ("mainstay", "crux"):
                model, effort = next(d for d in candidates()["advisor", tier] if d[0].startswith(family))
                self.assertEqual(dials[scene].split('", "'), ["--model", model, "--effort", effort])

    def test_runner_default_is_a_series(self):
        source = (PLUGIN / "scripts/run-codex.mjs").read_text(encoding="utf-8")
        self.assertIn(re.search(r'const DEFAULT_MODEL = "([^"]+)"', source)[1], known_models("codex"))

    def test_runner_models(self):
        models = {model for row in candidates().values() for model, _ in row}
        for lane, family in FAMILIES.items():
            with self.subTest(lane=lane):
                required = {model for model in models if model.startswith(family)}
                self.assertTrue(required)
                self.assertFalse(required - known_models(lane), required - known_models(lane))


if __name__ == "__main__":
    unittest.main()

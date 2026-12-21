"""Run all hook commands with isolated interpreter search paths."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


HOOKS = Path(__file__).resolve().parents[1] / "plugin/hooks/hooks.json"


class Manifest(unittest.TestCase):
    def test_reminders(self):
        hooks = json.loads(HOOKS.read_text(encoding="utf-8"))["hooks"]
        self.assertNotIn("PreToolUse", hooks)
        write, = hooks["PostToolUse"]
        self.assertEqual(write["matcher"], "Edit|Write|MultiEdit|NotebookEdit")
        self.assertIn("/hooks/judgment-reminder.py", write["hooks"][0]["command"])
        self.assertIn("/hooks/receipt-reminder.py", hooks["Stop"][0]["hooks"][0]["command"])


class Launcher(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.apps = self.root / "WindowsApps"
        self.apps.mkdir()
        (self.root / "hooks").mkdir()
        (self.root / "cat").symlink_to(shutil.which("cat"))
        self.executable(self.apps / "python3", 'echo "stub $*" >> calls\nexit 1')
        hooks = json.loads(HOOKS.read_text(encoding="utf-8"))["hooks"]
        self.commands = [hook["command"] for groups in hooks.values()
                         for group in groups for hook in group["hooks"]]
        self.assertEqual(len(self.commands), 4)

    def executable(self, path, body):
        path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        path.chmod(0o755)

    def check_commands(self, runtime):
        env = dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root),
                   PATH=os.pathsep.join(map(str, (self.apps, self.root))),
                   CLAUDE_PLUGIN_ROOT=str(self.root), REAL_PYTHON=sys.executable)
        payload = '{"agent_type":"fable-advisor:worker"}'
        calls = self.root / "calls"
        for index, command in enumerate(self.commands):
            with self.subTest(index=index):
                calls.write_text("")
                name = command.split("/hooks/")[1].split('"')[0]
                (self.root / "hooks" / name).write_text("import sys\nprint(sys.stdin.read())\n")
                result = subprocess.run([shutil.which("sh"), "-c", command], cwd=self.root,
                                        env=env, input=payload, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = [] if runtime == "py" else ["stub -c pass"]
                if runtime:
                    self.assertEqual(result.stdout.strip(), payload)
                    expected.append(runtime + " " + str(self.root / "hooks" / name))
                else:
                    self.assertIn("python runtime missing (fail open", result.stderr)
                    self.assertEqual(result.stdout.strip(), "{}")
                self.assertEqual(calls.read_text().splitlines(), expected)
                self.assertIn("command -v", command)

    def test_windows_alias_then_real_python(self):
        self.executable(self.root / "python", 'echo "python $*" >> calls\nexec "$REAL_PYTHON" "$@"')
        self.check_commands("python")

    def test_only_windows_alias(self):
        self.check_commands(None)

    def test_py_first_without_probe(self):
        self.executable(self.root / "py", 'echo "py $*" >> calls\nexec "$REAL_PYTHON" "$@"')
        self.check_commands("py")


if __name__ == "__main__":
    unittest.main()

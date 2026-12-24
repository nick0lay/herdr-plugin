"""The doctor with stand-ins for herdr, claude and ps. Their output is copied from herdr 0.9.5 and Claude Code 2.1.358."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).parent.parent / "scripts/herdr-sessions"
HERDR = """case "$*" in
  --version) echo "herdr $(cat "$HERE/herdr-version")";;
  "integration status") echo "pi: not installed ($HOME/x.ts)"; echo "claude: $(cat "$HERE/integration") (${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/herdr-agent-state.sh)"; echo "codex: outdated (v8 < v10) ($HOME/y.sh)";;
esac"""
CLAUDE = """case "$*" in
  --version) echo "$(cat "$HERE/claude-version") (Claude Code)";;
  "plugin list --json") pwd > "$HERE/asked-in"; cat "$HERE/plugins.json";;
esac"""


class Doctor(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = pathlib.Path(folder.name).resolve()
        self.bin, self.home, self.shop, self.records = (self.top / x for x in ("bin", "home", "shop", "records"))
        for x in (self.bin, self.home, self.shop, self.records):
            x.mkdir()
        self.command("herdr", HERDR)
        self.command("claude", CLAUDE)
        self.command("ps", 'echo "$PPID S Thu Dec 24 10:00:00 2026"')
        self.put("bin/herdr-version", "0.9.5")
        self.put("bin/claude-version", "2.1.357")
        self.put("bin/integration", "current (v11)")
        self.put("bin/plugins.json", "[]")
        self.put("records/state.json", json.dumps({"sessions": {"me": {"id": "me", "folder": str(self.shop)}}}))
        subprocess.run(["git", "init", "-q", self.shop], check=True)

    def put(self, name, text):
        path = self.top / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def command(self, name, text):
        self.put(f"bin/{name}", f'#!/bin/bash\nHERE="{self.bin}"\n{text}\n')
        (self.bin / name).chmod(0o755)

    def skill(self, folder, name, description, more=""):
        self.put(f"{folder}/{name}/SKILL.md", f"---\nname: {name}\ndescription: {description}\n{more}---\n\nThe text of the skill.\n")

    def plugin(self, name, enabled=True, **more):
        return {"id": f"{name}@market", "enabled": enabled, "scope": "user", "installPath": str(self.top / "plugins" / name), **more}

    def doctor(self, cwd=None, **env):
        env = {"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": str(self.home), "HERDR_SESSIONS_HOME": str(self.records),
               "CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "me", **env}
        run = subprocess.run([sys.executable, SCRIPT, "doctor"], capture_output=True, text=True, timeout=60, cwd=cwd or self.shop,
                             env={k: v for k, v in env.items() if v is not None})
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        return run.stdout

    def problem(self, text, *parts):
        lines = [line for line in text.splitlines() if line.startswith("PROBLEM")]
        self.assertEqual(len(lines), 1, text)
        for part in parts:
            self.assertIn(part, lines[0])

    # --- setup ---

    def test_good_setup_has_no_problem(self):
        text = self.doctor()
        self.assertNotIn("\nPROBLEM", text)
        self.assertEqual(text.count("\nok "), 5, text)

    def test_missing_herdr(self):
        (self.bin / "herdr").unlink()
        self.problem(self.doctor(), "herdr is not in PATH", "https://herdr.dev")

    def test_old_herdr(self):
        self.put("bin/herdr-version", "0.9.4")
        self.problem(self.doctor(), "0.9.4", "0.9.5 or newer", "herdr update", "brew upgrade herdr")

    def test_versions_are_compared_as_numbers(self):
        self.put("bin/herdr-version", "0.10.0")
        self.put("bin/claude-version", "2.1.1000")
        self.assertNotIn("\nPROBLEM", self.doctor())

    def test_missing_claude(self):
        (self.bin / "claude").unlink()
        self.problem(self.doctor(), "claude is not in PATH")

    def test_old_claude(self):
        self.put("bin/claude-version", "2.1.99")
        self.problem(self.doctor(), "2.1.99", "2.1.357 or newer", "claude update")

    def test_outdated_integration(self):
        self.put("bin/integration", "outdated (v9 < v11)")
        self.problem(self.doctor(), "outdated (v9 < v11)", "Fix: herdr integration install claude")

    def test_missing_integration_of_a_second_account(self):
        self.put("bin/integration", "not installed")
        self.problem(self.doctor(CLAUDE_CONFIG_DIR="/second account"), "not installed",
                     "Fix: CLAUDE_CONFIG_DIR='/second account' herdr integration install claude")

    def test_failing_ps(self):
        self.command("ps", "echo 'Operation not permitted' >&2; exit 1")
        self.problem(self.doctor(), "ps", "sandbox")

    def test_ps_that_may_not_be_run(self):
        (self.bin / "ps").chmod(0o644)
        for name in ("git", "cat"):
            self.command(name, f'exec {shutil.which(name)} "$@"')
        self.problem(self.doctor(PATH=f"{self.bin}"), "ps", "sandbox")

    def test_session_that_the_hooks_did_not_record(self):
        self.problem(self.doctor(CLAUDE_CODE_SESSION_ID="other"), "not recorded", "/reload-plugins")

    def test_no_records_at_all(self):
        (self.records / "state.json").unlink()
        self.problem(self.doctor(), "not recorded")
        self.assertEqual(list(self.records.iterdir()), [])  # looking must not write

    def test_by_hand_there_is_no_session_to_check_and_no_list(self):
        self.skill("home/.claude/skills", "till", "Counts the till.")
        text = self.doctor(CLAUDECODE=None, CLAUDE_CODE_SESSION_ID=None)
        self.assertNotIn("\nPROBLEM", text)
        self.assertNotIn("Counts the till", text)
        self.assertIn('claude "check my herdr-sessions setup"', text)

    # --- what else tells Claude how to work ---

    def test_enabled_plugins_only(self):
        self.skill("plugins/crew/skills", "shift", "Splits work among baristas.")
        self.skill("plugins/closed/skills", "night", "Splits work at night.")
        self.put("plugins/crew/commands/rush.md", "---\ndescription: \"Starts a rush.\"\n---\n")
        self.put("bin/plugins.json", json.dumps([self.plugin("crew"), self.plugin("closed", False)]))
        text = self.doctor()
        self.assertIn("- crew:shift: Splits work among baristas.\n", text)
        self.assertIn("- crew:rush: Starts a rush.\n", text)
        self.assertNotIn("night", text)

    def test_plugin_of_another_project_and_a_local_folder(self):
        """A plugin can be listed once for each project, with another version there."""
        for folder in ("plugins/crew", "plugins/old", "stable"):
            self.skill(f"{folder}/skills", "shift", f"From {folder}.")
        self.put("bin/plugins.json", json.dumps([
            self.plugin("crew", installPath=str(self.top / "plugins/old"), projectPath="/elsewhere"),
            self.plugin("crew", readFromFolder=str(self.top / "stable"))]))
        text = self.doctor()
        self.assertIn("crew:shift: From stable.", text)
        self.assertNotIn("From plugins", text)

    def test_plugin_that_names_its_skill_folders(self):
        self.skill("plugins/crew/skills/bar", "shift", "One by one.")
        self.skill("plugins/crew/more", "clean", "A whole folder.")
        self.skill("plugins/crew/skills/bar", "draft", "Not named.")
        self.put("plugins/crew/.claude-plugin/plugin.json", json.dumps({"skills": ["./skills/bar/shift", "./more/"]}))
        self.put("bin/plugins.json", json.dumps([self.plugin("crew")]))
        text = self.doctor()
        self.assertIn("crew:shift: One by one.", text)
        self.assertIn("crew:clean: A whole folder.", text)
        self.assertNotIn("Not named", text)

    def test_own_skill_is_not_listed(self):
        self.skill("plugins/herdr-sessions/skills", "herdr-sessions", "Our own.")
        self.put("bin/plugins.json", json.dumps([self.plugin("herdr-sessions")]))
        self.assertNotIn("Our own", self.doctor())

    def test_personal_and_project_skills_from_a_subfolder(self):
        self.skill("home/.claude/skills", "till", "Counts the till.")
        self.skill("shop/.claude/skills", "crew", ">\n  Splits work\n  among baristas.")
        self.skill("shop/bar/.claude/skills", "bar", "Cleans the bar.")
        self.skill("elsewhere/.claude/skills", "far", "Far away.")
        self.put("records/state.json", json.dumps({"sessions": {"me": {"folder": str(self.shop / "bar")}}}))
        text = self.doctor(cwd=self.home)  # Claude may have moved on; its skills come from where it started
        self.assertIn("- till: Counts the till.\n", text)
        self.assertIn("- crew: Splits work among baristas.\n", text)
        self.assertIn("- bar: Cleans the bar.\n", text)
        self.assertNotIn("Far away", text)
        self.assertEqual((self.bin / "asked-in").read_text().strip(), str(self.shop / "bar"))

    def test_second_account_has_its_own_personal_skills(self):
        self.skill("home/.claude/skills", "till", "Counts the till.")
        self.skill("second/skills", "beans", "Counts the beans.")
        text = self.doctor(CLAUDE_CONFIG_DIR=str(self.top / "second"))
        self.assertIn("Counts the beans.", text)
        self.assertNotIn("Counts the till.", text)

    def test_skills_synced_from_claude_ai(self):
        self.skill("home/.claude/skills/synced/account", "roast", "Plans the roast.")
        self.assertIn("- roast: Plans the roast.\n", self.doctor())

    def test_skills_that_claude_cannot_call_are_left_out(self):
        self.skill("shop/.claude/skills", "manual", "Only by hand.", "disable-model-invocation: true\n")
        self.skill("shop/.claude/skills", "hidden", "Switched off.")
        self.skill("shop/.claude/skills", "kept", "Still on.")
        self.put("shop/.claude/settings.local.json", json.dumps({"skillOverrides": {"hidden": "off"}}))
        text = self.doctor()
        self.assertNotIn("Only by hand", text)
        self.assertNotIn("Switched off", text)
        self.assertIn("Still on", text)

    def test_rules_files_are_named(self):
        for name in ("shop/CLAUDE.md", "shop/CLAUDE.local.md", "shop/.claude/rules/work.md", "home/.claude/CLAUDE.md"):
            self.put(name, "Be kind.")
        text = self.doctor()
        for name in ("shop/CLAUDE.md", "shop/CLAUDE.local.md", "shop/.claude/rules/work.md", "home/.claude/CLAUDE.md"):
            self.assertIn(f"- {self.top / name}\n", text)

    def test_unreadable_plugin_list_is_said(self):
        self.put("bin/plugins.json", "error: broken settings")
        self.assertIn("plugins could not be listed", self.doctor())


if __name__ == "__main__":
    unittest.main()

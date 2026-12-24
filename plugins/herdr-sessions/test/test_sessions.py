"""Hooks and commands with stand-in processes and a stand-in herdr. No Claude needed."""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import unittest

SCRIPT = pathlib.Path(__file__).parent.parent / "scripts/herdr-sessions"
HERDR = """#!/bin/bash
echo "$@" >> "$HERDR_SESSIONS_HOME/herdr.log"
case "$1 $2" in
  "worktree create"|"worktree open"|"tab create"|"workspace create")
    echo '{"result":{"root_pane":{"pane_id":"w9:p1","tab_id":"w9:t1","workspace_id":"w9"},"workspace":{"workspace_id":"w9"}}}';;
  "worktree list") echo '{"result":{"worktrees":[]}}';;
  "agent start") [ -e "$HERDR_SESSIONS_HOME/broken" ] && echo "{\"error\":{\"message\":\"$(cat "$HERDR_SESSIONS_HOME/broken")\"}}" || echo '{"result":{}}';;
  "pane run") ;;  # the real one prints nothing either
  *) echo '{"result":{}}';;
esac
"""


class Test(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = pathlib.Path(folder.name)
        (self.home / "herdr").write_text(HERDR)
        (self.home / "herdr").chmod(0o755)
        (self.home / "claude").write_text('#!/bin/bash\necho "$@" >> "$(dirname "$0")/claude.log"\n[ -z "$FAIL" ] || { echo "no credit" >&2; exit 1; }\ncat >> "$(dirname "$0")/prompt.txt"\nsleep ${SLOW:-0}\necho "Everyone passed it on."\n')
        (self.home / "claude").chmod(0o755)
        (self.home / "brief.md").write_text("Fix the grinder.")
        self.pids = {}

    def env(self, who, **more):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "HERDR"))}
        return {**env, "HERDR_SESSIONS_HOME": str(self.home), "PATH": f"{self.home}:{env['PATH']}", "CLAUDE_PID": str(self.pids[who].pid),
                "CLAUDE_CODE_SESSION_ID": who, "HERDR_SESSIONS_DEAD_SECONDS": "1", "HERDR_SESSIONS_SETTLE_SECONDS": "2", **more}

    def live(self, who):
        """A stand-in for the Claude process of a session."""
        self.pids[who] = process = subprocess.Popen(["sleep", "60"])
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)

    def die(self, who):
        self.pids[who].kill()
        self.pids[who].wait()

    def hook(self, who, name, env=None, **given):
        given = {"session_id": who, "hook_event_name": name, "cwd": str(self.home), **given}
        return subprocess.run([SCRIPT, "hook", name], input=json.dumps(given), capture_output=True, text=True,
                              env=self.env(who, **(env or {})), timeout=20)

    def begin(self, who, owner=None, source="startup", **env):
        self.live(who)
        if owner:
            env["HERDR_SESSIONS_OWNER"] = owner
        return self.hook(who, "start", env, source=source, session_title=who)

    def family(self):
        self.begin("boss")
        self.begin("kid", "boss")
        self.hook("kid", "prompt", prompt="the brief")

    def watcher(self, who, **env):
        process = subprocess.Popen([SCRIPT, "hook", "watch"], stdin=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env(who, **env))
        process.stdin.write(json.dumps({"session_id": who, "hook_event_name": "Stop"}))
        process.stdin.close()
        self.addCleanup(process.stderr.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return process

    def heard(self, process, seconds=20):
        self.assertEqual(process.wait(seconds), 2)
        return process.stderr.read()

    def run_as(self, who, *args, **env):
        return subprocess.run([SCRIPT, *args], capture_output=True, text=True, env=self.env(who, **env), timeout=30, cwd=self.home)

    def state(self):
        return json.loads((self.home / "state.json").read_text())

    def set_limit(self, value):
        data = self.state()
        data["limit"] = value
        (self.home / "state.json").write_text(json.dumps(data))

    # --- where sessions open ---

    def test_branch_in_another_repo_is_a_worktree_of_that_repo(self):
        self.begin("boss")
        target = self.home / "shop"
        subprocess.run(["git", "init", "-q", target], check=True)
        self.assertIn('Started "fix"', self.start_kid("boss", "fix", "--repo", str(target), "--branch", "feature")[1])
        log = (self.home / "herdr.log").read_text()
        self.assertIn(f"worktree create --cwd {target.resolve()} --branch feature", log)
        self.assertNotIn("tab create", log)

    def repo(self, name):
        subprocess.run(["git", "init", "-q", self.home / name], check=True)
        return (self.home / name).resolve()

    def test_start_uses_the_repo_of_the_session_and_not_the_current_folder(self):
        api, web = self.repo("shop-api"), self.repo("shop-web")
        self.live("boss")
        # After a `cd` and a compaction the `cwd` of the start hook is the other repo. Seen with Claude Code 2.1.358.
        self.hook("boss", "start", {"CLAUDE_PROJECT_DIR": str(api)}, source="startup", cwd=str(api))
        self.hook("boss", "start", {"CLAUDE_PROJECT_DIR": str(api)}, source="compact", cwd=str(web))
        self.start_kid("boss", "fix", "--branch", "feature", "--brief", "../brief.md", cwd=web)
        self.start_kid("boss", "talk", "--brief", "../brief.md", cwd=web)
        log = (self.home / "herdr.log").read_text()
        self.assertIn(f"worktree create --cwd {api} --branch feature", log)
        self.assertIn(f"workspace create --cwd {api} ", log)
        self.assertNotIn(str(web), log)

    def test_relative_repo_is_read_from_the_current_folder(self):
        api, web = self.repo("shop-api"), self.repo("shop-web")
        self.live("boss")
        self.hook("boss", "start", {"CLAUDE_PROJECT_DIR": str(api)}, source="startup", cwd=str(api))
        self.start_kid("boss", "fix", "--branch", "feature", "--brief", "../brief.md", "--repo", ".", cwd=web)
        self.assertIn(f"worktree create --cwd {web} --branch feature", (self.home / "herdr.log").read_text())

    def test_session_in_a_worktree_starts_from_that_worktree(self):
        api, tree = self.repo("shop-api"), self.home.resolve() / "tree"
        git = ["git", "-C", api, "-c", "user.name=Barista", "-c", "user.email=barista@example.com"]
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "Open the shop"], check=True)
        subprocess.run([*git, "worktree", "add", "-q", "-b", "other", tree], check=True)
        self.live("boss")
        self.hook("boss", "start", {"CLAUDE_PROJECT_DIR": str(tree)}, source="startup", cwd=str(tree))
        self.start_kid("boss", "fix", "--branch", "feature")
        self.assertIn(f"worktree create --cwd {tree} --branch feature", (self.home / "herdr.log").read_text())

    # --- waking the owner ---

    def test_owner_hears_the_result(self):
        self.family()
        watcher = self.watcher("boss")
        self.hook("kid", "stop", last_assistant_message="Grinder fixed.")
        self.assertIn("Grinder fixed.", self.heard(watcher))

    def test_result_that_came_before_the_watcher_is_not_lost(self):
        self.family()
        self.hook("kid", "stop", last_assistant_message="Grinder fixed.")
        self.assertIn("Grinder fixed.", self.heard(self.watcher("boss")))

    def test_running_job_is_not_the_end(self):
        self.family()
        watcher = self.watcher("boss")
        self.hook("kid", "stop", last_assistant_message="Started.", background_tasks=[{"type": "shell", "description": "build"}])
        time.sleep(2.5)
        self.assertIsNone(watcher.poll())
        self.hook("kid", "prompt", prompt="<task-notification>")
        self.hook("kid", "stop", last_assistant_message="Built.")
        text = self.heard(watcher)
        self.assertIn("Built.", text)
        self.assertNotIn("Started.", text)

    def test_death(self):
        self.family()
        watcher = self.watcher("boss")
        self.die("kid")
        self.assertIn("died", self.heard(watcher))

    def test_silence_is_told_again_after_twice_the_time(self):
        self.family()
        begin = time.time()
        self.assertIn("silent", self.heard(self.watcher("boss", HERDR_SESSIONS_SILENT_SECONDS="4")))
        self.assertIn("silent", self.heard(self.watcher("boss", HERDR_SESSIONS_SILENT_SECONDS="4")))
        self.assertGreater(time.time() - begin, 7)

    def test_dialog_wakes_owner_and_top(self):
        self.family()
        self.begin("grandkid", "kid")
        self.hook("grandkid", "prompt", prompt="the brief")
        kid, boss = self.watcher("kid"), self.watcher("boss")
        self.hook("grandkid", "asks", tool_name="AskUserQuestion", tool_input={"questions": [{"question": "Oat or soy?"}]})
        self.hook("grandkid", "human", message="Claude needs your permission")
        text = self.heard(boss)
        self.assertIn("Tell the operator now", text)
        self.assertIn("Oat or soy?", text)
        self.assertIn("you don't have to", self.heard(kid))

    def test_idle_for_a_minute_is_not_a_question(self):
        hooks = json.loads((SCRIPT.parent.parent / "hooks/hooks.json").read_text())["hooks"]["Notification"]
        self.assertFalse([h for h in hooks if "idle_prompt" in h["matcher"].split("|")])
        self.assertTrue([h for h in hooks if "permission_prompt" in h["matcher"].split("|")])

    def test_session_with_unfinished_children_is_not_finished(self):
        self.family()
        self.begin("grandkid", "kid")
        self.hook("grandkid", "prompt", prompt="the brief")
        self.hook("kid", "stop", last_assistant_message="Waiting.")
        self.assertEqual(self.state()["sessions"]["kid"]["state"], "waiting")
        self.assertFalse(self.state()["inbox"].get("boss"))

    def test_talk_with_the_operator_is_told_after_a_pause(self):
        self.family()
        self.hook("kid", "prompt", prompt="Operator: which grinder?")
        self.hook("kid", "stop", last_assistant_message="The left one.")
        begin = time.time()
        self.assertIn("left one", self.heard(self.watcher("boss")))
        self.assertGreater(time.time() - begin, 1.5)

    def test_nothing_to_watch(self):
        self.begin("boss")
        self.assertEqual(self.watcher("boss").wait(20), 0)

    def test_watcher_of_a_dead_owner_takes_nothing(self):
        self.family()
        watcher = self.watcher("boss")
        time.sleep(1)
        self.die("boss")
        watcher.wait(20)
        self.hook("kid", "stop", last_assistant_message="Grinder fixed.")
        self.assertEqual(len(self.state()["inbox"]["boss"]), 1)

    def test_owner_that_ran_claude_p_itself_is_not_told_twice(self):
        self.begin("boss")
        self.begin("kid", "boss", CLAUDE_CODE_ENTRYPOINT="sdk-cli")
        self.hook("kid", "stop", last_assistant_message="Done.")
        self.assertFalse(self.state()["inbox"].get("boss"))

    def test_headless_owner_waits_in_its_stop_hook(self):
        self.begin("boss", CLAUDE_CODE_ENTRYPOINT="sdk-cli")
        self.begin("kid", "boss")
        self.hook("kid", "prompt", prompt="the brief")
        self.die("kid")
        stop = self.hook("boss", "stop", {"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}, last_assistant_message="Waiting.")
        self.assertEqual(stop.returncode, 2)
        self.assertIn("died", stop.stderr)

    # --- ids ---

    def test_clear_keeps_the_children(self):
        self.family()
        self.pids["boss2"] = self.pids["boss"]
        self.hook("boss2", "start", source="clear")
        self.assertEqual(self.state()["sessions"]["kid"]["owner"], "boss2")
        self.assertNotIn("boss", self.state()["sessions"])

    # --- start, limit, close, restart ---

    def start_kid(self, who="boss", name="fix", *more, env=None, cwd=None):
        """`start`, with the first hook of the new session played by us."""
        command = subprocess.Popen([SCRIPT, "start", name, "--why", "Grinder is broken", "--brief", "brief.md", *more], text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=self.env(who, **(env or {})), cwd=cwd or self.home)
        new = None
        while command.poll() is None and not new:
            new = next((s["id"] for s in self.state()["sessions"].values() if s["name"] == name and s["state"] == "starting"), None)
        given = self.begin(new) if new else None
        out = command.communicate(timeout=20)[0]
        return new, out, given

    def test_start_hands_over_the_brief(self):
        self.begin("boss")
        new, out, given = self.start_kid()
        self.assertIn('Started "fix"', out)
        self.assertIn("Fix the grinder.", given.stdout)
        self.assertEqual(self.state()["sessions"][new]["depth"], 1)

    def test_start_refuses_a_second_session_for_the_same_work(self):
        self.begin("boss")
        self.start_kid("boss", "fix", "--branch", "grinder")
        self.assertIn('already a session "fix"', self.start_kid()[1])
        self.assertIn("already works on branch", self.start_kid("boss", "other", "--branch", "grinder")[1])

    def test_failed_start_leaves_nothing(self):
        self.begin("boss")
        (self.home / "broken").write_text("no luck")
        self.assertIn("Not started", self.run_as("boss", "start", "fix", "--why", "x", "--brief", "brief.md").stderr)
        self.assertEqual(list(self.state()["sessions"]), ["boss"])
        self.assertIn("tab close", (self.home / "herdr.log").read_text())

    def test_slow_start_is_not_cleaned_up(self):
        self.begin("boss")
        (self.home / "broken").write_text("timed out waiting for agent startup")
        # Stand-in for a Claude that runs although herdr says it doesn't.
        (self.home / "pgrep").write_text("#!/bin/bash\nexit 0\n")
        (self.home / "pgrep").chmod(0o755)
        self.assertIn('Started "fix"', self.start_kid()[1])
        self.assertNotIn("close", (self.home / "herdr.log").read_text())

    def test_limit_parks_and_raising_it_goes_on(self):
        self.family()
        self.set_limit(1)
        out = self.start_kid("kid")[1]
        self.assertIn("parked", out)
        self.assertIn("1. kid", out)
        self.hook("kid", "stop", last_assistant_message="Parked.")
        self.assertEqual(self.state()["sessions"]["kid"]["state"], "waiting")  # not reported as finished
        self.assertIn("Ask the operator", self.heard(self.watcher("boss")))
        raising = subprocess.Popen([SCRIPT, "limit", "5"], stdout=subprocess.PIPE, text=True, env=self.env("boss"))
        while not (new := next((s for s in self.state()["sessions"].values() if s["state"] == "starting"), None)):
            time.sleep(0.05)
        self.assertIn("Fix the grinder.", self.begin(new["id"]).stdout)
        self.assertIn('Started "fix"', raising.communicate(timeout=20)[0])

    def test_operator_decides_against_a_parked_session(self):
        self.family()
        self.set_limit(1)
        self.start_kid("kid")
        self.assertIn("will not be started", self.run_as("boss", "close", "fix").stdout)
        self.assertIn("Do that work yourself", self.heard(self.watcher("kid")))

    def test_close_only_below_and_only_after_reading(self):
        self.begin("boss")
        new, _, _ = self.start_kid()
        self.assertIn("not finished", self.run_as("boss", "close", "fix").stderr)
        self.hook(new, "stop", last_assistant_message="Done.")
        self.assertIn("not heard the result", self.run_as("boss", "close", "fix").stderr)
        self.begin("stranger")
        self.assertIn("No session", self.run_as("stranger", "close", "fix").stderr)
        self.heard(self.watcher("boss"))
        self.assertIn('Closed "fix"', self.run_as("boss", "close", "fix").stdout)

    def test_restart_continues_unfinished_work_only(self):
        self.begin("boss")
        new, _, _ = self.start_kid()
        self.hook(new, "prompt", prompt="Do the work")
        self.begin(new, source="resume")
        self.assertIn("interrupted", self.heard(self.watcher(new)))
        self.hook(new, "stop", last_assistant_message="Done.")
        self.begin(new, source="resume")
        self.assertEqual(self.watcher(new).wait(20), 0)
        self.begin("boss", source="resume")  # the operator's own session stays quiet, but still gets the result
        self.assertIn("Done.", self.heard(self.watcher("boss")))

    def test_child_that_returns_late_after_a_restart_is_not_dead(self):
        self.family()
        self.die("boss")
        self.die("kid")
        self.begin("boss", source="resume")
        watcher = self.watcher("boss", HERDR_SESSIONS_RETURN_SECONDS="6")
        time.sleep(4)
        self.assertIsNone(watcher.poll())
        self.assertIn("died", self.heard(watcher))

    # --- a chain that gets deep ---

    def deep(self, **env):
        """boss, a, b, c and then two sessions at level 4."""
        self.begin("boss")
        for owner, who in (("boss", "a"), ("a", "b"), ("b", "c"), ("c", "d"), ("c", "e")):
            self.begin(who, owner, **env)
            self.hook(who, "prompt", prompt="the brief")

    def investigations(self):
        file = self.home / "claude.log"
        return file.read_text().count("--strict-mcp-config") if file.exists() else 0

    def test_deep_chain_is_investigated_once_and_the_top_is_told(self):
        self.deep()
        watcher = self.watcher("boss")
        self.hook("c", "stop", last_assistant_message="Passed on.")  # must not make the report out of date
        text = self.heard(watcher)
        self.assertIn('reached level 4 when "c" started "d"', text)
        self.assertIn("Everyone passed it on.", text)
        self.assertEqual(len(list((self.home / "reports").iterdir())), 1)
        time.sleep(1)
        self.assertEqual(self.investigations(), 1)

    def test_investigation_gets_what_was_said_but_no_tool_results(self):
        lines = [{"type": "user", "message": {"content": "Fix the grinder, and " + "x" * 5000}},
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "herdr-sessions start b"}}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "content": "SECRET OUTPUT"}]}}]
        (self.home / "c.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines) + '{"half')
        self.begin("boss")
        self.live("c")
        self.hook("c", "start", {"HERDR_SESSIONS_OWNER": "boss"}, source="startup", session_title="c", transcript_path=str(self.home / "c.jsonl"))
        self.assertIn("passed it on", self.run_as("boss", "investigate", "c").stdout)
        prompt = (self.home / "prompt.txt").read_text()
        self.assertIn("Fix the grinder", prompt)
        self.assertIn("herdr-sessions start b", prompt)
        self.assertNotIn("SECRET OUTPUT", prompt)
        self.assertLess(len(prompt), 5000)

    def test_report_that_comes_after_all_sessions_ended_is_told(self):
        self.begin("boss")
        self.begin("kid", "boss", HERDR_SESSIONS_INVESTIGATE_LEVEL="1", SLOW="6")
        self.hook("kid", "prompt", prompt="the brief")
        self.hook("kid", "stop", last_assistant_message="Done.")
        self.die("kid")
        self.assertIn("Done.", self.heard(self.watcher("boss")))
        self.assertIn("passed it on", self.heard(self.watcher("boss")))

    def test_failed_investigation_is_told(self):
        self.deep(FAIL="1")
        self.assertIn("no credit", self.heard(self.watcher("boss")))

    def test_investigation_level_is_a_setting(self):
        self.deep(HERDR_SESSIONS_INVESTIGATE_LEVEL="0")
        time.sleep(1)
        self.assertEqual(self.investigations(), 0)

    def test_start_at_the_level_investigates(self):
        self.family()
        self.start_kid("kid", "fix", env={"HERDR_SESSIONS_INVESTIGATE_LEVEL": "2"})
        self.assertIn('when "kid" started "fix"', self.heard(self.watcher("boss")))

    def test_child_gets_the_account_of_its_owner(self):
        self.begin("boss")
        self.assertIn('Started "fix"', self.start_kid(env={"CLAUDE_CONFIG_DIR": "/home/barista/.claude-work"})[1])
        self.assertIn("pane run w9:p1 export CLAUDE_CONFIG_DIR=/home/barista/.claude-work", (self.home / "herdr.log").read_text())

    def test_tree(self):
        self.family()
        out = self.run_as("boss", "tree").stdout
        self.assertRegex(out, r"boss: .*you.*\n  kid: working")

    def test_forbidden_ps_is_one_clear_line(self):
        self.family()
        before = self.state()
        (self.home / "ps").write_text("#!/bin/bash\n")
        (self.home / "ps").chmod(0o644)  # Python then gets the PermissionError that the Bash sandbox gives
        tools = self.home / "tools"
        tools.mkdir()
        for name in ("env", "python3", "git"):
            (tools / name).symlink_to(shutil.which(name))
        for command in (["tree"], ["resume", "kid"]):
            run = self.run_as("boss", *command, PATH=f"{self.home}:{tools}")
            self.assertEqual((run.returncode, run.stdout), (1, ""))
            self.assertRegex(run.stderr, r"^[^\n]*\bps\b[^\n]*sandbox[^\n]*doctor[^\n]*\n$")
        self.assertEqual(self.state(), before)


if __name__ == "__main__":
    unittest.main()

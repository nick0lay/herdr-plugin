"""Tests with real processes. Run: python3 -m unittest discover plugins/resource-queue/test"""
import json
import os
import pathlib
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

QUEUE = pathlib.Path(__file__).parents[1] / "scripts/resource-queue"


class QueueTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = pathlib.Path(temp.name) / "state"
        self.project = pathlib.Path(temp.name) / "project"
        (self.project / ".claude").mkdir(parents=True)
        self.sessions = {}

    def session(self, name):
        """A stand-in for a Claude session: a process that lives until killed."""
        if name not in self.sessions:
            p = subprocess.Popen(["sleep", "60"])
            self.addCleanup(lambda: (p.kill(), p.wait()))
            self.sessions[name] = p
        return self.sessions[name]

    def start(self, session, *args, **more):
        env = {**os.environ, "RESOURCE_QUEUE_HOME": str(self.home),
               "CLAUDE_CODE_SESSION_ID": session, "CLAUDE_PID": str(self.session(session).pid), **more}
        p = subprocess.Popen([QUEUE, *args], env=env, cwd=self.project, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait(), p.stdout.close()))
        return p

    def remind(self, session, entrypoint="cli"):
        env = {**os.environ, "RESOURCE_QUEUE_HOME": str(self.home), "RESOURCE_QUEUE_REMIND_SECONDS": "1",
               "CLAUDE_CODE_ENTRYPOINT": entrypoint}
        p = subprocess.Popen([QUEUE, "remind"], env=env, cwd=self.project, text=True, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait(), p.stdout.close()))
        p.stdin.write(json.dumps({"session_id": session}))
        p.stdin.close()
        return p

    def run_queue(self, session, *args, **more):
        p = self.start(session, *args, **more)
        out, _ = p.communicate(timeout=10)
        return p.returncode, out

    def wait_in_line(self, session):
        p = self.start(session, "take", "shop")
        deadline = time.time() + 5
        while session not in self.run_queue("viewer", "list")[1]:
            self.assertLess(time.time(), deadline, "never joined the queue")
            time.sleep(0.05)
        return p

    def assert_still_waiting(self, p, seconds=1.5):
        time.sleep(seconds)
        self.assertIsNone(p.poll(), "got the resource too early")

    def crash(self, session):
        self.sessions[session].send_signal(signal.SIGKILL)

    def test_waits_until_released(self):
        self.assertIn("Your turn", self.run_queue("a", "take", "shop")[1])
        b = self.wait_in_line("b")
        self.assert_still_waiting(b)
        self.run_queue("a", "release", "shop")
        self.assertIn("Your turn", b.communicate(timeout=5)[0])

    def test_served_in_order(self):
        self.run_queue("a", "take", "shop")
        waiting = [(s, self.wait_in_line(s)) for s in "bcdef"]
        holder = "a"
        for i, (session, p) in enumerate(waiting):
            self.run_queue(holder, "release", "shop")
            self.assertIn("Your turn", p.communicate(timeout=5)[0])
            for _, later in waiting[i + 1:]:
                self.assertIsNone(later.poll())
            holder = session

    def test_only_one_wins_when_all_ask_at_once(self):
        running = [self.start(f"s{i}", "take", "shop") for i in range(8)]
        for _ in range(300):  # a busy computer needs longer
            if any(p.poll() is not None for p in running):
                break
            time.sleep(0.1)
        time.sleep(3)
        done = [(p.returncode, p.stdout.read()) for p in running if p.poll() is not None]
        self.assertEqual(len(done), 1, done)

    def test_crashed_holder_is_replaced(self):
        self.run_queue("a", "take", "shop")
        b = self.wait_in_line("b")
        self.crash("a")
        self.assertIn("without releasing", b.communicate(timeout=5)[0])

    def test_crashed_holder_keeps_it_while_its_job_still_runs(self):
        busy = self.project / "busy"
        busy.touch()
        (self.project / ".claude/resources.json").write_text(json.dumps({"shop": {"free_check": "test ! -e busy"}}))
        self.run_queue("a", "take", "shop")
        b = self.wait_in_line("b")
        self.crash("a")
        self.assert_still_waiting(b)
        busy.unlink()
        self.assertIn("Your turn", b.communicate(timeout=5)[0])

    def test_waiter_that_gave_up_is_skipped(self):
        self.run_queue("a", "take", "shop")
        b, c = self.wait_in_line("b"), self.wait_in_line("c")
        b.kill()
        b.wait()
        self.run_queue("a", "release", "shop")
        self.assertIn("Your turn", c.communicate(timeout=5)[0])

    def test_waiting_stops_when_its_session_ends(self):
        self.run_queue("a", "take", "shop")
        b = self.wait_in_line("b")
        self.crash("b")
        self.assertNotIn("Your turn", b.communicate(timeout=5)[0])

    def test_restarted_session_keeps_its_turn(self):
        self.run_queue("a", "take", "shop")
        self.crash("a")
        self.sessions.pop("a").wait()
        self.assertIn("already hold", self.run_queue("a", "take", "shop")[1])
        self.assert_still_waiting(self.wait_in_line("b"))

    def test_only_the_holder_can_release(self):
        self.run_queue("a", "take", "shop")
        code, out = self.run_queue("b", "release", "shop")
        self.assertEqual((code, out), (1, "You don't hold shop.\n"))

    def test_resources_are_independent(self):
        self.run_queue("a", "take", "shop")
        self.assertIn("Your turn", self.run_queue("b", "take", "oven")[1])

    def test_hint_names_the_resources_of_this_project_only(self):
        self.assertEqual(self.run_queue("a", "hint"), (0, ""))
        (self.project / ".claude/resources.json").write_text(json.dumps({"shop": {"what": "One test at a time."}}))
        self.assertIn("- shop: One test at a time.", self.run_queue("a", "hint")[1])

    def test_idle_holder_is_reminded_once_somebody_waits(self):
        self.run_queue("a", "take", "shop")
        p = self.remind("a")
        self.assert_still_waiting(p, 2)
        self.wait_in_line("b")
        self.assertEqual(p.wait(timeout=5), 2)
        self.assertIn("You still hold shop", p.stdout.read())

    def test_no_reminder_after_release_or_without_a_resource(self):
        self.assertEqual(self.remind("a").wait(timeout=5), 0)
        self.run_queue("a", "take", "shop")
        p = self.remind("a")
        time.sleep(0.5)
        self.run_queue("a", "release", "shop")
        self.assertEqual(p.wait(timeout=5), 0)

    def test_only_the_newest_reminder_stays(self):
        self.run_queue("a", "take", "shop")
        old = self.remind("a")
        time.sleep(0.5)
        new = self.remind("a")
        self.assertEqual(old.wait(timeout=5), 0)
        self.wait_in_line("b")
        self.assertEqual(new.wait(timeout=5), 2)

    def test_no_reminder_in_a_headless_session(self):
        self.run_queue("a", "take", "shop")
        self.wait_in_line("b")
        p = self.remind("a", "sdk-cli")
        self.assertEqual((p.wait(timeout=5), p.stdout.read()), (0, ""))

    def test_child_uses_the_turn_of_the_session_that_started_it(self):
        self.run_queue("parent", "take", "shop", CLAUDE_PID=str(os.getpid()))  # every command here runs below us
        code, out = self.run_queue("child", "take", "shop")
        self.assertEqual(code, 0)
        self.assertIn("started you holds shop", out)
        self.assertEqual(self.run_queue("child", "release", "shop"), (1, "You don't hold shop.\n"))
        self.assertIn("by parent", self.run_queue("viewer", "list")[1])

    def test_child_that_waits_already_goes_when_its_parent_gets_the_turn(self):
        self.run_queue("a", "take", "shop")
        parent = self.start("parent", "take", "shop", CLAUDE_PID=str(os.getpid()))
        while "1. parent" not in self.run_queue("viewer", "list")[1]:
            time.sleep(0.05)
        child = self.wait_in_line("child")
        self.run_queue("a", "release", "shop")
        self.assertIn("Your turn", parent.communicate(timeout=5)[0])
        self.assertIn("started you holds shop", child.communicate(timeout=5)[0])
        self.assertNotIn("1.", self.run_queue("viewer", "list")[1])

    def test_session_that_asks_twice_gets_one_turn(self):
        self.run_queue("a", "take", "shop")
        first, second = self.wait_in_line("b"), self.wait_in_line("b")
        self.run_queue("a", "release", "shop")
        said = sorted(p.communicate(timeout=5)[0].split(":")[0].strip() for p in (first, second))
        self.assertEqual(said, ["You already hold shop.", "Your turn"])

    def test_same_session_under_a_new_id_keeps_its_turn(self):
        self.run_queue("a", "take", "shop")  # /clear gives a session a new id
        pid = str(self.session("a").pid)
        self.assertIn("already hold", self.run_queue("after-clear", "take", "shop", CLAUDE_PID=pid)[1])
        self.assertEqual(self.run_queue("after-clear", "release", "shop", CLAUDE_PID=pid), (0, "Released shop.\n"))

    def assert_one_clear_line(self, result):
        code, out = result
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"^Nothing changed and you got no turn[^\n]*sandbox[^\n]*\n$")

    def test_forbidden_ps_is_one_clear_line(self):
        self.run_queue("a", "take", "shop")
        before = (self.home / "shop.json").read_text()
        tools = self.project / "tools"
        tools.mkdir()
        (tools / "ps").write_text("#!/bin/bash\n")
        (tools / "ps").chmod(0o644)  # Python then gets the PermissionError that the Bash sandbox gives
        for name in ("env", "python3"):
            (tools / name).symlink_to(shutil.which(name))
        for command in (["take", "shop"], ["release", "shop"], ["list"]):
            self.assert_one_clear_line(self.run_queue("b", *command, PATH=str(tools)))
        self.assertEqual((self.home / "shop.json").read_text(), before)

    def test_forbidden_queue_files_are_one_clear_line(self):
        self.run_queue("a", "take", "shop")
        (self.home / "shop.lock").chmod(0o400)
        for command in (["take", "shop"], ["release", "shop"], ["list"]):
            self.assert_one_clear_line(self.run_queue("b", *command))

    def test_bad_name_shows_help(self):
        code, out = self.run_queue("a", "take", "../evil")
        self.assertEqual(code, 1)
        self.assertIn("resource-queue take NAME", out)


if __name__ == "__main__":
    unittest.main()

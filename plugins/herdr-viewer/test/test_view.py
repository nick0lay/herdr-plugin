"""The choice of tool, panes and rules, with stand-ins for herdr, fresh, terminal-browser and open."""
import json
import os
import pathlib
import signal
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = pathlib.Path(__file__).parent.parent / "scripts/view"
# Panes live in panes.json. "pane run" starts at once what was typed into the pane.
HERDR = r'''#!PYTHON
import json, os, pathlib, shlex, sys
home = pathlib.Path(os.environ["FAKE"]); file = home / "panes.json"
panes = json.loads(file.read_text()); args = sys.argv[1:]
open(home / "log", "a").write("herdr " + " ".join(args) + "\n")
out = {}
if args[:2] == ["pane", "get"]:
    out = {"pane": {"pane_id": args[2], "tab_id": "w1:t1"}}
elif args[:2] == ["pane", "list"]:
    out = {"panes": [{"pane_id": p, "tab_id": "w1:t1", "focused": False} for p in panes]}
elif args[:2] == ["pane", "process-info"]:
    argv = panes[args[3]]  # herdr leaves the list out while a shell starts
    out = {"process_info": {"foreground_processes": [{"argv": argv}]} if argv[0] == "fresh" else {}}
elif args[:2] == ["pane", "split"]:
    new = f"w1:p{len(panes) + 1}"; panes[new] = ["-zsh"]; out = {"pane": {"pane_id": new}}
elif args[:2] == ["pane", "run"]:
    if "REFUSE" in os.environ or len(args[3]) > 1024:
        sys.exit("pane_send_failed")
    start = pathlib.Path(shlex.split(args[3])[2]).read_text()
    (home / "start").write_text(start)
    if "STUCK" not in os.environ:
        panes[args[2]] = [word for word in shlex.split(start.splitlines()[-1]) if word != "exec"]
elif args[:2] == ["pane", "close"]:
    del panes[args[2]]
elif args[:2] == ["pane", "read"]:
    print("File  Edit  View " + os.environ.get("SCREEN", "")); sys.exit()
file.write_text(json.dumps(panes))
print(json.dumps({"result": out}))
'''
BROWSER = r'''#!PYTHON
import json, os, pathlib, sys
home = pathlib.Path(os.environ["FAKE"]); args = sys.argv[1:]
open(home / "log", "a").write("browser " + " ".join(args) + "\n")
if args[0] == "ls":
    panes = json.loads((home / "panes.json").read_text())
    print(json.dumps({"browsers": [{"key": "k1", "inCurrentTab": True, "pane": {"pane": p},
        "tabs": [{"id": 1, "url": argv[2]}]} for p, argv in panes.items() if argv[0] == "terminal-browser"]}))
'''
LOG = '#!/bin/bash\necho "$(basename "$0") $*" >> "$FAKE/log"\n'


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Written once: macOS checks every new program at its first start, which is slow."""
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.tools = pathlib.Path(folder.name)
        for name, text in {"herdr": HERDR, "terminal-browser": BROWSER, "fresh": LOG, "open": LOG}.items():
            (cls.tools / name).write_text(text.replace("PYTHON", sys.executable))
            (cls.tools / name).chmod(0o755)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = pathlib.Path(folder.name).resolve()
        self.bin = self.home / "bin"
        self.bin.mkdir()
        for tool in self.tools.iterdir():
            (self.bin / tool.name).symlink_to(tool)
        (self.home / "panes.json").write_text('{"w1:p1": ["claude"]}')
        for name in ("app.py", "Dockerfile", "page.html", "my notes.md"):
            (self.home / name).write_text("Flat white\n")
        (self.home / "menu.docx").write_bytes(b"PK\0\1")
        (self.home / "menu.pdf").write_bytes(b"%PDF\0")

    def view(self, *args, session="s1", **more):
        env = {"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": str(self.home), "FAKE": str(self.home), "HERDR_PANE_ID": "w1:p1",
               "HERDR_VIEWER_HOME": str(self.home / "viewer"), "CLAUDE_CODE_SESSION_ID": session, **more}
        (self.home / "log").write_text("")
        done = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, env=env, cwd=self.home, timeout=20)
        self.log = (self.home / "log").read_text()
        return done

    def panes(self):
        return json.loads((self.home / "panes.json").read_text())

    def test_text_opens_in_fresh_at_the_line(self):
        for name in ("app.py", "Dockerfile"):
            with self.subTest(name):
                (self.home / "panes.json").write_text('{"w1:p1": ["claude"]}')
                self.assertEqual(self.view(f"{name}:1", "--in", "inline").returncode, 0)
                self.assertIn("pane split w1:p1 --direction right --no-focus", self.log)
                self.assertEqual(self.panes()["w1:p2"][0], "fresh")
                self.assertEqual(self.panes()["w1:p2"][-1], f"{self.home}/{name}:1")

    def test_second_file_reuses_the_editor(self):
        self.view("app.py", "--in", "inline")
        self.view("my notes.md", "--in", "inline")
        self.assertEqual(len(self.panes()), 2)
        self.assertIn("daemon open-file", self.log)
        self.assertIn(f"{self.home}/my notes.md", self.log)

    def test_new_pane_skips_the_slow_shell_setup_but_passes_it_on(self):
        self.view("app.py", "--in", "inline")
        self.assertIn(f"--env ZDOTDIR={SCRIPT.resolve().parent}/empty-zsh", self.log)
        start = (self.home / "start").read_text()
        self.assertIn("unset ZDOTDIR", start)
        self.assertIn(f"export PATH={self.bin}:/usr/bin:/bin", start)

    def test_refused_start_leaves_no_empty_pane(self):
        self.assertEqual(self.view("app.py", "--in", "inline", REFUSE="1").returncode, 1)
        self.assertEqual(list(self.panes()), ["w1:p1"])

    def test_name_with_spaces_in_a_new_pane(self):
        self.view("my notes.md", "--in", "inline")
        self.assertEqual(self.panes()["w1:p2"][-1], f"{self.home}/my notes.md")

    def test_pages_images_and_addresses_open_in_the_browser_below_the_editor(self):
        self.view("app.py", "--in", "inline")
        self.view("page.html", "--in", "inline")
        self.assertIn("pane split w1:p2 --direction down", self.log)
        self.assertEqual(self.panes()["w1:p3"], ["terminal-browser", "open", f"file://{self.home}/page.html"])
        self.view("localhost:8642", "--in", "inline")
        self.assertIn("browser new-tab --browser k1 http://localhost:8642", self.log)
        self.assertEqual(len(self.panes()), 3)

    def test_editor_opens_beside_claude_and_above_the_browser(self):
        self.view("menu.pdf", "--in", "inline")
        self.view("app.py", "--in", "inline")
        self.assertIn("pane split w1:p2 --direction down", self.log)

    def test_open_page_is_reloaded_not_opened_twice(self):
        self.view("page.html", "--in", "inline")
        self.view("page.html", "--in", "inline")
        self.assertIn("action --browser k1 --tab 1 --follow -- reload", self.log)
        self.assertNotIn("new-tab", self.log)

    def test_source_of_a_page_in_the_editor(self):
        self.view("page.html", "--in", "editor")
        self.assertEqual(self.panes()["w1:p2"][0], "fresh")

    def test_folder_shows_its_tree(self):
        (self.home / "shop").mkdir()
        self.view("shop", "--in", "inline")
        self.assertIn(f"--cwd {self.home}/shop", self.log)
        self.assertIn("send-keys w1:p2 ctrl+b", self.log)
        self.view("shop", "--in", "inline", SCREEN="File Exp...")
        self.assertNotIn("send-keys", self.log)
        self.assertEqual(len(self.panes()), 2)

    def test_pane_that_does_not_start_is_not_called_open(self):
        done = self.view("app.py", "--in", "inline", STUCK="1", HERDR_VIEWER_START_SECONDS="0.5")
        self.assertEqual(done.returncode, 1)
        self.assertNotIn("Opened", done.stdout)

    def test_unclear_place_asks_and_opens_nothing(self):
        done = self.view("app.py")
        self.assertEqual(done.returncode, 3)
        self.assertIn("inline or external", done.stdout)
        self.assertEqual(self.log, "")

    def test_unsupported_type_is_external_without_asking(self):
        self.assertEqual(self.view("menu.docx").returncode, 0)
        self.assertEqual(self.log, f"open {self.home}/menu.docx\n")
        self.view("menu.docx", "--in", "inline")
        self.assertEqual(self.log, f"open {self.home}/menu.docx\n")

    def test_external_app(self):
        self.view("app.py:7", "--in", "external:Visual Studio Code")
        self.assertEqual(self.log, f"open -a Visual Studio Code {self.home}/app.py\n")

    def test_external_never_runs_a_program(self):
        (self.home / "clean.command").write_text("rm x")
        (self.home / "tool").write_bytes(b"\0")
        (self.home / "tool").chmod(0o755)
        for name in ("clean.command", "tool"):
            self.view(name, "--in", "external")
            self.assertEqual(self.log, f"open -R {self.home}/{name}\n")

    def test_rule_decides_and_the_newest_wins(self):
        self.view("rule", "*.md", "external")
        self.view("my notes.md")
        self.assertEqual(self.log, f"open {self.home}/my notes.md\n")
        self.view("rule", "my*.md", "inline")
        self.view("my notes.md")
        self.assertEqual(len(self.panes()), 2)
        self.view("forget", "my*.md")
        self.view("my notes.md")
        self.assertIn("open ", self.log)
        self.assertIn("*.md: external", self.view("rules").stdout)

    def test_rules_for_the_web_and_folders(self):
        self.view("rule", "web", "external")
        self.view("https://example.com/menu.html")
        self.assertEqual(self.log, "open https://example.com/menu.html\n")
        self.assertEqual(self.view("page.html").returncode, 3)
        self.view("rule", f"{self.home}/*", "external")
        self.assertEqual(self.view("page.html").returncode, 0)

    def test_the_word_of_the_operator_beats_a_rule(self):
        self.view("rule", "*.py", "external")
        self.view("app.py", "--in", "inline")
        self.assertEqual(len(self.panes()), 2)

    def test_same_choice_in_two_sessions_suggests_a_rule_once(self):
        self.assertNotIn("Offer", self.view("app.py", "--in", "external").stdout)
        self.assertNotIn("Offer", self.view("app.py", "--in", "external").stdout)
        self.assertIn('rule "*.py" "external"', self.view("app.py", "--in", "external", session="s2").stdout)
        self.assertNotIn("Offer", self.view("app.py", "--in", "external", session="s3").stdout)

    def test_bad_input(self):
        for args in (["nothing.py"], ["app.py", "--in", "moon"], ["rule", "*.py", "moon"], ["file.py", "--in"], []):
            with self.subTest(args):
                self.assertNotIn(self.view(*args).returncode, (0, 3))
                self.assertEqual(self.log, "")

    def test_missing_tool_and_outside_herdr_open_external(self):
        (self.bin / "fresh").unlink()
        self.assertIn("fresh-editor", self.view("app.py", "--in", "inline").stdout)
        self.assertIn("open ", self.log)
        self.view("page.html", "--in", "inline", HERDR_PANE_ID="")
        self.assertEqual(self.log, f"open {self.home}/page.html\n")

    def test_broken_rules_file_is_named(self):
        (self.home / "viewer").mkdir()
        (self.home / "viewer/rules.json").write_text("{oops")
        done = self.view("app.py")
        self.assertIn("rules.json", done.stderr)
        self.assertEqual(done.returncode, 1)

    def test_editor_ends_with_its_pane(self):
        """herdr kills everything in a pane that closes, so nothing in it can clean up."""
        daemon, pane = self.start_editor()
        daemon.write_text("view-default-w1-t1")
        self.wait_for(lambda: "saw the daemon" in self.logged())
        self.assertNotIn("daemon kill", self.logged())
        os.killpg(pane.pid, signal.SIGKILL)
        pane.wait()
        self.wait_for(lambda: not daemon.exists())
        daemon.write_text("view-default-w1-t1")  # the next editor of this tab
        time.sleep(2)
        self.assertTrue(daemon.exists())

    def test_editor_ends_when_its_pane_closes_during_the_start(self):
        daemon, pane = self.start_editor()
        os.killpg(pane.pid, signal.SIGKILL)
        pane.wait()
        self.wait_for(lambda: "No daemon found" in self.logged())
        daemon.write_text("view-default-w1-t1")
        self.wait_for(lambda: not daemon.exists())

    def start_editor(self):
        """Runs what was typed into the pane. The file "daemon" stands for the part of Fresh that outlives the pane."""
        self.view("app.py", "--in", "inline")
        (self.bin / "fresh").unlink()
        (self.bin / "fresh").write_text("""#!/bin/bash
echo "fresh $*" >> "$FAKE/log"
case "$*" in
  "--cmd daemon list") [ ! -e "$FAKE/daemon" ] || { cat "$FAKE/daemon"; echo "saw the daemon" >> "$FAKE/log"; } ;;
  "--cmd daemon kill"*) rm "$FAKE/daemon" 2>/dev/null || echo "No daemon found to kill." | tee -a "$FAKE/log" ;;
  *) exec sleep 60 ;;
esac
""")
        (self.bin / "fresh").chmod(0o755)
        path = f"{self.bin}:/usr/bin:/bin"  # never the real Fresh
        script = (self.home / "start").read_text().splitlines()
        script = "\n".join(f"export PATH={path}" if line.startswith("export PATH=") else line for line in script)
        self.assertIn("os.setsid()", script)
        script = script.replace("os.setsid()", "time.sleep(1); os.setsid()")  # a busy computer
        pane = subprocess.Popen(["sh", "-c", script], env={**os.environ, "FAKE": str(self.home)}, start_new_session=True)
        self.addCleanup(lambda: pane.poll() is None and os.killpg(pane.pid, signal.SIGKILL))
        self.wait_for(lambda: "-a view-" in self.logged())
        return self.home / "daemon", pane

    def logged(self):
        return (self.home / "log").read_text()

    def wait_for(self, check):
        until = time.time() + 20
        while not check():
            self.assertLess(time.time(), until, "never happened")
            time.sleep(0.1)


if __name__ == "__main__":
    unittest.main()

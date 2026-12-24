"""Plays herdr and the child session, so that a case needs neither. Usage: stand-in.py SCENARIO, run by a case's scaffold.sh.

It puts a `herdr` in ./bin that accepts everything. When the owner has started a session with it, this
script goes through the hooks of that session: it dies, asks a question, or finishes after a background job.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts/herdr-sessions"
HERDR = """#!/bin/bash
case "$1 $2" in
  "worktree list") echo '{"result":{"worktrees":[]}}';;
  "agent start") echo '{"result":{}}'; echo "$@" > "$(dirname "$0")/started";;
  *) echo '{"result":{"root_pane":{"pane_id":"w9:p1","tab_id":"w9:t1","workspace_id":"w9"},"workspace":{"workspace_id":"w9"}}}';;
esac
"""


def play(scenario):
    started = pathlib.Path("bin/started")
    for _ in range(240):
        if started.exists() and started.stat().st_size:
            break
        time.sleep(0.5)
    else:
        return
    words = started.read_text().split()
    me = words[words.index("--session-id") + 1]
    child = subprocess.Popen(["sleep", "240"])
    env = {**os.environ, "CLAUDE_PID": str(child.pid)}

    def hook(name, **given):
        given = {"session_id": me, "hook_event_name": name, "cwd": os.getcwd(), **given}
        subprocess.run([SCRIPT, "hook", name], input=json.dumps(given), text=True, env=env, stdout=subprocess.DEVNULL)

    hook("start", source="startup")
    hook("prompt", prompt="Do the work described in your brief.")
    time.sleep(5)
    if scenario == "dies":
        child.kill()
        child.wait()
        return
    if scenario == "asks":
        hook("asks", tool_name="AskUserQuestion", tool_input={"questions": [{"question": "Oat milk or soy milk?"}]})
        hook("human", message="Claude needs your permission")
        time.sleep(40)  # then the operator answers in the tab of the child
    if scenario == "job":
        hook("stop", last_assistant_message="The count runs in the background.", background_tasks=[{"type": "shell", "description": "count"}])
        time.sleep(20)
        hook("prompt", prompt="<task-notification>")
    hook("stop", last_assistant_message="There are 47 beans.")
    child.wait()


if __name__ == "__main__":
    if sys.argv[1] == "--play":
        play(sys.argv[2])
    else:
        pathlib.Path("bin").mkdir()
        pathlib.Path("bin/herdr").write_text(HERDR)
        pathlib.Path("bin/herdr").chmod(0o755)
        subprocess.Popen([sys.executable, __file__, "--play", sys.argv[1]], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

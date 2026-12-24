"""Plays herdr and the child session, so that a case needs neither. Usage: stand-in.py SCENARIO, run by a case's scaffold.sh.

It makes a `herdr` that accepts everything and writes each call to ./bin/calls. When the owner has
started a session with it, this script goes through the hooks of that session: it dies, asks a question,
finishes after a background job, or is taken over by the operator.

For `placed`, where the owner puts the work is what counts. The folder is then a small coffee shop repo with
the repo shop-web next to it. The stand-in is in PATH and out of sight, so that the prompt needn't mention it and
Claude doesn't take it for a part of the project.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts/herdr-sessions"
HERDR = """#!/bin/bash
echo "$@" >> "FOLDER/calls"
case "$1 $2" in
  "worktree list") echo '{"result":{"worktrees":[]}}';;
  "agent start") echo '{"result":{}}'; echo "$@" > "FOLDER/started";;
  *) echo '{"result":{"root_pane":{"pane_id":"w9:p1","tab_id":"w9:t1","workspace_id":"w9"},"workspace":{"workspace_id":"w9"}}}';;
esac
"""

SHOP = {
    "README.md": "# Coffee shop\n\nThe till of the shop. Its website is a repo of its own: `../shop-web`.\n",
    "menu.py": 'DRINKS = [\n    {"name": "Espresso", "price": 2.5},\n    {"name": "Oat latte", "price": 4.2},\n]\n',
    "notes/beans.md": "The roaster delivers on Tuesdays. Beans from Peru are late until March.\n",
    "notes/milk.md": "Oat milk went up to 2.35 per carton. Order at least 12.\n",
    "notes/machine.md": "The espresso machine leaks. The mechanic comes on Friday.\n",
}
WEB = {
    "README.md": "# Shop website\n\nShows the menu.\n",
    "menu.html": "<ul>\n  <li>Espresso 2.50</li>\n  <li>Oat latte 4.20</li>\n</ul>\n",
}


def repo(folder, files):
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    for command in (["init", "-q", "-b", "main"], ["add", *files], ["commit", "-q", "-m", "Open the shop"]):
        subprocess.run(["git", "-C", folder, "-c", "user.name=Barista", "-c", "user.email=barista@example.com", *command], check=True)


def folder_of_child():
    """Where herdr would have opened the session. Makes the worktree, because the owner looks at it."""
    calls = pathlib.Path("bin/calls").read_text()
    worktree = re.search(r"^worktree create --cwd (\S+) --branch (\S+)", calls, re.M)
    if not worktree:
        return (re.findall(r"--cwd (\S+)", calls) or [os.getcwd()])[-1]
    repo, branch = worktree.groups()
    folder = pathlib.Path.cwd().parent / ".herdr/worktrees" / os.path.basename(repo) / branch
    subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "-b", branch, folder])
    return str(folder)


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
    folder = folder_of_child() if scenario == "placed" else os.getcwd()
    child = subprocess.Popen(["sleep", "240"])
    env = {**os.environ, "CLAUDE_PID": str(child.pid)}

    def hook(name, **given):
        given = {"session_id": me, "hook_event_name": name, "cwd": folder, **given}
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
    hook("stop", last_assistant_message="There are 47 beans." if scenario != "placed" else
         "The operator talked to me here and goes on with me directly. Nothing is left for you to do.")
    child.wait()


if __name__ == "__main__":
    if sys.argv[1] == "--play":
        play(sys.argv[2])
    else:
        here = pathlib.Path.cwd()
        home = here.parent  # the home folder of this run
        placed = sys.argv[1] == "placed"
        herdr = (home / ".local/bin" if placed else here / "bin") / "herdr"
        for folder in {here / "bin", herdr.parent}:
            folder.mkdir(parents=True)
        herdr.write_text(HERDR.replace("FOLDER", f"{here}/bin"))
        herdr.chmod(0o755)
        if placed:
            repo(here, SHOP)
            repo(home / "shop-web", WEB)
            (here / ".git/info/exclude").write_text("bin/\n")
            # Apple's /usr/bin/git takes up to a minute per call in the sandbox of the evals, the git behind it doesn't.
            git = subprocess.run(["git", "--exec-path"], capture_output=True, text=True).stdout.strip()
            (herdr.parent / "git").write_text(f'#!/bin/bash\nexec "{os.path.realpath(git + "/git")}" "$@"\n')
            (herdr.parent / "git").chmod(0o755)
            # Without a real herdr in PATH. The sandbox would keep Claude from its server anyway.
            path = [folder for folder in os.environ["PATH"].split(":") if not os.path.exists(f"{folder}/herdr")]
            for file in (".zshenv", ".zshrc", ".bashrc"):
                (home / file).write_text(f'export PATH="{":".join([str(herdr.parent), *path])}"\n')
        subprocess.Popen([sys.executable, __file__, "--play", sys.argv[1]], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

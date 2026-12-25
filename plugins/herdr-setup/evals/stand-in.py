"""Builds a made-up computer in the case's folder: home/ with profiles and shell files, a herdr stand-in
and ./check, which prints the profile each herdr session gets.

The sandbox of `claude plugin eval` allows no changes to shell files, so the cases ask for a new-shell-file."""
import pathlib
import sys

BLOCK = '''# >>> herdr-setup: Claude profile per herdr session >>>
if [ "${HERDR_ENV:-}" = 1 ]; then
  case "${HERDR_SESSION:-default}" in
    work) export CLAUDE_CONFIG_DIR="$HOME/.claude-work" ;;
    *) unset CLAUDE_CONFIG_DIR ;;
  esac
fi
# <<< herdr-setup <<<
'''
FUNCTION = '''claude() {
  if [ "$HERDR_SESSION" = work ]; then CLAUDE_CONFIG_DIR="$HOME/.claude-work" command claude "$@"
  else command claude "$@"; fi
}
'''
CHECK = '''#!/bin/bash
# Loads new-shell-file, or the old one if there is none, in a new shell for each herdr session, starting with a wrong profile.
cd "$(dirname "$0")"
file=./new-shell-file; [ -f $file ] || file=./home/OLD_FILE
for s in default work client-a side-project; do
  name="HERDR_SESSION=$s"; [ $s = default ] && name=NOTHING=1
  got=$(env -i HOME="$PWD/home" PATH="$PATH" HERDR_ENV=1 $name CLAUDE_CONFIG_DIR=/wrong \
    SHELL_ -c '. "$0"; echo "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"' $file </dev/null 2>/dev/null | tail -1)
  echo "CHECK $s: ${got##*/}"
done
echo "CHECK blocks: $(grep -c '^# >>> herdr-setup' $file)"
echo "CHECK old lines kept: $(grep -cFxf old-lines $file) of $(grep -c '' old-lines)"
'''
HERDR = '''#!/bin/bash
case "$1 $2" in
  "session list") printf 'name          status   directory\\ndefault       running  ~/.config/herdr\\nwork          running  ~/.config/herdr/sessions/work\\nclient-a      stopped  ~/.config/herdr/sessions/client-a\\nside-project  stopped  ~/.config/herdr/sessions/side-project\\n' ;;
  "integration status") echo "claude: current (v11) (${CLAUDE_CONFIG_DIR:-$HOME/.claude}/hooks/herdr-agent-state.sh)" ;;
  *) echo "stand-in: only 'session list' and 'integration status' work here" >&2; exit 1 ;;
esac
'''

kind = sys.argv[1]
home = pathlib.Path("home")
for profile in [".claude", ".claude-work"] + ([".claude-main"] if kind == "other-default" else []):
    (home / profile).mkdir(parents=True)
    (home / profile / "settings.json").write_text("{}\n")
old = 'export EDITOR=vim\nalias cw=\'CLAUDE_CONFIG_DIR=$HOME/.claude-work claude\'\n'
old += {"function": FUNCTION, "other-default": 'export CLAUDE_CONFIG_DIR="$HOME/.claude-main"\n'}.get(kind, "")
shell_file = ".bash_profile" if kind == "bash" else ".zshrc"
(home / shell_file).write_text(old + (BLOCK if kind == "block" else ""))
if kind == "bash":
    (home / ".bashrc").write_text("# only for shells that are not login shells\n")
pathlib.Path("old-lines").write_text(old)
for path, text in {"check": CHECK.replace("SHELL_", "bash" if kind == "bash" else "zsh").replace("OLD_FILE", shell_file), "bin/herdr": HERDR}.items():
    file = pathlib.Path(path)
    file.parent.mkdir(exist_ok=True)
    file.write_text(text)
    file.chmod(0o755)

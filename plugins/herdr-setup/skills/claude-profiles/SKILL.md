---
name: claude-profiles
description: Claude profile or account (work, personal, CLAUDE_CONFIG_DIR) for each herdr session. Use to set up, change, show or check which one a herdr session uses, also when herdr restores conversations after a restart.
---

# Claude profile per herdr session

After a restart herdr types `claude --resume ID` into the shell of each pane. So the shell has to choose the profile, by the name of the herdr session. One block at the end of the user's shell file does that, and is the whole configuration:

```bash
# >>> herdr-setup: Claude profile per herdr session >>>
if [ "${HERDR_ENV:-}" = 1 ]; then
  case "${HERDR_SESSION:-default}" in
    NAME|OTHER-NAME) export CLAUDE_CONFIG_DIR="$HOME/.claude-PROFILE" ;;
    *) unset CLAUDE_CONFIG_DIR ;;
  esac
fi
# <<< herdr-setup <<<
```

Names and folders in capitals are placeholders. Add a line for each further profile. `default` is the session that plain `herdr` opens. `*` is every session not named: keep what these use today. That is `unset` for `~/.claude`, or an `export` if the shell file already sets another folder for everything.

1. **Look:** the profiles (`~/.claude*` folders with a `settings.json`, and what aliases and functions in the shell file use), the sessions (`herdr session list`), and the block if there is one. When asked only to show or check, stop here and do step 4 without changing anything.
2. **Show the change**, ask whether to write it, and end your turn. The request itself is not a yes yet: this file runs in every shell they open. Skip the question only if they said to write without asking. Ask too if it is unclear which profile they mean.
3. **Write** it to the file that the user's login shell reads in a new pane: `~/.zshrc`, or for bash the file that its login shell really loads. Change an existing block instead of adding a second one. Leave everything else alone. If a `claude` alias or function also chooses a profile, keep it and say how the two work together.
4. **Check** each named session and one that isn't named, in a new shell that starts with a wrong profile:
   `env -i HOME="$HOME" PATH="$PATH" HERDR_ENV=1 HERDR_SESSION=NAME CLAUDE_CONFIG_DIR=/wrong zsh -lic 'echo "profile: ${CLAUDE_CONFIG_DIR:-~/.claude}"'`
   For each profile also run `CLAUDE_CONFIG_DIR=FOLDER herdr integration status`. If Claude isn't current there, herdr can't restore its conversations: offer `CLAUDE_CONFIG_DIR=FOLDER herdr integration install claude`.

Tell the user that panes already open keep their profile, and that a conversation can only be resumed with the profile it was started with.

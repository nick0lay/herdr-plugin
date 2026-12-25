# herdr-setup

Set up [herdr](https://herdr.dev) for Claude Code by asking for it. For now it does one thing: choose which Claude
profile (account) each herdr session uses, also when herdr restores its conversations after a restart.

| You say | You get |
|---|---|
| "My herdr sessions `work` and `client-a` should use my work profile" | The change to your shell file, written after your yes |
| "Which Claude profile does each herdr session use?" | A list. Nothing is changed |
| "Check my Claude profiles in herdr" | Each session tried in a new shell, and whether herdr can restore conversations in each profile |

## Install

Once per computer, in one of your accounts:

```bash
claude plugin install herdr-setup --marketplace nick0lay/herdr-plugin
```

## How it works

After a restart, herdr types `claude --resume <id>` into the shell of each pane. So your shell has to choose the
profile, by the name of the herdr session. The skill keeps one block at the end of your shell file for that:

```bash
# >>> herdr-setup: Claude profile per herdr session >>>
if [ "${HERDR_ENV:-}" = 1 ]; then
  case "${HERDR_SESSION:-default}" in
    work|client-a) export CLAUDE_CONFIG_DIR="$HOME/.claude-work" ;;
    *) unset CLAUDE_CONFIG_DIR ;;
  esac
fi
# <<< herdr-setup <<<
```

The block is the whole configuration. You can edit it yourself, and it works without this plugin. `herdr` opens the
session `default`, `herdr session attach work` the session `work`. Outside herdr the block does nothing.

## Limits

- For zsh and bash.
- Panes that are already open keep their profile.
- One profile per herdr session. A conversation can only be resumed with the profile it was started with, so if you
  start one with another account by hand, herdr can't restore it by itself.
- herdr restores only the conversation. Options you started Claude with, such as `--permission-mode`, are not
  repeated. Set them in the profile's `settings.json`.

## Tests

Evals with a made-up home folder:

```bash
claude plugin eval plugins/herdr-setup --scaffold --allow-tools Bash Write Edit --ablation none --no-publish --model haiku -j 4
```

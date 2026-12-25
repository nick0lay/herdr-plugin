# herdr-plugin

Small, independent Claude Code plugins for running several sessions side by side.

| Plugin | What it does | Status |
|---|---|---|
| [resource-queue](plugins/resource-queue) | Sessions take turns on something that can't run twice, such as a heavy local service, a fixed port or a browser | First version |
| [herdr-sessions](plugins/herdr-sessions) | Claude starts sessions in the right place in [herdr](https://herdr.dev), and is woken when one finishes, needs a human or dies | First version, [design](docs/design-main-plugin.md) |
| [herdr-viewer](plugins/herdr-viewer) | Claude opens files and web pages beside itself in herdr, and remembers what you want opened where | First version, [design](docs/design-viewer.md) |
| [herdr-setup](plugins/herdr-setup) | Claude sets up which Claude profile (account) each herdr session uses, also after a restart | First version |

> [!WARNING]
> The plugins are made for and tested with Claude Code sessions that run inside herdr. They have no control over
> sessions started elsewhere, such as in VS Code, a desktop app or a plain terminal, so things may not work as
> expected there.

Tested on macOS with real herdr sessions. On Linux only the unit tests of `resource-queue` and `herdr-sessions` were
run, not real herdr sessions. `herdr-viewer` is for macOS only.

## Install

In the folder of the project that should use the plugin:

```bash
claude plugin install herdr-sessions --marketplace nick0lay/herdr-plugin --scope local
herdr integration install claude   # once, for herdr-sessions
```

The same works for `resource-queue` and `herdr-viewer`. `--scope local` enables a plugin only for you and only in this
project. Without it, the plugin is on in all your projects. Then start a new Claude session in herdr, or run
`/reload-plugins` in an open one.

### Several Claude accounts

If you use more than one account on a computer, such as a personal and a work one, each has its own config folder:
`~/.claude`, and for example `~/.claude-work`, chosen with `CLAUDE_CONFIG_DIR`. Plugins and herdr's integration are
installed per config folder, so repeat both commands for each account that should have them:

```bash
CLAUDE_CONFIG_DIR=~/.claude-work claude plugin install herdr-sessions --marketplace nick0lay/herdr-plugin --scope local
CLAUDE_CONFIG_DIR=~/.claude-work herdr integration install claude
```

If you start an account with an alias, check that it sets `CLAUDE_CONFIG_DIR`. To see what an account has, run
`CLAUDE_CONFIG_DIR=~/.claude-work claude plugin list` in the project.

To give each herdr session its account, for example `work` your work account, use [herdr-setup](plugins/herdr-setup).
It also makes herdr restore conversations with the right one after a restart.

- A session that `herdr-sessions` starts uses the same account as the session that started it.
- `resource-queue` has one queue for all accounts of the same computer user, so they wait for each other.
- Both accounts share the project's `.claude/settings.local.json`, which holds the on/off switch of `--scope local`.
  If you uninstall or disable a plugin there with one account, it is off for the other one too.

## Documentation

- [Principles](docs/principles.md): what the plugins are for, what you get and what you can change
- [herdr and Claude Code: which one does what](docs/herdr-and-claude-code.md)
- [Feature map](docs/feature-map.md): what both tools offer, with versions
- [Development](docs/development.md): how to try a change without touching your installed plugins
- [Coffee shop](examples/coffee-shop), the example project the plugins are tried on

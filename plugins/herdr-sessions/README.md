# herdr-sessions

Claude sessions that start other sessions in [herdr](https://herdr.dev). Whoever starts a
session owns it and is woken when it finishes, needs a human, dies or goes silent. Nobody has
to remember to report, and nobody has to check in a loop.

## Install

```
/plugin install herdr-sessions --marketplace nick0lay/herdr-plugin
```

Then update herdr's own Claude integration, which brings conversations back after a restart:
`herdr integration install claude`.

## Use it

Just ask: "Do task 1 in its own session, and when it's done, task 4 on top of it." Claude
starts the first session, ends its turn, is woken with the result, checks it and starts the
second one.

It also works across repos. From a home repo where you control other projects, ask: "Add a
sold-out flag in `../shop-api`." The session that does it gets a herdr worktree of `shop-api`,
shown under the `shop-api` space. herdr opens that space if it wasn't open. Your home repo and
the main checkout of `shop-api` are not touched, and the result comes back to you.

What Claude runs for that, and what you can run too:

| Command | |
|---|---|
| `start NAME --why TEXT --brief FILE` | New tab in the space of the repo that the calling session was started in, whatever the current folder is. `--repo PATH` uses the space of another repo, `--branch NAME` makes a herdr worktree there, `--base REF` builds on another branch, `-- OPTIONS` go to Claude |
| `tree` | Who started whom, why, and what each session does now |
| `close NAME` | Close a finished session. Refuses if its result wasn't read or changes aren't committed. Branches are kept. **Files that git ignores are deleted with the worktree**, without a warning |
| `resume NAME` | Open a session again after it died |
| `limit [N]` | Show or set how deep chains may get, 10 by default |
| `investigate NAME` | A separate headless Claude reads the chain and explains why it got this deep |
| `doctor` | Checks the setup and lists what else tells Claude how to work. Changes nothing |

The script is `scripts/herdr-sessions` in the plugin's folder.

## How it works

Hooks record what each session does. While an owner is idle, a small script waits beside it
and wakes it when there is news. The script uses no tokens; only a wake-up costs a turn.

| What happens to a session | Who is woken |
|---|---|
| It finishes, or stops with an error | Its owner, with the last message |
| Its turn ends but a background job or its own sessions still run | Nobody yet |
| It waits on a question or a permission | The session at the top, which tells you, and the owner. herdr shows a notification |
| It dies | Its owner, after 20 seconds; up to 10 minutes right after a restart |
| It is silent for 30 minutes | Its owner; again after 1 hour, 2 hours and so on |
| You talk to it yourself | Its owner, after a pause of 2 minutes |

`claude -p` runs started by a session appear in the tree too. Sub-agents don't.

**After a herdr restart**, unfinished sessions that were started with `start` go on by
themselves. Your own sessions stay quiet, but are still woken by their children.

**At the depth limit** a new session is parked, not lost. The top session asks you. Raise the
limit and it starts by itself; close it and its owner is told to do the work itself.
A `claude -p` that Claude runs directly can't be parked. It is marked in the tree.

**A chain that reaches level 4** is investigated in the background while work goes on. The
operator's session is level 0, a session it starts is level 1. You get a notification, and the
top session tells you why the chain got this deep and what would prevent it. That is one extra
`claude -p` run for each session that starts others at that level. `HERDR_SESSIONS_INVESTIGATE_LEVEL`
changes the level; 0 turns it off.

**Several Claude accounts:** a new session gets the `CLAUDE_CONFIG_DIR` of its owner. Install
the plugin in each account.

**If you close a session that started others,** they go on working. A closed session in the middle
of a chain is reported to its own owner, which can open it again. News for a closed session at the
top waits until you open that conversation again with `claude --resume`.

## Check your setup

Your own skills, another plugin or a rule in CLAUDE.md may also tell Claude how to start sessions,
use worktrees or split work. Claude then chooses between them, and may not call this skill reliably.
Ask Claude: "Check my herdr-sessions setup." You get something like this:

> Overlaps: bean-crew:opening-routine
>
> **Problem:** herdr's Claude integration is outdated (v9 < v11). Fix: `herdr integration install claude`
>
> **Overlap:** `bean-crew:opening-routine` also opens a git worktree for each part of larger work and hands each
> one to a new Claude.
>
> **What you can do:** keep only one of the two on in this project, or name in CLAUDE.md the one to use.

| Checked by the script | |
|---|---|
| herdr and Claude Code | Found in `PATH` and new enough |
| herdr's Claude integration | Installed and current, for the Claude account in use (`CLAUDE_CONFIG_DIR`) |
| `ps` | Works; Claude Code's Bash sandbox forbids it |
| This session | Recorded by the plugin's hooks |

Overlaps are judged by Claude. The script gives it the descriptions of all skills and commands of the plugins that
are on in this project, of your own and of the project, and the paths of the CLAUDE.md, AGENTS.md and rules files.
Many skills make a long list: 240 of them cost about 25,000 tokens, once. Not covered: agents of plugins, text that
the hooks of other plugins add, and Claude Code's built-in skills.

The doctor only looks. It changes, disables and installs nothing, and sends nothing anywhere itself. Run by hand,
`scripts/herdr-sessions doctor` checks the setup only; for the overlaps it names the command that asks Claude.

## Settings

Environment variables of the session: `HERDR_SESSIONS_SILENT_SECONDS` (1800),
`HERDR_SESSIONS_SETTLE_SECONDS` (120), `HERDR_SESSIONS_DEAD_SECONDS` (20),
`HERDR_SESSIONS_RETURN_SECONDS` (600, the wait after a restart),
`HERDR_SESSIONS_INVESTIGATE_LEVEL` (4; 0 turns the automatic investigation off),
`HERDR_SESSIONS_CLAUDE_OPTIONS` (options for every session it starts, such as
`--model sonnet`), `HERDR_SESSIONS_HOME`.

## Your data

Everything stays in `~/.local/state/herdr-sessions` on your computer. `log.jsonl` holds events
with names and reasons, but no messages or code. `state.json`, `briefs/` and `reports/` do hold
briefs, last messages and reports. Finished sessions and their
briefs are deleted after 30 days; the log and the reports stay until you delete them.

## Needs

herdr 0.9.5 or newer, Claude Code 2.1.357 or newer, Python 3.9 or newer, macOS or Linux.
It doesn't work inside Claude Code's Bash sandbox, which forbids `ps`.

Tests: `python3 -m unittest discover plugins/herdr-sessions/test`. Evals, with real Claude as the
owner and a stand-in for herdr and the child:

```
claude plugin eval plugins/herdr-sessions --scaffold --allow-tools Bash --ablation none --no-publish --model haiku -j 3
```

Three cases check that the owner hears about its child. Four `place-*` cases check where Claude puts work:
a branch for code changes here, a branch in the other repo for its changes, no branch for a discussion, and
no session for a short summary. Three `doctor-*` cases check that a competing plugin and a competing rule are
named, and that harmless skills and plugins that are off are not. With the plugin, 3 of 3 runs passed for each
case, `place-*` and `doctor-*` with Haiku and with Sonnet, the others with Haiku. To compare with Claude without the plugin, add `--case 'place-*'` and use `--ablation with-without`.

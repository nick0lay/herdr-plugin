# Feature map

What herdr and Claude Code offer, whether we use it, and where to read more. An index, not
a copy: open the linked page for details.

| | Checked version | Installed | News |
|---|---|---|---|
| herdr | 0.9.5 (2026-10-14) | `herdr --version` | [Changelog](https://github.com/herdrdev/herdr/blob/master/CHANGELOG.md) |
| Claude Code | 2.1.357 (2026-12-23) | `claude --version` | [Changelog](https://code.claude.com/docs/en/changelog) |

When a version changes, read the changelog since the checked one, correct the tables below
and in [herdr and Claude Code](herdr-and-claude-code.md), and repeat the tests it affects.

**Use**: part of a plugin or its design. **Maybe**: could help later. **No**: not for these plugins.

## herdr

Pages are under `https://herdr.dev/docs/`. [llms.txt](https://herdr.dev/llms.txt) lists the raw files.

| Feature | What it gives | We | Page |
|---|---|---|---|
| Named sessions | A separate herdr per project | Use | `persistence-remote` |
| Detach and reattach | Work goes on without a terminal | Use | `persistence-remote` |
| Restore after a restart | Layout, names and Claude conversations come back | Use | `session-state` |
| Screen history | Old terminal text after a restart; off by default, may hold secrets | No | `session-state` |
| Live handoff | Update herdr without stopping panes; experimental, not for Homebrew | Maybe | `session-state` |
| Spaces, tabs, panes | Where work is placed | Use | `concepts` |
| Worktrees | A branch in its own space, next to its repo | Use | `cli-reference` |
| Agent commands | Start, prompt, wait for and read a Claude session | Use | `agent-automation` |
| Agent states | working, blocked, idle, done | Use | `agents` |
| Pane commands | Run a server or logs beside the work, wait for output | Use | `agent-automation` |
| Notifications | Call the operator | Use | `cli-reference` |
| Claude integration | Reports the Claude session, needed for restore | Use | `integrations` |
| Pane metadata | Own titles and labels in the sidebar | Maybe | `integrations` |
| herdr plugins | Actions, event hooks, panes, clickable links | Maybe | `plugins` |
| Socket API | Events without polling | Maybe | `socket-api` |
| SSH machines, remote attach | Sessions on other computers | Maybe | `connecting-machines` |
| herdr's agent skill | Teaches herdr commands; prefers side panes | No | `agent-skill` |
| Keys, themes, settings | The operator's own choice | No | `configuration` |

## Claude Code

Pages are under `https://code.claude.com/docs/en/`. [llms.txt](https://code.claude.com/docs/llms.txt) lists all of them.

| Feature | What it gives | We | Page |
|---|---|---|---|
| Plugins and marketplaces | How we ship | Use | `plugins/overview` |
| Skills | Instructions loaded when needed | Use | `skills` |
| Hooks | Run a command at fixed moments; can wake an idle session (`asyncRewake`); `Stop` tells running jobs and the last message | Use | `hooks` |
| CLAUDE.md, memory | Always loaded instructions | Use | `memory` |
| Background commands | Wake Claude when they end | Use | `interactive-mode` |
| Messages between sessions | `SendMessage`, `ListAgents`, notice when idle | Use | `cross-session-messaging` |
| Resume | Conversation, model and permission mode come back | Use | `sessions` |
| Sub-agents | Short side tasks in their own context, 3 levels deep by default | Use | `sub-agents` |
| Plugin evals | Compare results with and without a plugin | Use | `plugin-evals` |
| Permission modes and rules | What a session may do unasked | Use | `permission-modes` |
| Headless `claude -p` | One specified task, no operator; can be resumed by a human | Use | `headless` |
| Mods | Own panes, commands and tool rules inside Claude Code | Maybe | `plugins/mods/overview` |
| Goals | Work on until a condition is met | Maybe | `goal` |
| Scheduled prompts, `/loop` | Repeat a check | Maybe | `scheduled-tasks` |
| Channels | Outside events reach a session | Maybe | `channels` |
| Status line | Show the owner and the reason in the prompt | Maybe | `statusline` |
| Usage monitoring | OpenTelemetry metrics | Maybe | `monitoring-usage` |
| Remote Control | Steer a session from a phone | Maybe | `remote-control` |
| Worktrees | `--worktree`; herdr's are visible to the operator | No | `worktrees` |
| Agent view, background sessions | Many sessions on one screen; herdr does this | No | `agent-view` |
| Agent teams | Experimental; teammates stop on resume | No | `agent-teams` |
| Dynamic workflows | A script runs many subagents; no operator input | No | `workflows` |
| MCP servers | Connect outside tools | No | `mcp` |

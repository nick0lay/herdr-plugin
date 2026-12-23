# herdr and Claude Code: which one does what

Checked on 2026-12-23 with herdr 0.9.5 and Claude Code 2.1.357.
*Tested* means run with real sessions in a separate herdr. *Docs* means read only.

**herdr is the backend and the operator's view**: it keeps sessions running, shows them,
separates projects and restores them. **Claude Code is the brain**: it plans, does the work
and talks to other sessions.

## Where they overlap

| Need | herdr | Claude Code | Use | Why |
|---|---|---|---|---|
| Keep sessions running | Server; panes survive a closed terminal | Background sessions (`claude --bg`), a research preview | **herdr** | The operator sees and steers every session in one place |
| Separate projects | Named sessions: `herdr session attach <project>` | None | **herdr** | Each has its own panes, names and socket |
| Worktree for a task | `herdr worktree create` | `claude --worktree`, `EnterWorktree` | **herdr** | It gets a visible space next to its repo. Claude's own stay fine for subagents |
| Long-lived workers | A session per tab or worktree | Agent teams: experimental, off by default, not restored on resume | **herdr** | Workers must survive a restart |
| Short read-only question | A new session | Subagent | **Claude Code** | Cheap, and only the answer comes back |
| Messages between sessions | `herdr agent prompt` types into the pane | `SendMessage` | **Claude Code** | The receiver sees that it is from a session, not from the operator |
| First instruction to a new session | `herdr agent prompt` | A prompt at launch | **herdr** | It confirms that Claude is ready |
| "Tell me when it's done" | `herdr agent wait` | `notify_when_idle`; `Stop` hook | **Claude Code**, the hook | *Tested*: `notify_when_idle` is too early when a background job runs, and silent when the child died or waits on a question. The hook lists running jobs and holds the last message |
| Working or idle | `herdr agent list` | `ListAgents` | **herdr** | Covers every session in that herdr |
| Waiting on a dialog | State `blocked`, read from the screen | `Notification` hook | **Claude Code** | *Tested*: herdr missed a question in a named session, the hook reported it |
| Call the operator | `herdr notification show` | Notifications | **herdr** | Appears where the operator works |
| Logs, dev server, test watcher | Side pane | Background command | **herdr** if the operator wants to watch, otherwise Claude Code | |
| Waiting for a shared resource | None | A background command that ends wakes Claude | **Claude Code** | *Tested*; the resource queue uses it |

## Sub-agent, headless or interactive session

A sub-agent and `claude -p` do much the same job, but they are not the same thing.
*Tested* unless marked, mostly one run per case.

| | Sub-agent | Headless, `claude -p` | Interactive in herdr |
|---|---|---|---|
| Lives | Inside its parent | On its own | On its own |
| Parent dies | Dies too, result lost | Goes on and finishes | Goes on (separate process, *not tested*) |
| Asks a question | Can't (*docs*) | Can't; it writes the question as its result and ends | Yes |
| Needs a permission | Asks in the parent session (*docs*) | Denied, and it says so at the end | Asks in its own pane |
| Human takes over | Only from the parent session (*docs*) | `claude --resume ID`; the whole conversation is there | Any time |
| Parent has to manage it | No | A little: start the command, read the output | Yes, that is what the main plugin is for |
| May start more | 3 levels; `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` changes it (*docs*) | Yes; 2 levels tried | Yes |
| Good for | Reading a lot, returning a little | Building something from a finished spec | Discovery, review, anything unclear |

Cost is no reason to choose. Reading five documents and answering a question, three runs
each with Haiku: a sub-agent took 18 to 36 seconds and about $0.010, `claude -p` started by a
session took 23 to 38 seconds and about $0.012. Few runs, so read it as "about the same".

So we don't replace sub-agents with headless sessions: for "just get me the answer" they need
no management. For work that somebody may want to review or resume, use a session.

Before taking over a headless run, note that Claude may first ask whether to trust the
folder, and that a permission it was denied must now be given.

## After a herdr restart

*Tested*: the server was stopped while Claude was in the middle of a task, then started again.

| Comes back | Doesn't |
|---|---|
| Pane, folder, agent name, conversation, model, permission mode | The running command, and the work: Claude shows "Interrupted" and waits |

Lost as well, according to the docs: background commands and launch flags such as
`--settings`, `--add-dir` and `--allowedTools`. herdr resumes the sessions once a client
attaches, so somebody has to open herdr after a reboot.

Two ways to make a session continue, both *tested*:

1. A message: `herdr agent prompt NAME "..."`. Claude checked what was already done and finished the rest.
2. A plugin hook on `SessionStart` with source `resume` and `asyncRewake`. No operator needed.

The second fits the main plugin, limited to sessions that it started and that haven't
reported a result. A session the operator resumes by hand must stay quiet.
*Tested* with a real herdr restart and several sessions at once; `herdr-sessions` does it.

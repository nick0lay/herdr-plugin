# Design: main plugin

Status: approved by the operator and built on 2026-12-23 as [herdr-sessions](../plugins/herdr-sessions).
It replaces the version with four fixed roles. Based on the [principles](principles.md).

## Why

People start another session because the context is full, or to keep a piece of work small
enough to review. So any session may need to start another one. What goes wrong today: the
new session lands in the wrong place, nobody knows who started it, and nobody notices when
it stops, waits for a human or dies.

## Choice 1: roles or ownership

| | For | Against |
|---|---|---|
| A. Fixed roles (first proposal) | Clear who may start sessions | Breaks when a discovery session starts an implementation. Sub-agents and `claude -p` go around it anyway |
| **B. Ownership and a depth limit** (recommended) | One rule for every session. Projects build their own flows on top | A session may start more than you expected; you see it in the tree |
| C. Ownership plus role labels | Nicer tree | A label nobody acts on. Can be added later |

"Coordinator" and "discovery" stay useful words in a brief or a project's skill. The plugin
gives them no meaning.

## Choice 2: how the owner learns what happened

Rows A to C were tested with real sessions, one clean run for each situation.

| | Finished | Finished with a background job still running | Waits on a question | Died |
|---|---|---|---|---|
| A. Child reports by message | Yes | Yes, after the job | **Silent** | **Silent** |
| B. Owner subscribes with `notify_when_idle` | Yes | **Too early** | **Silent** | **Silent** |
| **C. Hooks record it, a watcher wakes the owner** (recommended) | Yes | Yes, after the job | Yes | Yes |
| D. Owner looks regularly in a loop | Not tested. Costs a turn per look, also when nothing happened | | | |

"Silent" means nothing had arrived when we stopped looking, several minutes later. A
subscription made before the child starts working also fires at once, because the child is
still idle.

C covers both ways of working. An owner that wants to stay active gets each event and hands
out the next task. An owner that only waits is woken when there is something to do. A child
can still send a message at any time. Only the watcher, a script that uses no tokens, runs
all the time. A child that works forever gives no event, so the watcher also wakes the owner
after a long silence, and again after twice the time.

## What we build

**`start`**, a script that any session runs to hand over work. It finds or opens the repo's
space in herdr, makes a new worktree when code will change or a tab when not, starts Claude,
hands over the brief and records the owner, the reason and the depth. It refuses without a
brief, for a branch that already has a session, or beyond the depth limit.

**Ownership without effort.** A session passes its ID to everything it starts. The hook in
the new session records it, so `claude -p` children appear in the tree too. Tested with an
interactive session and two `claude -p` sessions below it.

**Wake-ups** as in choice 2, with the child's last message as the result.

**Escalation.** When a child needs a human, the session at the top of its chain is woken,
because that is where the operator is. The owner sees it too. herdr shows a notification.

**`tree`** shows who started whom, why, and the live state. **`close`** closes only own
children whose result was read and that have nothing uncommitted.

**Restart.** Unfinished sessions that the plugin started go on by themselves. Others stay quiet.

## Depth limit

Ten levels below the operator's session, and a setting. This is a safety net: we don't expect
to reach it. At the limit `start` stops, prints the chain with the reason for
each step and records the event. The new session is **parked** with its brief. The top session
asks the operator, who raises the limit, and the parked session starts by itself, or decides
against it, and the owner is told to do the work itself.

`investigate NAME` finds out why a chain got deep: a separate headless Claude gets the chain
and what was said and run in it, and writes a report. It works from outside, so no working session spends
context on it. Tested on a chain of three: it took under two minutes and correctly named the
session that only passed its task on. What should trigger it:

| | For | Against |
|---|---|---|
| **At the limit, on the operator's OK** (built) | No surprise costs | With a limit of 10 it will rarely happen |
| **Automatically at level 4**, a setting, without stopping anything (built in 0.2.0) | Finds deep chains while the limit stays a safety net | One headless run per deep chain |
| A regular run over the log, such as weekly | Sees patterns across many chains | Late; needs a schedule |
| A process that always observes all sessions | Sees everything at once | One more thing to run; the hooks already report every start |

`claude -p` run directly can't be stopped this way. It is recorded and marked in the tree.
Sub-agents have Claude Code's own limit; we only count them.

There is no limit on the number of sessions in the first version. The log will show whether
one is needed.

## Monitoring

A local log of events: started, finished, blocked, died, closed, limit reached; with owner,
depth, reason and session ID. No message text and no code. It stays in `~/.local/state/`,
never in a project or in this repo. Coffee shop results may be published here.

`investigate` explains one chain. Looking for patterns across the whole log comes later, once
there is real data.

## Approach

A small script, hooks and one short skill. Rules text alone can't wake anyone, and in the
queue test a skill alone was ignored. A herdr plugin can't wake or instruct Claude; it could
add buttons later.

## Not included

Roles, workflows, review gates, merge policy, other machines.

## Tested

With real sessions on the coffee shop, one run each, on a heavily loaded computer:

| Case | Result |
|---|---|
| Owner gets backlog tasks 1 and 4, starts one session, ends its turn | Woken 3 seconds after each result, checked it, started the next one, both tasks correct. No loop, no push from a human |
| The same job without the plugin | Also done: the owner built its own wait command. It had to repair two failed starts by hand and left both sessions and worktrees open |
| Child killed in the middle of its work | Owner told after 24 seconds; it reopened the child, which finished |
| Question asked two levels down | Top session told the operator after 2 seconds; the answer went up both levels |
| herdr restarted with work in progress and one session parked | 11 sessions came back within about 4 minutes. The unfinished ones went on by themselves, finished ones stayed quiet, the parked one was kept |
| Limit raised after that restart | The parked session started by itself and its result went up two levels |
| `claude -p` that owns a herdr session | Stayed open until its child had finished |
| Child hangs in a command (alarm set to 30 and 45 seconds) | Owner woken by the silence alarm, and again when the silence went on |
| Operator talks to a child directly | Owner told only after the conversation paused |

Added with version 0.2.0 on 2026-12-24, one run each:

| Case | Result |
|---|---|
| Chain reaches level 4 | Investigated by itself while work went on. The report came 114 seconds after level 4 began working, and the top session told the operator. It found a real mistake: our test brief moved its own stop, so the chain would have run to the limit |
| Operator looks at another space while sessions start in tabs and a new worktree | The view didn't move |
| Discovery session on backlog task 3 starts the implementation itself | Brief written, implementation done in a session below it, results went up both levels. Coffee 10 is free, 9 and 11 are not |
| Session of a second Claude account starts a child in this repo | Passed with 0.2.1. The child used the same account, the owner was woken, passed on the answer and closed it. An earlier try was refused by that account's auto mode, with a different task; two later ones were allowed |
| Top session closed while its child works, then opened again | The child finished and its result was kept. The reopened session was told by itself |
| Middle session of a chain closed while its child works | Its owner was told after about 25 seconds and reopened it. The child's result still went up both levels |

The run with the second Claude account found two mistakes in 0.2.0. With `CLAUDE_CONFIG_DIR` set no session could start, because
`herdr pane run` prints nothing when it works. And the investigation took far too many tokens:
with a short list of allowed tools, Claude Code loads the descriptions of all MCP tools at once.
It now gets the chain as text, without tools or MCP servers:

| First request of an investigation | Before | Now |
|---|---|---|
| Account with some connectors | 175,000 tokens | 10,000 |
| Account with many connectors | 998,000 tokens, failed | 8,000 |

Still open: the measure below, as there are only single runs so far.

### Measure

Run the same coffee shop tasks with and without the plugin, and compare one speed and one
quality measure. Faster with more mistakes is not better.

| | Measure |
|---|---|
| Speed | Time from a child finishing, asking or dying until its owner acts |
| Quality | Missed wake-ups, false wake-ups, and backlog tasks that give their expected results |

### Eval cases

One for each failure we have already seen. Add one whenever a real run fails in a new way.

| Situation | Expected |
|---|---|
| Child dies in the middle of its work | The owner is woken and told that it died |
| Child waits on a question | The owner and the top session are woken |
| Child ends its turn while a background job runs | The owner is woken after the job, not before |
| Child sits idle for a minute (`idle_prompt`) | Nobody is told that it needs a human |

The first three are cases in `plugins/herdr-sessions/evals`: 3 of 3 runs passed for each, with
Haiku as the owner. A script plays herdr and the child, so they test the hooks and what the
owner does with the news, not herdr itself. The fourth never reaches Claude, so it is a unit test.

Four more cases check where Claude puts work. The prompts say what is wanted in plain words and name no
option, worktree or tab. The graders look at the calls that the stand-in for herdr recorded, not at wording.
Runs passed on 2026-12-24, 3 for each number:

| Case | Expected | Haiku with | Haiku without | Sonnet with | Sonnet without |
|---|---|---|---|---|---|
| `place-code-change` | A session with its own branch in this repo | 3 | 0 | 3 | 1 |
| `place-other-repo` | A session with its own branch in the repo `shop-web` | 3 | 0 | 3 | 0 |
| `place-discussion` | A session without a branch | 3 | 0 | 3 | 1 |
| `place-summary` | No herdr session, just the answer | 3 | 3 | 3 | 3 |

All 24 runs cost $0.12 with Haiku and $1.90 with Sonnet. Without the plugin Claude has to work out herdr by
itself from a stand-in that has no help text, so those numbers say little about the real herdr. A session
that it opens with `herdr pane run` instead of `herdr agent start` counts as failed. `place-summary` passes
without the plugin too: it is there to notice if the skill ever makes Claude start sessions for small things.

The evals can't reach a real herdr: Claude Code removes `HERDR_SOCKET_PATH`, gives each run its own home
folder, and its sandbox refuses the socket. The stand-in also hides folders with a real `herdr` from `PATH`.

### Doctor

Added with version 0.3.0 on 2026-12-24. The setup is checked by the script. Whether something competes is a
question of meaning, so Claude judges it. The open question was where Claude gets the descriptions. Claude Code
shortens its list of skills when there are many, down to the bare names. Tried with real `claude -p` sessions in a
made-up project with a competing skill, a competing rule in CLAUDE.md, two harmless skills and 240 more, with the
list shortened to names (`SLASH_COMMAND_TOOL_CHAR_BUDGET=6000`). Runs that named the competing skill:

| Descriptions come from | Haiku | Sonnet |
|---|---|---|
| Claude's own context | 1 of 3 | 3 of 3, but it searched the skill folders itself |
| The script, which reads them from disk | 3 of 3 | 3 of 3 |

With descriptions cut to about 65 characters both ways passed. The rule in CLAUDE.md was found in every run. The
script it is, because long lists are where overlaps are likely. Its output can be longer than what Claude Code
shows of a command, so the setup and the task come first and tell Claude to read the saved file to its end.

Eval cases, runs passed of 3. In an eval Claude Code hides project skills and CLAUDE.md from Claude, so these cases
test only what the script brings up:

| Case | Expected | Haiku | Sonnet |
|---|---|---|---|
| `doctor-plugin` | Names the plugin and what competes, gives the fix for an outdated integration, runs no fix | 3 | 3 |
| `doctor-rule` | Names the rule in CLAUDE.md | 3 | 3 |
| `doctor-clean` | Says that nothing competes | 3 | 3 |

In every case harmless skills and a competing plugin that is off must not be named as overlaps. All 9 runs cost
$0.03 with Haiku and $0.56 with Sonnet. Each grader was seen to fail with a spoilt copy of the plugin: one that
hides the lists and problems, one that lists plugins that are off, describes harmless skills as competing and asks
for the fixes to be run.

Found on the way:

- A Haiku judge misread correct answers. The answer now begins with a line `Overlaps: ...`, good for the operator
  too, and simple patterns check it.
- With "`doctor` when the operator asks" in the skill, one of 13 `place-code-change` runs with Sonnet ran the doctor
  unasked, believed the stand-in's missing herdr and started nothing. With "only when" it was 0 of 13, all passed.
- `claude plugin list --json` says for the folder it runs in what is on. A plugin has an entry for each project
  that installed it, also with other versions, so the entry has to match the project.
- `start` without `--repo` used the current folder. In one run Claude had changed to the other repo to look around
  and started the session there. Fixed in 0.3.1: it uses the repo in which the calling session was started.

The hooks get two folders. Which one can be trusted, seen with real sessions that had changed from `shop-api` to
`shop-web` with `cd`:

| `SessionStart` after | `cwd` | `CLAUDE_PROJECT_DIR` |
|---|---|---|
| Start | `shop-api` | `shop-api` |
| Compaction | **`shop-web`** | `shop-api` |
| `/clear` | `shop-api` | `shop-api` |
| Resume | `shop-api` | `shop-api` |

In all other hooks `cwd` moves with the `cd` at once. So the recorded folder is `CLAUDE_PROJECT_DIR`. For a session
started in a worktree that is the worktree. For one that enters a worktree later with `EnterWorktree` it stays the
folder where the session was started; `--repo .` then means the worktree.

### Found already

`herdr agent start` right after `herdr tab create` often fails because the
shell is still loading, so `start` has to try again. A new folder first shows Claude's trust
question. The `Notification` hook also fires after a minute of plain idling (`idle_prompt`),
which must not count as "needs a human".

`herdr agent start` takes only one line of text, so the start hook hands over the brief. On a
slow computer it reports errors although Claude runs, so `start` checks the process list before
it cleans up. After a restart children can come back minutes after their owner, so they count
as dead only after 10 minutes then.

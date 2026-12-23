# Design: main plugin

Status: second proposal, waiting for the operator's choice, 2026-12-23. No code yet.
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
once after a long silence.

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
each step and records the event. The session does the work itself or asks its owner.

`claude -p` run directly can't be stopped this way. It is recorded and marked in the tree.
Sub-agents have Claude Code's own limit; we only count them.

There is no limit on the number of sessions in the first version. The log will show whether
one is needed.

## Monitoring

A local log of events: started, finished, blocked, died, closed, limit reached; with owner,
depth, reason and session ID. No message text and no code. It stays in `~/.local/state/`,
never in a project or in this repo. Coffee shop results may be published here.

A skill that reads this log and explains why chains get deep comes later, once there is real
data.

## Approach

A small script, hooks and one short skill. Rules text alone can't wake anyone, and in the
queue test a skill alone was ignored. A herdr plugin can't wake or instruct Claude; it could
add buttons later.

## Not included

Roles, workflows, review gates, merge policy, other machines.

## To test while building

- A real herdr restart with the plugin installed, and several sessions resuming at once
- Waking the top session from a grandchild's hook
- Starting a session while the operator looks at another space
- A discovery session that starts an implementation by itself, on the coffee shop backlog
- A session of a second Claude account: `SendMessage` doesn't reach it, hooks should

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

### Found already

`herdr agent start` right after `herdr tab create` often fails because the
shell is still loading, so `start` has to try again. A new folder first shows Claude's trust
question. The `Notification` hook also fires after a minute of plain idling (`idle_prompt`),
which must not count as "needs a human".

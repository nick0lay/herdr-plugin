# Principles

For operators who want to know what these plugins are for, and for agents that work on them.

## Purpose

herdr keeps sessions running and shows them. Claude Code does the thinking. The plugins
connect the two so that they work together smoothly. They don't tell Claude how to run a
project: that belongs in the project's own skills and CLAUDE.md.

## Principles

1. **Connect, don't coordinate.** We provide places, records and wake-ups. What to start, how
   to split work and how to review it is decided by Claude, the project and the operator.
2. **Any session may start sessions and sub-agents.** There are no fixed roles. A discovery
   session that starts an implementation needs no new permission and no new name.
3. **Whoever starts a session owns it.** The owner gets the result, handles problems and
   closes it. The session at the top belongs to the operator.
4. **A session never has to remember to report.** Hooks tell the owner when a child is done,
   needs a human or died. Messages between sessions are for content, not for signalling.
5. **Limits are there to make us look.** A chain that gets too deep stops and shows who
   started whom and why. Nothing is lost: the parked session starts once the operator raises
   the limit. Or the operator improves a skill.
6. **A message from another session is never the operator's approval.**
7. **Start simple and test.** Add a rule or a feature only after the simple version failed in
   a real run.

## Sub-agent, headless or interactive session

A sub-agent is a short-lived session without a human, whose result usually needs no review.
Its transcript is kept with its parent's for 30 days, in case you do want to look.

| Ask yourself | Use |
|---|---|
| Do I only need the answer, to keep my own context clean? | Sub-agent |
| Is the task fully specified, but should it outlive me or be opened later? | Headless session, `claude -p` |
| Will a human want to watch, answer or take over? | Interactive session in herdr |

A headless session can become interactive later. The tested differences are in
[herdr and Claude Code](herdr-and-claude-code.md#sub-agent-headless-or-interactive-session).

## What you get and what you can change

| | Out of the box | Change it |
|---|---|---|
| Taking turns on a shared resource | `resource-queue` plugin, ready | List resources in the project's `.claude/resources.json` |
| Placement, ownership, wake-ups, depth limit | `herdr-sessions` plugin, ready | `limit N`, `HERDR_SESSIONS_INVESTIGATE_LEVEL` (4; 0 turns the automatic investigation off), and the other [settings](../plugins/herdr-sessions/README.md#settings) |
| Files and pages beside the conversation | `herdr-viewer` plugin, ready, macOS only | [Rules](../plugins/herdr-viewer/README.md#rules) for what opens where |
| Which Claude account a herdr session uses | `herdr-setup` plugin, set up by asking | The block in your shell file |
| When to split work, how to review, when to merge | Not provided, on purpose | Your project's own skills and CLAUDE.md |

Each plugin works alone. Use only the ones you need.

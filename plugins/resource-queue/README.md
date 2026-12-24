# resource-queue

Claude Code sessions take turns on something that can't run twice: a heavy local service,
a fixed port, a browser. A waiting session ends its turn and is woken when the resource is
free. Works with or without herdr. Needs Python 3.9 or newer, on macOS or Linux.

## Set up a project

Install the plugin, then list the shared resources in `.claude/resources.json`:

```json
{
  "coffee-shop-api": {
    "what": "The running shop on port 8642. One test at a time.",
    "free_check": "! pgrep -f morning_rush.py"
  }
}
```

- `what` tells Claude when it needs a turn.
- `free_check` (optional) is a command that succeeds when nobody uses the resource. It runs
  only when a session ended without releasing, because its job may still be running.

## How it works

1. At the start of a session, a hook names the project's resources. In other projects it says nothing.
2. Claude runs `scripts/resource-queue take NAME` in the background. When the command ends, Claude is woken.
3. Claude releases it with `release NAME`.
4. If a session sits idle on a resource that others wait for, a hook wakes it every 5 minutes. It then releases the resource, carries on, or reports what it is stuck on. `RESOURCE_QUEUE_REMIND_SECONDS` changes the interval.

`scripts/resource-queue list` shows who holds what and who waits; or ask Claude. The queue is shared by the whole
machine and kept in `~/.local/state/resource-queue`.

## Limits

- One slot per resource.
- A session that hangs inside a turn, for example on a permission dialog, can't be reminded. `list` shows how long it has held the resource.
- It is an agreement between sessions, not a lock on the service itself.
- Claude Code's Bash sandbox forbids `ps` and writing the queue. `resource-queue` then says so in one line and gives
  no turn. Claude runs it outside the sandbox where that is allowed, or asks you to turn the sandbox off with `/sandbox`.
- Subagents count as their session, so they don't wait for each other.

## Tests

```bash
python3 -m unittest discover plugins/resource-queue/test
```

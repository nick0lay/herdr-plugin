# resource-queue

Claude Code sessions take turns on something that can't run twice: a heavy local service,
a fixed port, a browser. A waiting session ends its turn and is woken when the resource is
free. Needs Python 3.9 or newer, on macOS or Linux.

> [!WARNING]
> Made for sessions that run inside [herdr](https://herdr.dev). It doesn't need herdr to run, but it has no control
> over sessions started elsewhere, such as in VS Code, a desktop app or a plain terminal. They may not wait for their
> turn, or may hang. A session without this plugin doesn't know about the queue at all.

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

Whoever takes the turn releases it. That can be a headless `claude -p` session for its own job, or the session or
script that starts several of them for one job. `take` then tells the sessions it started that it holds the resource
for them, so they don't wait for it. It has to run them one after another. A turn ends with the process that
took it, so a headless session that forgets to release blocks nobody after it exits.

`scripts/resource-queue list` shows who holds what and who waits; or ask Claude. The queue is shared by the whole
machine and kept in `~/.local/state/resource-queue`.

## Limits

- One slot per resource.
- A session that hangs inside a turn, for example on a permission dialog, can't be reminded. `list` shows how long it has held the resource.
- It is an agreement between sessions, not a lock on the service itself.
- Subagents count as their session, so they don't wait for each other. Neither do headless sessions that use the turn of the one that started them.
- Sessions started in herdr don't run below the one that started them, so they take their own turn.
- Headless sessions get no reminder. Claude Code stops their waiting after 2 hours at most.
- A `claude -p` started from a VS Code session is not recognised as headless and can hang while it holds a resource.

## With Claude Code's Bash sandbox

The sandbox is off unless you turn it on. It blocks this queue and, on its own, also local services. Where Claude
may retry outside the sandbox, it does so. Otherwise `resource-queue` says in one line that it is blocked and gives no turn.
To let both work, add this to `~/.claude/settings.json`:

```json
{
  "sandbox": {
    "excludedCommands": ["*/resource-queue *"],
    "network": { "allowLocalBinding": true }
  }
}
```

`allowLocalBinding` is for macOS and opens every localhost port to sandboxed commands.
Sessions inside and outside the sandbox then share the same queue.

## Tests

```bash
python3 -m unittest discover plugins/resource-queue/test
```

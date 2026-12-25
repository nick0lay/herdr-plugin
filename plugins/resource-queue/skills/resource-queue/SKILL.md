---
name: resource-queue
description: Take turns with other Claude sessions on something that can't be used twice at the same time. Use before you start, test against or change a shared local service, container, fixed port or browser, and whenever the project has a .claude/resources.json. Also use it to register such a resource.
---

# Resource queue

`.claude/resources.json` lists the project's shared resources by name.

1. Before using one, run `${CLAUDE_PLUGIN_ROOT}/scripts/resource-queue take NAME` with the Bash tool, `run_in_background: true` and `timeout: 7200000`. It ends when it is your turn, and that wakes you. Don't poll. Until then do other work, or end your turn.
2. Use the resource only after it printed "Your turn". Leave a service running if the next session can use it.
3. Run `${CLAUDE_PLUGIN_ROOT}/scripts/resource-queue release NAME` as soon as you are done, also when your work failed. Run it as its own command, not chained to another.

`${CLAUDE_PLUGIN_ROOT}/scripts/resource-queue list` shows who holds what and who waits. Never release, stop or work around something another session holds. If it takes too long, tell the user who holds it.

Whoever takes the turn releases it. If one turn should cover several `claude -p` runs that you start, take it yourself, run them one after another, then release it. They may run `take` too: it tells them that you hold it. Sessions you start in herdr take their own turn.

## Register a resource

Register what breaks or gives wrong results when two sessions use it at once: a fixed port, a shared database or container, one browser, a service too heavy to run twice. The project's rules or the user may name them. Otherwise propose the entry and add it to `.claude/resources.json` when the user agrees:

```json
{"shop-api": {"what": "The running shop on port 8642. One test at a time."}}
```

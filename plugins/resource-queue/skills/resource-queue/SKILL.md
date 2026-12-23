---
name: resource-queue
description: Take turns with other Claude sessions on something that can't be used twice at the same time. Use before you start, test against or change a shared local service, container, fixed port or browser, and whenever the project has a .claude/resources.json.
---

# Resource queue

`.claude/resources.json` lists the project's shared resources by name.

1. Before using one, run `${CLAUDE_PLUGIN_ROOT}/scripts/resource-queue take NAME` with the Bash tool and `run_in_background: true`. It ends when it is your turn, and that wakes you. Don't poll. Until then do other work, or end your turn.
2. Use the resource only after it printed "Your turn". Leave a service running if the next session can use it.
3. Run `${CLAUDE_PLUGIN_ROOT}/scripts/resource-queue release NAME` as soon as you are done, also when your work failed.

`${CLAUDE_PLUGIN_ROOT}/scripts/resource-queue list` shows who holds what and who waits. Never release, stop or work around something another session holds. If it takes too long, tell the user who holds it.

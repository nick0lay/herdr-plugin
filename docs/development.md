# Try a change before you use it

A plugin installed from a marketplace **in a local folder is not a copy**. Claude Code reads it
from that folder at every session start, so a half-finished edit reaches your daily sessions.
Tested with Claude Code 2.1.358, and the same in the
[docs](https://code.claude.com/docs/en/plugins/loading.md). So keep two folders:

| | Folder | Used by |
|---|---|---|
| Development | This checkout, any branch | Only test sessions, through `--plugin-dir` |
| Stable | A second clone that follows `main` | Your daily sessions, through the marketplace |

## Set up the stable folder, once

```bash
git clone -b main <this checkout> ~/.local/share/herdr-plugin
claude plugin marketplace remove herdr-plugin      # also removes its installed plugins
claude plugin marketplace add ~/.local/share/herdr-plugin
claude plugin install herdr-sessions@herdr-plugin
```

`install` enables it in all your projects. Add `--scope local` for only the current one.
For a second account, put `CLAUDE_CONFIG_DIR=<its folder>` before each `claude`.

Installed from GitHub instead, Claude Code keeps a copy itself and no second clone is needed.

## Try a change

```bash
examples/coffee-shop/try ~/coffee-shop-test
```

It makes a fresh coffee shop and starts the herdr session `herdr-plugin` for it. The plugins come
from this checkout, and records are kept in the new folder, so your real sessions and their
records are not touched. An installed copy of the same plugin is replaced in these sessions, not
run twice.

Then, in a terminal window outside herdr (herdr refuses to attach from one of its own panes):

1. `herdr session attach herdr-plugin`
2. In the space `shop-api`, run the `claude --plugin-dir ...` line that `try` printed. Accept the
   question about trusting the folder.
3. Ask for something from the table.

| Ask Claude | You should see |
|---|---|
| "Do backlog task 1 (`../backlog/1-sold-out.md`) in its own session on a branch." | A new space with a worktree. Your view doesn't move. The first session is woken with the result and checks it |
| "Start a herdr session named milk. Its only task: ask me with the question tool which milk to buy, and end with my answer." | A notification, and the first session tells you who waits and for what |
| Close the tab of a session while it works | After about 20 seconds its owner says that it died and how to resume it |
| "Who is working on what?" | The tree of sessions |

To see the automatic investigation without a chain of four, start `try` with
`HERDR_SESSIONS_INVESTIGATE_LEVEL=1` before it: then the first started session triggers it.
When done: `herdr session stop herdr-plugin`, `herdr session delete herdr-plugin`, and delete the
folder. Without the second command herdr would reopen the old sessions next time.

## Promote it

1. Unit tests and evals pass, and the change worked in the coffee shop.
2. Raise `version` in the plugin's `plugin.json`. Copies installed from GitHub update only then.
3. Merge to `main`.
4. `git -C ~/.local/share/herdr-plugin pull`. New sessions use it; running ones after `/reload-plugins`.

To go back: `git -C ~/.local/share/herdr-plugin checkout <older commit>`.

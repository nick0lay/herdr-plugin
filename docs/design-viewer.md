# Design: herdr-viewer

Status: approved by the operator and built, 2026-12-24. How to use it: [README](../plugins/herdr-viewer/README.md).
Tested with herdr 0.9.5, Fresh 0.5.13 and terminal-browser 0.19.0 on macOS.

## Why

To look at one file or page, the operator opens VS Code or a browser in another window. It
takes memory and leads away from the conversation. Claude should show it next to itself, in
the same herdr tab.

## What it does

`view TARGET`, a script that Claude runs, opens a file, `FILE:LINE` or a web address.

| Target | Inline | External |
|---|---|---|
| Web address, `localhost:PORT` | terminal-browser | Default browser |
| `.html`, `.htm`, `.svg`, `.pdf`, `.png`, `.jpg`, `.gif`, `.webp` | terminal-browser | Default app |
| Other text files, such as code and Markdown | Fresh, at the line | Default app |
| Folder | Fresh, with its file tree | Finder |
| Everything else, such as `.docx` or `.zip` | Not supported | Default app, without asking |

`--in editor` opens the source of an HTML or SVG file in Fresh.

## Inline or external

1. The operator said it ("open it inline", "open it in VS Code"): do that, don't ask.
2. The type is not supported inline: external, don't ask.
3. A rule matches: follow it, don't ask.
4. Otherwise ask once. The answer holds for the rest of the session, until the operator says
   something else.

The script says when to ask, Claude asks and passes the answer on with `--in`.

Claude asks with its `AskUserQuestion` tool, so the operator picks an option instead of typing. *Tested* on
2026-12-24 in real sessions with Haiku, Sonnet and Opus, one run each: the options appeared, and after "Inline" the
README opened beside Claude. Evals can't show this, because Claude Code turns that tool off in them.

## Rules

The operator wants Claude to learn from the conversation what to open where. Claude is already in
the conversation, so nothing extra reads it. The skill tells Claude to save lasting wishes
("always open Markdown inline") as a rule at once. The script counts choices by file type. The same
one in two sessions makes it suggest a rule, and Claude offers it. The newest matching rule wins.

## Layout

```text
┌ Claude ───────────┬ Fresh ────────────┐
│                   ├ Browser ──────────┤
└───────────────────┴───────────────────┘
```

The first one opens on the right, the second below it. Each is reused, so there are never more
than two extra panes in a tab. The focus moves only when the operator asked to edit.

## Approaches

| | Trade-off |
|---|---|
| Skill only | Smallest, but Claude has to find the right pane every time |
| **Script and a short skill** (chosen) | Some code to test, the same result every time |
| herdr plugin with a key | Claude can't use it. Can call the script later |

## What the tests showed

| Checked | Result |
|---|---|
| Second file in the running Fresh | Works, also with a line: `fresh --cmd daemon open-file NAME FILE:LINE` |
| Claude changes a file open in Fresh | Shown after about a second. Unsaved text of the operator stays |
| Operator then saves | Fresh asks: Overwrite or Cancel |
| Browser below Fresh | Works. `new-tab` finds the browser of its own herdr tab while others are open |
| HTML, SVG, PNG, PDF in the browser | Loaded; PDF also checked on a screenshot |
| Fresh's keys in herdr | `Ctrl+B` (file tree) is herdr's prefix. Fresh also has `Cmd+B`, if the terminal passes it on |
| Memory | Fresh about 65 MB. The browser added several hundred MB with two windows and three pages |

Not tested: how both look to a human at normal window width.

## Why there is a start hook

With many skills installed, Claude Code cuts the descriptions of skills that were never used. A new
user's Claude then doesn't know what this skill is for. So a start hook says it in two sentences.
*Tested* on 2026-12-24 with Sonnet and about 230 other skills, each run with a copy of the plugin that
was never used before:

| Request | Without the hook | With the hook |
|---|---|---|
| "Show me page.html, inline." | Printed in the chat, 5 of 5; the same with another description | Skill used, 5 of 5 |
| "Open notes.md for me" | Not tested | Skill used, 5 of 5 |
| "What is in notes.md?" | Not tested | Answered in the chat, 4 of 4 |

The hook must not explain "inline". A first version did, and Haiku then chose inline itself instead of asking in
7 of 16 runs of `asks-when-unclear`. Without that sentence it asked in 27 of 28, and in 15 of 16 without any hook.

After the skill had been used a few times, it was chosen without the hook too. The evals install no other
skills, so they pass either way. In none of these runs did Claude choose terminal-browser's skill instead.

## Watch out for

- Fresh goes on in the background when its pane is closed, and keeps its files read-only for any
  other Fresh. So it is ended with its pane. *Tested*: the file is free again, and unsaved text
  comes back in the next editor.
- herdr kills everything in a pane that closes. A cleanup inside the pane mostly didn't run on a busy
  computer: Fresh stayed in 5 of 6 closed panes and tabs. A small watcher outside the pane now ends it,
  4 of 4 within a second.
- A new pane first loads the operator's shell setup, which took 3 to 57 seconds. The tools don't
  need it, so the pane starts with an empty zsh setup. The script waits until the tool runs, so a
  second `view` finds the pane instead of making another.
- `open` would run programs and scripts. They are only shown in the Finder.
- Text typed into the pane by a script would land in the file. So the script sends a command only
  to a pane that it has just created.
- The terminal-browser skill also answers to "show me this page". Ours says where things
  open; clicking and reading a page stays in theirs.
- If Fresh or terminal-browser is missing, the other still works, and the script says what to
  install. Outside herdr everything opens external.

## Other editors

Fresh is the only one for now. What the viewer needs, tried on 2026-12-24 in a herdr pane (Neovim 0.13.0) and in a
terminal (Helix 25.07.1):

| Needed | Neovim | Helix |
|---|---|---|
| Open a second file, at a line, in the running editor | Works, with `--listen` and `--remote-expr` | Not possible from outside |
| Show Claude's change to an open file | Works by itself, since 0.13 | No, only after typing `:reload` |
| Keep unsaved text when Claude changes the file | Works, asks which version to keep | Not tested |
| Unsaved text after closing the pane | Kept, but the next start asks what to do with it | Lost |

So Neovim can be added as a setting when somebody wants it. Helix can't until it has remote control
([#2177](https://github.com/helix-editor/helix/issues/2177)) and automatic reload
([#1125](https://github.com/helix-editor/helix/issues/1125)).

## Not included

Other editors, a key for the operator, clicking in web pages, a notice when the operator has
finished editing, Linux.

## How we test it

- Unit tests with stand-ins for `herdr`, `fresh`, `terminal-browser` and `open`: the choice of
  tool, reuse of panes, missing tools, names with spaces.
- Evals: asks when the prompt leaves it open; doesn't ask for "inline" or for a `.docx`; saves a
  lasting wish; opens "show me ... inline"; answers a question about a file in the chat. The first
  version failed: Claude took "inline" for "print it in the chat", so the skill's description now
  says what it means.
- With many other skills installed, which the evals can't show: see below.
- Once for real on the coffee shop, with the operator watching.

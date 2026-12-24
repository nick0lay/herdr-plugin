# herdr-viewer

Ask Claude to open a file or a page, and it appears beside the conversation in the same
[herdr](https://herdr.dev) tab instead of in another window.

| You say | You get |
|---|---|
| "Open app.py at line 42" | "Inline or external?" as options to pick from, once per session |
| "Open app.py inline" | The [Fresh](https://github.com/sinelaw/fresh) editor on the right |
| "Show me report.html inline" | [terminal-browser](https://terminal-browser.com), below the editor if that is open |
| "Open it in Visual Studio Code" | That app |
| "Always open Markdown inline" | A rule. No question next time |

Pages, SVG, images and PDFs go to the browser, code and all other text to Fresh. Everything else,
such as `.docx`, opens in its default app without asking. So does everything when you are not in
herdr or the tool is missing. Programs are never run, only shown in the Finder.

Needs macOS, Python 3.9 or newer and herdr. `brew install fresh-editor` for the editor,
terminal-browser for pages.

## Rules

Claude saves a rule when you state a lasting wish. When you choose the same place for a file type
in two sessions, it offers one. The newest matching rule wins, and what you say now beats any rule.
Ask Claude for the list, or edit `~/.config/herdr-viewer/rules.json`:

```json
{
  "*.md": "inline",
  "*.pdf": "external:Preview",
  "https://github.com/*": "external"
}
```

To notice repeated choices, `choices.json` in the same folder keeps file types, places and session
IDs. No file names and nothing from the conversation.

## Good to know

- A start hook tells Claude in two sentences when to use this plugin. Claude Code may cut the
  description of a skill that was never used, and Claude would then print the file in the chat.
- A file that Claude changes while you have it open is refreshed after about a second. If you have
  unsaved text, it stays, and Fresh asks before it overwrites Claude's change.
- Close the pane whenever you like: unsaved text comes back when you open the file again.
- A file open in two tabs is read-only in the second one.
- `Ctrl+B`, Fresh's key for the file tree, is also herdr's prefix. Use the View menu, or `Cmd+B`
  if your terminal passes it on.
- Fresh needs about 65 MB. The browser needs several hundred.

Tests: `python3 -m unittest discover plugins/herdr-viewer/test`. Evals, with real Claude and
stand-ins for herdr, the editor and the browser:

```
claude plugin eval plugins/herdr-viewer --scaffold --allow-tools Bash --ablation none --no-publish --model haiku -j 4
```

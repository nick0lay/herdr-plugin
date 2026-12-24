---
name: herdr-viewer
description: Open a file, folder or web page on the operator's screen, "inline" (in a pane beside Claude, not printed in the chat) or in an external app, and remember what they want opened where. Use whenever the operator says "open", "show me" or "let me edit" about a file or page, or says where such files should open.
---

# herdr viewer

For the operator's eyes and edits. For your own reading and editing use your normal tools.

Run `${CLAUDE_PLUGIN_ROOT}/scripts/view TARGET`. TARGET is a file, `FILE:LINE`, a folder or a web address. The script picks the editor or the browser.

- The operator said where: add `--in inline`, `--in external` or `--in "external:App Name"`. `--in editor` shows the source of an HTML or SVG file.
- They didn't: run it without `--in`. If it says to ask, ask "inline or external?" with the AskUserQuestion tool and use the answer for the rest of this session, until they say otherwise.
- They want to edit now: add `--focus`. When they say they are done, read the file again.

## Rules

Listen for lasting wishes, also in passing: "always", "from now on", "I prefer PDFs in Preview". Save them at once with `view rule PATTERN PLACE` and say so in one line. PATTERN is `"*.md"`, `"/path/*"`, `"https://site/*"` or `web`. If the script suggests a rule, offer it with the AskUserQuestion tool; save it only after a yes. `view rules` lists them, `view forget PATTERN` removes one.

To click, fill in or read a page that is open, use the terminal-browser skill.

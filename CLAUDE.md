# herdr-plugin

Small, independent Claude Code plugins, one folder each under `plugins/`. They connect herdr
(keeps sessions running, shows them) with Claude Code (does the thinking). They don't decide
how a project works.

## Principles

Full version, for operators too: `docs/principles.md`.

- No fixed roles. Any session may start sessions and sub-agents.
- Whoever starts a session owns it: gets the result, handles problems, closes it.
- Hooks report to the owner. Never rely on a session remembering to report.
- Limits exist to make us look at the chain, not to forbid work.
- Project workflow belongs in the project's own skills, not here.

## Rules

- Start simple. Add something only when a requirement needs it.
- Test every assumption before building on it.
- Test every feature, ideally end to end with real sessions or with an eval.
- Keep skills short and clear. Add guidance only after the simple version failed.
- This repo will be public. No personal data, no names or logs of real projects. Only coffee shop results belong here.

## Testing

- Never create, close or restart anything in the operator's own herdr sessions. Use the herdr session `herdr-plugin`; the operator can watch with `herdr session attach herdr-plugin`.
- Try the plugins of this checkout on a fresh coffee shop, apart from the installed ones: `examples/coffee-shop/try <folder>`. How a tested version gets installed: `docs/development.md`.
- `python3 -m unittest discover plugins/resource-queue/test`, and the same for `plugins/herdr-sessions/test` and `plugins/herdr-viewer/test`
- Evals of `herdr-sessions`, `herdr-viewer` and `herdr-setup`: command in their READMEs

## Choosing between herdr and Claude Code

- Decisions and tested behaviour: `docs/herdr-and-claude-code.md`
- What exists and where it is documented: `docs/feature-map.md`. If your installed version is newer than the one named there, read the changelog in between first.

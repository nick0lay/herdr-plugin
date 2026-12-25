# herdr-plugin

Small, independent Claude Code plugins for running several sessions side by side.

| Plugin | What it does | Status |
|---|---|---|
| [resource-queue](plugins/resource-queue) | Sessions take turns on something that can't run twice, such as a heavy local service, a fixed port or a browser | First version |
| [herdr-sessions](plugins/herdr-sessions) | Claude starts sessions in the right place in [herdr](https://herdr.dev), and is woken when one finishes, needs a human or dies | First version, [design](docs/design-main-plugin.md) |
| [herdr-viewer](plugins/herdr-viewer) | Claude opens files and web pages beside itself in herdr, and remembers what you want opened where | First version, [design](docs/design-viewer.md) |

> [!WARNING]
> The plugins are made for and tested with Claude Code sessions that run inside herdr. They have no control over
> sessions started elsewhere, such as in VS Code, a desktop app or a plain terminal, so things may not work as
> expected there.

- [Principles](docs/principles.md): what the plugins are for, what you get and what you can change
- [herdr and Claude Code: which one does what](docs/herdr-and-claude-code.md)
- [Feature map](docs/feature-map.md): what both tools offer, with versions
- [Development](docs/development.md): how to try a change without touching your installed plugins
- [Coffee shop](examples/coffee-shop), the example project the plugins are tried on

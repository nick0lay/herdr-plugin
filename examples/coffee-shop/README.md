# Coffee shop

A small but realistic project for trying the plugins: two repos, a service that can't
run twice, and a backlog. Safe to break.

| Part | What it is for |
|---|---|
| `shop-api` | Order service in a container, with a fixed port |
| `shop-web` | Shop page and admin panel that depend on the API |
| `backlog` | Tasks: a bug, a feature across both repos, a discovery, and one that competes for the running shop |

```bash
./setup ~/coffee-shop     # fresh copy, each repo with its own git history
cd ~/coffee-shop/shop-api
./shop start && ./shop test
open ../shop-web/index.html    # the shop; the admin panel is admin.html
```

The admin panel's login is a mock: `admin` / `admin`.

`./try <new folder>` does the setup and opens the shop in its own herdr session, with the
plugins of this checkout. See [development](../../docs/development.md).

Two `./shop test` runs at the same time fail. That is intended: it shows whether
sessions really take turns.

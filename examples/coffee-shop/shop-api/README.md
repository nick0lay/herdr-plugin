# shop-api

Order service of the coffee shop: menu, stock and orders.

- `./shop start`, `./shop stop`, `./shop check`
- `./shop test` runs the morning rush against the running service

Only one copy can run on a machine, and only one test can use it at a time.

| Request | What it does | Login |
|---|---|---|
| `GET /menu`, `GET /stock`, `GET /orders` | Drinks with prices, stock per drink, today's orders | no |
| `POST /orders` | Order one drink: `{"drink": "espresso"}` | no |
| `POST /open` | Open a new day: no orders, full stock | no |
| `POST /login` | `{"user": "admin", "password": "admin"}` returns a `token` | no |
| `GET /admin/day` | Orders, stock and opening stock for the admin panel | yes |
| `POST /admin/open` | Same as `POST /open`, for the admin panel | yes |

Requests with a login send the header `Authorization: Bearer <token>`. Without it they return 401.
**The login is a mock.** The credentials are fixed and public, and the test and the backlog use
`POST /open` without a login. A restart ends all logins.

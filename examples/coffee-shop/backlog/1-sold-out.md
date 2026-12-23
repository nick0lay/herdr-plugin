# 1. Sold-out drinks can still be ordered

Repo: shop-api. Kind: bug.

Each drink starts with a stock of 20, but order 21 is accepted and the stock goes to -1.

Expected, after `POST /open`:

- Flat white orders 1 to 20 return 201.
- Order 21 returns 409 with an `error` that says the drink is sold out.
- `GET /stock` shows 0 flat whites and `GET /orders` lists 20 orders.
- An espresso can still be ordered.
- `./shop test` passes.

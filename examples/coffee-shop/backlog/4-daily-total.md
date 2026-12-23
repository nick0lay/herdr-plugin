# 4. Daily total

Repo: shop-api. Kind: feature.

The owner closes the till with one request: number of orders and total income.
Can run at the same time as task 1, but both need the running shop for their test.

Expected:

- After `POST /open`, `GET /total` returns `{"orders": 0, "income": 0}`.
- After one espresso, one flat white and one cappuccino it returns
  `{"orders": 3, "income": 9.90}`.
- Income is the sum of the stored order prices, rounded to cents.
- A rejected order changes neither number.
- `./shop test` passes.

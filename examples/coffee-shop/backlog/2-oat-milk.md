# 2. Oat milk for 0.50 extra

Repos: shop-api and shop-web. Kind: feature.

Customers can choose oat milk for flat white and cappuccino. The page depends on the API change.

Expected in shop-api:

- `POST /orders` with `{"drink": "flat-white", "milk": "oat"}` returns 201 with `"milk": "oat"`
  and `"price": 4.30`. `GET /orders` shows the same.
- Without `milk`, the price stays 3.80.
- Oat milk in an espresso, or an unknown milk, returns 400 and stores no order.
- `./shop test` passes.

Expected in shop-web:

- Flat white and cappuccino offer oat milk and show the extra 0.50. Espresso doesn't.
- Ordering a flat white with oat milk on the page stores an order with `"milk": "oat"`.

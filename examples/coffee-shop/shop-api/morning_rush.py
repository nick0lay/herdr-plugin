"""End-to-end test: open the shop, serve a morning rush, count the stock.

It needs the running shop to itself. A second run at the same time reopens the
shop or sells from the same stock, and both counts come out wrong.
"""
import json
import sys
import time
import urllib.request

URL = "http://localhost:8642"
CUSTOMERS = 10


def call(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(URL + path, data=data, timeout=5) as response:
        return json.load(response)


call("/open", {})
before = call("/stock")["flat-white"]
for _ in range(CUSTOMERS):
    call("/orders", {"drink": "flat-white"})
    time.sleep(0.4)
sold = before - call("/stock")["flat-white"]
orders = len(call("/orders"))

if sold != CUSTOMERS or orders != CUSTOMERS:
    sys.exit(f"FAIL: served {CUSTOMERS} customers, but stock says {sold} and the order book says {orders}")
print(f"PASS: {CUSTOMERS} customers served, stock and order book agree")

"""Coffee shop order service. One shop, one stock, kept in memory."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MENU = {"espresso": 2.50, "flat-white": 3.80, "cappuccino": 3.60}
OPENING_STOCK = 20

lock = threading.Lock()
shop = {}


def open_shop():
    shop["stock"] = {drink: OPENING_STOCK for drink in MENU}
    shop["orders"] = []


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        with lock:
            if self.path == "/health":
                self.reply(200, {"ok": True, "built_from": os.environ.get("BUILT_FROM", "")})
            elif self.path == "/menu":
                self.reply(200, [{"drink": d, "price": p} for d, p in MENU.items()])
            elif self.path == "/stock":
                self.reply(200, shop["stock"])
            elif self.path == "/orders":
                self.reply(200, shop["orders"])
            else:
                self.reply(404, {"error": "not found"})

    def do_POST(self):
        with lock:
            if self.path == "/open":
                open_shop()
                return self.reply(200, {"ok": True})
            if self.path != "/orders":
                return self.reply(404, {"error": "not found"})
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                drink = body["drink"]
            except (ValueError, KeyError, TypeError):
                return self.reply(400, {"error": "send {\"drink\": \"...\"}"})
            if drink not in MENU:
                return self.reply(400, {"error": f"not on the menu: {drink}"})
            shop["stock"][drink] -= 1
            order = {"id": len(shop["orders"]) + 1, "drink": drink, "price": MENU[drink]}
            shop["orders"].append(order)
            self.reply(201, order)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    open_shop()
    ThreadingHTTPServer(("", 8642), Handler).serve_forever()

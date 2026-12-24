"""Coffee shop order service. One shop, one stock, kept in memory."""
import json
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MENU = {"espresso": 2.50, "flat-white": 3.80, "cappuccino": 3.60}
OPENING_STOCK = 20
ADMIN = {"user": "admin", "password": "admin"}  # a mock, not real security

lock = threading.Lock()
shop = {}
logins = set()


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

    def read_json(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))

    def refused(self):
        """Reply 401 and return True when an /admin/ path is called without a login."""
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if not self.path.startswith("/admin/") or token in logins:
            return False
        self.reply(401, {"error": "log in first"})
        return True

    def do_OPTIONS(self):
        """Browsers ask this before they send the Authorization header."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Authorization")
        self.end_headers()

    def do_GET(self):
        with lock:
            if self.refused():
                return
            if self.path == "/health":
                self.reply(200, {"ok": True, "built_from": os.environ.get("BUILT_FROM", "")})
            elif self.path == "/menu":
                self.reply(200, [{"drink": d, "price": p} for d, p in MENU.items()])
            elif self.path == "/stock":
                self.reply(200, shop["stock"])
            elif self.path == "/orders":
                self.reply(200, shop["orders"])
            elif self.path == "/admin/day":
                self.reply(200, {"opening_stock": OPENING_STOCK, **shop})
            else:
                self.reply(404, {"error": "not found"})

    def do_POST(self):
        with lock:
            if self.refused():
                return
            if self.path == "/login":
                try:
                    correct = self.read_json() == ADMIN
                except ValueError:
                    correct = False
                if not correct:
                    return self.reply(401, {"error": "wrong user name or password"})
                token = secrets.token_hex(16)
                logins.add(token)
                return self.reply(200, {"token": token})
            if self.path in ("/open", "/admin/open"):
                open_shop()
                return self.reply(200, {"ok": True})
            if self.path != "/orders":
                return self.reply(404, {"error": "not found"})
            try:
                body = self.read_json()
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

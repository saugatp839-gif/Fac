import json
import re
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

import bot2

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_COINS = set(bot2.COINS)


def make_response(status, payload):
    return status, json.dumps(payload, ensure_ascii=False).encode("utf-8")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/api/order", "/order"):
            status, body = make_response(404, {
                "success": False,
                "error": "Endpoint not found. Use /order?email=...&coin=..."
            })
            return self._send(status, body)

        params = parse_qs(parsed.query)
        email = (params.get("email") or [""])[0].strip()
        coin_value = (params.get("coin") or [""])[0].strip().lower()

        if not EMAIL_RE.fullmatch(email):
            status, body = make_response(400, {
                "success": False,
                "error": "A valid email query parameter is required."
            })
            return self._send(status, body)

        # Accept one coin or a comma-separated list, e.g. coin=ltc,doge.
        coins = list(dict.fromkeys(x.strip() for x in coin_value.split(",") if x.strip()))
        if not coins:
            status, body = make_response(400, {
                "success": False,
                "error": "The coin parameter is required.",
                "supported_coins": sorted(ALLOWED_COINS)
            })
            return self._send(status, body)

        invalid = [coin for coin in coins if coin not in ALLOWED_COINS]
        if invalid:
            status, body = make_response(400, {
                "success": False,
                "error": "Unsupported coin.",
                "invalid_coins": invalid,
                "supported_coins": sorted(ALLOWED_COINS)
            })
            return self._send(status, body)

        if len(coins) > 3:
            status, body = make_response(400, {
                "success": False,
                "error": "Maximum 3 coins per request. Send separate requests for more."
            })
            return self._send(status, body)

        try:
            # Each invocation logs in and performs one claim attempt per requested coin.
            # Do not call main(): main() is the interactive Termux interface.
            bot2.SESSION.cookies.clear()
            bot2.CFG = {"email": email}
            bot2.STOP = False

            if not bot2.login_site():
                status, body = make_response(502, {
                    "success": False,
                    "email": email,
                    "error": "Login failed. Check the email and the target website response."
                })
                return self._send(status, body)

            results = []
            for coin in coins:
                result = bot2.claim_coin(coin)
                results.append({"coin": coin, "result": result})

            status, body = make_response(200, {
                "success": True,
                "email": email,
                "results": results,
                "note": "One claim attempt was made per requested coin. This endpoint does not run an endless loop."
            })
            self._send(status, body)

        except Exception as exc:
            status, body = make_response(500, {
                "success": False,
                "error": "Internal API error",
                "detail": str(exc)[:300]
            })
            self._send(status, body)

    def do_POST(self):
        status, body = make_response(405, {
            "success": False,
            "error": "Use GET with email and coin query parameters."
        })
        self._send(status, body)

    def _send(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        # Keep routine HTTP logs out of the JSON response.
        pass

"""Loopback Bitcoin JSON-RPC relay for the bounded ord pilot."""
import http.client
import json
import os
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "bitcoin-mainnet.g.alchemy.com"
METHODS = {
    "getblockchaininfo", "getblockcount", "getbestblockhash", "getblockhash",
    "getblockheader", "getblock", "getrawtransaction", "gettxout",
    "getblockstats", "getindexinfo", "getnetworkinfo",
}
MAX_REQUEST = 256 * 1024
MAX_RESPONSE = 16 * 1024 * 1024
MAX_CALLS = 2500
MAX_BATCH = 100


class Budget:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS budget (id INTEGER PRIMARY KEY, used INTEGER)")
        self.db.execute("INSERT OR IGNORE INTO budget VALUES (1, 0)")
        self.db.commit()

    def reserve(self, n):
        with self.db:
            return bool(self.db.execute(
                "UPDATE budget SET used=used+? WHERE id=1 AND used+?<=?", (n, n, MAX_CALLS)
            ).rowcount)


def upstream(key, request):
    connection = http.client.HTTPSConnection(HOST, timeout=15)
    try:
        connection.request("POST", "/v2/" + key, json.dumps(request),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("upstream request failed")
        b = response.read(MAX_RESPONSE + 1)
        if len(b) > MAX_RESPONSE:
            raise ValueError("upstream response too large")
        return json.loads(b)
    finally:
        connection.close()


def handler_for(budget, forward):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *_):
            pass

        def reply(self, status, result):
            data = json.dumps(result).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Connection", "close")
            self.close_connection = True
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            if self.path != "/" or self.headers.get("Transfer-Encoding"):
                self.reply(404, {})
                return
            try:
                size = int(self.headers.get("Content-Length", "-1"))
                if not 0 < size <= MAX_REQUEST:
                    raise ValueError
                request = json.loads(self.rfile.read(size))
                batch = isinstance(request, list)
                items = request if batch else [request]
                if not 1 <= len(items) <= MAX_BATCH:
                    raise ValueError
                if any(
                    not isinstance(i, dict) or not isinstance(i.get("method"), str)
                    or i["method"] not in METHODS
                    or (i.get("params") is not None and not isinstance(i["params"], list))
                    or type(i.get("id")) not in (int, str) for i in items
                ):
                    raise ValueError
            except (ValueError, RecursionError):
                self.reply(400, {"error": "read-only RPC request rejected"})
                return
            if not budget.reserve(len(items)):
                self.reply(429, {"error": "pilot RPC budget exhausted"})
                return
            expected = {i["id"]: i.get("jsonrpc") == "2.0" for i in items}
            try:
                normalized = [dict(i, jsonrpc="2.0", params=i.get("params") or []) for i in items]
                result = forward(normalized if batch else normalized[0])
                rows = result if batch else [result]
                if not isinstance(rows, list) or len(rows) != len(items):
                    raise ValueError
                if any(not isinstance(row, dict) for row in rows):
                    raise ValueError
                if len(expected) != len(items) or {r.get("id") for r in rows} != set(expected):
                    raise ValueError
                clean = []
                for row in rows:
                    row_id = row["id"]
                    error = row.get("error")
                    mapped = {"id": row_id}
                    if expected[row_id]:
                        mapped["jsonrpc"] = "2.0"
                    if error:
                        if not isinstance(error, dict) or type(error.get("code")) != int:
                            raise ValueError
                        mapped["result"] = None
                        mapped["error"] = {"code": error["code"], "message": "Bitcoin RPC returned an error"}
                    elif "result" in row:
                        mapped["result"] = row["result"]
                        if not expected[row_id]:
                            mapped["error"] = None
                    else:
                        raise ValueError
                    clean.append(mapped)
            except (OSError, ValueError, TypeError, RecursionError, http.client.HTTPException):
                self.reply(502, {"error": "Alchemy RPC unavailable or incompatible"})
                return
            self.reply(200, clean if batch else clean[0])

    return Handler


def main():
    key = os.environ.get("ALCHEMY_BITCOIN_KEY", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,200}", key):
        raise SystemExit("Set ALCHEMY_BITCOIN_KEY through Render secrets; don't commit it")
    budget = Budget(os.environ["ORD_BUDGET_DB"])
    with HTTPServer(("127.0.0.1", 18333), handler_for(budget, lambda body: upstream(key, body))) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()

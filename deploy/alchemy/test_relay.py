import http.client
import json
import tempfile
import threading
import unittest
from http.server import HTTPServer

import relay


class TestRelay(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.calls = []
        self.budget = relay.Budget(self.dir.name + "/budget.sqlite")
        self.budget.db.close()

    def tearDown(self):
        self.dir.cleanup()

    def test_loopback_filtering_and_persistent_budget(self):
        def forward(body):
            self.calls.append(body)
            items = body if isinstance(body, list) else [body]
            result = [
                {"jsonrpc": "2.0", "id": b["id"], "result": "abcdef"}
                if b["method"] != "getblock" else
                {"jsonrpc": "2.0", "id": b["id"], "error": {"code": -5, "message": "private"}}
                for b in reversed(items)
            ]
            return result if isinstance(body, list) else result[0]

        def once(payload):
            ready = threading.Event()
            ports = []
            def run():
                budget = relay.Budget(self.dir.name + "/budget.sqlite")
                with HTTPServer(("127.0.0.1", 0), relay.handler_for(budget, forward)) as server:
                    ports.append(server.server_address[1])
                    ready.set()
                    server.handle_request()
                budget.db.close()
            t = threading.Thread(target=run)
            t.start()
            self.assertTrue(ready.wait(1))
            client = http.client.HTTPConnection("127.0.0.1", ports[0], timeout=2)
            try:
                client.request("POST", "/", json.dumps(payload))
                res = client.getresponse()
                return res.status, json.load(res)
            finally:
                client.close()
                t.join(2)
                self.assertFalse(t.is_alive())

        relay.MAX_CALLS = 3
        self.assertEqual(once({"method": "sendrawtransaction", "id": 1})[0], 400)
        self.assertEqual(once({"method": "getblockcount", "id": "a"}),
                         (200, {"id": "a", "result": "abcdef", "error": None}))
        self.assertEqual(self.calls[0]["jsonrpc"], "2.0")
        code, result = once([
            {"jsonrpc": "2.0", "method": "getrawtransaction", "id": 2},
            {"jsonrpc": "2.0", "method": "getblock", "id": 3},
        ])
        self.assertEqual(code, 200)
        self.assertEqual([r["id"] for r in result], [3, 2])
        self.assertEqual(result[0]["error"]["code"], -5)
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(once({"method": "getblockcount", "id": 4})[0], 429)
        self.assertEqual(len(self.calls), 2)


if __name__ == "__main__":
    unittest.main()

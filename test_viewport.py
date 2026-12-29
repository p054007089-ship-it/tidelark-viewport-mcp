import json
from pathlib import Path
import subprocess
import sys
import unittest
from viewport import audit, dispatch


class Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("example.json").read_text())

    def test_overlap(self):
        row = audit(self.data)["reports"][0]
        self.assertEqual(row["issues"][1]["area"], 320)
        self.assertEqual(row["issues"][0]["overflow_trbl"], [0, 0, 4, 0])

    def test_touching_edges(self):
        self.data["targets"][0]["x"] = 236
        self.data["targets"][1]["y"] = 700
        self.assertTrue(all(r["ok"] for r in audit(self.data)["reports"]))

    def test_invalid(self):
        for v in (None, -5, 0, True, float("nan"), 1e30):
            self.data["design"]["width"] = v
            with self.assertRaises(ValueError):
                audit(self.data)

    def test_names(self):
        self.data["targets"][1]["name"] = "jump"
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_fit(self):
        self.data["screens"] = [{"width": 720, "height": 400}]
        for mode, kind in [("contain", "small_target"), ("cover", "outside_safe_area"),
                           ("stretch", "small_target")]:
            self.data["fit"] = mode
            issues = audit(self.data)["reports"][0]["issues"]
            self.assertIn(kind, [i["type"] for i in issues])

    def test_rpc(self):
        args = {"name": "audit_game_hud", "arguments": self.data}
        events = [{"jsonrpc":"2.0", "id":i, "method":method, "params":params}
                  for i, (method, params) in enumerate([
                      ("initialize", {"protocolVersion":"2025-06-18"}),
                      ("notifications/initialized", {}), ("tools/list", {}),
                      ("tools/call", args), ("ping", {})])]
        del events[1]["id"]
        process = subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("viewport.py"))],
            input="".join(json.dumps(e)+"\n" for e in events), capture_output=True, text=True, check=True)
        records = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual([r["id"] for r in records], [0,2,3,4])
        self.assertEqual(records[1]["result"]["tools"][0]["name"],args["name"])
        self.assertEqual(json.loads(records[2]["result"]["content"][0]["text"]), audit(self.data))
        args["arguments"] = {}
        self.assertTrue(dispatch(events[3])["result"]["isError"])


if __name__ == "__main__":
    unittest.main()

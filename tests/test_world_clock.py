import importlib.util, os, pathlib, tempfile, unittest
from datetime import datetime
from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_loader("wc", loader=None)
src = pathlib.Path(__file__).parent.parent / "omarchy-world-clock"
wc = importlib.util.module_from_spec(spec)
exec(compile(src.read_text(), str(src), "exec"), wc.__dict__)


class TestWorldClock(unittest.TestCase):
    def test_defaults_winter(self):
        noon = datetime(2026, 12, 24, 12, tzinfo=ZoneInfo("UTC"))
        snap = wc.snapshot(now=noon, cfg=dict(wc.DEFAULTS))
        self.assertEqual(
            snap["bar"],
            "Bangalore 17:30  ·  Dublin 12:00  ·  New York 07:00",
        )
        self.assertFalse(snap["showSeconds"])

    def test_toronto_and_dst(self):
        cfg = {"hour12": True, "showSeconds": True, "zones": [
            {"zone": "America/Toronto", "label": "Toronto"},
            {"zone": "Europe/Dublin", "label": "Dublin"}]}
        july = datetime(2026, 7, 1, 12, tzinfo=ZoneInfo("UTC"))
        snap = wc.snapshot(now=july, cfg=cfg)
        self.assertEqual([c["time"] for c in snap["clocks"]],
                         ["08:00:00 AM", "01:00:00 PM"])
        self.assertTrue(snap["showSeconds"])

    def test_load_config_malformed_and_empty_zone(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "config.json")
            for payload in ("[]", "null", '{"zones": 42}', '{"zones": [{"zone": ""}]}'):
                with open(p, "w") as f:
                    f.write(payload)
                cfg = wc.load_config(p)
                self.assertEqual(len(cfg["zones"]), 3)
                self.assertIsNot(cfg["zones"], wc.DEFAULTS["zones"])


if __name__ == "__main__":
    unittest.main()

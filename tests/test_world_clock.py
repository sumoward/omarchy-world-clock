import importlib.util, os, pathlib, tempfile, unittest
import json
import subprocess
import sys
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_loader("wc", loader=None)
src = pathlib.Path(__file__).parent.parent / "omarchy-world-clock"
wc = importlib.util.module_from_spec(spec)
exec(compile(src.read_text(), str(src), "exec"), wc.__dict__)


class TestWorldClock(unittest.TestCase):
    def load_config(self, raw):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "config.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            return wc.load_config(path)

    def test_defaults_winter(self):
        noon = datetime(2026, 12, 24, 12, tzinfo=ZoneInfo("UTC"))
        snap = wc.snapshot(now=noon, cfg=dict(wc.DEFAULTS))
        self.assertEqual(
            snap["bar"],
            "Bangalore 17:30  ·  Dublin 12:00  ·  New York 07:00",
        )
        self.assertFalse(snap["showSeconds"])

    def test_bar_style_defaults_and_validation(self):
        self.assertEqual(self.load_config({})["barStyle"], "auto")
        for value, expected in (("auto", "auto"), ("full", "full"), ("compact", "compact"),
                                ("invalid", "auto"), ("", "auto"), (None, "auto"),
                                (False, "auto"), (["compact"], "auto")):
            with self.subTest(value=value):
                cfg = self.load_config({"barStyle": value})
                self.assertEqual(cfg["barStyle"], expected)
                self.assertEqual(wc.snapshot(cfg=cfg)["barStyle"], expected)
                self.assertEqual(wc.snapshot(cfg={**cfg, "barStyle": value})["barStyle"],
                                 expected)

    def test_bar_compact_default_cities(self):
        noon = datetime(2026, 12, 24, 12, 0, 9, tzinfo=ZoneInfo("UTC"))
        for show_seconds, expected in (
            (False, "Ban 17:30 · Dub 12:00 · NY 07:00"),
            (True, "Ban 17:30:09 · Dub 12:00:09 · NY 07:00:09"),
        ):
            with self.subTest(show_seconds=show_seconds):
                cfg = self.load_config({"showSeconds": show_seconds})
                self.assertEqual(wc.snapshot(now=noon, cfg=cfg)["barCompact"], expected)

    def test_bar_compact_uses_short_label_overrides(self):
        noon = datetime(2026, 12, 24, 12, tzinfo=ZoneInfo("UTC"))
        cfg = self.load_config({"barStyle": "compact", "zones": [
            {"zone": "UTC", "label": "Original Name", "shortLabel": "  OverrideExtra  "},
            {"zone": "UTC", "label": "UTC", "shortLabel": "  "},
            {"zone": "UTC", "label": "Rio de Janeiro City", "shortLabel": 123},
        ]})
        snap = wc.snapshot(now=noon, cfg=cfg)
        self.assertEqual(snap["barStyle"], "compact")
        self.assertEqual(snap["barCompact"], "Override 12:00 · UTC 12:00 · RDJ 12:00")
        self.assertEqual(snap["bar"], "Original Name 12:00  ·  UTC 12:00  ·  Rio de Janeiro City 12:00")
        self.assertEqual([clock["label"] for clock in snap["clocks"]],
                         ["Original Name", "UTC", "Rio de Janeiro City"])
        self.assertIn("Original Name: 12:00", snap["tooltip"])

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

    def test_config_accepts_only_boolean_options(self):
        for value, expected in ((True, True), (False, False), ("false", False),
                                ("0", False), (1, False), (None, False)):
            with self.subTest(value=value):
                cfg = self.load_config({"hour12": value, "showSeconds": value})
                self.assertIs(cfg["hour12"], expected)
                self.assertIs(cfg["showSeconds"], expected)

    def test_config_normalizes_zones_and_labels(self):
        cfg = self.load_config({"zones": [
            {"zone": " Europe/Dublin ", "label": " Dublin "},
            {"zone": "  America/Toronto  ", "label": "  "},
            {"zone": "Asia/Kolkata", "label": 42},
            {"zone": "UTC", "label": "  abcdefghijklmnopqrstuvwxyz  "},
            {"zone": "  Not/A_Zone  "},
        ]})
        self.assertEqual(cfg["zones"], [
            {"zone": "Europe/Dublin", "label": "Dublin"},
            {"zone": "America/Toronto", "label": "America/Toronto"},
            {"zone": "Asia/Kolkata", "label": "Asia/Kolkata"},
            {"zone": "UTC", "label": "abcdefghijklmnopqrstuvwx"},
        ])

    def test_config_path_requires_absolute_xdg(self):
        for xdg, base in ((None, "/home/clock/.config"), ("", "/home/clock/.config"),
                          ("relative", "/home/clock/.config"), ("/custom", "/custom")):
            with self.subTest(xdg=xdg):
                env = {"HOME": "/home/clock"}
                if xdg is not None:
                    env["XDG_CONFIG_HOME"] = xdg
                with patch.dict(os.environ, env, clear=True):
                    self.assertEqual(wc.config_path(),
                                     base + "/omarchy-world-clock/config.json")

    def test_snapshot_config_path_abbreviates_only_home_directory(self):
        for xdg, base in (("", "~/.config"), ("/home/clock/custom", "~/custom"),
                          ("/home/clock-other/custom", "/home/clock-other/custom")):
            with self.subTest(xdg=xdg):
                with patch.dict(os.environ, {"HOME": "/home/clock", "XDG_CONFIG_HOME": xdg}):
                    snap = wc.snapshot(cfg=dict(wc.DEFAULTS))
                self.assertEqual(snap["configPath"],
                                 base + "/omarchy-world-clock/config.json")

    def test_invalid_theme_falls_back_to_auto_and_displays_dark(self):
        cfg = self.load_config({"theme": "invalid"})
        self.assertEqual(cfg["theme"], "auto")
        self.assertEqual(wc.snapshot(cfg=cfg)["theme"], "dark")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "HOME": d, "XDG_CONFIG_HOME": ""}
            cli = [sys.executable, str(src)]
            status = subprocess.run([*cli, "status", "--json"], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(status.returncode, 0, status.stderr)
            self.assertEqual(len(json.loads(status.stdout)["clocks"]), 3)
            config = subprocess.run([*cli, "config-path"], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(config.returncode, 0, config.stderr)
            self.assertEqual(config.stdout.strip(),
                             f"{d}/.config/omarchy-world-clock/config.json")
            invalid = subprocess.run([*cli, "invalid"], env=env,
                                     capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 1)
            self.assertIn("usage:", invalid.stderr)

    def test_national_colour_defaults_and_wcag_aa_contrast(self):
        cfg = self.load_config({"theme": "light", "zones": [
            {"zone": "Asia/Kolkata", "label": "Bangalore"},
            {"zone": "Europe/Dublin", "label": "Dublin"},
            {"zone": "America/New_York", "label": "New York"},
            {"zone": "America/Toronto", "label": "Toronto"},
        ]})
        snap_light = wc.snapshot(cfg=cfg)
        snap_dark = wc.snapshot(cfg={**cfg, "theme": "dark"})
        self.assertEqual(len({c["color"] for c in snap_light["clocks"]}), 4)
        self.assertEqual(len({c["color"] for c in snap_dark["clocks"]}), 4)
        self.assertEqual(snap_light["clocks"][0]["color"], "#B34700")
        self.assertEqual(snap_dark["clocks"][0]["color"], "#FF9933")
        self.assertEqual(snap_light["clocks"][1]["color"], "#0C7038")
        self.assertEqual(snap_dark["clocks"][1]["color"], "#4ADE80")
        for light_hex, dark_hex in wc.all_national_colour_pairs():
            self.assertGreaterEqual(wc.contrast_ratio(light_hex, "#FFF1E5"), 4.5, light_hex)
            self.assertGreaterEqual(wc.contrast_ratio(dark_hex, "#1A1817"), 4.5, dark_hex)

    def test_custom_color_override_validation_and_contrast_adaptation(self):
        cfg = self.load_config({"theme": "dark", "zones": [
            {"zone": "Europe/Dublin", "label": "Dublin", "color": "#6d28d9"},
            {"zone": "UTC", "label": "UTC", "color": "not-hex"},
            {"zone": "Asia/Tokyo", "label": "Tokyo", "color": "#000"},
        ]})
        self.assertEqual(cfg["zones"][0]["color"], "#6D28D9")
        self.assertNotIn("color", cfg["zones"][1])
        self.assertEqual(cfg["zones"][2]["color"], "#000000")
        snap = wc.snapshot(cfg=cfg)
        self.assertGreaterEqual(wc.contrast_ratio(snap["clocks"][2]["color"], "#1A1817"), 4.5)
        self.assertGreaterEqual(wc.contrast_ratio(wc.adapt_color_for_theme("#FFFF00", False), "#FFF1E5"), 4.5)
        qml = (pathlib.Path(__file__).parent.parent / "WorldClock.qml").read_text(encoding="utf-8")
        self.assertIn("modelData.color", qml)


if __name__ == "__main__":
    unittest.main()

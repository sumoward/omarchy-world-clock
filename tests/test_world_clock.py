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

    def assert_readable_colors(self, light, dark):
        def luminance(color):
            channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
            return sum(weight * (value / 12.92 if value <= 0.04045
                                 else ((value + 0.055) / 1.055) ** 2.4)
                       for weight, value in zip((0.2126, 0.7152, 0.0722), channels))

        for color, paper in ((light, "#fff1e5"), (dark, "#1a1817")):
            self.assertRegex(color, r"^#[0-9a-f]{6}$")
            darker, lighter = sorted((luminance(color), luminance(paper)))
            self.assertGreaterEqual((lighter + 0.05) / (darker + 0.05), 4.5,
                                    f"{color} on {paper}")

    def clock_with_color(self, theme="auto", **settings):
        cfg = self.load_config({"theme": theme, "zones": [
            {"zone": "Europe/Dublin", **settings}]})
        return wc.snapshot(cfg=cfg)["clocks"][0]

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

    def test_national_default_colors_in_each_theme(self):
        zones = [*wc.DEFAULTS["zones"], {"zone": "America/Toronto", "label": "Toronto"}]
        expected = [("#b55200", "#ff9933"), ("#0e6b38", "#34d378"),
                    ("#1b4d89", "#6da4f5"), ("#b81d24", "#ff6b6b")]
        for theme, active in (("light", 0), ("dark", 1), ("auto", 1)):
            with self.subTest(theme=theme):
                cfg = self.load_config({"theme": theme, "zones": zones})
                clocks = wc.snapshot(cfg=cfg)["clocks"]
                self.assertEqual([(c["colorLight"], c["colorDark"]) for c in clocks], expected)
                self.assertEqual([c["color"] for c in clocks], [pair[active] for pair in expected])

    def test_unmapped_zone_color_is_stable_and_readable(self):
        name = "Pacific/Chatham"
        self.assertNotIn(name, wc.NATIONAL_COLORS)
        first = self.clock_with_color(theme="light", zone=name, label="Chatham")
        second = self.clock_with_color(theme="dark", zone=name, label="Chatham Islands")
        pair = first["colorLight"], first["colorDark"]
        self.assertIn(pair, wc.FALLBACK_COLORS)
        self.assertEqual(pair, (second["colorLight"], second["colorDark"]))
        self.assertEqual((first["color"], second["color"]), pair)
        self.assert_readable_colors(*pair)

    def test_builtin_color_contrast(self):
        for source in (wc.NATIONAL_COLORS.values(), wc.COLOR_PRESETS.values(), wc.FALLBACK_COLORS):
            for light, dark in source:
                with self.subTest(light=light, dark=dark):
                    self.assert_readable_colors(light, dark)

    def test_single_hex_color_is_normalized(self):
        for value in (" #0F0 ", "#00FF00"):
            with self.subTest(value=value):
                clock = self.clock_with_color(color=value)
                self.assertEqual(clock["colorDark"], "#00ff00")
                self.assertEqual(clock["color"], "#00ff00")
                self.assert_readable_colors(clock["colorLight"], clock["colorDark"])

    def test_per_theme_color_overrides(self):
        override = {"light": "#123", "dark": "#ABC"}
        for theme, expected in (("light", "#112233"), ("dark", "#aabbcc")):
            with self.subTest(theme=theme):
                clock = self.clock_with_color(theme=theme, color=override)
                self.assertEqual((clock["colorLight"], clock["colorDark"]), ("#112233", "#aabbcc"))
                self.assertEqual(clock["color"], expected)

    def test_named_color_and_colour_alias(self):
        clock = self.clock_with_color(colour="  JaPaN  ")
        self.assertEqual((clock["colorLight"], clock["colorDark"]), ("#b00841", "#ff7096"))
        clock = self.clock_with_color(color="ft-teal", colour="japan")
        self.assertEqual((clock["colorLight"], clock["colorDark"]), ("#0d7680", "#4db6c0"))

    def test_auto_and_invalid_colors_use_national_default(self):
        for value in ("auto", "  AUTO ", "", "unknown", "#12", "#ggg", "#11223344",
                      None, 123, [], {}):
            with self.subTest(value=value):
                clock = self.clock_with_color(color=value)
                self.assertEqual((clock["colorLight"], clock["colorDark"]), ("#0e6b38", "#34d378"))

    def test_missing_or_invalid_theme_color_uses_national_default_on_that_side(self):
        for value, expected in (
            ({"light": "#123"}, ("#112233", "#34d378")),
            ({"light": "canada", "dark": "#abc"}, ("#0e6b38", "#aabbcc")),
            ({"light": "#123", "dark": []}, ("#112233", "#34d378")),
        ):
            with self.subTest(value=value):
                clock = self.clock_with_color(color=value)
                self.assertEqual((clock["colorLight"], clock["colorDark"]), expected)

    def test_low_contrast_overrides_are_adjusted_on_either_theme(self):
        for value in ("#777", {"light": "#fff1e5", "dark": "#1a1817"}):
            with self.subTest(value=value):
                clock = self.clock_with_color(color=value)
                light, dark = clock["colorLight"], clock["colorDark"]
                originals = ("#777777", "#777777") if isinstance(value, str) else tuple(value.values())
                self.assertNotEqual(light, originals[0])
                self.assertNotEqual(dark, originals[1])
                self.assert_readable_colors(light, dark)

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


if __name__ == "__main__":
    unittest.main()

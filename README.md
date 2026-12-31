# World Clock for Omarchy

QML bar widget + FT panel, stdlib Python helper, manifest sumoward.world-clock.

Defaults: **Bangalore** (Asia/Kolkata), **Dublin** (Europe/Dublin), **New York** (America/New_York). Configure the zone list (including swapping New York for Toronto), labels, 12/24-hour format, seconds, and theme.

Financial Times look: salmon paper, ink, claret header rule, and serif type, with a dark variant. Popup times and row accents default to national colours where available.

## Install / try
```sh
omarchy plugin add https://github.com/sumoward/omarchy-world-clock.git --enable
```

Tests: `python3 -m unittest discover -s tests`.

## Configure
The `barStyle` setting defaults to `auto`: the bar uses the full label when it fits, then tries a compact label and elides it if needed. Set `full` or `compact` to always use that format. Each zone can set an optional `shortLabel` (up to 8 characters) for the compact bar. The tooltip and popup still show the full city names and times.

Override any popup row's colour with `zones[].color` (or `colour`): choose a hex colour, a light/dark pair, or a named preset. Colours are kept readable on both themes.

See [docs/configure.md](docs/configure.md).

## Publish
Push repo, file omacom/omarchy-plugin-marketplace submission issue. Nothing published without Brian's approval.

## Licence

World Clock family: [VS Code](https://github.com/sumoward/world-clock-vscode) · [JetBrains](https://github.com/sumoward/world-clock-jetbrains) · [Herdr](https://github.com/sumoward/world-clock-herdr) · [Chrome](https://github.com/sumoward/world-clock-chrome) · [Omarchy](https://github.com/sumoward/omarchy-world-clock).

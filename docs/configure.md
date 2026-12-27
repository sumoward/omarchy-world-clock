# Configure

Copy [`config.default.json`](../config.default.json) to `~/.config/omarchy-world-clock/config.json` and edit it. If `XDG_CONFIG_HOME` is set to an absolute path, use it instead of `~/.config`.

- `zones`: ordered list of labels and IANA time zones. An empty list restores the defaults: Bangalore (`Asia/Kolkata`), Dublin (`Europe/Dublin`), and New York (`America/New_York`). To switch New York to Toronto, edit that entry's zone to `America/Toronto` and its label to `Toronto`.
- `zones[].shortLabel`: optional abbreviation for the compact bar, for example `"shortLabel": "BLR"`. Leading and trailing whitespace is removed and the value is limited to 8 characters. Without an override, the compact bar uses up to three initials for a multi-word label (New York → NY) or the first three characters of a single word (Bangalore → Ban).
- `zones[].color` (or `colour`): optional override for the popup time and its accent. By default (`"auto"`), mapped regions use national colours and unmapped zones get a stable accent from a Financial Times-style palette. Use a hex colour (`"#RGB"` or `"#RRGGBB"`), separate hex colours (`{"light": "#1b4d89", "dark": "#6da4f5"}`), or a case-insensitive preset: `india`, `ireland`, `usa`, `canada`, `uk`, `japan`, `australia`, `france`, `germany`, `ft-claret`, or `ft-teal`. If both spellings are present, `color` wins. Hex colours are adjusted if needed for readable contrast; a missing or invalid value uses the default for that theme.
- `hour12` and `showSeconds`: JSON booleans (both default to `false`).
- `barStyle`: `auto` (default) uses the full label when it fits, then the compact label, then elides the compact label if necessary. `full` and `compact` force their respective formats without elision. The tooltip and popup show full labels and times in every mode.
- `theme`: `auto` (resolves to `dark`), `light`, or `dark`.

The IANA time zone database handles DST automatically.

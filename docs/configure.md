# Configure

Copy [`config.default.json`](../config.default.json) to `~/.config/omarchy-world-clock/config.json` and edit it. If `XDG_CONFIG_HOME` is set to an absolute path, use it instead of `~/.config`.

- `zones`: ordered list of labels and IANA time zones. An empty list restores the defaults: Bangalore (`Asia/Kolkata`), Dublin (`Europe/Dublin`), and New York (`America/New_York`). To switch New York to Toronto, edit that entry's zone to `America/Toronto` and its label to `Toronto`.
- `hour12` and `showSeconds`: JSON booleans (both default to `false`).
- `theme`: `auto` (resolves to `dark`), `light`, or `dark`.

The IANA time zone database handles DST automatically. Day = claret, night = teal.

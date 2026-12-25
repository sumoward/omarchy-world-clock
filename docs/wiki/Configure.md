# Configure

Copy [`config.default.json`](https://github.com/sumoward/omarchy-world-clock/blob/main/config.default.json) to `~/.config/omarchy-world-clock/config.json` and edit it. If `XDG_CONFIG_HOME` is set to an absolute path, use it instead of `~/.config`.

- `zones`: ordered list of `label` and IANA `zone` pairs. Entries with an invalid zone are skipped; if none remain, the defaults are used: Bangalore (`Asia/Kolkata`), Dublin (`Europe/Dublin`) and New York (`America/New_York`). For Toronto, set the zone to `America/Toronto` and the label to `Toronto`. A missing label shows the zone name; labels are cut to 24 characters.
- `hour12` and `showSeconds`: JSON booleans (both default to `false`).
- `theme`: `auto` (resolves to `dark`), `light`, or `dark`.

DST is handled automatically. In the panel, times from 07:00 to 18:59 local are claret, others teal.

[Home](Home) · [Install](Install) · [Configure](Configure) · [Publish](Publish)

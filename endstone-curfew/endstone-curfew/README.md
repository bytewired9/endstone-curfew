# Endstone Curfew

A per-player, real-world, recurring curfew plugin for Endstone. Each player sets their own curfew in real clock time (with a timezone). As curfew approaches they get reminders at **15 minutes**, **5 minutes**, and **10 seconds**; at curfew start they're temp-banned until the curfew ends and kicked with a friendly message. The ban lifts itself automatically, and the whole thing repeats **daily**.



## Commands

| Command | What it does |
|---|---|
| `/curfew <start24> <end24> <tzcode>` | Set your recurring curfew. All three args required. |
| `/curfew end` | Clear your curfew and lift any active curfew ban on you. |
| `/afk` | Bypass your curfew until you move (for stepping away from the keyboard). |

### `/curfew` details

- **start24 / end24** — 24-hour times. Accepts `HH` or `HHMM`: `22`, `2200`, `6`, `0600` all work.
- **tzcode** — a 3–4 letter timezone code, e.g. `CST`, `EST`, `PST`, `CET`, `CEST`, `GMT`, `JST`, `AEST`.
- **Overnight windows work.** `/curfew 2200 0600 CST` means 10 PM → 6 AM the next morning; the plugin handles the midnight crossing.

Examples:
```
/curfew 2200 0600 CST    # 10 PM – 6 AM Central, recurring nightly
/curfew 23 7 GMT         # 11 PM – 7 AM GMT
/curfew end              # cancel my curfew
```

### How timezone codes are resolved

A code like `CST` could be **US Central, China Standard, and Cuba Standard** all at once (44 IANA zones report "CST" at some point in the year). To pick the right one, the plugin **geolocates the player's connection IP** and matches the code to their region:

- A player connecting from the US who types `CST` → resolved to `America/Chicago`.
- A player connecting from China who types `CST` → resolved to `Asia/Shanghai`.
- Type a code that doesn't match your location (e.g. `JST` from a US IP) → rejected with a hint.

Internally the resolved **IANA zone** is stored, which keeps daylight saving automatic. The confirmation message shows the plain IANA name (e.g. `America/Chicago`).

**Geolocation** uses `ip-api.com` by default (free, no API key). If your server blocks outbound HTTP, resolution falls back to a sensible default region per code. Change or disable the endpoint via `geo_ip_endpoint` in `config.toml`.

### `/afk`

Sets an AFK bypass and records your current block position. While AFK, curfew won't ban you. The moment you move to a **different block**, the bypass ends automatically. Small camera/head movement doesn't count — it's tracked by block coordinates.

## How enforcement works

- A watcher runs about once per second and checks every online player against their own curfew window in their own timezone.
- Approaching curfew, it fires the three reminders once each (15m / 5m / 10s).
- At curfew start, unless the player is AFK-bypassing, it adds a ban that **expires exactly at the curfew end time** and kicks them. Because the ban has an expiry, they can rejoin on their own once curfew ends.
- Everything is recurring: the window is recomputed each day, and reminders re-arm after each cycle.

## Config

```toml
# Endpoint used to geolocate a player's IP for timezone codes. Must contain '{ip}'.
geo_ip_endpoint = "http://ip-api.com/json/{ip}?fields=status,timezone,countryCode"

# Per-player curfews, written automatically by UUID. You set these in-game.
[curfews]
```

## Install

1. Drop `endstone_curfew-1.0.0-py3-none-any.whl` into your server's `plugins/` folder.
2. Restart. Endstone installs the wheel (including its `tzdata` dependency) and loads the plugin.

Requires Endstone (Python 3.10+). Uses only the standard library plus `tzdata` (bundled as a dependency) so timezones work on Windows as well as Linux.

**Network note:** to disambiguate 3-letter timezone codes, the server makes an outbound HTTP request to `ip-api.com` when a player runs `/curfew`. If outbound HTTP is blocked, the plugin still works but falls back to a default region per code. No request is made for `/curfew end`, `/afk`, or during normal enforcement.

## Notes / design choices

- **Curfew is per-player.** Each `/curfew` sets it for whoever runs the command — no global curfew — so different players can each have their own bedtime.
- **`/afk` drops the instant you change block**, so you can't set AFK and keep playing.
- The reminder resolution is ~1 second, so the "10 seconds" reminder lands within a second of the mark.
- The kick/ban screen message is plain text (no colour codes); in-chat messages use colour.

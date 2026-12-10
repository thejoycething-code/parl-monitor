# In-country routes for geo-blocked parliament sites

**Rule (Chris, 10 December 2026, project instructions):** a geographic
(country-only) block on a public parliamentary site may be routed around with a
VPN or proxy in that country. It does not extend to bot checks, CAPTCHAs, WAF
challenges, logins or IP blocks aimed at us. Free routes first; Chris decides
any spending.

## How a host qualifies

`tools/geo_probe.py` asks each host in `config/geo_probe_hosts.tsv` once from
three places: our own connection (UK), a Tor exit in the UK (same country,
different address), and a Tor exit in the host's own country. Verdicts:

| verdict | meaning | action |
|---|---|---|
| geo | UK and UK exit refused; home exit got a real page, no challenge | route it |
| ip-block | UK exit answered, our address did not | left alone |
| challenge | a challenge page on any route | left alone |
| open | answers us directly now | nothing needed |
| down-everywhere | home exit failed too | recheck later; may need another in-country route |

Only "geo" hosts go into `config/geo_routes.yaml` (a host covers its
subdomains). Anything that shows a challenge through the route later is a
refusal like any other: the fetcher records the gap and stops.

## The route

- `tools/geo_tor.sh` runs one Tor per country (`ExitNodes {cc}`,
  `StrictNodes 1`, data in `~/pm-tor/<cc>`): SocksPort 9150+i, HTTPTunnelPort
  9250+i, i = ar 0, us 1, mx 2, it 3, es 4, ca 5, au 6, ve 7, ni 8, gb 9.
  Argentina's (9150/9250) is shared with the HCDN collector.
- `tools/mini_run.sh` runs `geo_tor.sh ensure` before every job and exports
  `GEO_PROXY_<CC>=127.0.0.1:<HTTPTunnelPort>` for each exit that is up.
  `GEO_ROUTES=0` in `~/runner/settings` turns it off.
- `src/http.py` sends a routed host's requests through that proxy with
  CONNECT (TLS end to end, verified against the real host); same honest
  User-Agent, throttle, retry and raw archive. Without the variable the host
  is asked directly, as before.
- ffmpeg, curl and yt-dlp children: `ffmpeg_env(url=...)` adds the proxy as
  `http_proxy`/`https_proxy` for a routed URL.
- Tor is slow (a few seconds a request) and its exits change; keep requests
  at the normal per-host pace. Where a country has no Tor exits, the
  fallback is GitHub's US runners (US hosts only, minutes permitting) or a
  paid in-country VPN, which needs Chris's go.

## Probe results

See the table below, updated each probe run.

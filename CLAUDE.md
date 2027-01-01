# CLAUDE.md — Pulse (Streamlit swing-trade dashboard)

Read this first. Then find code through **CODEMAP.md** (sections, functions, line numbers) and read only the lines you
need (`grep -n`, `sed -n 'A,Bp'`) — never whole files.

## Project
- Pulse is a Streamlit market / swing-trade dashboard, live on Streamlit Community Cloud from this public repo. The
  owner uploads changed files by hand through the GitHub web page.
- Modules: `app.py` (UI and pages), `backend.py` (storage, logins, profiles, demo accounts, bots, monitor, mail),
  `engine.py` (indicators, patterns, strategies, bot rules, backtests, valuation), `mock_data.py` (Yahoo / SEC /
  FINRA data with cache, sample data offline), `chart.py` (components, browser backup, Long Term charts), `macro.py`,
  `econ.py` (Macro & Economic Data, v5.21–5.25),
  `worker.py` (24/7 worker for a PC / VPS), `broker.py`, `connect.py` (users' own accounts, v5.76 / v5.77), `users_bot.py` (bot for
  their demo accounts, GitHub Action, v5.77), `dip_watch.py` (v5.79), `ai_help.py` (Pulse AI, v5.59). Components: `pulse_chart/`,
  `pulse_list/`, `pulse_macro/`.
- Streamlit Cloud runs Python 3.11: no nested same-quote f-strings, no backslashes or comments inside f-string
  expressions.

## Conventions
- Code comments Turkish (some German), UI texts English, README with a German "Neu in vX.Y" section on top.
- Answer the owner in his language (German or Turkish).
- Versions stay in sync: APP / ENGINE / DATA / CHART / UI / BACKEND / MACRO / ECON / WORKER / BROKER `_VERSION` and
  `<meta name="pulse-ui">` in `pulse_chart/index.html`. The `pulse-macro` and `pulse-list` metas change only when
  those files change.
- New code lines at most ~140 characters.
- Each version delivers: the changed files (`pulse_chart/index.html` as `pulse_chart_index.html`), `README.md`, a zip
  with the full folder structure, a preview image and a short summary.
- After changing code run `python tools/codemap.py` so CODEMAP.md stays correct.
- Claude's sandbox may refuse shell commands on `app.py` and `README_1.md` (a privacy guard: they hold an e-mail
  address). Then read them with the Read tool, edit with Edit, and update the app.py part of CODEMAP.md by shifting
  line numbers for the lines you added (v5.16 did it that way).

## Fixed UI rules (owner's decisions)
- Black background.
- Pulse AI (v5.59, owner): sidebar card "New to the market?" + button `ai_tog` (Ask Pulse AI) under the IBKR card opens
  `ai_panel()` — an `@st.fragment` called at the end of `main()`, container `ai_panel` fixed right of the sidebar
  (`--ai-left` set by `_AI_JS`; ≥ 1100 px the page gets `padding-left:380px`, ≤ 760 px full screen). Panel: "Looking at:"
  chip (`_ai_looking`), Simple / Detailed (`seg` key `ai_lvl`), history, page chips (`_ai_chips`, pills `ai_chip`), chat
  input `ai_in`, footer with the daily limit (`AI_LIMIT` = 20 AI answers per user; glossary answers do not count) and
  "Educational only – not investment advice". No "?" icons — the owner wants ✦ Explain text buttons (`ai_explain`,
  keys `aix_*`, tertiary + `:material/auto_awesome:`). Pages report what they show via `ai_note(key, text)`; `main()`
  clears `ss["_ai_notes"]` each full run. Bot knowledge comes from `en.strat_info` (+ Pairs / Rotation texts,
  `AI_BOT_RULES`) — keep it in sync when bot rules change. v5.60: `H()` also records each card's text
  (`_ai_cap_add`, only while `ss["_ai_cap"]` is set — `main()` sets it right before the page and clears it before the
  footer; `ai_panel` clears it too) into `ss["_ai_seen"]`; `_ai_screen(q, level)` picks the cards that match the question
  (`_ai_words`, `_AI_SYN` maps Turkish / German words to the English card texts) — so new cards built with `H()` are seen
  automatically; charts and `st.dataframe` are not. `ai_help.ask`: Gemini → Groq → OpenRouter (keys
  `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` from secrets → env), cooldown per provider on 429 / 401 / 5xx,
  bad models skipped, glossary fallback, 6-h answer cache; state via `globals().get` (reload-safe). Never log or show keys;
  only the owner sees provider status in the footer. The AI never gives buy / sell advice (system prompt).
- Keyboard (owner's decision, v5.16 / v5.18): click-only dropdowns are the Markets filters — Top Movers "All
  markets", "All sizes", "Any volume", "Candle interval" — and since v5.18 the Short Interest "Symbol" select on Long
  Term (keys in `chart.NOKBD_KEYS`; inner input readonly, inputmode="none", pointer-events: none; a tap on the field
  opens the list). Every other select / search / input field keeps normal typing (Company, asset search …). Newer
  Streamlit renders `st.selectbox` as a React-Aria combobox, so target widgets by their `st-key-<key>` class.
  Since v5.29 also click-only: Valuation model (`vt_*`), Quarterly Results (`qm_*`, `qr_*`, `qs_*`), Demo account
  select (`demo_acc`) and account settings (`mng_ccy_*`, `mng_start_*`); a `NOKBD_KEYS` entry ending in `*` matches a
  key prefix.
- Forex & News (v5.18): left column 3–4 big top-story cards (`md.get_forex_news()["top"]`, chosen by `_top_pick`:
  market-moving words + recency ≤ 36 h + image, one per category where possible; never invented), right column the
  remaining headlines (up to 30) in a card that stretches to the left column's height and scrolls inside
  (`.st-key-fx_news_row`, list key `fx_news_list` with `contain:size`). News category "Markets" = Wall Street / Big
  Tech / AI. Same pattern for the FX Pairs card next to the Forex chart (v5.20: keys `fx_pairs` / `fx_pairs_list`,
  row found via `[data-testid="stHorizontalBlock"]:has(.st-key-fx_pairs)`).
- Long Term (v5.16): left column Semiconductors + VIX, right column Short Interest; both end at the same height (CSS
  on `.st-key-lt_row`). Short-interest dates FINRA does not return are estimated (`engine.si_fill`: `SI_BASE` anchor
  curves for SPY/QQQ/IWM/DIA/NVDA/AAPL/MSFT/TSLA/META/AMZN, else volume × share count; scaled to the latest real
  report), drawn lighter and marked "≈ estimate"; they are never stored and never used for the KPI tiles. Clicking a
  year opens its 24 record dates.
- Long Term (v5.17): Fear & Greed and History are equal-height cards (`.st-key-lt_fg_row`), each ending with a Buffett
  quote box (`_quote_box`, yellow left accent) at exactly the same height; a third quote card (`render_lt_quote`,
  key `lt_quote`) closes the right column under Short Interest. Quote texts live in `mock_data` (`_FG_QUOTE`,
  `LT_QUOTE_RULE1`, `LT_QUOTE_LEVERAGE`). The app's CSS has no `--panel` / `--acc` variables: use literal colors or
  `var(--x, #fallback)`. Streamlit gives markdown blocks `margin-bottom:-1rem` — reset it when a card ends with H().
- Markets → Macro & Economic Data (v5.21, owner's focus since v5.24): directly under the Global Macro map / Top 10,
  inside the same frame (`_econ_section()` after `macro_live()`). Topics (v5.24: 3, v5.30: 5 at the owner's request) —
  Banking & Finance · Consumer · Labor Market · Economic Growth · Trade & Capital Flows — as pill buttons (inactive `#2A2A2E` with light text, active `#FFFFFF` with black text), sub-pills per chart,
  timeframe buttons 1Y · 5Y · 10Y · All bottom left (disabled for country comparisons). No dropdowns. Definitions
  (`TOPICS`, `CHARTS`, TradingView colours, `need` = sources a chart depends on) live in `econ.py`; the HTML/JS is
  `chart._ECON_HTML` (`econ_html`), embedded with `st.iframe` (fallback `components.html`), height `ECON_H`; selection
  client-side (localStorage `pulse-econ-1`). While `ec.is_loading()` the section is a fragment (`econ_poll`,
  `run_every=6`) that calls `st.rerun()` once loading ends.
- Quotes (v5.61, owner): `md.get_quotes` = Yahoo first; symbols Yahoo does not return go to a second real source
  BEFORE sample data — crypto `binance_daily` (`data-api.binance.vision`, no key, `X-USD` → `XUSDT`), US stocks / ETFs
  `finnhub_quote` (`FINNHUB_API_KEY`, header `X-Finnhub-Token`), max `ALT_MAX` = 12 per call, gates `binance` /
  `finnhub_q`; such quotes carry `via`. `md.price_check(t)` (60 s cache) feeds Pulse AI's "Price check" line. Owner
  decided: no onvista (no public API) and no Polymarket.
- Data sources (only what answers Streamlit Cloud; FRED times out and the IMF DataMapper is blocked there — do not use
  them): OECD KEI monthly (`o:MEASURE:AREA[:yoy|mom|diff]`, measures IR3TIB IRLT UNEMP EMP H_EARN TOVM CCICP, areas
  USA EA20 CHN DEU GBR ITA JPN, one request), BLS API v1 without key (`l:SERIES`, POST, 10 years; DBnomics BLS mirror
  as fallback; retried at most hourly — daily quota), FRED mirror (`g:SERIES`, v5.25: GitHub Action
  `.github/workflows/econ-data.yml` runs `tools/fetch_us_data.py` every 6 h and force-pushes `econ_us.json` to the
  branch `data` — never to main; the app reads it from raw.githubusercontent.com; add FRED series there, not in the
  app), BEA API (`a:CODE`, NIPA T20600 monthly; optional fallback with the owner's free `BEA_API_KEY` secret via
  `ec.set_keys`, never logged), World Bank (lending rate; gold value = FI.RES.TOTL.CD −
  FI.RES.XGLD.CD), ECB 3M Euribor (`e:EUR3M`), macro.py payload for G20 bars. `|` chains fallbacks; `src2` / `sub2` /
  `n2` label a fallback. v5.30: the FRED mirror also carries RSAFS, T10Y2Y and ICSA (monthly averages), UNRATE,
  BOPGSTB / BOPTEXP / BOPTIMP, IEABC / IEABCG / IEABCS / IEABCPI / IEABCSI / IEAI, IIPUSNETIQ / IIPUSASSQ / IIPUSLIAQ,
  real GDP of 9 countries (heatmap fallback; China only from OECD KEI `B1GQ_Q`) and `TICEXTDEBT` (gross external debt
  scraped from the Treasury TIC tables); quarterly series are encoded with `f: "q"`; a series missing in one run keeps
  its previous values. Chart options: `stack` (stacked bars), `yagg` (10Y / All: one point per year), `neg` (colour
  below zero), `tag` (KPI label), `kind: "hm"` (GDP heatmap, `econ.heat`), refs `d:A,B` (difference). Never invented: missing → "n/a" plus the reason from the status line (`_ERR`). Snapshot
  `.pulse_data/econ_snapshot.json` (version-tagged), TTL 3 h, failed sources retry every 10 min (`RETRY_GAP`).
  Watchlist News next to it stretches to the left column's height and scrolls (`.st-key-mk_news` / `mk_news_list`).
- Markets right column (v5.26): the "Indicators" header in `render_tech` is a click-only toggle (`st.button` key
  `ind_tog`, `_toggle_ind`, state `ss["ind_open"]`, default collapsed). Collapsed: only the header with the overall
  signal; the watchlist below (`render_watchlist_compact`) gets `max_h` for all rows (62 px per row). Expanded: tiles +
  indicator rows, watchlist back to 300 px.
- One live price (owner's decision, v5.27 — "23-hour trading"): no pre-market / after-hours rows or session splits
  anywhere. `md.get_ext_quotes` returns merged live quotes (`md.live_merge`: outside the US session `last` = latest
  extended-hours trade, `change_pct` vs the previous official close; `q["live"]` = 'pre' | 'post', `ext` always None;
  window = `md.live_window`, New York time). Detail headers use `md.live_detail`; Top Movers use session `'live'`
  (`md.mv_live`, no Session switch). `ext_html` / `ext_text` / `ext_row` in app.py are empty stubs — never bring
  ☀️ / 🌙 rows back.
- Watchlist (v5.27): compact search `st.selectbox` key `wl_add` under the heading (`accept_new_options=True`, local
  `md.NAMES` list, other text resolved by `_wl_resolve` via `md.search_symbols`; normal keyboard — not in
  `chart.NOKBD_KEYS`; `_wl_pick` callback adds and clears it). Rows are `removable=True` (× right of ↑ ↓,
  `on_remove` → `_wl_set`).
- Valuation data (v5.28): SEC requests go only through `md._sec_get` (declared User-Agent `sec_ua()` — default the
  repo's GitHub no-reply alias, override with the owner's secret `SEC_USER_AGENT`; never put the owner's e-mail in
  code; ≤ 8 req/s; after an error `_sec_down()` pauses direct calls 10 min; `sec_status()` gives the reason). Fallback
  order for `get_sec_quarterly`: SEC → mirror (`sec_mirror`, branch `sec-data`, written only by
  `.github/workflows/sec-data.yml` / `tools/fetch_sec_data.py`) → Alpha Vantage (`get_av_quarterly`, owner's
  `ALPHAVANTAGE_API_KEY`); `get_revenue_breakdown`: SEC → mirror (segments exist only in SEC XBRL). Peers: empty
  multiples get a fallback (`_val_alt`, mark †) or a reason (`v["nm"]`: loss / neg. growth / neg. EBITDA) instead of
  "—". Piotroski rows always carry a value note (`engine.piotroski`).
- Logos / list selection / analyst panel (v5.29): `avatar()` shows a logo only when `md.logo_state` says it exists or
  is not checked yet (server-side probe, 7-day cache; Top Movers pre-checks with `md.logo_check`); a known-missing logo
  becomes a gradient ticker badge (`.av.avb`, v5.30 without ring) — never a broken image (Safari draws "?").
  `pulse_list` rows (v5.30): subtle blue left edge, strong left edge when selected, full blue border only while pressed
  or dragged (`.row.press`, ghost). A click on a watchlist row (Markets and Demo) opens the full Markets chart
  (`sym` + `f=chart` → `anchor("chart")` scrolls there). Analyst Ratings & Expectations = `_an_cards` (glass cards, container
  queries on `.an-wrap`); keep every data field when changing it. v5.31: the owner removed the "Estimate revisions
  (last 90 days)" card — do not bring it back; the expectations table stands alone (`.an-g2` one column).
- Valuation layout (v5.31): "Dividend Yield vs Its History" (`yield_fig`) is 430 px high; zone labels take the first
  free slot (top/bottom × left/right, ≥ 17 px apart) so they never overlap. Under the Piotroski F-Score sits a Buffett
  quote card (`.ltq-box` = Long-Term quote design, text `md.VAL_QUOTE_PRICE`, pills Price | Value). "Distance from
  Peak" (`v_uw`) has its y-axis up to +10 % with a dashed zero line.
- Dividends (v5.32): `md.get_dividends` reads first `get_history_max(t).attrs["divs"]` (same Yahoo request, `_div_map`),
  then `Ticker.dividends`; an unanswered fetch returns an empty Series with `attrs["src"]="none"` (`_degraded` → 10-min
  cache, never 6 h). `_divst_live` retries outside the 30-min `value_bundle` cache; the Defensive yield card always
  renders and states the reason when there is no chart. Yields only from real prices (`attrs["src"]=="real"`).
  `en.dividend_stats` starts the yield history after the last dividend pause > 400 days (+ one year for a full TTM,
  `y_since`); `yield_fig` leaves shorter gaps open (NaN).
  v5.33: further fallbacks in `get_dividends` — direct Yahoo chart API without yfinance (`_yh_chart_month`: range max,
  monthly closes + dividend events), then the last good copy on disk (`_div_disk`, `.pulse_data/divs/`, marked
  `attrs["stale"]` → 10-min retry). Prices for the yield history come from `md.get_yield_px` (max history → chart-API
  months → disk copy; never sample prices). `dividend_stats` accepts monthly prices (≥ 24 points over ≥ 2 years).
  Owner's rule: the Defensive "Dividend Yield vs Its History" chart must not disappear — keep these fallbacks.
  v5.34 (owner): the dividend card (`_div_card`, plot key `v_div`) sits directly under the checks panel for EVERY model
  type when the company pays a dividend (`divst.d0 > 0` or dividends in the cash flow); for Defensive always. The
  type chart (Price Cycles / Profits vs Debt, key `v_type`) follows below it.
- Smooth charts (owner, v5.35 — "like TradingView"): `pulse_chart` never sends anything to Python while panning or
  zooming (no rerun). Input handlers call `reqDraw()` (one draw per animation frame), never `draw()` directly. Price
  and pane Y ranges glide (`autoScale` eases toward the target, ~80 ms; `S.ySnap` jumps on symbol / interval change,
  fit and log toggle; manual scale is immediate). Pinch keeps the bar under the finger midpoint (`pinch.i`), one
  remaining finger continues as a pan, momentum after release (`startInertia`). Double tap = only short one-finger
  taps (lifting two pinch fingers must never count); a short two-finger tap zooms out; `dblclick` within 700 ms after
  a touch double tap is ignored. Plotly (`plot()` → `_smooth_pan`): time-axis charts `dragmode="pan"` with fixed Y,
  other charts fixed axes (no box zoom); config `doubleClick: "reset"`, no scroll zoom.
- Macro KPI line (v5.35): 5 px between the value and ▲ / ▼ (`.k .kv .up/.dn`). Valuation (v5.35): Buffett card under
  the Growth / Multiple Map (`_quote_card`, `md.VAL_QUOTE_WONDERFUL`, pills Wonderful company | Fair price); the
  Piotroski card uses the same helper. "Dividend Yield vs Its History" is 560 px high.
- Global Trading Clocks (owner, v5.36): Markets, left column directly under the Top Movers. `chart._CLOCK_HTML` is its
  own component (`_clock_component`, temp dir named by content hash, `<meta name="pulse-clock">`), called via
  `ch.world_clock(quotes)`; all hands, session status (LSE / TSE with lunch / NYSE / Xetra, regular hours, no
  holidays), countdowns, overlap footer and the Berlin-time session timeline run in the browser. Python only sends the
  index day changes (`WC_SYMS` ^FTSE ^N225 ^GSPC ^IXIC ^GDAXI via `md.get_quotes`, real values only, else "n/a") from
  the fragment `world_clock_live` (run_every 60 s) — new args never reload the iframe. Toggle bar: `st.button` key
  `wc_tog` in container `wc_open` / `wc_closed`, state `ss["show_world_clock"]` (default open), arrow ▾ / ▴ via CSS.
  No pre-market / after-hours states on the clock (v5.27 rule). v5.37 (owner: colours must be clearly visible):
  zone colours London #4D7CFF, Tokyo #9B7BFF, New York #2FA8FF, Frankfurt #19C2AE — breathing halo per sub-dial
  (`.halos` clipped to the dial, `radial-gradient(circle closest-side …)`), stronger drifting corner glows (`.zg`),
  zone-tinted faces (`face_<id>`) and a thin zone ring; only transform / opacity are animated.
  v5.38 (owner): sub-dials carry only ticks and hands — SVG flag medal above 12 and value plate below 6 sit outside
  the hands' reach; never put text on a dial again. Exactly one index per exchange: `WC_SYMS` = ^FTSE ^N225 ^GSPC
  ^GDAXI (Nasdaq removed). Times via IANA zones (`wallToUtc`, DST-safe), UTC reference in the centre. Info cards
  (`.cards`): local time + zone, OPEN / LUNCH / CLOSED / HOLIDAY, live countdown that skips weekends and holidays.
  `HOL` / `EARLY` hold the official 2026–2027 holiday and early-close calendars (NYSE, LSE, JPX, Xetra) — extend them
  for 2028. Toggle bar centred (arrow absolutely positioned), block `margin-top:-6px`. v5.39 (owner): the session
  bar timeline (rows, header, hour axis) is removed — do not bring it back; only the "Overlaps today" info line
  (`#tl .info`, computed in `drawTimeline` from the local-time spans) stays under the status line.
  v5.40 (owner): outer bezel (`.case`) is warm brushed bronze / champagne gold — coin-edge fluting, engraved hour
  notches (`.case::before`), highlight / shadow, gold inner edge (`.dial` outer shadow); no cool grey there again.
  Exception to "no text on a dial": the city name as a faint watermark (fill-opacity .32, under the hands) in the
  upper part of each sub-dial — nothing else.
  v5.41: `_clock_component(h)` is cached per content hash (`_CLOCK_H`) and declared as `pulse_clock_<hash>` — keep
  both, otherwise `st.cache_resource` serves the old component after an update and the live app shows the old clock.
  v5.42 (owner): clock larger (`.wrap` padding 16px 10px, `.case` / cards max 720 px, equal 16 px top / bottom /
  gap); toggle bar full column width, text centred, no extra margins; city names gold `#D9B877` (dial watermark
  fill-opacity .45, bar via `.st-key-wc_tog button p span`). v5.43 (owner): no sticky right column — both Markets
  columns scroll together with the page; the free space right of the clock is accepted.
  v5.44 (owner): clock centre shows Europe/Berlin time (label from Intl: CET / CEST), not UTC. Session & Liquidity
  Radar = `chart._RADAR_HTML` / `ch.session_radar()` (own component `pulse_radar_<hash>`); its JS reuses the clock's
  exchange / holiday / status code via `_SESS_JS` (sliced from `_CLOCK_HTML` between `var C = [` and the Guilloché
  comment — keep those markers). Rendered in the right Markets column only while the clock is open, in container
  `mk_radar`. v5.45 (owner): clock and radar sit in their own row (`st.columns([2.15, 1])` after the Markets
  columns) so both start at the same height; panel title "Global Session" (no "European session" wording); world
  clock of 15 cities (`CITY`, flags from flagcdn.com, sorted by UTC offset, live time, offset to the viewer, ☀ / ☾ —
  no exchange status: no verified hours / holidays for those markets). v5.47 (owner): the panel is ONLY a World Clock
  (`_RADAR_HTML`, meta pulse-radar 4): 23 cities in 4 regions (`G`), flag + country + live time + weekday + offset +
  ☀ / ☾; no phase, liquidity, "Next up" or "Today's sessions" — never repeat London / Frankfurt / New York / Tokyo there.
- Top Movers (v5.44): seg Gainers / Losers / Volume (Volume = both lists merged, sorted by rvol). v5.45 (owner):
  Quick inspect removed again — do not bring it back.
- Valuation (v5.44): `get_valuation` also has `ps` and `roe` (Yahoo info, else SEC: market cap ÷ revenue TTM, net
  income TTM ÷ equity — `equity` added to `_SEC_INSTANT` / basis items; P/S fallback EV/sales marked †). Multiples
  Comparison columns = `_PCOLS`. `peer_scatter` returns `(fig, mode)`; mode "sales" = revenue growth × P/S fallback.
  `render_analyst_panel` renders nothing when there is no analyst data.
  v5.45 (owner): never show "—", "n/a" or "—%" for a whole metric — hide it (head tiles via `raw_` lists in
  `render_value_head`, Cyclicality tiles, Multiples Comparison columns `cols_` without any value). Head tiles take
  company data first, then the peer valuation of the same symbol. `_is_fin` (sector / industry words or `_FIN_SYMS`)
  marks banks / fintechs / insurers: no EV/EBITDA, FCF yield, Debt/Equity tiles, no EV/EBITDA column, and the fair
  value drops `_FIN_DROP` methods (EV/EBITDA, EV/Sales, FCF-DCF, owner earnings, EVA) and adds P/B × ROE. Latest
  rating changes: 8 entries (`ud.head(12)` as reserve), fixed 58 px rows. Buffett "On quality" card sits centred
  (`.qmid`) right before "Forward P/E Comparison", not under the growth map.
- Valuation (v5.47, owner): `en.blend(band=4, spread=2.5)` drops methods > 4× from the price or > 2.5× from the
  weighted median of the others (`why` shown under "Left out"); `render_value_model` adds "Analyst price targets"
  (`key="target"`, weight 0.2, only with ≥ 3 analysts). Ratios and quality: raw values with fallbacks from `f`
  (OCF / net income, last buyback / dividend), rows without a value hidden, balance-sheet ratios hidden for `_is_fin`.
  Forward P/E Comparison plots only companies with a value (card hidden below 2). `_cell` shows an empty cell instead
  of "n/a" (reasons like "loss" stay). `render_revenue_mix` renders nothing without SEC segment data.
- Motion (v5.48, owner — "more life, no jank on iPad"): global CSS animates only opacity / transform. Stale elements
  stay at opacity .9 (no grey flash), `stSkeleton` shimmers, `stHorizontalBlock` / Plotly / component iframes fade in
  on mount (opacity only — a transform would break `position:fixed` children like `.entry-bg`). `src_chip("real")` has
  a pulsing `.lvdot`. Card classes (`.kpi`, `.tile`, `.an-card`, `.idx`, …) lift with a gold glow on hover only
  under `(hover:hover) and (pointer:fine)`; touch gets `:active` scale. Bordered `st.container`s have no stable
  selector in Streamlit 1.68 (same testid as plain blocks) — style our own HTML classes instead. Login adds `.eshine`
  (conic shimmer around the ring), `.eb-beam` (light cone), breathing `.eb-area` / `.eb-main`.
- Navigation (v5.49, owner — "no black / grey loading flashes"): `_NAV_JS` (injected once into the parent document
  from `main()`) intercepts left clicks on `<a target="_self" href="?…">`, pushes the URL and dispatches `popstate`, so
  Streamlit 1.68's own `onHistoryChange` reruns with the new query string — no page reload, session kept. `body.pnav`
  hides stale elements after the header (`:has(.hdr-line) ~ …`, opacity only) and shows a 2 px mint bar; removed when
  `data-test-script-state` returns to `notRunning`; no run within 2.5 s → classic reload. Keep `.hdr-line` as the
  header's last element. Search `q` is cleared when `(SEC, ACTIVE, FX, OPP, AIP, SECTOR)` changes; `anchor()` adds a
  timestamp so a repeated `f=` target scrolls again.
- Fair value for loss-makers (v5.49, owner — IREN): when `core_models` has neither `c_fpe` nor `c_dcf`
  (`inputs["loss_phase"]`), it adds `c_evs` (peer median EV/Sales, converted to a forward multiple with the peer revenue
  growth, × next-12-month revenue capped at 2× TTM, minus net debt) and `nav` (book value per share). `pb_roe` returns
  no method for a negative median ROE, `capital_models` skips EVA for ROIC ≤ 0, `blend` lets `key="target"` sit up to
  6× from the price. Login wordmark `div.entry-head h1` is a mint gradient with a slow `ewm` shimmer.
- v5.50 (owner): login logo without the outward ring waves (`.ering` removed — do not bring them back); `.eglow` only
  breathes in opacity. `yield_fig`: dividend yield on the primary (right) axis with its own range, US 10Y on `yaxis2`
  (left) so low yields are not squeezed. `render_value_peers`: map card only when `peer_scatter` returns a figure,
  Multiples Comparison only with ≥ 2 companies that have a value (rows without any value dropped); one card alone
  takes the full width; no "Not enough peer multiples" / "Could not build a peer list" texts; `_cell` hides "n/a".
- v5.51 (owner): live intraday candles — `chart_tail_live` (5-s fragment under the Markets chart, container
  `ch_tail`, only for 1m–1h and while `_tail_open`) calls `md.get_live_tail` (Yahoo chart API, range 1d, 4-s shared
  cache, last candle pulled to `meta.regularMarketPrice`) and posts `{type:"pulse:tail"}` to every `pulse_chart`
  iframe. `pulse_chart` `onTail` / `mergeTail` tweens the live candle, appends new ones, follows the right edge,
  extends SMA / RSI (`extendInd`) and re-merges the last tail after every `applyArgs`; `countdown()` draws the bar's
  remaining time under the last-price tag. The Buffett "wonderful company" quote sits inside the "<sym> and S&P 500"
  card (`.vq-in`), no `.qmid` block. `render_value_peers` first calls `md.peer_refill` (second fetch via
  `get_valuation.__wrapped__`, ≤ every 5 min per symbol, else `_val_disk` copy marked `src="disk"`), and renders
  nothing — not even header / "Edit peers" — when map, table and Forward P/E all lack data (a custom peer list
  without data is reset to the automatic peers).
- v5.52 (owner): world clock — `snap()` in `_CLOCK_HTML` writes `--cs` (even integer px, ≤ 720) and `--pad` so the
  dial sits on whole pixels; `fit()` sends the iframe height from `scrollHeight` (ignores < 240 px); look unchanged.
  Shareholder Returns: `en.sh_returns(f, basis)` merges Yahoo years, SEC annual `buyback` / `divpaid` (new
  `_SEC_Q_CONCEPTS`, `get_latest_basis` → `annual` + `bb_ttm` / `div_ttm`) and a "<year> TTM" column; mirror files
  carry `v: 2`. Sidebar demo card has no bot count. Forex & News list: `fitNews()` in `_NAV_JS` hides rows that do not
  fit `.st-key-fx_news_list` and spreads the free height as row padding (no scrolling). The Buffett "wonderful company"
  card is `_quote_card(..., big=True)` (`.ltq-box.big`, gold #F5B544 like the other quotes).
- v5.53 (owner): the world clock's glow layers (`.zg`, `.halo`) must not use `mix-blend-mode` or `will-change`
  (Safari / iPad drew horizontal streaks between the dials); `.halos` is clipped with `clip-path`, halos pulse in
  opacity only. `fitNews()` (`_NAV_JS`) now handles both `fx_news_list` and `mk_news_list`; `get_watchlist_news` fetches
  6 per ticker for 8 tickers so the tall Watchlist News card fills.
- v5.54 (owner): minute charts — `pulse_chart` `fitView` shows only as many candles as fit at ~6 px (`wantBars`, min 60,
  never all 2700 of 7 days of 1m); `resize()` keeps the candle width in pixels and the right edge when the width changes
  (fullscreen on / off), so nothing is squeezed left and no black void appears; right margin for price tags ≤ 16 % of the
  plot for intraday; `autoScale` counts SMA lines only within half a candle range of the candles; the live candle tweens
  1.4 s; `chart_tail_live` runs every 3 s.
- v5.55 (owner): `yield_fig` — with US 10Y the dividend yield owns the upper ~76 % (`yaxis` domain .26–1, zone labels
  placed with that scale), the 10Y line sits in its own thin panel (`yaxis2` domain 0–.18, same x axis) and never over
  the cheap / median / expensive zones. Demo equity curve: `bk.demo_equity_curve` replays the trade history on real
  hourly (account < 25 days) or daily closes (`app._eq_prices`, real data only), draws buys ▲ / sells ▼, falls back to the
  snapshots `acct["eq"]` when it cannot be rebuilt reliably (trades truncated, prices missing, end value > 3 % off).
  `_quote_card(..., up=True)` = the larger "Price is what you pay" card (22 px, `.ltq-box.up`). Sidebar: second card
  `_ibkr_card` (Interactive Brokers) below the Demo card — values come only from the worker's `ibkr_status` file
  (`broker._status_loop`, read-only account summary every 60 s, own connection / event loop, clientId + 100); without it
  the card says "Not linked" / "Offline" with the reason, never invented numbers.
- v5.56 (owner): Valuation head card (`render_value_head`, container key `vhead`): right column is one `.vright` block —
  company name on top (`_full_name`: legal suffix dropped; `_brand_color`: `_BRAND` map, else a fixed colour from the
  ticker, dark colours lifted; serif stack Playfair / Didot / Bodoni 72 / Georgia, glow via `--bc`), tiles in `.vgrid`
  stretched to the box bottom (`grid-auto-rows:1fr`, CSS chain on `.st-key-vhead`; markdown `margin-bottom:0`). The
  chart "Valuation Range by Method" is back (`football_fig`, key `v_ff`, between Blended Fair Value and the checks; bars
  low–high, diamond base, dotted price line, dashed fair-value line, grey = not in the blend, methods > 4× from the price
  left out). World clock: `snap()` writes `--cs`, `--pad` and the integer left offset `--off` (case is `align-self:flex-start`),
  `.inner` fades in only after the first snap (`html.rdy`, fallback 900 ms) — same hatch / rosette on every open, data and
  session code untouched. Same fade-in for the Global Session panel and for `pulse_chart` canvases (first draw with bars).
- v5.57 (owner): `pulse_fx.js` (repo root) is injected once into the parent document together with `_NAV_JS`
  (`_FX_JS` / `_fx_loader`, script id `pulse-fx-js`, `data-v` = APP_VERSION; a new version stops the old one via
  `window.__pulseFx.stop`). It loads GSAP 3.15.1 and Lenis 1.3.30 from cdn.jsdelivr.net (fallbacks: CSS keyframes,
  native scrolling). Valuation head: `.vright` = `.vhero` stage (aurora `.vaur`, dot grid `.vdots`, beam `.vbeam`,
  running price line `_VWAVE`, name `.vname` built by `_vname_html` as `.vw` / `.vc` spans with `--i`, `.vsub` ticker
  pill + sector) above `.vgrid` (`margin-top:auto`). JS sets `.vright` min-height to the row bottom (tiles end at the
  box bottom), fits the font size (offsetWidth of the words, ≤ 2 lines, 30–104 px), plays the GSAP intro once per
  name (chars rise with blur, tiles stagger) and a hover magnet on desktop. `.vw` and `.vgrid` start hidden and show
  via `vsafe` after 2.4 s if JS never runs. `_NAME_FIX` gives a name when the source returns only the ticker.
  Scroll reveal: Plotly charts (fade + clip wipe), `.ltq-box`, `.an-card`, `.tile` that are below the fold when first
  seen fade in on entering the viewport; elements on screen at first paint are never hidden. Lenis only with
  `(hover:hover) and (pointer:fine)` (wrapper `stMain`, `allowNestedScroll`, news lists / data frames / popovers
  excluded); iPad touch keeps native scrolling. React Bits is React-only — its effects (split text, shiny text,
  aurora, magnet) are rebuilt in vanilla JS / CSS. Never add or remove child nodes of React-owned elements from JS.
- v5.62 (owner): "Valuation Range by Method" (`football_fig`, `v_ff`) is gone again — in its place `render_value_model`
  shows the full model part for EVERY stock, not in a collapsed expander: header "Value Path & DCF", then
  `render_value_future` (Model Settings, Value Path chart, Year by Year, EPS, Model Drivers, Quarter by Quarter,
  Sensitivity, DCF, EPS history, P/E band). Without EPS or without a path it still shows a Value Path note plus the
  DCF card (`_dcf_card`). More history: `md._sec_facts_pack` merges all concept names per metric (latest-ending one is
  the base, older periods from the others fill gaps; `_sec_metric_series`) and reads `ifrs-full` (20-F filers, e.g.
  IREN's older years; `_SEC_Q_IFRS`, `_SEC_BS_IFRS`); USD only, a foreign-currency filer keeps one concept. Mirror format
  `v: 3` (`tools/fetch_sec_data.py`), extra symbols in `tools/sec_universe.txt` (IREN, CRWV, NBIS, MSTR …).
  `en.fiscal_quarters` adds older fiscal years from SEC annual periods (`sec_fy_ends`, ≤ 10 years) but drops added
  years without a single reported quarter; `en.extend_annual(f, sec)` prepends SEC years and fills gaps for the
  Fundamentals charts ONLY (valuation keeps the original `f`; Growth Rates recomputed with `en.yoy` from the extended
  lists; `render_fund_drill(..., f)`). `en.merge_quarters` adds SEC quarters to Yahoo's `get_quarterly` for the Quarter
  by Quarter view. Seasonality: `en.seasonality_full(px, bench)` — mode own (full history), short (≥ 12 own months,
  young listing) or mixed (own months + grey S&P 500 months, captioned); never invented values.
- v5.63 (owner — AMZN showed "No reported EPS"): `value_bundle` takes `eps_last` from `_eps_last_chain` — Yahoo analyst
  `eps_last_fy`, `d.eps`, `an.trailing_eps`, last `f` EPS (or net income ÷ shares), latest SEC annual EPS (≤ 600 days
  old), sum of the last 4 reported quarters, price ÷ P/E (`d` or own peer valuation), SEC TTM net income ÷ shares.
  `render_value_future` falls back to the no-EPS note only when there is neither EPS nor `dhist` (driver model).
  Calm view switching (`pulse_fx.js`, VER 5.63 — bump VER with every change or the old script keeps running): while
  `body.pnav` is set (internal link, from `_NAV_JS`) and on the first build, `body.pcalm` hides everything after the
  header (`:has(.hdr-line) ~ *`), and after 140 ms a skeleton veil `#pulse-veil` ("Loading <page · symbol>") sits under
  the header; when the run ends the new page fades in as a whole (`preveal`, .36 s). Safety: reveal after 12 s (boot 8 s).
  Widget reruns (sliders, selects) are not veiled.
- v5.64 (owner): Imprint shows both phone numbers (`IMPRINT_PHONES`, `tel:` links; a secrets `phone` is added if new).
  `en.blend` winsorises: with ≥ 3 methods each counts at most 1.6× away from the weighted median (`capped`, shown under
  the fair value as "Counted at most 1.6× …"); the table still shows the raw method value. DCF block only with a
  computed DCF (last FCF > 0, `_dcf_ok`) — otherwise no card at all and Sensitivity takes the full width; with
  positive FCF the card states it (`_fcf_line`: last FY FCF, FCF margin, SEC TTM). "Dividend Yield vs Its History" only
  when the company pays (divst `d0`, cash-flow dividends or `f.dividends_paid` in the last 3 years) — also for
  Defensive (overrides the v5.32 "always" rule for non-payers). P/E history: `_pe_hist` → `en.pe_series_ttm` (price ÷
  TTM EPS of 4 reported quarters from `fiscal_quarters`, valid from quarter end + 40 days; else annual EPS incl. SEC
  years; else old `pe_series`); band lines = 10th / 50th / 90th percentile of the shown series. Sidebar: the AI card
  (`_AI_CARD`) and `_AI_SB_CSS` are part of the sidebar markdown block, `render_ai_launcher(card=False)`; Demo → IBKR
  and IBKR → AI card are both 14 px.
- v5.65 (owner): Growth / Multiple Map (`peer_scatter`) shows company logos inside the circles (Plotly layout images in
  data coordinates, fixed axis ranges, ~70 % of the circle, `sizing="contain"`, assumed plot width 460 px; known-missing
  logos skipped); other circles are a light disc `#E9ECF1`, the selected company stays blue (`ACCENT`, white ring).
  Impossible blocks disappear completely: `render_value_future` writes the "Value Path & DCF" header and the Model
  Settings into `st.empty` placeholders and clears them when no path can be built (only DCF stays, titled "Discounted
  Cash Flow", if `_dcf_ok`); with user-changed settings the dropdown stays with a one-line hint. No Sensitivity card
  without a grid, no P/E card without a P/E series (EPS chart full width), no checks card without checks, cyclical
  timing / Price Cycles only with > 60 weekly bars. Model Settings = `st.expander` ("⚙ Model settings …", collapsed)
  directly above the Value Path; the "Data basis" inside is an `st.toggle` (`vbasis_show`) — expanders cannot nest.
  Charts: `fair_path_chart` legend below the plot (set AFTER `_layout`, which overrides legends), "earnings peak" and
  "today" as boxed annotations, selected point label as an arrow annotation; `quarter_bar_fig` y headroom for QoQ
  labels / error bars, legend below; Quarter by Quarter table full width in a horizontal scroll box (min 660 px),
  chart and text below. DCF (`en.dcf`): start growth ≤ `DCF_G_CAP` 25 %, discount ≥ `DCF_R_MIN` 8 % and ≥ terminal +
  4 pts, 85 % of the start growth for 3 years then linear fade to terminal; `realistic=False` only inside
  `reverse_dcf`; app: start FCF via `en.dcf_start_fcf` (last year > 1.5× the 3-year median → average of both), growth
  halfway to revenue growth when EPS growth is > 10 pts above it. All method DCFs use the realistic version too.
- v5.66 (owner): the "Cycle Position & Timing" card is removed (`timing_html` no longer rendered; Price Cycles stands
  alone, full width). Dividend card only via `_pays_dividend`: `divst.d0` > 0, or dividend events in the price data in
  the last 24 months; a real price-data answer with no event = no dividend even if the cash flow shows dividends (e.g.
  CRWV preferred dividends before the IPO); cash-flow dividends count only when the price data did not answer.
  No overlapping text on Valuation: `plot()` runs `_no_overlap` for every key starting with "v_" (outside bar labels get
  headroom, `cliponaxis=False`, `uniformtext` hide; a horizontal legend above the plot moves below it, + 34 px bottom
  margin; annotations get a background box). `peer_scatter` places ticker labels with `_label_slots` (first free slot
  of 8 around each circle, estimated in pixels). Value Path legend at y −0.17.
- Stock Brief (v5.67, owner — "Search a stock"): section `"Stock Brief"` (Main Menu after Markets, `render_brief`),
  search `st.selectbox` key `sb_q` (`_sb_pick` → query params `sym` / `sec`), `seg` `sb_lvl` Simple / Detailed and
  `sb_tab` Overview · Fundamentals · Technicals · News & X. Data `sb_bundle(sym, token, peer_ovr, vt)` (30 min, reuses
  `value_bundle`, `_fair_parts` and fetches segments / earnings / insiders / short / SEC + Yahoo quarters / peer prices
  via `md._pmap`); mock company data → no brief. engine: `factor_grades` (Valuation / Growth / Profitability /
  Momentum / Revisions, A+ … F via `GRADE_CUTS`, now / 3M / 6M — past columns recomputed with old prices and quarters,
  Revisions now only), `brief_traits` (always moat, growth, profitability, balance sheet (bank-style for `_is_fin`),
  valuation; 6th slot = first of dividend (yield ≥ 1.5 %), dilution, cyclicality, buybacks, volatility (beta ≥ 1.6),
  cash conversion; `added` / `left_out` shown), `chart_read` (zones from `ranked_sr_zones`, retest zones `_flip_zones`
  held / pending, RSI / MACD, momentum label, levels, checks, simplified 2026/27 setup check), `brief_bull_bear`.
  `render_value_model` is split into `_fair_parts` + `_value_model_tail`. Chart zone labels take the first free slot
  (above / below the zone, left then right) and never cover another label or zone. md: `get_insiders` (6 h),
  `implied_move` (ATM straddle ≤ 45 days, 1 h), `get_analyst` adds `trend` / `updown`, `grok_x(t, name, start)` =
  xAI Responses API with `x_search` in a background thread (`_GROK` / `_GROK_RUN` / `_XAI_USE` via `globals().get`),
  secrets `XAI_API_KEY` (or `GROK_API_KEY`), `XAI_MODEL`, `XAI_DAILY_MAX` (default 40 calls / day), 3 h cache (15 min
  after a failure), posts kept only when their status id is in the response citations; the page polls with
  `_sb_grok_poll` (fragment, 4 s). Without a key the X card shows Reddit / StockTwits / X counts from
  `get_market_pulse`. News summary `_sb_news_lines` asks Pulse AI as user "stock-brief" (not the users' daily limit),
  else newest headline per topic. Narrow screens (≤ 1100 px): chart / news columns stack (CSS `:has(.st-key-sb_…)`).
- v5.68 (owner): Valuation head is calm — no running wave (`_VWAVE` removed), no aurora / dot grid / beam, no
  shine, intro or hover magnet (overrides the v5.57 stage); `.vhero` keeps only the name (`_vname_html`, size fitted
  by `pulse_fx.js` `fitName`), ticker pill and sector · industry. `pulse_fx.js` VER 5.68. World clock on laptops: the
  global rule that hides element containers with `iframe[height="0"]` excludes `pulse_clock` / `pulse_radar` — a hidden
  component iframe gets no width and no `requestAnimationFrame` in Chrome, so the clock never sent its height (Safari
  was fine); `_CLOCK_HTML` (meta 11) `fit()` falls back to `setTimeout` and sends a provisional 760 px while it has no
  width. Never hide a self-sizing component before it has measured itself. Stock Brief tablet layout: grids use
  `minmax(min(100%, 268 / 200 / 150 px), 1fr)` so a 1366 px iPad with sidebar gets the same 3 columns as a laptop;
  Technicals columns 2.05 : 1, levels table = name + zone below + distance (`.sb-lv`), peer table min-width 470 px.
- v5.69 (owner — "laptop 4 + 2, iPad 3 + 3; load faster"): card grids have a maximum column count, never more —
  `.sb-g3` ≤ 3 (`minmax(max(min(100%,248px), calc((100% - 32px) / 3)), 1fr)`), `.sb-g4` / `.sb-g5` / `.vgrid` ≤ `--k`
  (tiles: `--k` = count, 6 segments → 3; Valuation head / Profile tiles `_vgrid_k(n)`: 6 → 3, 8 → 4, 5 → 3),
  `.sb-ngrid` ≤ 2. Do not go back to plain `auto-fit, minmax(Npx, 1fr)` for card rows. Speed: `md._ttl_cache` is
  single-flight (same key in flight → others wait ≤ 45 s, then fetch themselves). `md.prefetch_symbol(t, peers, brief)`
  runs every data call of Valuation / Stock Brief in parallel (6 workers) — called first in `value_bundle` and
  `sb_bundle`; add new per-symbol data calls of those pages to `_pf_jobs`. `md.prefetch_bg(tickers)` = one daemon
  thread for the whole app, 2 workers, each stock at most every 25 min, max 6, no indices / FX / crypto; triggered after
  Valuation (watchlist), Stock Brief (recent + watchlist) and Markets (ACTIVE + 4 watchlist). State `_PF_BG` via
  `globals().get`.
- v5.70 (owner — Stock Brief): the bottom tiles (Next earnings, Analyst targets, Insiders · 6 months, Short interest)
  render for EVERY stock — real value first, then labelled fallbacks (earnings: `ei` date → Yahoo info
  `earningsTimestamp*` → last report + 91 days marked "~" / "estimated"; insiders: Form 4 summary →
  `insider_transactions` of 183 days (`via="transactions"`, `n_tx`) → `held_pct` only (`src="held"`); short:
  `sb_bundle["si"]` (`md.get_short_interest`, `_sb_si_slim`) → Yahoo snapshot → info `shortPercentOfFloat`), else
  "Not reported" / "No coverage" / "Not announced" (`_SB_NONE`, muted `.sb-none`). Dates as "Feb 18", year in the sub
  line. `md.info_shared(t)` (15 min, single-flight) / `_info_of(t)` is the one Yahoo `info` call for detail, analyst,
  valuation, share profile and analyst detail; first job in `_pf_jobs` (brief also prefetches short interest).
  Business = `_sb_business_points` (3–4 `<ul class="sb-ul">` items: first summary sentence without geography, activity
  sentences "X segment offers Y" → "X: Y", then SEC segments with share, then sector / employees); `_sb_short` never
  ends on a filler word. Overview cards are flex columns, footers `.sb-foot` (margin-top auto); ≥ 1500 px the first
  card gets 1.2fr (`.sb-g3.sb-ov`). Factor grades show 1 reason in Simple, 3 in Detailed. engine: `chart_patterns`
  double top / bottom and (inverse) H&S carry `i0`, `neck`, `lv`, `broken`, `target`; `_brief_patterns` (≤ 8, last 60
  bars: chart patterns conf ≥ .55, RSI / MACD divergences regular + hidden, candles ≤ 3 days, golden / death cross ≤ 30,
  breakout / breakdown + retest ≤ 40) → `chart_read()["patterns"]`, rendered as "Patterns spotted · N" (`.sb-pt`).
  News & X: container `sb_more` (list `sb_more_list`, in `fitNews()`) under the X card — remaining headlines, analyst
  rating changes ≤ 90 days, extra posts, sorted by `_t`; CSS stretches the right column to the left one
  (`stLayoutWrapper` inside `sb_more` must flex too), ≤ 1100 px min-height 440. `[data-testid="stMarkdownContainer"]
  a.nw` has no underline. Watchlist star: `.st-key-sb_wl` flex-centred, 44 × 44 button.
- v5.71 (owner): "Patterns spotted" shows at most the 2 strongest patterns — `en._brief_patterns(..., max_n=2)` scores
  type weight × conf × recency, drops failed formations (close beyond the pattern extreme after the last pivot),
  finished ones (target reached after the break) and stale ones, keeps one per family (chart formations: one per
  direction `chart-bull` / `chart-bear`; div; candle; cross; retest), min score `_PAT_MIN` 0.36; empty list → "No
  standout chart pattern right now". `chart_read` uses the same top pattern for `pattern` and the "Pattern:" line.
  Technicals columns end flush (CSS on `:has(.st-key-sb_chartcard)`, `.sb-momcard` grows). Chart drawings: on touch a
  drawing point is set only by a short tap (≤ 10 px, < 600 ms, `S.toolTap` in `pointerdown` / `endPointer`); a swipe
  pans even with a tool active (it used to save a trendline — the owner's "blue line" on EUR/USD). The chart blocks
  text selection / iOS callout (`user-select:none`, selection cleared on pointerdown). `app._draws_v571` removed the
  owner's EUR/USD line drawings once (flag `dr_v571` in `V571_WIDGETS`). Company-only news: `md.is_focused(t, name,
  text, social)` (`_mentions` + `_ALIAS` brand names, `_MKT_WRAP` market wraps, posts mixing `_IDX_TAGS` or ≥ 2 other
  cashtags) filters every news source except SEC in `_news_scan`, `soc["top"]` (now up to 15) and — for cached data —
  `_sb_news`; `md.company_news_more(t)` (Google News 30 days, 1 h cache, prefetched) fills the feed "More about
  <sym>" (news + rating changes first, posts last).
- v5.72 (owner — chart like TradingView): `pulse_chart` indicator area: `S.paneUI` {sub, hidden} in localStorage
  `pulse-panes-v1` (`subH()` used by `layout` / `priceH`; zero-height panes skipped in draw / grid / scales); grip
  `drawSep` between price and sub panes — drag = resize, double tap = `togglePanes`, tap on "▴ Volume · RSI" = show.
  Double click / tap never zooms (`onDouble`): price pane → `openCandleDlg` (cfg.candle: body / border / wick, bu bd ru
  rd wu wd as #RRGGBB or #RRGGBBAA, prev; palette `openPalette` with grey / hue / shade rows, custom colours
  localStorage `pulse-cust-colors`, HSV spectrum + hex, opacity), sub pane → hide, annotation → edit text, axis → auto
  scale. `chart.DEFAULT_CFG["candle"]`, `merge_cfg` accepts alpha only there. Fullscreen = in-page (`setPfs`: class
  `pulse-pfs` on `window.frameElement`, CSS injected into the parent, `html:has(iframe.pulse-pfs)` locks scrolling and
  releases itself when the iframe goes); closes only via its button (no Esc). Annotation tools (group "notes": text,
  note, pnote, callout, `ANN`), text via `editAnnText` modal, boxes wrapped (`wrapLines`) and de-overlapped
  (`placeAnn` → `S.annOff`). `closeModal` runs `S.onModalClose` (cancel). Forex: `.st-key-fx_health` −.45rem.
  FRED mirror: `tools/fetch_us_data.py` — API with secret `FRED_API_KEY` first, then fredgraph.csv / `data/<ID>.txt`
  (20 s timeouts, a path is skipped after a 403 or two failures); on failure it republishes the previous file with
  `last_err` / `last_try` (t unchanged) and the run fails at "Report FRED failure"; `econ.fetch_gh` shows `last_err`.
  Key stats = `_key_stats_html` (detail → `get_valuation` → `get_analyst` → dividends ttm → `_beta_calc`; empty values
  hidden; `.ks-box` tiles + `.ks-bar` 52-week range). Stock Brief bull / bear card: `en.brief_focus` ("🔥 In focus",
  ≤ 4) → What to watch (no longer `sb-foot`) → `en.brief_horizon` block (`.sb-hz`, short / medium / long, lean).
  Speed: `md._sflight` single flight for `get_sentiment` / `get_news_pulse`, social sources fetched in parallel,
  `get_market_pulse` runs both in parallel, brief prefetch includes them. `_NAV_JS` veils a company pick in `sb_q`
  (option click / Enter) like an internal link; `pulse_fx.js` VER 5.72 labels "Loading Stock Brief · SYM".
- v5.73 (owner): chart indicator panes each have their own height — `S.paneUI.h` {pane id: share of plot height}
  (localStorage `pulse-panes-v1`), `subHeights()` / `layout()`; dragging the top edge k of indicator k (`sepAt`,
  `sepDrag`) changes only that pane, the price pane absorbs it (min `SUBMIN` 36 px, all panes ≤ `SUBMAX` 0.8); double tap
  on the top grip (k = 0) hides the area, on an inner edge `resetPaneSizes`. The v5.72 `sub` total is only a fallback.
  Stock Brief: "Outlook by horizon" removed (owner — do not bring it back; `en.brief_horizon` stays unused), "What to
  watch" above "🔥 In focus", last `.sb-bb` without bottom margin. `_brief_patterns`: candidates carry `tier` 1 (strict
  v5.71 rules) or 2 (wider: older / less close — triangles ≤ 25, formations broken ≤ 60 or unbroken ≤ 45 / 7 %, regular
  divergences ≤ 20, hidden ≤ 12, single candles, crosses ≤ 30, retests ≤ 40); slot 1 only tier 1 ≥ `_PAT_MIN`, slot 2
  any other family ≥ `_PAT_MIN2` 0.24 and only next to a first. Pattern block `.sb-patbox` fills the chart card
  (flex chain on `.st-key-sb_chartcard`), note `.sb-patnote` at the bottom. Login: page is one viewport
  (`stMainBlockContainer` min-height 100dvh, flex column, card wrapper `margin:auto 0`, footer last) so Imprint /
  Disclaimer / Data & Privacy / © are visible on open (iPad 1106 × 722, laptop 1440 × 790, 1280 × 680 with the
  `max-height:720px` compact rules); `.pfoot-entry` 3 fixed columns up to 1240 px wide, centred with translateX;
  the zero-height autofill iframe container is taken out of the flow (position absolute, not hidden). BLS:
  `econ.fetch_bls` falls back to the FRED mirror (`BLS_GH`: PAYEMS, UNRATE, CES0500000003 — added to
  `tools/fetch_us_data.py`) after BLS v1 and DBnomics.
- v5.74 (owner — "only the green chart more active"): the v5.73 background extras (EKG line, gold line, pulse dots,
  sparks, breathing bars) are removed again — do not bring them back. `_entry_bg` = v5.47 background, but the green
  main line sits in its own SVG `.eb-green` (opacity .3 instead of .17, same 3 px stroke): `ebbeat` heartbeat on
  `.eb-main`, two running light pulses (`.eb-run` dasharray 7 43, 6 s) with a soft `.eb-runglow`; the area fill stays
  in the dim layer (both `eb-line` groups float in sync). Login card: original size (padding 44 / 40 / 30, logo 72,
  inputs 46, button 48); `@media (max-height:820px)` uses the compact v5.73 values, `max-height:720px` even tighter —
  footer fully visible on open at 1106 × 722, 1280 × 680, 1440 × 790, 1106 × 830, 1370 × 894.
- v5.75 (owner): fullscreen chart never jumps — never put `filter` / `transform` on `[data-stale]` or other ancestors of
  `position:fixed` elements (it cancels fixed; this was the size jump); `#pulse-pfs-css` neutralises all ancestors of
  `iframe.pulse-pfs`, `S.pfsWant` + MutationObserver keep the class until the button closes it. `pulse_chart` total height:
  grip `#hgrip` under the chart, `S.paneUI.H` {base height: px} (`userH`, wins in `fitHeight`, no `growFor`), double tap =
  reset. Stock Brief "Price, zones & momentum" = own component `chart.brief_chart(fig, meta)` (`_SBC_HTML`, the Plotly
  figure from `_sb_chart` + `plotly.min.js` from the installed package; fallback `plot()`): no text on candles — zone
  labels in the right gutter, breakout / retest as small ▼ ▲ at the candle with names next to the legend; grips for RSI,
  MACD and total height (localStorage `pulse-sbchart-v1`). Its iframe is excluded from the zero-height hide rule.
  Pulse Assistant open (≥ 1100 px): `stMainBlockContainer` padding 14 px, no max-width (no gap beside the panel).
- Own broker account (v5.76, owner — "a short section where users type their API key, at the place of the IBKR card"): `connect.py`
  (`PROVIDERS`: Alpaca, Trading 212, OKX, Binance, Bybit, Bitget; add a platform = one entry + one `read_*` function). Sidebar card
  `cards()` + button `cn_btn` (fragment `launcher`, `st.dialog` with `body`) replace the IBKR card until the worker writes `ibkr_status`.
  Rules (real accounts: see v5.77 below): platforms whose demo key also opens the real account, e.g. Capital.com, stay
  out; GET requests only — no orders, keys never shown, logged, or put into profile / STORE / browser backup. Saved only encrypted (`_seal`:
  HMAC-SHA256 counter mode + HMAC tag, per-user keys, standard library only — a new package would restart both Cloud apps; kv `brokers`, master key secret `PULSE_VAULT_KEY`, else derived from the `[pulse_store]` token; neither → session memory only);
  reading tries both keys (`_open_any`), writing uses the first. `snap()` refreshes in a background thread (60 s), never blocks the page. Wishes for other
  platforms: kv `broker_wish`, shown to the owner. `connect.CSS` has no `<style>` tag: append it to the sidebar style block. Not tested
  with real demo keys yet (only simulated servers, 29 Dec 2026).
- Demo / real, plan, users' bot (v5.77, owner — "let people choose demo or real, show what share goes to which strategy and whether the money is
  enough, save it, show it on Short Term, the bot works there"): connection id `cid` = `okx` (demo) or `okx:real`. REAL accounts are display
  only: `connect.py` has no order request, `bot_can` refuses them, `bot_accounts` returns demo ids only and checks the sealed `_real` flag. A real key is
  stored only when the platform confirms it is read-only (`ro` = `ro_okx` / `ro_binance` / `ro_bybit`; a key that can trade is rejected); Alpaca,
  Trading 212 and Bitget real keys stay in the session. Do not build real-money trading for users: portfolio management / signal execution for others
  needs a BaFin licence (§ 15 WpIG, § 32 KWG, crypto Art. 59 MiCAR); for the owner's own account only when he asks and after demo results.
  Plan per connection (kv `brokers` → `plan` {alloc %, bot, was, pv}; sum ≤ 100): `plan_ui` in the dialog and, via `plan_panel`, in the expander at the
  top of `render_short`. `fit()` = money check from `STRATS[..]["tab"]` (share of past signals affordable, share of the money used; 2,514 dip and 172
  breakout signals since 2024, OKX contract sizes) — technical, never worded as advice.
  `users_bot.py alpaca|okx` (`.github/workflows/users-bot.yml`, both jobs at every cron, each account once a day): reads kv `brokers` from the private data
  repo, writes only `pulse/bot_status_<platform>.json` (one writer per file). Trades through `alpaca_bot.run` / `okx_bot.run` with `cfg["share"]` =
  % of today's account value (no fixed boxes); `buy_shares` never spends more than the account's cash and skips stocks the user holds himself. Skips the
  account of the owner's own bots and accounts linked twice. Bot off = no new trades, open ones are managed until closed (`was`). Prices never come
  from a user's key. Secrets `PULSE_STORE_REPO`, `PULSE_STORE_TOKEN` (+ `PULSE_VAULT_KEY` if set in Streamlit, same value). Public log: counts only.
  Owner's key rejected twice with HTTP 401 (he made new keys on 29 Dec 2026) or missing: `users_bot.py` also trades the owner's account by its Pulse plan
  (same order names, open trades go on) and hands over the dip signals (job `signals`); any other error → no trading that run.
  Checked 29 Dec 2026 on simulated accounts only (18 months stocks, 5 months crypto, whole path once); a 100 % dip account equals the owner's bot.
- Orders in plain words (v5.78, owner): `connect._orders` turns Alpaca's order list (GET, 5 days) into Bought / Waiting / Not bought / Sold /
  Stop-loss set / Refused (v5.79: a dip limit replaced by the watcher is hidden); `_orders_html` shows it at the end of the Short Term account card. Snapshot key `ord` (None = no answer, missing = other platform).
- Cheap Companies (v5.48): `md.get_value_stocks` fills growth from the screener's forward / TTM EPS, then margin /
  growth / PEG from `get_valuation`, PEG = fwd P/E ÷ growth as last resort; the app formats cells as strings (empty
  instead of "None") and drops all-empty columns.
- Login (v5.47, owner): footer (`imprint_html`) in English — Imprint / Disclaimer / Data & Privacy, legal references
  kept. Logo centred, EKG line strong green (`.ekb` glow) with a running highlight (`.ekg`); background `_entry_bg`:
  bars and a second price line scroll endlessly (`ebscroll`, two seamless copies, `_eb_wave` periodic), main line
  floats with a light dot, two soft orbs. CSS only, reduced motion respected.
- Login (v5.45, owner): `ENTRY_LOGO_LIVE` (EKG trace runs endlessly via stroke-dashoffset, mint glow + two ring
  pulses) and animated `_entry_bg` (bars breathe, line floats, light dot runs along it) — `ENTRY_ANIM_CSS`, only CSS,
  `prefers-reduced-motion` respected. Layout, colours, form and footer unchanged.
- IPOs (v5.45, owner): `_ipo_clean` keeps only operating-company IPOs (drops ETFs, funds, trusts, notes, structured
  products, SPACs, rows without exchange / symbol), max 8, blanks instead of "—" / nan, drops all-empty columns.
- IPOs (v5.44, owner): never sample IPOs. Sources Finnhub (key) → Nasdaq → Yahoo `yf.Calendars().get_ipo_info_calendar`;
  nothing real → empty frame `src="none"` and the app shows `_ipo_watch()` (IPO & Catalyst Watch with the next
  high-impact USD / EUR events from `md.get_calendar_rows`, real rows only).
- Demo (v5.45, owner): no Active-bots cards under "Open positions" (the v5.44 `_demo_bots_html` was removed).
- Entry and order-block markers sit to the right of the chart, not on top of the candles.
- Bot form: only Strategy, "Max. size of strategy (%)" and the strategy's 1–5 rule cards. Pattern breakout also keeps
  the 15-minute confirmation; Momentum rotation keeps its own settings.
- Bot rules (v5.14): Pattern breakout trades long only and only while SPY and QQQ are above their 50-day EMA (no
  Direction / filter choice). No fixed number of positions and no time limit — limits are money only (1 % risk to the
  stop, at most 10 % of the account per position, the strategy share, cash). The Ichimoku bot trades Bitcoin only.
- Ichimoku bot (v5.15): always a fixed Kumo breakout (mode 0, Bitcoin 10 / 30 / 60, stop follows the Kijun, long and
  short, Kijun bounce as second entry). No staged entry and no automatic stage choice; no choice in the bot form.
- Short Term backtest rules 2026/27 (v5.58, owner — from 11 studies): engine `BT26` + `vol_regime` (SPY 10-day vol,
  ^VIX, ^VIX3M), `session_state` (NY time, `md.us_hours`), `c15_timing`, `bt26_plan`, `bt26_apply`; app
  `render_bt_lessons` (card "Rules 2026/27" under the Strategy seg), `bt26_context` (cached 10 min), `bt26_tag`,
  `bt26_count_line`, `bt26_detail_html`. Applied only in `run_ai_scan` (all rules) and `run_strat_scan` (size, time stop,
  provisional daily candle) on a COPY of the plan (`r["plan0"]` = original). Bots, `ai_evaluate`, `swing_plan`,
  `confirm_15m` and Ichimoku / Pairs / Rotation stay unchanged — move a rule to the bots only when the owner asks.

## Backtest Lab (`backtest_app.py` + `btlab/`, v3.5)
- v3.5 (owner's picture, 1 Jan 2027): lab strategy `fib_pull` (`btlab/fib.py`, `Fib`, NOT in `OWN`). `entry` = `confirm` (his rule: low in the 50–61.8 % zone, confirmation
  candle, next open) or `limit` (changed version, default: limit at `level` 38.2 %, no candle, sale `bounce`). Limit mode works like `dip_limit`: `fib_ctx` ranks all
  orders of an evening by 90-candle momentum, `overlap` + `own.take_orders` keep only orders with a free place (without this the result is ~8 points a year too high).
  Short limits: `exits.fill_px`, `checks._entry_bad`. `sg["part1"]` = share sold at TP1. Targets never count on the day a limit fills.
  Universe `crypto20` (`btlab/coins.py`, `CoinSource`, members = intervals per coin) from branch `btlab-coins` (`coins.npz` + `coins.json`, built by
  `tools/make_coin_pack.py` from `btlab-crypto`; static, to 27 Dec 2026; tests: `BTLAB_COINS` = folder). Tab "Check 3 trades" = `check_tab` / `fib.check_trade` / `check_fig`.
  Results (10 universes, > 50,000 variants): the picture rule never got above 14 %/yr anywhere, shorts lose; limit version only on coins, daily: 42 %/−29 % (Aug 2017–2026,
  1,202 trades, WR 64 %, PF 1.63, no funding), research engine with funding 44 %/−25 % since June 2018; 1,728 neighbours all positive, median 28 %; chosen on
  2018–22 only → 23 %/yr in 2023–26; fills only 1 % below the limit 25 %; Kraken prices 2023–26 40 %; 2025 only 3–6 %. With 2-%-risk sizing 0 of 300 runs with random days and the same
  order distance came close. 4H: 22 %/−60 %. Stocks at most 17 % in any setting. Do not tune further on the same data; next step is a forward test.
- v3.4 (owner's idea): lab strategy `bb_open` (`paper.PaperGen`): both Bollinger bands opening + close outside a band → that direction, exit on a close
  outside the opposite band (`exit` opp) or beyond the middle (`mid`), reason "Cross"; stop `stop_k` × ATR from the signal close. Same entries as the
  research script (134 of 135), look-ahead check passed.
- v3.3 (owner — new stock strategy > 30 %, Nasdaq rule in the lab, Ichimoku + Donchian combined): `btlab/own.py` (keys `strategies.OWN` /
  `config.OWN`). `dip_limit`: `dip_ctx` ranks all stocks every evening (12-month return percentile among ≥ 10M $ stocks, then lowest RSI(2)),
  signal carries `lim` (`exits.fill_px`: filled only when the price trades below), `ord` and `ahead`; every evening is simulated
  (`overlap`), then `take_orders` keeps only orders the account could place (free places, no second order in a held stock). `nq_trend`:
  `nq_plan` = one account for all parts (trend / dip on TQQQ, extra dips on UPRO / TNA / SOXL), units change inside a trade
  (`G.resize` → parts `Trim` / `AddTo`), returns via `metrics.plan_returns` (sizing model equal → `plan`); the ETF replaces the universe.
  `trend_duo`: `variants` = cloud and Donchian generator, each with its share (`sg["size"]`), Donchian trails at the N-day channel
  (`trail_ch`). Checked: 835 of 835 dip trades equal a separate fast engine, Nasdaq daily returns equal the plan, 20 old runs unchanged.
  Do not tune `dip_limit` further on the same data (≈ 3,700 variants tried, 2016 lost 27 %); next step is a forward test.
  Tested 29 Dec 2026 and NOT built in (10 years, base 41 %/yr, −29 %): news and earnings filters from SEC filing dates (branch `btlab-events`,
  1,788 single trades: no usable difference; dropping every signal with a fresh 8-K costs a third of the return), at most 2 stocks per sector (36 %),
  no biotech (35 %), only biotech with fresh company news dropped (43 %, −26 %, not significant). Loss-cutting: sell a losing position at the open
  after RSI(2) > 30 from day 5 (44 %, average loss −7.2 instead of −8.1 %) — owner decided against it; tight stops hurt.
- v3.2 (owner): `squeeze` is an ordinary choice again (default off, removed from `BO_FIX`). Rule search for ≥ 20 % a year: selected on one
  half of the years, checked on the other; free searches collapse to 0–6 % out of sample, only the RVOL ≥ 3 / wide-candle / day-low stop /
  5R family held in both halves (README "v3.2" has the settings). Do not tune it further on the same data; next step is a forward test.
  v3.2.1: every new `btlab` module must be in `_BTLAB_MODS` (backtest_app.py); `sim.run` raises when most symbols fail instead of 0 signals.
- v3.1 (owner — trend, contraction, divergence, expansion; remove clutter): new `qm_breakout` params `tr21`, `tr50`, `atr_avg`, `atr_rng`,
  `div` / `div_kind`, `zone`, `tr_atr`, `vol_n` (RVOL 20 / 50 days, default 20), `ent` close | stop with `trig_adr` (`TraderGen._orders`,
  signal carries `trig`; `exits.fill_px` = order price, open after a gap, or None = not filled; a close back below the level sells at the
  next open). Fields with `"fix"` in the spec are built in and not shown (`config.BO_FIX`: level = base top, confirmation wait 5,
  no opening range / stop width limits, `hl`, `rng_adr`) — the owner removed them, do not bring them back unasked. `swing` is on by default.
  Older records keep their stored values (`_compat`, `BO_V30`; hashes unchanged); `config.fixed_now` lists what differs when such a run is
  the parent. Form order: `config._BO_ORDER`. Tested: the squeeze removes about two thirds of the trades, the stop order loses money.
- v3.0 (owner — selectable breakout conditions, "find the breakout candle correctly"): `btlab/bases.py` = structure of the base
  (`pivots` confirmed swing highs / lows, `lines` two fitted lines, `patterns` + `REAL` / `NAMES`, `level`, `line_first`, `vix_fix`,
  `squeeze`, `momentum`), all causal up to evening e. New `qm_breakout` params, all off by default and in `config._V21` (old hashes
  unchanged): `gc`, `vixfix`, `swing`, `squeeze`, `dry_x` (setup, `TraderGen._base_ok`), `form` = `real` or one pattern (old loose
  values = `FORM_OLD`), `lvl_by` (sets `s["lvl"]`; other levels need the close of e at or below it), `sweep` (in `_geom`: a wick ≤ 0.5
  ADR over an older top without a close above it keeps the base, level = highest wick), `body_atr`, `mom`, `line1` (`_candle_ok`, on the
  chosen candle size). Market option `ema50` = SPY and QQQ above their 50-day EMA (`scan["mkt50"]`, all trader strategies; pass `spy_df`
  to `scan_ctx` / `unpack`). Signals carry `bk` (breakout candle when a confirmation follows); `traders.chart_form` → level line, pattern
  lines and the yellow square in the trade chart. Tested: breakout candle re-checked on raw prices for 861 of 861 trades.
- v2.9 (owner — "no half-hearted breakouts"): `cloud_bo` `brk_min` = min. distance (%) of the signal close beyond the cloud edge, ANDed
  into `x_ok` in `Gen._cloud_ind`. Owner's settings: 1D, stop 1.5 %, `conf_n` 1, MACD zero, exit far. BNB has no CME future, so
  what can be shorted at IBKR is BTC / ETH / SOL / XRP (`broker.py` does not send crypto or futures yet).
- v2.8 (owner — "wait for N days, MACD settings not only above / below 0, overbought / oversold too"): `cloud_bo` entry conditions, all
  off by default, shorts mirrored, combined with AND in `Gen._cloud_ind` → `x_ok[long]` (vectors, checked at the signal candle):
  `conf_n`, `macd` (zero / signal / zero_signal / early / cross / zcross / hist, `macd_lv` in % of the price), `obos` (skip / after / both /
  only) measured by `obos_by` (rsi / wt / macd = rank in its own 250 candles / any), `ind`, `ind_wait`, `rev_size` (longs from below the
  cloud); exits `tp_struct`, `ind_exit`. Defaults live twice: `strategies.CLOUD28` = `config.PARAM_SPEC["cloud_bo"]` — a new key must
  be added to both and to `_V21` (else old run hashes change). `config.visible` accepts callables in `show`. `exits.part_unit` r / atr / pct;
  after a partial sale the cloud leads the rest (before v2.8 a hidden 2 × ATR trail did). Panes: `chartdata._cloud_panes`.
  Tests (5 coins, daily, 800+ variants): fixed take-profits hurt, 1 day of waiting helps most; ranking 2018–21 says nothing about
  2022–26, so do not tune further on small differences.
- v2.7 (owner — "Kumo breakout, 4H and 1D, long above / short below, nothing inside, 1D bigger"): `cloud_bo` `tf` = `4h1d` ("Both",
  crypto only; default `1d`, picked in the sidebar right under the direction) → `strategies.variants` gives sub `4h` and sub `1d`;
  `CloudDay` builds daily candles from the 4-hour ones and acts only
  on the last candle of the UTC day (`eod_only`, `dc`), checked trade by trade against a pure daily run. `size_1d` 70 / `size_4h` 30 =
  share of the account (`sg["size"]` → `invest_frac`, trade field `_sub`). `min_in` 0 = a jump through the cloud counts. "Equal"
  sizing of `cloud_bo` runs through `risk_returns` as a real account (`_acct` in `sim._sizing_run`).
  The owner uses ONLY Leading Span A and B (cloud) — never make Kijun / Tenkan part of a default rule here (default `exit` far).
- v2.6 (owner — "wait for the green candle"): `conf_wait` (5) = candles to wait for the `conf_n` green ones (`TraderGen._confirm`: red
  candles above the base top neither count nor cancel, a close back inside the base does). With a confirmation the breakout may come
  in the last candle of the session. Records without the field = 1 (`_compat`).
- v2.5 (owner — "wait for a strong breakout and a green candle, no red candles"): defaults of `qm_breakout` = `green` on,
  `brk_adr` 0.25, `conf_n` 1, `vol_x` 1.0, `form` one. `conf_n` works for every candle size (`_day_intra`; signal moves to the last
  confirming candle, may be the next session). Intraday volume of `qm_breakout` = volume so far ÷ mean of the last 20 sessions up to the same
  time (`_slot_vol`, v2.5.1). Triangle = contraction + higher lows + 2 days near the top. Old records keep "off"
  (`config.BO_OLD` in `_compat` and `cfg_hash`); the app switches the strong breakout on when a run before v2.5 is the
  template (`backtest_app._tmpl`, `config.strong_bo`).
- v2.4 (owner — "not 3 days without a new high: sell when a top forms, e.g. double top, or when it turns down from
  one level on three days"): the `stall_*` fields of v2.3 are
  gone — do not bring them back. `top` (off / level / double / hs / any), `top_days` 3 (level: days
  whose high is within 0.5 × ADR of the highest high since the entry), `top_sig` (early = first red close after the last high,
  neck = close below the neckline), `top_adr` 1.0, `top_sw` 0.75 for all long trader strategies (`TraderGen._topped`,
  swings from daily high / low since the entry; reasons `LevelTop`, `DoubleTop`, `TripleTop`, `HeadShoulders`, texts `exits.TOPS`).
  State lives in `sg["_zz"]` and restarts when the same signal is simulated again. Off by default.
- v2.3 (owner — "no red candles, fewer fake breakouts"): `qm_breakout` params `form`
  (`TraderGen._forms`: triangle / contract / flag), `green`, `bo_pos`, `brk_adr` (`_solid`), `conf_n` (daily only: signal moves to
  the last confirming day; `sig["conf"]` → `plan` skips an open back inside the base; `sig["e"]` = evening of the base for the
  chart). Exits in `close_exit`: `fake_n` (`Fakeout`, needs `lvl`).
  Never filter on the colour of the entry day itself — it is unknown at the open. New fields are in `_V21` (hash unchanged).
- v2.2 (owner — "scan the whole US market"): universe `us_all` (`btlab/usmarket.py`), only for `C.TRADERS`. Stock list = Nasdaq
  Trader `nasdaqtraded.txt` (`parse_traded`: common stocks + ADRs on NYSE / Nasdaq / NYSE American) + former index members;
  prices = pack on branch `btlab-us` (`us_meta.json`, `us_NN.npz` < 50 MB), written only by `.github/workflows/btlab-us.yml` /
  `tools/fetch_us_market.py` (Saturdays, manual, or push to `btlab-us-fetch`); keeps stocks with ≥ `MIN_DV` 5M $ once.
  `PackSource` / `Frames` read it via memmap (never build a dict of all DataFrames). `sim.run` swaps the source itself, tests:
  `BTLAB_US_PACK` = folder. Membership = price and dollar volume of that day (`uni["liq"]`): growth rank only among those stocks
  (`traders._thr_market`, float32). `BIG` = 1200 stocks: generators not cached, breadth from every k-th stock, calendar = SPY.
  Delisted stocks are missing (survivorship bias) — say so with every result.
- Memory (v2.2): the live app restarted after ~17 runs in a row and lost the runs kept only on the server. Cause most likely
  `_GEN_CACHE` (now also limited by `_GEN_ROWS`) and one `st.cache_data` copy per ticker list; prices now live once in
  `_price_box` (`_boxed`: per symbol, only missing ones are fetched). `_trader_candles` counts the funnel per day (`funnel_days`).
  Russell 2000: iShares moved the holdings file (`latest-holdings.csv`), the old link only returns the product page.
- v2.1 (owner — "LULU": a breakout bought two days before earnings lost 6.8 R): `btlab/earnings.py` — report dates from SEC
  8-K item 2.02 (`EarningsSource`: SEC → Yahoo; tests: `BTLAB_EARN` file), loaded per symbol with signals and only while a rule
  is active (`earnings.active`); code `a` = filed ≥ 15:55 New York → reaction next day, else same day. `attach(G, reports)` sets
  `earn_last` (last candle before the reaction). Rules: `filters.earn_in` (blocked reason `earn_in`), `exits.earn` hold / flat /
  cushion + `earn_r` (reason `Earnings`, sold at that candle's close). Dates are stored in `rec["earnings"]` for the chart.
  Only the date is used, never the result. Trader params `stop_adr`, `tgt_adr` (sets `sg["full"]` in `plan`), `part = "adr"` /
  `part_adr`: distances in daily ADR — `stop_min_atr` and ATR targets use the ATR of the entry candles (tiny on 1h).
  `exits.lock_r` / `lock_back` = profit lock. `cfg_hash` ignores the v2.1 fields at their default (`_V21`), so old runs are
  still recognised. `chart_base` also works on small candles. With the wide base stop, R targets are far away (3.5 R ≈ 50 %).
- v2.0 (owner — strategies from his video notes, separated by trader): `btlab/traders.py` `TraderGen` (keys
  `strategies.TRADERS` / `config.TRADERS`): `qm_breakout`, `qm_ep`, `qm_bounce`, `qm_parabolic`, `qm_lostmo` (Qullamaggie),
  `ml_pullback`, `ml_bounce`, `ml_parabolic`, `ml_pullshort`, `ml_fakeout` (Martin Luk). Order per stock and day: evening
  scan (day e) → market filter → setup → trigger on day e + 1; `_pre_*` (vector mask), `_setup_*` (geometry), `_need_*`
  (superset from daily bars, also picks which intraday candles to load), `_trig_*` (daily), `_itrig_*` (small candles).
  Growth rank = `scan_ctx`: only the daily threshold of the best / weakest X % across the universe (members of that day);
  packed into `rec["scan"]["thr"]` so the trade chart can rebuild one symbol. Param `tf` 1d (default) … 5m; 4h = session
  halves built from 1h (`_four`), a signal of its second candle enters the next morning. With small candles
  `sim._trader_candles` loads only stocks with a setup and moves the start to the first candle. New exit hooks in
  `exits.simulate`: `G.part_exit` (reason `Part`, once per trade, decision at the close) and reason `MaxDays`; `x_ma` =
  trailing average (armed after a close on the right side), `tgt_ma` = target average. Form fields may carry `sec`
  (sub-heading). Numbers without a source are marked "suggestion" in the help texts — keep that. Start versions were run
  once and not tuned (README table).
- v1.9 (owner — "find published, already backtested strategies"): `btlab/public.py` `PubGen` (keys `strategies.PUBLIC`):
  `rsi2`, `double7`, `ibs` (rule band / plain), `turn_month` (NYSE calendar from `month_pos`, no price look-ahead),
  `sector_trend` (close-only Donchian / Keltner, stop = max lower band since entry), `ath_trend` (high − 10 × ATR42;
  warm-up `sim.warm_days` 1830 days). Defaults = published rules. Exits via `close_exit` → reason "Rule" (`public.why`,
  in `exits.RESUME`), trade chart shows `stop_at`. Form texts `public.NOTES`. Universe `sectors` (`universe.SECTORS`),
  `YEARS` up to 25. ETF strategies need Costs ≈ 0.02 % per side; the default 0.15 % kills the short-term ones.
  `tools/fetch_btlab_data.py` now also loads sector ETFs and ETF history since 1993 (Action not run yet).
- v1.8 (owner — strategies from his studies, lab only, `btlab/paper.py` `PaperGen`): `vix_etn` (Zarattini, Mele & Aziz
  2025: eVRP = ^VIX − SPY 10-day vol, contango VIX < ^VIX3M; rules passive / evrp / boc / sized; `pair` chooses the ETNs
  and REPLACES the universe in `sim.run`; context via `paper.vix_ctx` in sim and chartdata; trade size `sg["size"]` →
  `invest_frac`; target change > `rebal` points = "Resize" close + reopen), `orb_retest` (Pineda 2026, intraday 5m /
  15m / 30m / 1h, New York session from UTC bars: OR from 9:30, first break, min. excursion, retest ± tol within window,
  entry next open, stop other OR side, target = pre-retest extreme `sg["full"]`, `hold_min` from the entry candle,
  "Session" exit at the last candle's close), `vp_macd` (Wang 2026: P* = Σ(C·V·σ·r) ÷ ΣV over t−N…t−1, entry cross of
  λ × signal, exit classic cross), `kama` (Mariani 2025: z of close − KAMA, fixed or dynamic threshold, or trend mode).
  Strategy exits: `close_exit(j, long, i, sg)` → reasons Signal / Resize / Cross / Z (in `exits.RESUME`, only while
  Trailing stop = Strategy default); `sg["nostop"]` = no strategy stop (R = nominal 2 × ATR). Universes `etf3` (SPY,
  QQQ, DIA) and `qqq`. Data Action also fetches DIA, VIX ETNs, crypto and `intraday.pkl.gz` (QQQ / SPY / DIA 5m–1h,
  keys `SYM@tf`). ORB targets are 0.2–0.4 % — run it with costs ≈ 0.01 % per side.
- v1.7 (owner — Pulse rules 2026/27 + sizing methods): `params.buf_atr` / `chase_atr` / `close_pos` for `ai` (0 = off;
  applied in `AIGen._rules26`, fresh breakouts only; candidates cached in `strategies._AI_CANDS` independent of these
  params), `sizing.volscale = "regime"` (`filters.regime_size`: VIX ≥ VIX3M → no new longs (blocked `vol_regime`),
  eVRP ≤ 0 → ½, VIX > 30 → max ½, shorts ½; `Market.evrp` = VIX − 10-day index vol; loads ^VIX3M), `exits.time_mode`
  (`no_tp1` = time stop only before TP1), `exits.stop_min_atr` (strategy stop moved out to ≥ k × ATR; `_sd` grows),
  sizing models `fixed` (`amount` of `capital`, no compounding) and `pct` (`pos_pct` of the account) via
  `metrics.risk_returns`. All new fields default to old behaviour. Pattern detection already demands ≥ 0.25 ATR past
  the line, so `buf_atr` 0.25 changes nothing. Without Yahoo (Claude's sandbox, the owner's Cowork VM): GitHub Action
  `.github/workflows/btlab-data.yml` (`tools/fetch_btlab_data.py`, pandas < 3, trigger = push to branch `btlab-fetch`)
  writes `market.pkl.gz` + `universe.json` (S&P 500 lists → `BTLAB_UNIVERSE`, `universe.offline_lists`) to branch
  `btlab-data`. Cowork VM: one call ≤ 180 s and no background processes → `BTLAB_CACHE_DIR` disk cache
  (`strategies.disk_get` / `disk_put`), `sim.run(..., workers, prewarm_only, budget)`, `tools/btlab_suite.py`
  (`--prewarm --budget`, `--max-runs`, resumable via `--out`): chains of one change each per strategy + sizing runs.
- v1.6: lab-only strategy `cloud_bo` (owner's Senkou A / B cloud breakout, long + short) on intraday candles. Param
  `tf` (15m / 30m / 1h / 4h default / 1d, `strategies.timeframe`); `sim.run(..., intraday=)` loads them via
  `data.IntradaySource` (Bitstamp → Binance `data-api.binance.vision` → Yahoo, chunked + parallel; `used` / `label()`;
  app: `CachedIntraday`, tests / CLI `--intra`: `data.PickleIntraday`, keys `SYM@tf`). Daily data still give index,
  regime, vol and calendar; intraday market state = previous daily close (`sim.mday`). Trades keep daily `_entry_ts`
  / `_exit_ts` / `_parts` / `_path` for the metrics plus `_ebar` / `_sbar` / `_xbars` / `_xend` (bar times for
  `checks.execution`, same-day sequential trades in `metrics._live` / `_gross`, `exposure`, `daily_book`). Signals
  (`Gen._cloud`): breakout = first close outside after ≥ `min_in` closes inside (`mode` any / through); `stage1` % > 0
  adds a stage-1 signal on the close back into the cloud (`held0`; the rest is added in `exits.simulate` as a part
  with negative fraction, reason `Add`; `CloudFail` closes it); breakout without stage 1 opens `part` = 1 − stage1.
  Exits `P["exit"]`: kijun (close-based, ratchets only while the Kijun is on the trade side), kijun_stop (intraday
  stop), inside, far (`CloudExit`). `exits.RESUME`: after these close-based exits the loop resumes at the decision
  bar. Chart: intraday window = last `chartdata.MAX_BARS` candles, UNIX times + `tlab` labels.
- v1.6.1 (owner): `cloud_bo` uses TradingView's Ichimoku inputs — Conversion / Base / Leading Span B Length and
  Lagging Span (params `tenkan` 9, `kijun` 26, `senkou` 52, `lag` 26; `strategies.ichimoku_tv`: cloud shifted `lag` − 1
  candles like TradingView; `chikou` only for the chart). engine.ichimoku_series (Pulse bot) is unchanged. Stop-loss
  (`stop_line` near = broken edge / far / off, `stop_pct` default 1 %, `stop_trail` on = follows the line, only in the
  trade's favour; `Gen.cloud_stop`, stage 1 uses its entry-side edge) is a stop order while Exits → Stop-loss is
  "Strategy default"; exit `none` = stop only. `config._compat`: v1.6 records get `lag` = kijun + 1 and
  `stop_line` off, so they reproduce.
- v1.5: lab-only strategy `crypto_trend` (Zarattini, Pagani & Barbon 2025, long only): entry when the close equals the
  N-day closing high, exit on the first close below the ratcheting closing-channel midpoint (`exits.simulate`: `cstop`,
  reason `TrendStop`, exit at the next open; no intraday stop). Param `lookbacks` = `paper` (ensemble of
  `strategies.CT_LOOKBACKS`, each a separate sub-position via `strategies.variants`) or one N; `sim`, `checks` and
  `chartdata` loop over `variants` (trade `setup` = `N=…`). Sizing model `vol` (`metrics.vol_returns`): weight =
  min(`vt_lev`, `vt_target` ÷ realized vol) ÷ `_slots` (symbols × sub-models, `sim._sizing_run`), daily resize with
  `vt_band`, resize costs `_rate`, total ≤ `vt_gross`; vol from `sim._realized_vol` (trade fields `_sig`, `vol_entry`).
- v1.4: risk model reports only trades the account took (`metrics.risk_returns(..., taken)`, `side_returns` → 3rd value
  `{side: [trades]}`, `sim._side_kpis`: `skipped`, `signals`; trade column `taken`; exposure from taken trades). New
  sizing keys (risk model only): `heat` (max. total open risk at entry stops, 0 = off), `min_stop_atr` (sizing stop ≥
  k × ATR, trade field `_atr`), `rank` (same-day order: `mom_vol` default, `momentum`, `volume`, `alpha`; inputs
  `mom_63` / `rel_vol` from data up to the signal close, `sim._rank_inputs`). `config._compat` sets `rank="alpha"`
  for older configs so old runs and their children stay comparable. `backtest_app.py` hot-reloads `btlab` when
  `BTLAB_VERSION` changes (no reboot — a reboot deletes runs kept only on the server) and `get_store()` is keyed by the
  secrets, so adding `[pulse_store]` switches to GitHub without a reboot; `store.copy_runs` / `local_copy_box` copy
  server-only runs into the data repo. Bump `BTLAB_VERSION` with every lab change, or the running app keeps old code.
- v1.3: trade chart (first result tab). `chartdata.build(rec, sym, trades, source)` reloads one symbol with the run's
  exact date range, rebuilds the generator via `sim._gen`, re-traces every logged trade with `exits.simulate(...,
  trace=dict)` (stop path + targets) and scans untraded signals with `filters.allow`. Drawing:
  `btlab/assets/trade_chart.html` (TradingView Lightweight Charts v5, vendored, Apache 2.0). Development period only.
- v1.2: `sizing.model` = `equal` (capital split across open signals — all-in with one position, large drawdowns) or
  `risk` (`metrics.risk_returns`: risk_pct to the stop, max_pos, max_gross, optional Grossman–Zhou drawdown control).
  `config.primary()` counts changes: a setting that only takes effect with the changed mode is part of that change.
- v1.1: settings are a typed spec in `config.py` (`PARAM_SPEC`, `FILTER_SPEC`, `EXIT_SPEC`, `SIZING_SPEC`,
  `COST_SPEC`: choice or number with limits and `show` conditions). The form, `normalize`, `diff` and `summary` all
  read it; fields that have no effect are reset to their default so they never count as a change. Old v1.0 option
  names are translated in `config._compat`. Lab-only strategy `donch_atr` (Poluri 2026). Exits: `exits.simulate`
  (strategy defaults unchanged + ATR / % / swing stop, R / ATR / % / partial targets, chandelier, close − k·ATR, %,
  SuperTrend, PSAR, MA, channel trailing, trailing start, break-even, time, opposite signal).
- A second Streamlit app in this repo (Streamlit Cloud: same repo, main file `backtest_app.py`). It imports
  `engine.py` for the signals and nothing else from Pulse. Storage: `[pulse_store]` secrets → private data repo,
  folder `btlab/` only (Pulse uses `pulse/`); without secrets a local folder (`BTLAB_STORE`, default `.btlab_runs/`).
- Modules: `config` (options, normalize, one-change `diff`), `universe` (S&P 500 / Nasdaq-100 point-in-time from the
  Wikipedia change lists, Russell 2000 = current IWM list), `data` (Yahoo `auto_adjust=False` / pickle), `strategies`
  (engine-exact signals: decision at the close of bar i, entry at the open of i+1), `exits` (Pulse bot v5.14 defaults
  + overrides), `filters` (causal regime: SMA200 ± band, VIX 20/30, panic, breadth, efficiency ratio, gap),
  `metrics` (equal-capital portfolio, deflated Sharpe), `regime` (matrices, ex-post phases, one-change suggestions),
  `checks` (truncated-data lookahead tests), `sim` (one run), `store` (Local / GitHub), `cli`.
- **New chat about backtests:** read `btlab/LAB_NOTES.md` in the private data repo first (every run, its single change
  and its effect), then `ledger.csv`, then only the runs you need: `runs/<id>/run.json`, `trades_long.csv`,
  `trades_short.csv` (`.csv.gz` when large; every trade carries its regime labels, MAE / MFE and gap flags).
- Rules: one change per run (the verdict compares with the parent; more changes = "not comparable"). The hold-out is
  sealed: development trades close at the last development close, and hold-out results live only in
  `holdout.json.gz` — never read or open it unless the owner asks for that run (`python -m btlab.cli holdout <id>
  --yes` records the opening). Every run counts as a trial in the deflated Sharpe, so do not re-run configurations
  just to check. Any new signal or filter must be causal and must pass `checks.lookahead_signals` /
  `lookahead_market`.
- CLI: `python -m btlab.cli run|ledger|show|compare|holdout … --github owner/repo` (token from `GITHUB_TOKEN` or
  `gh auth token`); prices via `--yahoo` (often blocked in Claude's sandbox) or `--pickle FILE`.

## Alpaca bot (`alpaca_bot.py`, v1.0 — owner, 28 Dec 2026)
- Paper money only: Dip (`btlab/own.py`) and Breakout (`btlab/traders.py`, params `BRK` = run 20261227-210745) on an Alpaca paper account, run by
  `.github/workflows/alpaca-bot.yml` after the US close (3 runs a night, idempotent). Never add the live address or accept live keys unasked.
- One virtual cash box per strategy (`alpaca_bot.json`), no lending between boxes. Stateless: `ledger()` rebuilds positions and boxes from
  Alpaca's order history; `client_order_id` = `pulse_<dip|brk>_<B|S|X>_<signal day>_<symbol>…` — never change this format while positions are open.
- Order types: dip = day limit with attached stop (OTO), breakout = market bracket; the evening run replaces the day legs by a GTC stop / OCO.
  Exits = market order for the next open. Whole shares only.
- Signals come from the same functions as the lab (`dip_ctx`, `DipGen`, `scan_ctx`, `TraderGen`), so a rule change in the lab changes the bot.
- The repo and its action logs are public: the log prints counts only (`BOT_LOG=full` for local use), never keys or symbols.
- Prices: Alpaca SIP bars when the account may read them, else `yahoo_prices` (paper-only accounts get IEX only, useless for volume).
- Checked: 10-year replay against a simulated account = 822 of 835 dip and 361 of 362 breakout trades of the lab; 31 random evenings with
  truncated 420-day data gave identical signals. Not yet run against the real Alpaca API.

- v1.1 (owner, 29 Dec 2026): news diary. After a run the job `signals` writes the evening's dip signals (symbol, limit, stop only — never equity,
  quantity or fills) to the branch `bot-signals` (`dip/<day>.json`). A scheduled Claude task labels them in the Sheet "Strateji günlükleri", tab
  "Dip" (Temiz / Şüpheli / Belirsiz; until 30 Dec 2026 in "Backtest günlüğü", tab "Haber notları"). The labels change no order; evaluate them after at least 6 months, never tune the label rule meanwhile.

- Dip watcher (`dip_watch.py` v1.0, v5.79, owner 30 Dec 2026: "if the price was there, buy at the market price; if that is not possible, the limit order
  goes on"): during the US session `users_bot.py watch` (`.github/workflows/dip-watch.yml`, 9 crons, shifts of 338 min, job `next` starts the following
  one) looks every 40 s at Yahoo minute candles. Limit touched but not filled → cancel, then a day limit at limit × 1.01 with the same stop distance
  (`client_order_id` … `_M<hhmmss>`); price > 1 % away or no fill within 45 s → the old limit is (put back) `_L<hhmmss>`. Price still at / below the
  limit → waits 5 min, the limit usually fills itself. `ledger()` keeps all buy orders of a signal in `buys`; `lim` / `stop` = last order (same distance).
  Unfinished jobs live in `Watch.limbo` with a fixed order name, so a lost answer never buys twice. Only accounts linked in Pulse with the bot on and a
  dip share; no credit (`amount`). Backtest (`dip_limit`, 10 years, fills only ≥ 0.25 % below the limit = 32.8 %/yr, −31 %): touched ones bought 0.3 %
  dearer 39.5 %/−29 %, 1 % dearer 38.1 %; every buy at the market 0.3 % dearer 33.2 %, 0.5 % 28.5 %. Checked on 1,240 random simulated days with
  outages, lost answers and partial fills; not yet seen a real Alpaca session (first one 31 Dec 2026).

## Strategy journals (`journal.py`, v1.0 — owner, 30 Dec 2026: "add the buy levels, also of limit orders that were not filled; separate journals")
- One tab per strategy in the Sheet "Strateji günlükleri": every signal with its buy level and stop, state (Bekliyor / Dolmadı / Açık / Kapandı) and
  result, computed from daily candles for each signal on its own — never the owner's account, quantities or money (public repo).
- `alpaca_bot.public` writes `dip`, `brk` (level = base top) and `watch` (10 stocks closest below their level) into `dip/<day>.json` on `bot-signals`;
  the bot's own signals are unchanged. `.github/workflows/journal.yml` (after every users-bot run + 2 crons) → `journal/stocks.json`, `journal/options.json`
  there; `kraken_bot.py run` → `journal/crypto.json` on `bot-paper` (levels for today's close, trades since the start, one strong / weak row a day).
- v1.1 (owner, 31 Dec 2026: "do not write down what the bot will not buy"): `placed()` keeps only dip signals the bot orders — at most 5 stocks at a time, no
  second order in a held stock — computed on a model account from the rows themselves, never from the real account. Checked: 5 / 5 / 2 rows for 28 / 29 /
  30 Dec = the bot's real order counts. The raw signals stay complete in `dip/<day>.json`. A row removed from the file must also be removed from the Sheet
  (`edits` counts rows).
- `follow()` uses the bots' stops and exits: 835 of 835 dip and 364 of 364 breakout lab trades give the same day and price.
- Options: short call + put just outside the expected move, sold at the close before earnings, bought back at the close after (`OPT` = fixed rule, do not
  tune while it runs). DoltHub SQL API, ≈ 45 s per symbol; quotes of a day arrive the next day. VIX < 20 → row stays with `rule` false. Checked against the
  research trades NVDA 17 Nov and DELL 24 Nov 2026.
- `upd` = when a row last changed. `python journal.py edits FOLDER HAVE SINCE` prints the `applyEdits` steps; the scheduled Claude task "Strateji günlükleri"
  (daily 12:43 Berlin, formerly "Dip haber notları") sends them and fills the dip news columns M–R. Newest row on top, so never sort the tabs or change column order without changing `TABS`.

## Kraken paper accounts (`kraken_bot.py`, v1.3 — owner, 28 / 30 Dec 2026)
- Three separate accounts (`RULES`): `cloud_bo` alone, `donch_atr` alone, `trend_duo` (owner: test them apart, not only merged); each risk 2 %,
  max 25 %, gross 100 %, 40,000 $, on Kraken perpetual candles (`PF_XBTUSD` …), run by
  `.github/workflows/kraken-bot.yml` daily after 00:00 UTC. Public data only: no account, no key, sends no orders anywhere.
- Stateless: every run recomputes the account from `kraken_bot.json` `start` (2026-12-29); only trades entered from that day on count. Changing
  the rule, the start or the capital rewrites the whole forward test — do not do it while the test runs.
- `raw_trades` taps `metrics.side_returns` inside `sim.run` to get the lab's own trades; `account` = `risk_returns` + funding (equal to the lab to
  1e-15 without funding). `YEARS` must be a value of `config.YEARS`.
- v1.2 (owner, 30 Dec 2026): two more accounts (`RANK`), own start `start2` (2026-12-31), the first three untouched: `strength` = strong / weak
  alone, `half` = ONE account, half Ichimoku, half strong / weak (`account(..., share, extra=Book)`: common equity, each new position sized from it).
  Rule in `kraken_rank.py`: top 20 by 30-day Binance spot volume among coins with a Kraken perp (≥ 90 days old), sum of ranks of close ÷ 30- / 60- /
  90-day high, 4 best long, 4 worst short, seven daily tranches, no stop, costs 0.15 % per side, funding. Finished days (choice, Kraken closes,
  funding) are frozen in `kraken_rank.json` on branch `bot-paper` — never edit or delete it while the test runs. Binance down → only these two
  accounts wait, the next run catches up. Research 2023–2026 with
  Kraken's own prices, funding and listed coins (data: branch `btlab-kraken`, only contracts still listed): `half` ≈ 40 %/yr, largest drop −17 %,
  years 52 / 45 / 49 / 17; `strength` ≈ 25 %/yr, −30 %, years 3 / 47 / 60 / −1. With every Binance perp it looked twice as good (≈ 50 %/yr):
  much of that came from shorting small coins Kraken does not list — always test on the venue's coin list. 2021 was −21 % (alt season hurts
  the shorts); chosen after > 300 variants with all years seen, so only the forward test counts.
- v1.3 (owner asked how to combine Bollinger and strong / weak): sixth account `bollhalf` = ONE account, half `BOLL` (lab key `bb_open`), half strong /
  weak, same `start2`; `RANK` entries carry the other half as third field. Research on Kraken data 2023–2026: half and half ≈ 40–44 %/yr, −18 / −19 %,
  years 51 / 64 / 42 / 19 (Bollinger alone 46 %/−33 %, strong / weak alone 25 %/−30 %, correlation −0.03). Mixing the signals was worse every time:
  Bollinger only when the rank agrees 30–36 %, Bollinger on all top-20 coins 4–29 %, strong / weak without coins beyond the middle band 14 %.
- Research notes (owner's ideas, 30 Dec 2026): **Bollinger opening** — daily BB 20 / 2 on BTC, ETH, SOL, XRP: upper band
  rising and lower falling, close outside a band → that direction, exit on a close outside the opposite band, stop 2 ATR, risk 2 %, max 25 %: 2023–2026
  ≈ 40 %/yr, −35 %, win rate 38 %, years 62 / 48 / 8 / 49; 0.83 correlated with Ichimoku; choosing settings year by year from the past gave only ≈ 10 %/yr;
  4H candles and commodities (gold ≈ 13 %) do not work. **Short strangle before earnings** — real bid / ask (DoltHub, branch `btlab-options`), 26,700
  events: loses on average; positive only with VIX ≥ 20, IV ≥ 60 %, ≥ 300 m$ daily volume, spread ≤ 20 % of the premium (199 trades, win rate 76 %);
  past winners among stocks do not repeat (rank correlation 0). Without earnings, one-day selling loses at every VIX level.
- Real orders would need the owner's own Kraken derivatives account and a separate, explicitly requested executor.

## OKX demo bot (`okx_bot.py`, v1.1 — owner, 28 Dec 2026)
- GitHub starts scheduled runs of this repo 0.5–10 h late: evening crons wait until 00:05 UTC (`wait_night`, `OKX_WAIT`), night crons catch up.
- Kraken closed its public futures demo, so real (demo) orders go to OKX Europe (`https://eea.okx.com`), X-Perps = `instType=FUTURES`, `ruleType=xperp`;
  the demo lists its own ids, always look them up
  (28 Dec 2026: no SOL in the demo; missing coins are skipped). Demo only: every request sends `x-simulated-trading: 1` — never remove it or accept live keys unasked.
- Two rules side by side (`I` = `cloud_bo`, `D` = `donch_atr`), each half of the demo money (`box_max` in `okx_bot.json`), total ≤ 97 % of it. Signals,
  sizes and stops come from `kraken_bot.py` (`lab()` taps `exits.simulate` for today's stop).
- State = the open stop order at OKX: `algoClOrdId` `p<I|D><coin><yymmdd><L|S>`; entry `e…`, exit `x…`. Do not change this format while positions
  are open. Orders are sent once; after a lost answer the order is looked up by its name. Entries only on the signal day before 08:00 UTC.
- Needs long / short position mode, Futures mode, a key with Trade and the market "Expiry" (else error 50124). Secrets `OKX_DEMO_KEY`,
  `OKX_DEMO_SECRET`, `OKX_DEMO_PASSPHRASE`; variable `OKX_STOP` = 1 stops new entries. Repo and logs are public: never print balances or keys.

## Data and safety
- Storage: kv stores `auth`, `profiles`, `demo`, `state`, `shortint` — local `DATA_DIR`, or the private GitHub data
  repo through `[pulse_store]` (files under `pulse/`). One writer per store: never run the Cloud app and a local / VPS
  instance on the same data store at the same time (each keeps its own copy, the last write wins, bots trade twice).
- Passwords and one-time codes only as hashes; the browser backup never contains passwords. Never disable TLS or
  unset proxies.
- Never send the owner's e-mail address to external services; the SEC User-Agent stays generic. No secrets in this
  public repo — `.streamlit/secrets.toml` is git-ignored and must never be uploaded.
- After each finished change, Claude may commit, push and merge into main without asking (Pulse then goes live), and reports what changed.
- Updates without reboot (v5.19): Streamlit Cloud re-runs only app.py after a push; app.py then reloads stale modules
  itself (`importlib.reload` of mock_data / engine / chart / backend when their `_VERSION` differs, under
  `_reload_lock`, after `bk.kv_flush()`). Therefore every module-level mutable state in `backend.py` (stores, locks,
  threads, caches, hooks) must be written as `NAME = globals().get("NAME", default)` so a reload keeps it — a plain
  `NAME = {}` would wipe the store or start a second monitor (double trades). Since v5.21 macro and econ are reloaded
  too (their `_LOCK` / `_ST` use `globals().get`; macro before econ). broker / worker are not reloaded (own hooks).

## Research note: tight EMA cluster (owner's idea from an X post on $BE, 30 Dec 2026) — tested, NOT built in
- Rule: EMAs 9 / 21 / 50 (set B: also 200) within k × ATR14 on the days before, close breaks out (new N-day high or cross), entry next open,
  stop under the cluster (or 2 × ATR), exit on a close beyond EMA21 (or EMA50). Second pass: Bollinger width in the lowest 40 % of 120 days.
- Commodities (22 futures), metals, FX / bond / index futures, 24 ETFs, 2002–2026: 0–2 % a year, no setting near 25 %.
- US stocks: only the version with ALL FOUR EMAs incl. 200 within 0.5 ATR + RS ≥ 70th percentile works: 23.5 % / −55 % alone, 28.9 % / −44 %
  with narrow Bollinger (339 trades 2016–2026, WR 35 %) — but 17.5 % / −32 % without one single trade (FCEL 2020, +694 %), ≈ 0 without the best
  10; walk-forward 11–15 %. Delisted stocks are missing. Do not present it as a 25 % strategy.
- Coins, Kraken list / prices / funding, 2023–2026, top 20 by volume, long + short, set A, k = 1, new 20-day high / low, stop under the cluster,
  exit EMA21, 8 positions ≤ 20 %, risk 1.5 %: 48.8 % / −33 %, WR 39 %, years 90 / 57 / −15 / 93; without the cluster condition 19.4 %.
  16 neighbours: median 47 %, lowest 30 %. Random entry days: median 5 %, 95th percentile 24 %. Bollinger adds nothing here (47.3 %).
  Picking settings on 2019–2022 gives only ≈ 14 % a year in 2023–2026 (Binance prices, top 20; same as the mean of all 2,304 settings), so expect far less than 48.8 %.
- Daily correlation with the running Kraken accounts: 0.5–0.6 with Ichimoku / Donchian / Bollinger, 0.16 with strong / weak.

## Research note: Bollinger on commodities with leverage (owner's question, 30 Dec 2026) — tested, NOT built in
- Bands opening + close outside (`bb_open` rule) on 17 futures and 16 ETFs with carry (^IRX): win rate 12–44 %, profit factor mostly < 1 in at least one of
  2002–14 / 2015–22 / 2023–26. Only gold looks good lately (2023–26 16.9 %/−18 %, PF 2.72, 17 trades) but made 0 % with −56 % over 2002–2026;
  3× = −4.9 %/yr, −96 %. Leverage does not repair a profit factor near 1.
- **Metals, back into the band in trend direction** works: BB 20 / 2, close back inside the lower band above EMA200 → long (mirrored short), next open,
  sell on a close beyond the middle band, stop 2 ATR. Gold, silver, platinum, palladium, copper futures 2002–2026: 411 trades (16 a year, 9 days),
  WR 65 %, PF 1.74, Sharpe 0.76; per period PF 1.50 / 1.93 / 2.23. Risk 1 % per trade 3.9 %/−8 %, 3 % 11.4 %/−23 %, 5 % 18.5 %/−36 %
  (since 2017 25.6 %/−25 %, no losing year; positions 1.5× on average, up to 2.5×, all together up to 7.7×). Worst year 2012 (−4 % per 1 % risk).
- Checks: 0 of 150 look-ahead differences; 40 neighbour settings nearly all positive (BB length 10 not); one day late PF 1.7–1.9; random entries on the same side
  of the trend: Sharpe median 0.20, none of 300 better; settings chosen on 2002–2022 only: 2023–26 PF 2.3, WR 69 %. But the SAME rule fails in energy,
  grains / softs, FX, bonds, indices and coins, and it came out of ≈ 3,000 tested variants — treat the numbers as optimistic.
- Venues: Kraken lists only gold, silver, copper (Jul / Aug 2026) → 1.6 %/yr per 1 % risk, too weak without platinum / palladium. Alpaca has GLD, SLV, PPLT, PALL,
  CPER: long + short, risk 4 %, total ≤ 2×: 11.9 %/−22 % since mid-2012, 18.9 %/−14 % in 2023–26 (9 / 27 / 26 / 16). Correlation with Dip 0.03 and with the
  coin accounts ≈ 0. On top of Dip in the same account (metals risk 2 %, ≤ 1×): 49 %/−26 % instead of 40 %/−29 % (2017–2026).

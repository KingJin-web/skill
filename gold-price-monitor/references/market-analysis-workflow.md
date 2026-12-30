# Gold: 局势分析 + 走势预测 Workflow

For requests like "分析当前局势", "预测黄金走势", "现在还值得买吗", "能不能抄底" — as opposed to a plain price quote or a scheduled price push.

## 1. Data collection (all verified to work)

Run everything from `execute_code` with `terminal()` so results land in Python for the indicator math.

**Spot / futures / cross-asset — Yahoo chart API (no key, generous limits):**

```bash
curl -s -H 'User-Agent: Mozilla/5.0' \
  'https://query1.finance.yahoo.com/v8/finance/chart/GC%3DF?range=2y&interval=1d'
```

Symbols (URL-encode `=` as `%3DF`, `^` as `%5E`):

| Purpose | Symbol | Notes |
|---|---|---|
| COMEX gold futures | `GC%3DF` | use for MA/RSI/vol history — daily bars, 504 in 2y |
| Spot approx | `XAUUSD=X` | sparse intraday; prefer gold-api for the quoted spot |
| Dollar index | `DX-Y.NYB` | 104 = strong-dollar headwind zone |
| 10y nominal yield | `%5ETNX` | |
| Silver futures / ETF | `SI%3DF` / `SLV` | for the gold/silver ratio |
| Copper futures | `HG%3DF` | for gold/copper ratio |
| Gold ETFs / miners | `GLD`, `IAU`, `GDX` | miner underperformance = risk-off, not gold-specific |
| Equities | `%5EGSPC`, `%5EIXIC` | |
| Volatility / oil / BTC | `%5EVIX`, `CL%3DF`, `BTC-USD` | VIX spike + semis crash = liquidation regime |

`meta.regularMarketPrice` and `meta.regularMarketChangePercent` give a clean last quote; `indicators.quote[0]` gives the OHLC/close series.

**Real yield — FRED CSV, no key:**

```bash
curl -s 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10' | tail -n 8
```

Returns `date,value`; the last row is the freshest 10y TIPS yield. This is the single most important number for the forecast. FRED lags by 1-2 business days — say so rather than implying it is live.

If FRED answers 403 (Akamai `You don't have permission to access ... on this server` HTML) or returns nothing, use the Treasury real-yield-curve CSV instead — it is the same number, published by the Treasury:

```bash
curl -s -A 'Mozilla/5.0' 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_real_yield_curve&field_tdr_date_value=2026&page&_format=csv'
```
`Date,"5 YR","7 YR","10 YR","20 YR","30 YR"`, dates are `MM/DD/YYYY` and rows are NOT date-sorted (newest and oldest are interleaved by month) — parse, sort by date and take the latest row's `10 YR`. Say which source the number came from.

**Spot + FX — from the skill's main APIs:**

- `https://api.gold-api.com/price/XAU` → `price`, `updatedAt`
- `https://open.er-api.com/v6/latest/USD` → `rates.CNY`, `CNH`, `JPY`
- Verification: CNY/gram must land near the SGE print below. Compute `price/31.1034768*CNY` and compare — a gap over ~1% means one feed is stale.

**China domestic — Sina quotes (same-day, this is the default path):**

```bash
curl -s -H 'Referer: https://finance.sina.com.cn' \
  'https://hq.sinajs.cn/list=gds_AU9999,gds_AUTD,nf_AU0,gds_AGTD' | iconv -f gbk -t utf-8
```

`gds_AU9999` (沪金99) is the cleanest domestic reference; `gds_AUTD` 黄金T+D, `nf_AU0` 沪金连续, `gds_AGTD` 白银T+D (元/千克). For `gds_*` rows read 最新价 `[0]`, 最高 `[4]`, 最低 `[5]`, 时间 `[6]`, 参考昨结 `[7]`, 日期 `[12]`; sanity-check the high/low against the day's international range converted at the same FX before quoting them.

**SGE official daily table — history only, and it needs a browser:**

```
https://sge.com.cn/h5_sjzx/quotationdailynew?end_date=YYYY-MM-DD&start_date=YYYY-MM-DD
```

The 品种/开盘/最高/最低/收盘 table is rendered client-side, so `curl` returns the HTML shell with zero numbers in it. Read it in `browser_exec` via `js("document.body.innerText")` when you need the official daily table; use Sina for same-day quotes. A curl of that URL is not data.

**Cross-check + narrative — search, not extract:**

Query Chinese finance media for the same day ("国内金价 元/克 上海金") to pick up T+D, 沪金主力, 品牌足金饰品克价, and 回收价. Jin10 prints the Shanghai-vs-international basis directly ("上海金午盘价 X，较国际金价 Y") — that basis is the cleanest read on domestic premium/discount and on whether capital controls or retail panic is distorting the domestic price.

## 2. Fast fallbacks when a source blocks

- `stooq.com/q/d/l/?s=xauusd&i=d` serves a JavaScript proof-of-work challenge to curl. Skip it; Yahoo covers the same ground.
- `barchart.com/forex/quotes/^XAUUSD/technical-analysis` returns 403 to the browser. Skip it.
- Hard-blocked gold-forecast pages: `admiralmarkets.com` (Akamai "Access Denied" reference number), `beinsure.com` and `discoveryalert.com` (Cloudflare "Performing security verification" interstitial that never clears). Take the numbers from the search snippet or find the same claim on Kitco/Yahoo — do not burn calls retrying them.
- Cloudflare-protected analysis sites (invezz, some brokers) show a verification interstitial: close and rely on search snippets, or use a non-protected equivalent.
- When a site is paywalled/JS-heavy, its search-result snippet often already contains the number needed — read snippets before reaching for the browser.
- `web_extract` 报错/只返回搜索索引时（它不总能真的取页），先用 `curl -sL --max-time 30 -A 'Mozilla/5.0' <url> -o /tmp/x.html`，再 python `re.sub(r'<script.*?</script>|<style.*?</style>',' ',t,flags=re.S)` → 剥标签 → `\s+` 归一，取 `t[i-200:i+700]` 左右的关键段；比起浏览器快，也方便把整页存下来反复查。
- For long-form context when `web_extract` is unconfigured, `browser_exec` + `js("document.body.innerText")` and slice in two passes; a single 15k-char dump truncates.

## 3. Indicators to compute (in Python, not by eye)

- MA10/20/50/100/200 and % distance from each — the % below MA200 is the headline bear/bull number.
- RSI(14) daily with Wilder smoothing.
- ATH over the window, date of ATH, drawdown %.
- 52w low and the trailing range.
- `meta.fiftyTwoWeekHigh` is the *intraday* extreme, not the highest daily close — in a violent year the two differ by ~5% (e.g. a 5,586 print against a 5,318 close in the same window). Pick one and label it: table drawdown off the daily-close high, prose "距历史高点" off the spot ATH the media quotes. Mixing them makes two sections of the same report disagree.
- Realized vol: 20d and 60d annualized (×√252). Then convert to forward bands:
  `band(days) = spot × (1 ± σ_daily × √days)` with `σ_daily = ann_vol/√252`.
  State 1-week / 1-month / 3-month 1σ ranges. This is the honest answer to "where will it be" and it disciplines the scenario table — a target outside 1σ needs a stated catalyst.
- Ratios: gold/silver (≈85+ = precious complex stress), gold/copper (growth proxy).

## 4. Analytical framework

Lead with the **contradiction**, not a list of facts. The report earns its keep by naming which force dominates and what would flip it. Standard drivers, in priority order:

1. **Real yield + policy path.** Price the whole futures strip, not one headline number — see `fed-rate-path-pricing.md` for the source (frenzycap FedWatch page read via browser innerText), the `(post−pre)/0.25` decomposition of each meeting's implied hike odds, the Polymarket cross-check, and the market-terminal-vs-dot-plot gap that is the actual expected difference. Quote the second meeting too; "hike is priced, next one is not" is where the surprise lives.
2. **Liquidation vs safe-haven.** VIX, semis index, a one-day pop that fades — that is a deleveraging regime where gold is sold for cash.
3. **Tariff/trade shocks** — inflationary at first (bearish for gold through the rate channel) until they escalate into a growth/fiscal shock.
4. **Central-bank buying vs ETF/retail demand** — see the structural-bid rule in SKILL.md.
5. **Technicals as timing, not thesis**: the pivot/support/resistance ladder from a levels page plus the MA stack.

Check the "three bottom conditions" heuristic when someone asks "has it bottomed?": price far below the 200d MA, a sharp dollar spike, and a speculative-position washout. Two of three is the historical 90%-positive-3-month setup — but say the sample is small and the washout is usually the missing one.

## 5. Forecast discipline

- Give **probability-weighted scenarios** (typically 50/30/20), each with a price path, the trigger, and the level that invalidates it. Never one point target.
- Show sell-side targets only as direction, with the distance-from-spot percentage computed. When banks have cut twice in a month, say so: a target needing +17% in five weeks is a house view, not a forecast.
- Separate horizons explicitly: 1 month / 1 quarter / 1 year+. A deep drawdown inside an intact long-term bull case is a normal, nameable state.
- **半年/跨年展望（"预测 2027 上半年"）的固定动作**：
  - 期限 σ：`σ_H = σ_年化 × √(H 年)`（半年乘 0.707），用 20d 与 60d 年化波动各算一遍，报「H 个月 1σ 区间」，不硬编高点。
  - 路径分两段：**Q1 看已定价的会议**（逐会概率 ≥80% 的加息月最痛），**Q2 看市场隐含终端落在哪次会议**（frenzycap 逐会 `EFFR after` 的峰值会议，这次是 6 月）——金价历史上常在最后一次加息**之前**见底（2018 年 8 月见底、12 月才最后加），把「低点月份」写在这个会议 ±1 个月，而不是等降息信号。
  - 概率加权：`EV = Σ pᵢ × 区间中点`，和现价比一下（结论往往是「和现价差不多，但分布右偏」），写出两侧幅度（下行 −17% vs 上行 +24%）；三个情景概率和必须正好 100%。
  - 情景表带一列 **¥/克**（`$/oz × USDCNY / 31.1035`，系数 ≈0.2148），并有一行「持仓成本折成 $/oz」对回本位。
  - 卖方目标都是**年末**口径（高盛 4,650 / UBS 5,000 都是 2027 年底）：画在半年情景图上要标 `(2027底)`，文字里说明与 H1 区间不是同一时间轴，否则就是拿年底目标答半年问题。
  - 必写「什么会让这个判断失效」（核心 PCE 连两月 <3%、非农连负 → 底部提前）。
  - 用户说「用你所有能力」时：三段图 + 逐会概率表 + 情景表 + 卖方对照 + 事件日历 + 持仓对照，缺一项都算没做完。
- Close with a dated event calendar from sources that actually load: `https://www.frenzycap.com/economic-releases` — its Scorecard table gives each indicator's latest actual vs forecast, the typical miss and the **next release date**, which is enough to date NFP / CPI / PCE / claims precisely. (`frenzycap.com/economic-calendar` is a 404 — the releases page is the real one.) Then `https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm` for the `*` marks: a starred meeting ships the SEP and the dot plot, and that is the meeting worth scheduling an event-commentary job around. US 08:30 ET = 21:30 CST in EST; the 14:00 ET decision = 03:00 CST the next day.

## 6. Report structure (what the user gets)

Plain text for CLI (no markdown rendering). Sections in this order:

1. **当前坐标** — one tight table: spot, futures, ATH/drawdown, 52w low, SGE Au99.99, T+D, 沪金, 品牌足金, DXY, USDCNY, 10y nominal, 10y TIPS, gold/silver, RSI, vol.
2. **核心矛盾** — 3 numbered forces, each with the mechanism and this session's number.
3. **技术面** — MA table with % deviation; support/resistance ladder; RSI/布林/MACD read.
4. **走势预测** — scenario table (probability / path / trigger), σ bands, sell-side targets with % distance, then 短期/中期/长期 verdicts, then a one-line conclusion.
5. **操作建议** — split by instrument: 实物金/积存金 (batch entries with explicit 2nd/3rd levels, and the 金饰 vs 投资金条 spread warning), ETF (right-side signal checklist, not left-side guessing), 杠杆/期货 (usually: stand aside, name the vol number), 已套牢 (never cut at RSI 30; state the reduce level).
6. **日历** — dated events with star ratings.
7. Sources + disclaimer + one concrete follow-up offer.

## 7. Chinese-market specifics

- Quote domestic in **元/克** and international in **$/盎司**; convert in the table so the user does not do it.
- 金饰 ≠ 投资金: buy/回收 spread is ~30% (加工费). Say it every time the user might be about to buy jewellery as an investment.
- 内外价差 (Shanghai vs international, per gram) near zero = normal arbitrage; a widening premium means domestic panic buying or capital-control friction.
- 品牌足金 quotes move in big steps (¥30-40/day in a fast market) — use them as a consumer-facing colour note, never as the analytical price.
- SGE and major banks issue 风险提示 and raise margins during capitulation — mention it, it tells the user the exchange itself expects more volatility.

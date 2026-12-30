---
name: gold-price-monitor
description: Gold price, macro-regime and trend-forecast analysis.
version: "1.0.0"
tags: ["finance", "gold", "price-monitoring", "investment", "cron-jobs", "api-integration"]
---

# Gold Price Monitor

Real-time gold price monitoring, plus macro-regime situation reads and trend forecasts.

## When to Use

- Scheduled/on-demand gold price pushes (spot, ¥/gram, FX conversion).
- "分析当前局势" / "预测黄金走势" / "现在值不值得买" / "能不能抄底" — full situation read + forecast; follow `references/market-analysis-workflow.md`.
- Budget or DCA planning for physical gold, 积存金, or gold ETFs.
- Not for: single-stock equity analysis (use the deep-analysis skill).

## Overview

This skill provides a complete workflow for monitoring gold prices, calculating exchange rates, generating investment suggestions, and delivering periodic reports via automated cron jobs.

## Key Features

1. **Real-time Price Fetching**: Get current gold prices from reliable APIs
2. **Exchange Rate Calculation**: USD to CNY/CNH conversion
3. **Investment Advice**: Regime-based verdicts (real yield, policy direction, trend, range percentile) rather than fixed price bands
4. **Automated Reporting**: Set up scheduled jobs for periodic updates
5. **Multi-format Output**: Structured reports with tables and clear formatting

## Workflow

### 1. Price Data Collection
- Primary API: Gold API (https://api.gold-api.com/price/XAU)
- Backup API: Alternative gold price sources
- Data points: USD/oz, CNY/oz, CNY/gram

### 2. Exchange Rate Integration
- Source: ExchangeRate-API (https://open.er-api.com/v6/latest/USD)
- Rates: USD/CNY (onshore), USD/CNH (offshore)
- Update frequency: Daily

### 3. Investment Advice Generation
- Regime classification per the rules below (never static bands)
- Position sizing with explicit tranche levels
- Risk management + the calendar event that could break the position
- Market context: real yield, policy pricing, cross-asset regime

### 4. Report Formatting
- Aligned plain-text tables — this user reads reports in a CLI/chat where markdown does not render, so asterisks and `#` show as literal characters
- Channel matters: QQ / WeChat / Telegram render markdown, so there tables and bold are the expected form (and a PNG chart can be attached with `MEDIA:/abs/path`); the plain-text rule is for CLI delivery
- **Email edition = HTML, not markdown**: white background, gold left-border title block, a row of number cards (spot / day % / day range / domestic ¥/g / DXY / TIPS), one table of technical levels, 2-3 dated news bullets, next-session watch list, disclaimer. 400-600 characters of body text; keep the rest in tables so a phone can scan it.
- Subject lines are fixed shapes and carry the price: `【黄金晨报】<date> 金价 <price> 美元/盎司` for the 08:00 brief, `【黄金日报】<date> 金价 <price> 美元/盎司（20:00汇总）` for the evening summary. The time label is the actual run time, not a literal in the template.
- Two-job cadence that does not repeat itself: 08:00 brief = overnight moves + today's calendar; 20:00 summary = the day's own OHLC, technical levels and tomorrow's watch list. Do not send the same body twice.
- Full delivery mechanics (two-phase ctk, relative attachment paths, sent-box verification, cron scan pitfall) live in the `agently-mail` skill's `references/cron-email-jobs.md`.
- Clear price comparisons, action items split by instrument
- Timestamp and data sources at the end

## Script Implementation

### Core Script: `gold_price_report.py`
- Location: `~/.hermes/scripts/gold_price_report.py`
- Dependencies: urllib, json, datetime
- Output: Formatted report string

### Brief Script: `gold_market_brief.py` (agent-mode cron data pack)
- Location: `~/.hermes/scripts/gold_market_brief.py`
- One call collects everything the analyst needs: London spot (gold-api), COMEX daily bars + MA10/20/50/200 + RSI + 1σ bands (Yahoo `GC=F`), SGE Au99.99 / T+D / SHFE front month (Sina), USD/CNY, DXY, 10y nominal + TIPS real yield (FRED `DFII10`, with automatic fallback to the US Treasury real-yield-curve CSV when FRED answers 403 / times out), silver + gold/silver ratio, S&P/Nasdaq/VIX/BTC, domestic-vs-international premium, dated event calendar.
- Prints a plain-text data pack for the cron agent prompt. `--event` gives a shorter pack for event windows.
- Stdlib only; full run ~10-17s. Use this, not a static price-band script, for any analysis job.

### Cron Job Configuration

#### Price push (dumb, cheap, half-hourly)
- `--script gold_price_report.py --no-agent`; stdout is delivered verbatim. No LLM cost.
- Schedule: `0,30 * * * 1-5`
- 推送正文除了伦敦金/汇率/折算价，还要给 **上金所 Au99.99（¥/克、日涨跌、日内区间）+ 内外价差（上金所 − 折算国际价）**：`gds_AU9999` 新浪行情，字段 `[0]`=现价 `[4]`=高 `[5]`=低 `[7]`=昨收（`[7]` 不是昨收以外的东西，用它对的结果和行情软件一致）。用户买的是积存金，下单看的是国内价。

#### Pre-market brief (agent mode, daily)
```bash
hermes cron create "0 8 * * 1-5" "<brief prompt>" \
  --name "黄金早盘简报" --script gold_market_brief.py \
  --deliver origin --timezone Asia/Shanghai --continuity
```
`--script` (without `--no-agent`) injects the data pack into the agent prompt each run; `--continuity` feeds the previous run back in so it does not repeat itself.

#### Event commentary (one-shot, ISO timestamp)
```bash
hermes cron create "2026-11-25T21:50:00" "<event prompt>" \
  --name "PCE即时解读" --script gold_market_brief.py \
  --deliver origin --timezone Asia/Shanghai --no-wrap-response
```
A bare ISO timestamp is a one-shot. Naive timestamps are read in the profile zone, so pin `--timezone Asia/Shanghai` and state US release times in Beijing time (8:30 ET = 21:30 CST when EST, 20:30 when EDT).

## Support Files

### References
- `references/api-integration.md` - Comprehensive API integration guide with examples, error handling patterns, and best practices
- `references/session-implementation.md` - Detailed implementation notes from initial session, including issues encountered, solutions applied, and lessons learned
- `references/fed-rate-path-pricing.md` - 把联邦基金期货整条曲线翻译成「每次会议加息概率 + 终端 + 与点阵图的差」：frenzycap 页面解析、`(post−pre)/0.25` 反推、Polymarket 交叉验证、年度概率的表述纪律、加息问题的报告结构
- `references/market-analysis-workflow.md` - Situation-read + forecast workflow: verified data endpoints (Yahoo chart API, FRED DFII10, SGE/Sina domestic quotes), analytical framework, scenario-table and report structure
- `references/cron-email-jobs.md` - 把定时报告接进邮件：cron 任务字段形状、prompt 内联的两阶段 `agently-cli message +send`、自测限制、已投递不可撤下的数字纪律

### Templates
- `templates/gold_price_report_template.py` - Complete script template with error handling, validation, and investment advice generation

### Scripts
- `scripts/validate_apis.py` - API validation script to test connectivity, response formats, and data integrity
- `scripts/gold_dashboard.py` - One-shot analysis dashboard: spot, FX, DXY/TNX/TIPS, cross-asset, MA/RSI/vol, 1σ bands. Prints plain text for CLI delivery. Lives only in the skill dir — invoke by absolute path, and back-fill TIPS from the FRED CSV when its own lookup times out.

## API Integration

### Gold API
```python
url = "https://api.gold-api.com/price/XAU"
# Returns: {"price": 4487.600098, "currency": "USD", "updatedAt": "..."}
```

### ExchangeRate API
```python
# Primary API
url = "https://api.exchangerate-api.com/v4/latest/USD"
# Returns: {"rates": {"CNY": 6.77, "CNH": 6.76}}

# Alternative API
url = "https://open.er-api.com/v6/latest/USD"
# Returns: {"rates": {"CNY": 6.8, "CNH": 6.79}}
```

### Quick Currency Extraction
```bash
# Get CNY rate only
curl -s "https://api.exchangerate-api.com/v4/latest/USD" | grep -o '"CNY":[0-9.]*'
```

## Investment Advice Logic

### Classify by regime, never by static price band

Hardcoded dollar bands ("$3,100-3,700 = good entry") rot within weeks and then actively mislead: a 36% drawdown from an all-time high passed straight through a band that had been labelled "relatively low / good entry". Derive the verdict from live data on every run, in this order:

1. **Real yield first** (10y TIPS, FRED `DFII10`). Gold pays no coupon; the real yield is its cost of carry and the dominant driver. Rising real yield → headwind regardless of price level. Falling/peaking → tailwind.
2. **Policy direction** (Fed funds futures pricing, "higher for longer" vs cuts). The regime label that matters is hike cycle / hold / easing cycle — not the price.
3. **Trend structure**: spot vs MA20/50/200. Below MA200 with falling MAs = bear structure; an oversold RSI (≤30) inside a bear structure means "bounce likely, bottom unconfirmed", not "buy".
4. **Position in range**: percentile of the trailing 2y range and drawdown from ATH — computed, not remembered.
5. **Who is the marginal buyer**: Western ETF/leveraged flows move price; central-bank buying is a slow floor (see the demand-split note below).

Recompute and state the numbers with the report date. Never quote a level from an earlier session without re-confirming spot.

### Structural-bid vs marginal-price split

Central-bank purchases (WGC quarterly data) and record ETF holdings create a floor but do not ignite rallies; bar/coin and jewellery demand *fall* when price falls. Say this explicitly instead of treating "central banks still buying" as a bullish conclusion.

### Test a bounce with ETF tonnage before calling it a bottom

A rally off a multi-month low is a flow event until proven otherwise, and the ETF is the cheap way to prove it. Pull SPDR Gold Shares tonnage plus the month's net flow — `sc.macromicro.me/series/3069/gold-spdr-gold-trust-etf-tonnes` for the series, `xauusdglobal.com/tools/gold-etf-flows-tracker` for GLD+GLDM tonnes and monthly net flow in tonnes/USD.

Read it comparatively, not absolutely: price down 15-20% in a month with only a few tonnes of ETF outflow means the selling was leveraged/speculative and the long-only base never left — and, crucially, has not *returned* either. Write it as "没跑 ≠ 回来了" and conclude the rally lacks configuration-money confirmation. Conversely, tonnage building while price grinds sideways is the quiet positive signal. Never infer the marginal buyer from the price chart alone.

### Liquidity-over-haven rule

In a leveraged equity/AI unwind, gold is sold as a liquidity source (margin calls, redemptions) — the "stocks down → gold up" intuition fails. Check VIX, semis (^SOX), and whether the move is a forced deleveraging before calling a drop a safe-haven anomaly.

### Geopolitical premium test — a strike is not automatically bullish

"地缘冲突 → 黄金涨" fails whenever the real yield is the dominant driver. Before writing a strike up as a safe-haven bid, run three checks and show them as a table:

1. **Did risk-off actually happen?** Check S&P and VIX the same session. VIX 16 (+8% off a low) with S&P −0.4% is not risk-off; no panic means no haven bid.
2. **Does it touch oil / chokepoints / great-power confrontation?** A limited strike on a non-oil target leaves WTI flat and changes nothing. Worse, if conflict *does* lift oil, in a hike cycle it raises inflation → raises hike odds → **bearish** for gold (the 2026 mechanism, the reverse of the textbook).
3. **What does the structure say?** Below MA200 in a down year, event pops are sold into; ETF outflows and crowded longs supply the sellers.

When the Fed is hiking and the next meeting carries ~80%+ hike pricing, the honest answer is "不是黄金避险失灵，是实际利率太高（机会成本）" — give the hedge table (实际利率下行 / 美元信用 / 系统性金融风险 / 战争扩散 — 今天属于哪一项) and the two triggers that would restore the haven bid (policy pause/turn, conflict spilling into energy or great-power confrontation). Flag that in the first hour of a crisis gold is often the ATM being tapped. Note the 上金所 ¥/克 can look flat while London falls 1% (session timing + 内外价差) — report the premium, do not sell it as domestic resilience.

### Position Sizing
- **Hike cycle + below MA200**: no leveraged longs; accumulate physical/ETF only in tranches with a stated second and third entry level.
- **Hold/easing + above MA200**: balanced allocation, add on pullbacks to MA50.
- Always give the invalidation/stop level and the calendar event that could break it.
- **持仓用户在亏钱时，先反推成本再给档位**：成本 = 市值 ÷ (1 + 持有收益率)，回本需涨 = 1 ÷ (1 + 持有收益率) − 1；把成本折成 ¥/克 与现价对比（例：-9.4% → 成本≈现价×1.104，回本需涨 +10.4%），再用“反弹到 MA20 / MA50 对应的 ¥/克”给出减仓档位。此时不要建议补仓摊平——若该资产已超配（>40%），补仓只会加重集中度；也不要在 60 日低点上方 4% 内劝割。

## Analysis Mode: 局势分析 + 走势预测

When the user asks for a situation read or a forecast ("分析当前局势", "预测走势", "值不值得买", "现在能抄底吗") — not just a price quote — run the full workflow:

1. `python3 ~/.hermes/skills/gold-price-monitor/scripts/gold_dashboard.py` for one-shot spot, FX, DXY, TNX, TIPS, silver/copper/ETF, MA/RSI/vol indicators and 1σ bands. It is a *skill* script — there is no copy under `~/.hermes/scripts/`, so the short path fails; always spell the skill dir out. The dashboard's FRED lookup times out independently of the network: when it prints `实际利率 查询失败`, do not ship the read without TIPS — run `curl -s 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10' | tail -n 8` as a separate call and quote that value with its date. If FRED answers 403 / an HTML "You don't have permission to access" page (it sits behind an Akamai wall and blocks this server on some days) or returns nothing, fall back to the Treasury real-yield-curve CSV: `curl -s -A 'Mozilla/5.0' 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_real_yield_curve&field_tdr_date_value=2026&page&_format=csv'` — header `Date,"5 YR","7 YR","10 YR","20 YR","30 YR"`, dates are MM/DD/YYYY and rows are NOT date-sorted, so parse, sort by date and take the latest row's `10 YR` as the 10y real yield. Say which source the number came from.
2. Pull SGE domestic quotes + a Chinese-media cross-check (Au99.99, T+D, 沪金, 品牌足金, 内外价差) — see `references/market-analysis-workflow.md`.
3. Pull the calendar and the macro narrative (Fed pricing, PCE/CPI/NFP dates, tariffs, bank target revisions).
4. Deliver the structured report in `references/market-analysis-workflow.md` §Report structure: price table → macro contradiction → technicals → probability-weighted scenarios with σ bands → advice split by instrument → dated calendar → disclaimer.
5. End by offering the two follow-ups the user actually takes: a daily pre-market auto-brief, or event-moment commentary.
6. When the question is about the *policy path* ("明年加息概率"), the answer is a meeting-by-meeting table plus a calendar-year probability table with stated method — follow `references/fed-rate-path-pricing.md`, and never sum or multiply the marginal meeting odds into a false-precision number.

### Chart deliverables (QQ / WeChat / Telegram)

A three-panel dark chart carries a rate-path + asset answer better than prose:

1. asset price vs 10y TIPS real yield on a **twin axis with the right axis inverted** — the two lines then move together, which is the point being made;
2. implied policy path as a step chart, each FOMC date labelled with that meeting's implied hike probability underneath;
3. scenario ranges as horizontal bars with the probability printed at the right edge, plus vertical lines at spot and at the consensus target.

- CJK labels: `FontProperties(fname="/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")` and pass `fontproperties=` to every `set_title`/`set_ylabel`/`annotate`.
- Matplotlib may live in a different interpreter than the default `python3` (which can be a Hermes venv without pip). Probe `/usr/bin/python3 -c "import matplotlib"`; install and run with that same interpreter, not the default one, or the import silently stays missing.
- Render, then **look at the PNG** (vision_analyze) before sending: catch tofu glyphs, clipped annotations and — most common — one panel labelled "spot" while another uses the futures price.
- **双轴图必须把两条序列都裁到同一时间窗再画**：只裁金价、把 TIPS 全历史（`tips.csv` 有二十年）丢进 twin axis，x 轴会被长序列撑成二十年，金价被压成右端一条细线；vision 会直接说「金价只在最右边出现」。两边都 `d >= 起始日` 过滤后再 plot。
- **倒置右轴别只 `invert_yaxis()`**：接着用过滤后的数据显式 `set_ylim(max+0.15, min-0.15)`，刻度才是正数、单调、每格 0.2；否则刻度里夹着十几年前的旧值，vision 会判「轴乱序/负数」。
- **wqy-zenhei 没有 U+2212「−」和 en dash「–」**（报 `Glyph 8722 missing`）：标签里 `−`、`–`、`—` 先 replace 成 ASCII `-` 再渲染。`plt.rcParams['axes.unicode_minus']=False` 只管坐标轴刻度，不管你自己写的 annotate/text。
- vision_analyze 偶尔读错倒置轴的负号；它说「刻度乱序」时先用 `region` 裁右轴那一小块复核一次，再决定改不改图。

## Error Handling

### Common Issues
1. **API Timeouts**: Implement retry with exponential backoff
2. **Data Unavailability**: Graceful fallback to cached data
3. **Network Errors**: User notification with error details
4. **Rate Limiting**: Respect API limits with delays

### Monitoring
- Check API response codes
- Validate data integrity
- Log errors for debugging

## Cron Job Management

### Creation
```bash
hermes cron create --name "gold-price-report" --schedule "0,30 * * * *" --script gold_price_report.py --deliver origin
```

### Management Commands
- List: `hermes cron list`
- Run immediately: `hermes cron run <job_id>`
- Pause: `hermes cron pause <job_id>`
- Resume: `hermes cron resume <job_id>`
- Delete: `hermes cron remove <job_id>`

## Report Template

The block below documents the field set. Render it as aligned plain text, not markdown — see §Report Formatting.

```
黄金价格报告
时间: YYYY-MM-DD HH:MM:SS

💰 实时金价:
• 国际金价: $X.XX/盎司
• 人民币金价: ¥X.XX/盎司 (¥X.XX/克)

💱 汇率信息:
• 美元/人民币: X.XXXX
• 美元/离岸人民币: X.XXXX

📈 价格换算:
• 1盎司黄金 = X.XX美元 = ¥X.XX
• 1克黄金 = $X.XX = ¥X.XX

💡 投资建议:
1. 当前价格水平: [Level]
2. 仓位建议: [Suggestion]
3. 操作策略: [Strategy]
4. 风险提示: [Warning]
```

## Best Practices

### Data Reliability
- Use multiple data sources for validation
- Implement data freshness checks
- Cache recent prices for offline use
- Validate all API responses before processing

### Investment Advice
- Always include disclaimers
- Base advice on objective analysis
- Consider user risk tolerance
- Update advice logic as market evolves
- Provide clear, actionable recommendations

### Reporting
- Consistent formatting
- Clear action items
- Timely delivery
- Error notifications
- Use structured markdown for readability

### Script Development
- Place scripts in `~/.hermes/scripts/` directory
- Implement comprehensive error handling
- Include data validation
- Use proper logging
- Test scripts independently before deployment

### Cron Job Management
- Use descriptive job names
- Set appropriate schedules
- Monitor job execution
- Implement error notifications
- Test jobs manually before automation

## Integration Points

### With Other Skills
- **Financial Analysis**: Combine with stock market data
- **News Integration**: Add market news context
- **Portfolio Tracking**: Link to investment portfolios

### External Systems
- **Messaging Platforms**: Telegram, Discord, etc.
- **Database Storage**: Historical price tracking
- **Alert Systems**: Price threshold notifications

## Troubleshooting

### Common Problems
1. **No data received**: Check API endpoints and network
2. **Incorrect prices**: Validate against multiple sources
3. **Cron job not running**: Check job status and permissions
4. **Formatting issues**: Test script output separately
5. **Script path errors**: Ensure script is in `~/.hermes/scripts/` directory
6. **API rate limiting**: Implement delays between requests

### Pitfalls and Lessons Learned

#### Script Location Requirements
- **Issue**: Cron jobs require scripts to be in `~/.hermes/scripts/` directory
- **Solution**: Always place scripts in this directory, not in `/root/` or other locations
- **Example**: Use `~/.hermes/scripts/gold_price_report.py` not `/root/gold_price_report.py`

#### API Response Validation
- **Issue**: APIs may return unexpected data formats
- **Solution**: Always validate response structure before processing
- **Best Practice**: Check for required fields, validate data types, verify ranges

#### Error Handling in Scripts
- **Issue**: Scripts may fail silently without proper error handling
- **Solution**: Implement comprehensive try-catch blocks with informative error messages
- **Example**: Catch urllib errors, JSON decode errors, and data validation failures

#### Sina quote decoding (domestic gold)
- `https://hq.sinajs.cn/list=gds_AU9999,gds_AUTD,nf_AU0` needs `Referer: https://finance.sina.com.cn` **and** a GBK decode — UTF-8 with `errors="replace"` silently mangles the Chinese name field but the numbers survive.
- Parse on `hq_str_<code>`; splitting on `list=` returns the whole request string.
- `var hq_str_nf_AU0=` puts 中文名 in field 0, so SHFE values shift one slot vs SGE: 最新价 is `[8]`, 昨结 is `[10]`. `[5]` is a `0.000` placeholder — using it as the price prints a bogus `¥0.00/克`, so parse `[8]`/`[10]` and guard with `if px > 0`.
- Daily K history: `https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_K=/InnerFuturesNewService.getDailyKLine?symbol=AU0` (wrap in `([...]);` — strip the leading `<script>` junk and the JSONP wrapper).
- **LIVE 现货/期货（本机 `get_quote('GC=F')` 会因 yfinance 缺失报 ModuleNotFoundError，别再试）**：`curl -s 'http://qt.gtimg.cn/q=hf_GC,hf_XAU,hf_DX' | iconv -f gbk -t utf-8`，逗号分隔：`[0]` 现价、`[1]` 涨跌幅%、`[2][3]` 买/卖、`[4]` 高、`[5]` 低、`[6]` 时间、`[7]` 昨收、`[8]` 开盘、末位是中文名（纽约黄金 / 伦敦金）。**必须用 `[4]/[5]` 报日内区间**——只有它才对得上用户看到的「先跌后涨」（12/23 现货低点 3,568 就是这么读到的，8:35 那个时点快照只能看到 −0.24%）。
- **COMEX 十年日 K（算 MA/ATR 用这个）**：`https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20t=/GlobalFuturesService.getGlobalFuturesDailyKLine?symbol=GC`，列 open/high/low/close/date。解析别用 `index('var t=')+6`（会从 `(` 开始、JSONDecodeError），用 `t.index('[', t.index('var t='))` 到 `t.rindex(']')+1`。腾讯 `web.ifzq.gtimg.cn/.../kline?param=hf_GC,day` 对期货返回 `param error`，别浪费一轮。
- 2026 基线（下次对比用）：COMEX 高 5,446.5(1/28)、低 3,538.5(11/20)，MA60 3,907 / MA250 4,411，ATR14 ≈ 100 美元（2.76%/日）。

#### 「黄金暴跌是为什么」先核对日期与幅度
- 用户说的「暴跌」可能不在今天：先拿 `hf_XAU` 的 `[0]` 现价 / `[1]` 涨跌幅 / `[7]` 昨收，再补一句前一个交易日的收盘变化，确认到底哪一根 K 线是大跌（例：当天现货 +0.2%，-1.43% 是隔夜那一根）。第一句就对齐时点（「今天其实小涨，昨天那根才是」），再解释原因——顺着用户的措辞把今天的波动当成暴跌讲，整段逻辑都会错。
- 只解释「为什么跌」时也要给回撤全貌：年内涨跌 + 距 ATH 百分比 + 周线/月线级别，单看一根日 K 容易把 30%+ 的回撤写成一天的事。

#### 「数据出来跌一下又涨回」先量化再解释
- **幅度先行**：报数据前/后两个时点的价 + 全日最高最低。12/23 PCE 那次 8:35 只 −0.24%、收盘 +0.17%、日内低点 −0.9% → 第一句就该说「这是 0.2% 级的针」，并折成用户仓位金额（5,393 元 × 0.17% ≈ 9 元）。不先量化就会把噪音讲成行情。
- **真伪看交叉验证：债市与美元必须先动**。当日 10Y 5.03%（前日 5.01%）、DXY 106.4 都没动 → 判定技术性波动，不是宏观重定价。
- **数据内部反向细节**：同比 3.4%（存量、超预期）vs 环比 0.2%（增量、前值 0.3%）；核心环比折年 2.43% vs 前值 3.66%。第一反应按同比卖、第二眼按环比买。
- **已被定价的数据没有延续性**：加息概率 一个月前 63% → 一周前 80% → 当天 85%，增量≈0 → 没有卖盘接力。
- **地板**：央行购金（前三季 675 吨）+ 3,426/3,570 前低 + ATR 100 美元 时空头回补能很快。
- 给用户结论时落到「每日 ATR 折成他的持仓金额」（ATR 2.76% × 5,393 ≈ ±149 元/日），把「别看日线」变成数字。

#### Charm: continuity + "silent if nothing new" = permanently silent briefs
- A daily brief created with `--continuity` returned `[SILENT]` on its second manual test run, because continuity fed the prior run in and the model judged "nothing new". Continuity suits incremental scouts, not fixed-format recurring briefs.
- Fix: do not put `--continuity` on a brief that must always ship. Add to the prompt: "必须输出完整报告，禁止输出 [SILENT] 或任何抑制投递的控制符".

#### Agent-mode cron jobs invent analyst targets unless told not to
- Observed: a brief run quoted a "JPM cut 2027 target to $4,600" that no source in the run supported. Numbers the script did not collect are the model's weakest point.
- Fix: every agent-mode prompt must say "只使用数据包里的数字，或明确标注来源的搜索结论；查不到就写查不到，不要编造研报数字".
- Same failure mode with *indicators*: one run printed "TIPS 2.734%" while the data pack (FRED `DFII10`) said 2.79% — the model had substituted an alternate source and a made-up decimal. Pin each indicator to its collector: "TIPS 只用数据包里的 FRED 值，不自行换源或补小数位".
- Same for break/new-low claims: require a cross-check against the pack's own recent lows and Yahoo `meta.fiftyTwoWeekLow` before writing "跌破上周低点/创 N 个月新低"; otherwise the narrative contradicts the table two lines above.
- ETF flow tonnage, GDP revision and similar macro stats need a dated search hit — no hit means omit or mark 待核实, never a rounded guess.

#### Static price bands in the no-agent half-hourly script actively mislead
- Observed: `gold_price_report.py` had `>3500 = "中等水平，适中配置"`. Through a $5,589 → $3,513 collapse it kept printing "medium level, moderate allocation" every 30 minutes — advice pointing the wrong way at 34% annualized vol.
- Fix: the no-agent pusher now only reports price, FX, conversion, and drawdown-from-ATH, then hands position sizing to the daily agent job (20:00 黄金日报). Never encode a regime verdict in a price band.
- Same reason the skill's §Investment Advice Logic says "classify by regime, never by static price band".

#### Cron Job Output Delivery
- **Issue**: Scripts that import hermes_tools may fail in cron context
- **Solution**: Use `no_agent=True` and let script output be delivered directly
- **Key**: Scripts should only print to stdout, not attempt to send messages themselves

#### 定时报告的三个硬约束
- **`cronjob run` 的临时 prompt 不会传到子会话**：用它“临时改收件人/改主题”做自测无效，邮件照样发给原配置的收件人。自测就标 `【自测】` 真发后核对已发送箱，或干脆只验证到发送命令返回。
- **标题/主题里的时点不要写死**：模板里固定“20:00 汇总”“早盘”会在任意时刻的手动测试或补跑里说谎。时点取自实际运行时间，或只在定时那一次拼进主题。
- **汇总任务要自己取数，不要去拼接历史推送**：20:00 日报由 `gold_market_brief.py` 现场取当日 OHLC/均线，而不是把 16 份半小时推送回读一遍——推送文件里的时效、口径都不一致。

#### 改现有 cron 任务的 prompt：`show` 不存在，读 jobs.json
- `hermes cron show <id>` 不存在（只有 list/create/edit/pause/run/remove）。要看 prompt，读 `~/.hermes/cron/jobs.json` 的 `jobs[]`（含 `id`/`name`/`prompt`/`script`/`deliver`/`timezone`）。
- 改 prompt 用 `hermes cron edit <id> --prompt "<全文>"`，是整体替换：先读出原文，在 Python 里拼接好再传参，别在 shell 里手写多行。
- `--script` 只接 `~/.hermes/scripts/` 下的路径，不能带参数；要 `--event` 那种短数据包必须另写一个 wrapper 脚本。
- 改完 `hermes cron doctor` 确认一遍（返回 `no issues` 才算收工）。
- **按任务挑模型**：`hermes cron edit <id> --model <model-id> --provider custom`（`custom` = config 里 `model.provider` 的自定义网关，模型名必须在其 `/v1/models` 列表里）。pin 之前先两步验证：`hermes -m <id> -z "只回答：收到"` 看能否调通，再 `hermes -m <id> -z "请运行一次 date 命令，把输出原样给我"` 看它是否真会调工具（要跑 terminal/web 的日报不能只测文本回复）。写完 `hermes cron list` 不显示 `model`/`provider`，要读 `~/.hermes/cron/jobs.json` 确认。分工示例：长数据包 + 写 HTML + 发信的日报用推理强的模型（如 glm-5.4），纯摘要改写的简讯用 flash 档（如 ling-3.2-flash），no_agent 脚本任务不需要模型。
- **改动真跑一遍**：`hermes cron run <id>` 是真实运行——20:00 邮件任务会真发一封（主题按实际运行时间写，如「14:34汇总」）、QQ 任务会真推一条。提前告诉用户这是自测输出别当错乱；跑完查 `~/.hermes/cron/output/<id>/<时间>.md` 看最终答复，再 `agently-cli message +list --dir sent --limit 2` 核对已发送箱。

#### 简报里的“固定跟踪位”要写进 prompt，不要写在脚本的静态文案里
- 让 agent 每天输出同一张跟踪表：失效位 / 反转确认位(MA20) / 实际利率基准，每行带“距现价 %”，状态只用 未触及/已触发/已失效，触发必须在正文点明。
- 数字必须带日期戳（“MA20 = 3,826（12/01）”），事件（FOMC/CPI）之后由 prompt 明令替换基准，否则一个月后整张表在说谎。
- 脚本 `gold_market_brief.py` 的日历段与“判断基准”段**不要写死价格**：结构判定、失效位（近60日最低收盘）、阻力（MA20/MA50）都在同一次运行里用 `vals` 算出来再 f-string；情景只留 A/B/C 的定义，概率交给当天 agent 给（写死 45%/35%/20% 两周后就跟数据包打架）。日历只留已确认日期的事件（PCE、FOMC、每周四初请），不要铺一整月 JOLTS/非农/CPI，过一个月每行都在说谎。
- 改完脚本先 `python3 ~/.hermes/scripts/gold_market_brief.py | tail -15`：日历、判断基准两段必须和同一份输出的技术面（MA/近60日低点）自洽；块里若出现“MA20 约 3,826”而同一次运行算出 3,697，就是又写死了。prompt 里的“固定跟踪位”表也只能引用数据包字段（近60日最低收盘 / MA20 / TIPS），不写具体价位。
- **删任务或改任务名后 grep 一遍旧名字**：报告脚本/prompt 里“详见每日 08:00《黄金早盘简报》”这类指向已删任务的文案会变谎话；`grep -rn '早盘\|08:00' ~/.hermes/scripts/*.py` 顺着查一遍再改。

#### SEP 夜（FOMC 点阵图）的取数与排期
- 点阵图在 14:00 ET 随声明发布，PDF 地址是 `https://www.federalreserve.gov/monetarypolicy/files/fomcprojtablYYYYMMDD.pdf`，日期用会议**首日**（如 12/8-9 会议 → `20261209`）；发布前返回 404，可先用上一次会议的文件名验证模式。
- 首选读 `https://www.frenzycap.com/fedwatch` 的 `Fed dot plot vs the market` 表（会先出现新一行），PDF 作备选，新闻作第三备选；三路都读不到就写“点阵图未获取”。
- 事件任务排在决议后 15 分钟（北京 03:15），此时记者会（03:30）还没开始，prompt 里要写明“只解读声明+点阵图，不要假装记者会内容已知”。

#### agently-cli 认证自检命令
- 是 `agently-cli +me`，不是 `agently-cli account +info`（后者报 unknown command）。偶发 `TLS handshake timeout` 重试 2-3 次即恢复；事件类一次性任务要在 prompt 里写死重试规则，否则凌晨一次网络抖动就丢掉整封邮件。

### Debug Steps
1. Run script manually: `python3 ~/.hermes/scripts/gold_price_report.py`
2. Check cron job status: `hermes cron list`
3. Verify API connectivity
4. Review error logs
5. Test script in isolation first
6. Validate API responses with `scripts/validate_apis.py`

## Future Enhancements

### Potential Additions
- **Multi-metal support**: Silver, platinum, palladium
- **News sentiment**: Market news impact scoring into the scenario weights
- **Portfolio integration**: Track gold holdings
- **Mobile alerts**: Push notifications for price alerts

### Scalability
- **Multiple users**: User-specific configurations
- **Custom schedules**: User-defined reporting frequency
- **Data visualization**: Charts and graphs
- **API expansion**: Additional data sources

## Security Considerations

### API Keys
- Store securely in environment variables
- Rotate keys regularly
- Monitor usage for anomalies

### Data Privacy
- Don't store sensitive financial data
- Encrypt any cached information
- Follow data protection regulations

## Performance Optimization

### Efficiency
- Cache API responses
- Batch multiple requests
- Optimize script execution
- Use connection pooling

### Resource Management
- Monitor memory usage
- Implement cleanup routines
- Set appropriate timeouts
- Handle large datasets efficiently
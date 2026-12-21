---
name: fund-etf-analysis
description: "基金/ETF 值不值得买、同类对比、买入排名与分红评估。"
version: "1.0.0"
author: Hermes Agent
license: MIT
tags: ["finance", "fund", "etf", "index-valuation", "dividend", "ranking"]
metadata:
  hermes:
    tags: ["finance", "fund", "etf", "index-valuation", "dividend", "ranking"]
    related_skills: ["gold-price-monitor", "deep-analysis", "blocked-page-recovery"]
---

# Fund / ETF & Index Valuation Analysis

Evaluate a Chinese fund/ETF ("XXX 怎么样"), compare peers ("有没有类似的"), or rank what to buy now ("给出现在适合买入的排名"). Applies to 场外联接基金 (A/C/I 类)、场内 ETF、以及它们跟踪的指数.

## When to Use

- 用户给一个基金/ETF 代码或名字问「怎么样 / 值不值得买 / 能不能定投」
- 「有没有类似的」「同类推荐」「给出现在适合买入的排名」
- 评估分红可持续性、A/C 份额选择、场内 ETF 还是场外联接
- 红利/高股息陷阱、指数编制规则对比、估值分位判断
- 用户发来持仓截图 / 持仓列表（「这是我当前支付宝基金持仓分析一下」）→ 组合体检，见 `references/portfolio-review.md`
- Not for: single-stock deep dives (use `deep-analysis`), gold macro (use `gold-price-monitor`).

## Always-on rules

1. **结论先行**：第一段给一句话结论 + 两个分数（质地 X/10、价格 Y/10），后面再给依据。用户要的是可执行判断，不是资料堆。
2. **只用累计净值（ACWorthTrend）算收益和回撤**。单位净值（DWJZ）被分红切低，用它算出来的"近 1 年 -2%"会让一只年化 9% 的红利基金看起来像亏钱。
3. **每月分红 ≠ 股息率**。联接基金的分红里含调仓实现的资本利得，会从净值扣掉；把 12 个月分红加总除以净值得到 "7% 股息率" 是错的，指数口径的股息率才 4.5% 左右。必须在回答里点明这一点。
4. **估值分位优先于绝对估值**。PE 9 倍看着便宜，处于自身 5 年 98% 分位就是贵。报告里 PE、PB、股息率、风险溢价都要带分位。
5. **同类差异在编制规则，不在名字**。都叫"红利低波"的三个指数行业权重、调样频率可能相差一倍（金融占比 31% vs 56%），必须列出编制差异表才能说"更优"。
6. **每个数字带数据日期**，并给出数据源清单在末尾；不给投资建议式承诺，附一句免责。

## Workflow

### Step 1 — 拿基本盘
```bash
curl -s "https://fundmobapi.eastmoney.com/FundMNewApi/FundMNNBasicInformation?FCODE=<code>&deviceid=1&plat=Iphone&product=EFund&version=6.3.8"
```
取 SHORTNAME / ESTABDATE / ENDNAV(规模) / DWJZ / SOURCERATE→RATE(申购费) / MINSG / INDEXNAME / RISKLEVEL / JJJL。再加 `FundMNDetailInformation` 取 BENCH、MGREXP(管理费)、TRUSTEXP(托管费)、INVSTRA。全部端点与字段见 `references/eastmoney-fund-api.md`。

### Step 2 — 算业绩和风险（必须用累计净值）
```bash
curl -s -m 25 "https://fund.eastmoney.com/pingzhongdata/<code>.js" -o /tmp/pz.js
```
从 `Data_ACWorthTrend`（[[时间戳ms, 累计净值],...]）算：1M/3M/6M/1Y/2Y/3Y/5Y 收益、逐年收益、成立以来累计与年化、最大回撤（全区间与近 3 年）。`Data_netWorthTrend` 的 `unitMoney` 字段标记每次分红日期。

### Step 3 — 分红与份额结构
- 分红历史：新浪 `http://stock.finance.sina.com.cn/fundInfo/view/FundInfo_JJFH.php?symbol=<code>`
- A/C 类规模同时查（C 类代码通常 = A+1），说清 A 适合长期持有、C 适合短持，并算出"A 的申购费 vs C 的销售服务费"分界点。
- 场内 ETF 规模是判断流动性的第一指标：低于 10 亿的不做首选，说明原因。

### Step 4 — 指数估值
- 蛋卷（覆盖面有限，可用就很快）：`https://danjuanfunds.com/djapi/index_eva/detail/<代码>` — 已确认可用：`SH000922`(中证红利)、`SH000015`(上证红利)、`CSIH30269`(中证红利低波)、`SH000300`。不适用：`930955`、`H30269`、`SPCLLHCP` 返回 `result_code` 非 0。
- 兜底：`https://www.xushilu.com/valuation/<代码>`，PE 和分位在 `<title>` 里（如 "PE 9.76 · PE 分位 97.03%"），页面正文是 JS 渲染的，用 grep title 而不是解析 DOM。
- 第三条路：web_search 带指数名 + "PE 股息率 估值分位"，常能抓到基金公司投教页/券商报告的当月数值（如"动态市盈率 10.04 倍、股息率 4.39%"）。

### Step 5 — 同类对比与排名
找同类：`https://fundsuggest.eastmoney.com/FundSearch/api/FundSearchAPI.ashx?m=1&key=<关键词>`，关键词用指数名或产品名。对每个候选重复 Step 1 的规模/净值查询。

排名维度（权重从高到低）：① 估值分位 ② 编制规则是否真的抗陷阱 ③ 规模与流动性 ④ 费率、A/C 结构 ⑤ 历史回撤与波动。输出为单表，含"排名 | 标的 | 适合度 | 理由"，并给一句"只能买一只就买 X"。

### Step 6 — 报告结构
1. 结论（质地分/价格分 + 一句话）
2. 它是什么（全称、跟踪指数、成立日、经理、规模、费率、分红）
3. 业绩与风险表（累计净值口径，含逐年）
4. 估值表（PE/PB/股息率/风险溢价 + 分位 + 横向对比）
5. 优点 / 缺点 / 注意事项
6. 操作建议表（现在能不能买、分批还是定投、A 还是 C、仓位上限、什么信号停手）
7. 数据来源与日期 + 免责

## 常见坑

- **单位净值 vs 累计净值 vs 复权净值**：见上面规则 2。`pingzhongdata` 的单位净值序列 1.12、累计净值序列 1.84（008163 例）。**但用户 App 截图通常显示「复权净值」口径（分红再投），比累计净值口径高出约 20-25pp**（008163：复权 +107.93% / 累计 +84.3%，年化 11.19% vs 9.27%）；最大回撤同理（App −13.77% vs ACWorth −13.2%）。用户拿 App 数字来对时，先说明三个口径，不要否定截图，再给出对应年化（复权口径 6.9 年 +107.93% ≈ 11.2%/年）。
- **`/pingzhongdata/` 的 http 地址 301**：用 https 或 curl -L，否则拿到 0 字节。
- **`fundf10.eastmoney.com/fhsp_XXXXXX.html` 常 302 无内容**：改走新浪 JJFH 页或 web_search 抓到的基金档案片段。
- **`fund.eastmoney.com/XXXXXX.html` 页面发布时间嵌在注释里**（`<!--published at ...-->`），能用来判断数据新鲜度。
- **规模只看一个数会错**：A 类单独 139 亿 + C 类 29 亿，只报 A 类会低估总规模。
- **雪球文章**被安全策略拦截时用 `https://r.jina.ai/<url>` 取原文（详见 `blocked-page-recovery` skill）；看到的"行业权重 31%"这类数字必须带原始出处链接。
- **ETF 联接基金有约 5% 现金仓位**，跟踪略滞后于 ETF，报告里提一句即可，别当成缺陷。
- 高股息类资产的年度"静态股息率"随价格上涨会掉 1-2 个百分点，别引用一年前的股息率当现状（要跑 web_search 确认当月值）。
- **同指数两只基金的年化波动率差 2 倍以上 = 数据口径有问题，别引用波动率**：`Data_ACWorthTrend` 对 QDII 老基金（160213 国泰纳指100）算出的年化波动只有 9.6%，同指数的南方 016452 是 23.7%，两者日收益相关系数却是 0.999。同指数对比只比 收益率 / 费率 / 规模；波动率与回撤要么换两边一致的数据源，要么不报。
- **QDII 的 `Data_ACWorthTrend` 时间戳按 UTC 转日期会差一天**（净值日 16:00 UTC）：写报告日期时用基金页面的 `nav_date` 或取日期的次日对齐，别把周五净值标成周六。
- **场外基金「今天跌了多少」要等当晚净值**：用其跟踪的场内 ETF 当日涨跌推算——020602→563020（易方达红利低波ETF）、008163→515450（南方红利低波50ETF）；并说明当晚净值会跟随、T 日 15:00 前申购按当日净值成交（所以当天的加仓是「买在今天的收盘价」，不是昨天的高点）。
- **指数/ETF 实时涨跌走腾讯行情**：`curl -s 'https://qt.gtimg.cn/q=sh000922,sh512890' | iconv -f gbk -t utf-8`，`~` 分隔、从 1 起计：4=现价 5=昨收 31=时间 32=涨跌额 33=涨跌幅%。东方财富 `push2.eastmoney.com/api/qt/stock/get` 返回空 `data` 时直接换这条，别反复重试。
- **用户加仓后要重算整张持仓表**（总市值、成本、浮亏、各标的占比、新钱按 T 日净值确认），并把快照写入 `/root/notes/investment/持仓记录-YYYY-MM.md`、在 `投资笔记 MOC.md` 加 wikilink——用户说「更新一下」通常就是做这件事。
- **同风格双持要按费率取舍**：都叫红利低波，020602 管理+托管 0.20%/年、规模 41 亿，008163 是 0.60%/年、139 亿 → 费率低者做主仓，另一只保留但不再加仓；先在一张表里列 指数/费率/规模/近1年 再下结论。
## 已装的数据源技能（优先用它们取数）

| 需求 | 用什么 | 调用要点 |
|---|---|---|
| 场外基金净值/累计净值 | stock-analysis 插件 `get_fund_quote` | `{"symbol":"008163"}` → nav / accumulated_nav / nav_date |
| 个股、ETF 行情与 PE/PB | `get_quote` | `{"symbol":"600519"}`、`{"symbol":"510880"}` |
| ETF 持仓、折溢价 | `get_etf_details` | `{"symbol":"510880"}`；nav_history 偶发超时，要容错 |
| K 线结构、风控位、15 日波动区间、回测 | `kline-structure-chart` skill | `cd ~/.local/share/stock-skill/kline-structure-chart && .venv/bin/python scripts/analyze_and_forecast.py --symbol 600519 --output-dir <绝对目录>` |
| 多市场行情/财务/选股/因子/宏观/回测 | `quant-buddy-skill` | 需在 skill 目录 `config.json` 填 quantbuddy.cn 的 api_key（当前未配置） |

- 插件工具在本会话可能还不可见（"deferred: tools (next session)"）：直接调 handler，`cd ~/.hermes/plugins/stock-analysis-plugin && /root/.hermes/hermes-agent/venv/bin/python -c "import sys;sys.path.insert(0,'.');from hermes import tools;print(tools.get_fund_quote({'symbol':'008163'}))"` — handler 只收一个 dict。
- `get_fund_quote` 的 nav 是已披露日终净值（`stale: true` 正常），`estimated_nav` 常为 null，不能当实时价。
- `kline-structure-chart` 的 `verdict` 可能因大盘风控否决（`risk_veto`）——照实说"仅观察位、不构成做多建议"，不要改成买入结论。
- 这些是加速器，不是替代：报告仍要按上面 Step 1–6 的口径（累计净值、分位、数据日期）。

## Support files

- `references/eastmoney-fund-api.md` — 东方财富基金接口完全清单、字段含义、解析片段、替代数据源（新浪/蛋卷/xushilu）
- `references/dividend-etf-framework.md` — 红利/红利低波指数编制对比、高股息陷阱三类、股息税速查、排名用检查表
- `references/portfolio-review.md` — 持仓截图体检：分桶、重复持仓、费率漏损、目标配置表

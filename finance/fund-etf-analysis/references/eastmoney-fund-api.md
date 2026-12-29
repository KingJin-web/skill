# 东方财富基金接口速查（已实测）

## 1. 基本信息
```
https://fundmobapi.eastmoney.com/FundMNewApi/FundMNNBasicInformation?FCODE=<code>&deviceid=1&plat=Iphone&product=EFund&version=6.3.8
```
JSON 顶层 `Datas`，关键字段：

| 字段 | 含义 |
|---|---|
| SHORTNAME / FCODE | 简称 / 代码 |
| DWJZ / LJJZ | 单位净值 / 累计净值 |
| RZDF | 当日涨跌 % |
| ENDNAV | 规模（元），FEGMRQ 为规模日期 |
| ESTABDATE / ISSBDATE | 成立日 / 发行日 |
| SOURCERATE / RATE | 原申购费 / 折后申购费 |
| MINSG / MINRG | 最小申购 / 最小认购 |
| INDEXCODE / INDEXNAME | 跟踪指数 |
| RISKLEVEL / JJGS / JJJL | 风险等级 / 基金公司 / 经理 |
| SGZT / SHZT | 申购/赎回状态（"开放申购" 或 "场内交易"） |
| FEATURE / FTYPE | 类型标签 |

注意：ETF 的 `MGREXP`/`TRUSTEXP` 常为 `--`，需要 `FundMNDetailInformation` 才给全（管理费/托管费/业绩基准/投资范围 BENCH、INVSTRA）。

## 2. 明细
```
.../FundMNDetailInformation?FCODE=<code>&deviceid=1&plat=Iphone&product=EFund&version=6.3.8
```
返回 FULLNAME、BENCH、MGREXP、TRUSTEXP、SALESEXP、INVTGT、INVSTRA、ENDNAV。

## 3. 阶段涨幅
```
.../FundMNPeriodIncrease?FCODE=<code>&deviceid=1&plat=Iphone&product=EFund&version=6.3.8
```
`Datas` 是列表，每项 `{title: 区间代码, syl: 涨幅, avg: 同类平均, hs300, rank, sc, diff}`。title 是字母代号（Z/Y/J…），不稳定，**不要依赖它算区间收益**——用 pingzhongdata 的累计净值自己算。

## 4. pingzhongdata（算业绩/回撤的权威源）
```bash
curl -s -L -m 25 "https://fund.eastmoney.com/pingzhongdata/<code>.js" -o pz.js
```
文件是 JS 字面量，用正则抽数组：

```python
import re, json
s = open('pz.js', encoding='utf-8', errors='ignore').read()
nw = json.loads(re.search(r'var Data_netWorthTrend\s*=\s*(\[.*?\]);', s, re.S).group(1))
ac = json.loads(re.search(r'var Data_ACWorthTrend\s*=\s*(\[.*?\]);', s, re.S).group(1))
```

- `Data_netWorthTrend`: `[{x: 毫秒时间戳, y: 单位净值, equityReturn: 日收益%, unitMoney: "分红：每10份派现金元"}]`，`unitMoney` 非空即分红日。
- `Data_ACWorthTrend`: `[[时间戳, 累计净值], ...]` —— **算收益、年化、回撤都用这个**。
- 文件里还有 `syl_1n / syl_6y / syl_3y / syl_1y` 等字符串（阶段涨幅），但以自算为准。
- 一行算区间收益：`(ac[-1][1] / ac[-1-days][1] - 1) * 100`（1M≈21，3M≈63，6M≈126，1Y≈252，2Y≈504，3Y≈756）。
- 年化：`(last/first) ** (1/years) - 1`，years = (末-初毫秒)/1000/86400/365.25。
- 最大回撤：遍历累计净值做 running peak。

## 5. 搜索基金
```
https://fundsuggest.eastmoney.com/FundSearch/api/FundSearchAPI.ashx?m=1&key=<urlencoded 关键词>
```
`Datas[]` 有 CODE / NAME / CATEGORYDESC。适合找同类候选，注意结果常常混入非目标产品（要按名称和指数过滤）。

## 6. 指数估值
**蛋卷（首选，JSON 干净）**
```
https://danjuanfunds.com/djapi/index_eva/detail/<指数代码>
```
返回 `data.pe / pb / pe_percentile / pb_percentile / yeild(股息率小数) / roe / eva_type(high|mid|low) / date`。
实测可用：`SH000922`(中证红利)、`SH000015`(上证红利)、`CSIH30269`(中证红利低波)、`SH000300`。
实测**不可用**（返回 result_code 非 0 / 无 data）：`930955`、`H30269`、`SPCLLHCP`、`SH931468`。

**xushilu 兜底**
```
https://www.xushilu.com/valuation/<指数代码>
```
数值在 `<title>`：例如 `红利低波100（930955）估值 — PE 9.76 · PE 分位 97.03%`。正文由 JS 渲染抓不到，grep title 和 `分位` 片段即可。

**第三路**：web_search `"<指数名> PE 股息率 估值分位"`，能命中基金公司投教页（南方基金 EDU 每月更新）和券商报告，带日期引用。

## 7. 分红历史
- 新浪：`http://stock.finance.sina.com.cn/fundInfo/view/FundInfo_JJFH.php?symbol=<code>`（HTML 表格，含权益登记日/发放日/每份分红），web_search 也能直接抓到摘要。
- 天天基金 `https://fundf10.eastmoney.com/fhsp_<code>.html` 常 302 空响应，别硬啃。

## 8. 其他
- 基金主页 `https://fund.eastmoney.com/<code>.html` 的 `<!--published at ...-->` 带页面发布时间。
- 查 A/C 类同时跑一次 BasicInformation（C 类代码通常 A+1），用两边的 ENDNAV 相加报总规模。

## 9. 费率与档案（fundf10 页面，实测可用）

页面是服务端渲染的 HTML，先 `re.sub(r'<[^>]+>', ' ', h)`、把 `&nbsp;` 换空格、压缩空白，再正则：

```python
# 费率：管理费 / 托管费 / 销售服务费
h = urlopen(f"https://fundf10.eastmoney.com/jjfl_{code}.html").read().decode('utf-8','ignore')
txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h).replace('&nbsp;', ' '))
for k in ["管理费率", "托管费率", "销售服务费率"]:
    m = re.search(k + r'\s*([0-9.]+%?)', txt)
```

- 截图里拿不到费率时这是最快的路；`基金规模` 在 jbgk 页面常抓不到，规模仍用 §1 的 ENDNAV。
- 档案页 `https://fundf10.eastmoney.com/jbgk_<code>.html` 同法取 `成立日期`、`基金经理人`。
- A/C 对比就用这三项之和（综合费率）。例：红利低波联接A 0.15/0.05/0.00=0.20%；标普500 A 0.50/0.15/0.00=0.65%，C 加 0.30 销售服务费=0.95%；全球成长 A 1.20/0.20/0.00=1.40%，C 加 0.40=1.80%；国泰纳指 0.80/0.20=1.00%。

## 10b. 最近几日净值与日涨跌（比 pingzhongdata 更快）

```bash
curl -s -m 20 -H 'Referer: https://fundf10.eastmoney.com/' \
  'https://api.fund.eastmoney.com/f10/lsjz?fundCode=008163&pageIndex=1&pageSize=6'
```
`Data.LSJZList[]` 每项 `FSRQ`(净值日) / `DWJZ`(单位净值) / `LJJZ`(累计) / `JZZZL`(日涨跌%)。问「今天涨跌了多少」时先在 16:00 后跑这条看最新净值日到哪天（T 日净值一般 20:00 后才出，白天拿到的是上一交易日）。旧实时估值接口 `fundgz.1234567.com.cn/js/<code>.js` 已 404，别走。

`jbgk_<code>.html` 除成立日期/经理外，还能正则出「跟踪标的」「业绩比较基准」「基金类型」——判断被动指数 vs 主动混合、两只同主题基金是否同一指数的唯一依据。

## 11. 持仓与仓位（回答「现在买的是哪些股」）

```
https://fundmobapi.eastmoney.com/FundMNewApi/FundMNInverstPosition?FCODE=<code>&deviceid=1&plat=Iphone&product=EFund&version=6.3.8
https://fundmobapi.eastmoney.com/FundMNewApi/FundMNAssetAllocationNew?FCODE=<code>&deviceid=1&plat=Iphone&product=EFund&version=6.3.8
```

- `FundMNInverstPosition` → `Datas.fundStocks[]`（**只给前十大**，`GPDM` 代码 / `GPJC` 名称 / `JZBL` 占净值% / `PCTNVCHGTYPE` 新增|增持|减持 / `PCTNVCHG` 变动 pp），`Datas.fundboods[]` 债券，`Datas.fundfofs[]`。**报告期在顶层 `Expansion`（如 `2026-09-30`）**，不在 Datas 里——引用时必须带这个日期。
- `FundMNAssetAllocationNew` → `Datas[0]`：`GP` 股票% / `ZQ` 债券% / `HB` 现金% / `JJ` 基金% / `QT` 其他%，`FSRQ` 日期。`JJ` 高 = 持有 ETF（可能是杠杆 ETF）。
- `FundMNSectorAllocation` 对这类基金常返回空 `Datas: []`，别指望行业配置。
- 前十大合计只有 20-25% 说明仓位非常分散，**不能写「重仓某某」**；剩余部分 QDII 季报不披露明细（多为 A 股/港股通），要明说「约 50% 未披露」。
- 季报滞后：Q4 持仓要等次年 1 月下旬，`Expansion` 是 9 月底的数据时说清「不代表当前仓位」。
- 历史对比：把上一季的 `PCTNVCHG` 读出来就是「新进/增持/减持」，比再拉一次旧报告快。

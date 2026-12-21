#!/usr/bin/env python3
"""One-shot gold analysis dashboard.

Prints plain text suitable for CLI delivery: spot, FX, cross-asset context,
real yield, moving averages, RSI, realized vol and forward 1-sigma bands.

Usage: python3 gold_dashboard.py [--range 2y]

No third-party dependencies beyond the stdlib. Every endpoint is public and
keyless; a failed endpoint degrades to a line saying so instead of aborting.
"""
import json
import math
import sys
import urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0"}
TROY_OZ_G = 31.1034768


def _get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def _json(url):
    return json.loads(_get(url))


def quote(symbol, rng="5d", interval="1d"):
    """Return (price, change_pct, series, timestamps) for a Yahoo symbol."""
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{symbol}?range={rng}&interval={interval}"
    )
    d = _json(url)["chart"]["result"][0]
    meta = d["meta"]
    q = d["indicators"]["quote"][0]
    series = [
        (t, c) for t, c in zip(d["timestamp"], q["close"]) if c is not None
    ]
    return (
        meta.get("regularMarketPrice"),
        meta.get("regularMarketChangePercent"),
        series,
        meta,
    )


def rsi(closes, n=14):
    if len(closes) <= n:
        return None
    gains = [max(closes[i] - closes[i - 1], 0) for i in range(1, len(closes))]
    losses = [max(closes[i - 1] - closes[i], 0) for i in range(1, len(closes))]
    ag, al = sum(gains[:n]) / n, sum(losses[:n]) / n
    for i in range(n, len(gains)):
        ag = (ag * (n - 1) + gains[i]) / n
        al = (al * (n - 1) + losses[i]) / n
    if al == 0:
        return 100.0
    return 100 - 100 / (1 + ag / al)


def stdev(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def main():
    rng = "2y"
    if "--range" in sys.argv:
        rng = sys.argv[sys.argv.index("--range") + 1]

    print("=" * 58)
    print(f"黄金仪表盘  {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}")
    print("=" * 58)

    # --- spot -------------------------------------------------------------
    try:
        g = _json("https://api.gold-api.com/price/XAU")
        spot = float(g["price"])
        print(f"现货 XAU            ${spot:,.2f}/oz   ({g.get('updatedAtReadable', '')})")
    except Exception as e:  # noqa: BLE001
        spot = None
        print(f"现货 XAU            查询失败: {e}")

    fx = {}
    try:
        fx = _json("https://open.er-api.com/v6/latest/USD")["rates"]
        cny = fx.get("CNY")
        if spot and cny:
            print(
                f"汇率                USD/CNY {cny:.4f}   USD/CNH {fx.get('CNH', 0):.4f}"
            )
            print(
                f"换算                ¥{spot / TROY_OZ_G * cny:,.2f}/克"
                f"  ¥{spot * cny:,.0f}/oz"
            )
    except Exception as e:  # noqa: BLE001
        print(f"汇率                查询失败: {e}")

    # --- futures history + indicators -------------------------------------
    try:
        px, chg, series, _ = quote("GC%3DF", rng, "1d")
        closes = [c for _, c in series]
        if spot is None:
            spot = px
        print(f"\nCOMEX GC=F          ${px:,.2f}   {chg:+.2f}%")
        print(f"数据点              {len(closes)}")
        for n in (10, 20, 50, 100, 200):
            if len(closes) >= n:
                ma = sum(closes[-n:]) / n
                print(f"  MA{n:<3d}           {ma:,.2f}   ({px / ma - 1:+.1%})")
        r = rsi(closes)
        if r:
            tag = "超卖" if r <= 30 else "超买" if r >= 70 else "中性"
            print(f"  RSI(14)         {r:.1f}   {tag}")
        ath = max(closes)
        print(f"区间高点           {ath:,.2f}   回撤 {px / ath - 1:+.1%}")
        print(f"区间低点(60d)      {min(closes[-60:]):,.2f}")
        rets = [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]
        for w in (20, 60):
            if len(rets) > w:
                ann = stdev(rets[-w:]) * math.sqrt(252)
                print(f"  {w}d年化波动      {ann:.1%}")
        if len(rets) < 21:
            print("  历史数据不足，无法计算波动率区间")
            sd = None
        else:
            ann20 = stdev(rets[-20:]) * math.sqrt(252)
            sd = ann20 / math.sqrt(252)
        if sd:
            print("\n前瞻 1σ 区间 (20d年化波动)")
            for days, label in ((5, "1周  "), (22, "1个月"), (66, "3个月")):
                s = sd * math.sqrt(days)
                print(f"  {label}  {px * (1 - s):>9,.0f} ~ {px * (1 + s):>9,.0f}")
    except Exception as e:  # noqa: BLE001
        closes = []
        print(f"\nCOMEX 历史         查询失败: {e}")

    # --- cross-asset ------------------------------------------------------
    print("\n跨资产")
    for sym, label in (
        ("DX-Y.NYB", "美元指数 DXY "),
        ("%5ETNX", "美10年收益率 "),
        ("SI%3DF", "白银期货     "),
        ("HG%3DF", "铜期货       "),
        ("GLD", "GLD ETF      "),
        ("GDX", "金矿股 GDX   "),
        ("%5EGSPC", "标普500      "),
        ("%5EIXIC", "纳指         "),
        ("%5EVIX", "VIX          "),
        ("CL%3DF", "WTI原油      "),
    ):
        try:
            p, c, _, _ = quote(sym)
            print(f"  {label}  {p:>10,.2f}   {c:+6.2f}%")
        except Exception:  # noqa: BLE001
            print(f"  {label}  查询失败")

    # --- ratios -----------------------------------------------------------
    try:
        si, _, _, _ = quote("SI%3DF")
        cu, _, _, _ = quote("HG%3DF")
        if spot and si:
            print(f"\n金银比              {spot / si:,.1f}")
        if spot and cu:
            print(f"金铜比              {spot / cu:,.0f}")
    except Exception:  # noqa: BLE001
        pass

    # --- real yield -------------------------------------------------------
    try:
        rows = [
            ln.split(",")
            for ln in _get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10").strip().splitlines()[1:]
        ]
        rows = [r for r in rows if len(r) == 2 and r[1] not in ("", ".")]
        print("\n10年期实际利率 (TIPS, FRED DFII10)")
        for d, v in rows[-5:]:
            print(f"  {d}   {float(v):.2f}%")
        print("  → 实际利率上行=持有黄金的机会成本上升")
    except Exception as e:  # noqa: BLE001
        print(f"\n实际利率            查询失败: {e}")

    print("\n提示: SGE 国内报价与内外价差需另查 references/market-analysis-workflow.md §1")


if __name__ == "__main__":
    main()

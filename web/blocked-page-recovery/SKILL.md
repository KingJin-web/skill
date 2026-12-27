---
name: blocked-page-recovery
description: "Use when a fetch fails: 403/429, paywall, WAF, bot wall."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Research, Archives, Wayback, Paywall, WAF, Fallback]
    related_skills: [grounded-citations]
---

# Blocked-Page Recovery

When a page won't fetch — 403/429, Cloudflare "Just a moment...", a paywall,
or a bot-detection interstitial — don't give up and don't loop on the same
URL. Third-party services often hold a **copy** of the page. Work down this
ladder, cheapest first.

## The ladder

```
1. Wayback Machine  — archive.org "available" API  (snapshot + timestamp)
2. archive.today    — domain rotation: archive.ph → .md → .li → .is
3. Jina Reader      — only if JINA_API_KEY is set  (live server-side render)
4. API-first pivot  — look for /api/, /graphql, .json, or RSS on the same host
5. Real browser     — browser tool as the last, most expensive resort
```

Run it in one shot with the bundled script:

```bash
python3 scripts/recover_page.py "https://example.com/blocked-article" --json
```

The script tries each route in order, validates every body (see "Fake
successes" below), and prints the first genuine hit with its provenance.

## Provenance discipline (non-negotiable)

Every recovered copy carries a provenance you MUST preserve when citing:

| Route | Provenance | How to cite |
|-------|-----------|-------------|
| Wayback / archive.today | `snapshot` | Cite WITH the snapshot date: "as archived 2026-08-06". Never present a snapshot as the live page — it may be stale. |
| Jina Reader | `live` | Server-side re-render of the live page; cite normally. |
| Live fetch / browser | `live` | Cite normally. |

If the user needs *current* data (prices, availability, breaking news), a
snapshot is context, not an answer — say so explicitly and note its age.

## Manual routes

### 1. Wayback Machine (best provenance, try first)

```bash
# Discovery: returns closest snapshot URL + timestamp as JSON
curl -sL "https://archive.org/wayback/available?url={URL}"
# Then fetch archived_snapshots.closest.url
```

For enumerating many snapshots (or recovering deleted pages), the CDX index:

```bash
curl -sL "https://web.archive.org/cdx/search/cdx?url={URL}&output=json&limit=10"
```

CDX intermittently returns 503 under load — if it does, fall back to the
`available` API; don't retry-hammer it.

Works for: any publicly crawled URL. Fails for: robots-blocked sites,
never-crawled URLs, JS-only SPAs (snapshots don't render).

### 2. archive.today (paywalls, deleted content)

User-submitted archives — often has paywalled news articles Wayback lacks.
Rate-limits aggressively (429) and rotates domains, so iterate:

```bash
for d in archive.ph archive.md archive.li archive.is; do
  curl -sL --max-time 20 "https://$d/newest/{URL}" -o ~/.hermes/cache/scratch/page.html \
    -w "%{http_code}" && break
done
```

**Validate the body, not the status code** — a 429 still ships several KB of
rate-limit HTML that looks like a success to a size check alone.

### 3. Jina Reader (anonymous works again; key is optional)

`r.jina.ai` re-renders the live page in a real browser server-side and
returns markdown. It currently answers **without** an API key; if a key is
set, send it:

```bash
curl -s -m 40 "https://r.jina.ai/{URL}"            # works anonymously
curl -s -H "Authorization: Bearer $JINA_API_KEY" "https://r.jina.ai/{URL}"
```

- Handles JS SPAs and **first-party bot walls that reject datacenter IPs** —
specifically mp.weixin.qq.com ("环境异常"), xueqiu.com ("请求异常已被安全策略拦截"),
and 403s on investinglive / fxbrokertrust / cryptoticker. If the body is only
"Security Verification" / a CAPTCHA page, the route failed — do not cite it.
  - Note: mp.weixin.qq.com blocks with a captcha redirect on the origin; r.jina.ai
    returned the full article for xueqiu but also surfaced the origin captcha body.
    Either way, `curl r.jina.ai/{url}` is the first retry after a block.
- The proxy-transcript often prepends a `Title:` line and keeps inline links;
  save the output to a file (`-o`) and read it with read_file to quote exactly.
- Cheapest next step after a blocked browser fetch: DO NOT keep re-fetching the
  same HTML; switch to r.jina.ai or API found in step 4.

### 4. API-first pivot

WAFs protect the HTML surface far more aggressively than the data endpoints
behind it. After 2-3 blocked attempts on a site, stop fighting the HTML and
look for:

- `/api/...`, `/graphql`, or `.json` variants of the page URL
- An RSS/Atom feed (`/feed`, `/rss`, `<link rel="alternate">` in any copy
  you did recover)
- A sitemap (`/sitemap.xml`) revealing canonical URLs that may not be gated

### 5. Syndication mirrors (X/Twitter, …)

X/Twitter 把 HTML 挡在登录墙后面；同一内容有 syndication JSON，直接拿全文、作者、时间、互动数、媒体，不需要登录：

```bash
curl -sL -A 'Mozilla/5.0' 'https://api.fxtwitter.com/<user>/status/<id>' -o /tmp/fx.json
python3 - <<'EOF'
import json; t = json.load(open('/tmp/fx.json'))['tweet']
print(t['author']['name'], '@'+t['author']['screen_name'], t['created_at'], 'likes', t['likes'], 'views', t['views'])
print(t['text'])
for p in (t.get('media') or {}).get('photos', []): print('photo', p['url'])
print('quote:', (t.get('quote') or {}).get('text'))
EOF
```

- 引用推（`quote`）、图片、视频都在同一 JSON 里；用户只丢一个链接时先跑这个，再决定要不要展开。
- 引用时注明是 syndication 镜像（互动数可能略滞后），不要当成 x.com 页面原文。

## Fake successes — routes that LIE

These return HTTP 200 with a plausible body that is NOT the page. The script
rejects them automatically; reject them manually too:

- **Google Cache is dead** (since mid-2024). `webcache.googleusercontent.com`
  returns 200 + tens of KB, but it's a Google Search interstitial with a JS
  redirect, not a cache. Never use it.
- **AMP caches** (`*.cdn.ampproject.org`) mostly return a ~300-byte
  `<title>Redirecting</title>` meta-refresh stub pointing back at the
  original (blocked) URL. Treating that as success creates a fetch loop.
- **Rate-limit bodies**: archive.today 429 pages are multi-KB HTML. Check for
  the target's actual content (title words, expected strings), not just size.

Detection heuristics the script applies: body under a per-route byte floor;
meta-refresh/JS-redirect stubs whose target is the original host; interstitial
titles ("Just a moment", "Redirecting", "Google Search", "Attention Required").

## Proxy relays: don't

Generic "web proxy" relays are man-in-the-middle by construction. Never send
cookies or Authorization headers through one, and don't use them for anything
the user will rely on — provenance is unverifiable. Prefer archives, which at
least timestamp their copies.

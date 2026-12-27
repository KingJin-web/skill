# 无头浏览器视觉验收 + 视觉调参手册

用于「写完整页面 → 逐屏截图 → 视觉打分 → 再改」的迭代循环（浏览器工具 + vision_analyze）。

## 1. 每次调用都要自带导航（标签页会丢）

无头标签页可能在两次工具调用之间回到 `about:blank`，`js()` 会返回 `[]`、`innerHeight` 变成默认值、截图全白。
**规则：把「导航 + 置前 + 等待 + 断言 + 截图」写在同一次 browser_exec 调用里。**

```python
cdp('Emulation.setDeviceMetricsOverride', width=1440, height=900, deviceScaleFactor=1, mobile=False)
cdp('Page.bringToFront')          # 先置前，再导航，动画才会跑
goto_url("http://127.0.0.1:8899/?v=8")
cdp('Page.bringToFront')
time.sleep(10)
print(js("JSON.stringify({ready:!!window.__siteReady, frame:gsap.ticker.frame, vis:document.visibilityState})"))
```

`?v=N` 递增的 query 用来绕开缓存；`Page.reload(ignoreCache=True)` 常被判定为重复输出，直接换 URL 更稳。

## 2. rAF 被暂停 ≠ 页面有 bug

`document.visibilityState === 'hidden'` 时浏览器暂停 rAF → GSAP ticker 停 → loader 卡在 `opacity:1`、`window.__siteReady` 为 false，看起来像「页面挂了」。
**判据：读 `gsap.ticker.frame` 是否递增。** 不涨就是被节流，不是代码问题；`Page.bringToFront()` 后等几秒再看。

页面应暴露一个显式完成信号（`window.__siteReady = true` 放在 `finishLoad()` 最末），验收只看它 + `#loader` 的 opacity，别靠 sleep 猜。

## 3. 截图写法

```python
import base64
r = cdp('Page.captureScreenshot', format='png')
open('/root/.hermes/cache/scratch/shot.png','wb').write(base64.b64decode(r if isinstance(r,str) else r['data']))
```
然后 `vision_analyze(image_url='/root/.hermes/cache/scratch/shot.png', question=...)`。
`capture_screenshot()` 助手会自己切页，容易截到别的状态；CDP 自己写文件最可控。

**长页分屏**：先 `window.__lenis ? window.__lenis.scrollTo(y,{immediate:true}) : window.scrollTo(0,y)`，再截视口。

`captureBeyondViewport=True` + `clip` 会造出**假象**：`position:fixed` 的全屏 canvas 只覆盖视口高度，clip 里就出现一条水平硬切黑带。**这类「硬切边」先怀疑截法，再用真实滚动后的视口截图复核**，别去改 CSS。

## 4. 让 reveal 动画走完再打分

ScrollTrigger 的 reveal 元素未滚动到就还是 `opacity:0`，截出来像「卡片空白」。要么滚到位等 1–2s，要么强制推完时间线：

```python
js("(()=>{ gsap.globalTimeline.progress(1); return 1; })()")
```

`js()` 的返回值必须是可 JSON 序列化的原始值；返回 gsap 对象会报 `Object reference chain is too long`。统一写成 `(()=>{ ...; return 1; })()`。

## 5. 打分提问模板（vision）

一屏一题，问题里限定维度，避免长篇散文：

- 首屏：「是否过曝 / 底座是否自然 / 有无硬切边 / 极光是否呆板 / 1-10 分 + 最影响观感的 1 个问题」
- 区块：「卡片是否完整 / 文字可读性 / 有无空白错位 / 评分」

每轮只修 2–3 个最高收益项，再截一轮；2–3 轮足够，别无限打磨。

## 6. 视觉调参经验（WebGL / Three）

- **极光像一团雾** → 做**多层帘幕**：每层不同 base height（如 .28/.46/.60）、不同光柱频率（18/27/39）、乘性 fbm 做大尺度明暗扰动；下缘用 `smoothstep(-0.055,0.012,d)` 锐化，向上 `exp(-d*2.5)` 渐隐。分辨率从 0.6 提到 `min(1, 1500/innerWidth)`，低分辨率会把光柱糊成雾。
- **加性混合粒子过曝**（整棵树发白）→ 降 light 强度与 `toneMappingExposure`（→1.0）、降 sprite 尺寸与 emissiveIntensity；不要先动粒子颜色。
- **3D 场景底部硬切**（雪丘/地面被 canvas 下沿切一刀）→ 给 canvas 加
  `-webkit-mask-image:linear-gradient(to bottom,#000 72%,rgba(0,0,0,.5) 88%,transparent 100%)`，让它渐隐进背景，比调几何便宜。
- **接触阴影看不见** → 阴影平面高度要由地面函数算（`hillY(x,z)`），写死常量会埋到地表以下。
- **渐变文字后面有矩形暗块** → `background-clip:text` + 动画 的文字上再叠 `filter:drop-shadow()` 会合成出矩形；改 `text-shadow`。
- **右侧一条橙红竖条** → 那是原生滚动条；`html{scrollbar-width:none}` + `::-webkit-scrollbar{width:0;height:0;display:none}`。
- 3D 场景里「空状态」要有常驻氛围物（雪粉/积雪层/高光），否则球体看着像占位符。

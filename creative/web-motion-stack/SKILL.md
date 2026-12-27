---
name: web-motion-stack
description: "Use when building animated web pages: 16 JS motion libs."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [frontend, animation, scroll, webgl, motion, javascript, website]
    related_skills: [p5js, popular-web-designs, claude-design, sketch]
---

# Web Motion Stack — 16 个前端动效库

来自 X 清单（@dariosolenne 转 @0xsoul）的 16 个仓库。**已在本机安装、跑通、量过体积**。写网站时按需挑 1–3 个，不要全上。

## When to Use（何时用）

- 用户要"网站看起来高级 / 有设计感 / 像设计公司做的"
- landing page、作品集、产品页、活动页、数据故事页
- 给内容站（博客/百科）加轻量"质感"
- 用户点名其中某个库（GSAP、Lenis、p5、Three 等）

不要用：只做表单/后台、要求极致加载速度且不做说明的站点。

## 本地安装（已就绪）

```bash
# 位置 /root/weblibs（npm，19 个直接依赖 / 66 包）
# 冒烟测试页 /root/weblibs/demo.html，起静态服务即可看：
cd /root/weblibs && python3 -m http.server 8899   # 然后开 /demo.html
```

重装（版本为 2026-12 实测）：

```bash
cd /root/weblibs && npm i @barba/core @theatre/core @theatre/studio paper typed.js lenis \
  matter-js p5 aos gsap lottie-web motion swiper pixi.js animejs three @react-three/fiber react react-dom
```

## 16 个库：用途 · 体积 · 选型

| 库 | npm | gzip 体积 | 干什么 | 什么时候用 |
|---|---|---:|---|---|
| **GSAP** | `gsap` | 27 KB | 时间线、ScrollTrigger、SplitText | 通用动画主力，首选之一 |
| **Lenis** | `lenis` | 6 KB | 丝滑平滑滚动 | 长页面、叙事页，首选之一 |
| **AOS** | `aos` | 4 KB | 滚动进场淡入 | 最简单的 reveal，博客/落地页 |
| **Swiper** | `swiper` | 43 KB | 触屏轮播 / 3D 卡片 | 产品、图集、推荐位 |
| **Typed.js** | `typed.js` | 3 KB | 标题打字效果 | 仅 hero 一句，易俗，慎用 |
| **Anime.js** | `animejs` | 113 KB | 一套 API 动所有东西 | 轻量替代 GSAP（v5 API 变了） |
| **Motion** | `motion` | 70 KB | 弹簧/手势/退出动画 | React 项目首选（`motion/react`） |
| **Lottie** | `lottie-web` | 74 KB | AE 动画 JSON 播放 | 有现成 AE/JSON 素材时 |
| **Matter.js** | `matter-js` | 25 KB | 2D 物理（重力/碰撞） | 趣味互动、玩具式 demo |
| **p5.js** | `p5` | **301 KB** | 生成艺术、创意编码 | 背景艺术/插画，必须懒加载 |
| **Paper.js** | `paper` | 103 KB | 矢量图形变形 | 需要路径/布尔运算的图形 |
| **PixiJS** | `pixi.js` | **251 KB** | WebGL 2D 高速渲染 | 大量精灵/粒子/游戏化，慎用 |
| **Three.js** | `three` | ~150 KB* | 浏览器 3D | 3D 展示/产品模型；r188 只提供 ESM |
| **React Three Fiber** | `@react-three/fiber` | 取决于 tree-shake | React 里写 Three | React + 3D 才用 |
| **Barba.js** | `@barba/core` | 9 KB | 页面切换过渡（PJAX） | 多页面站；与 SPA/hash 路由冲突 |
| **Theatre.js** | `@theatre/core` | 49 KB | 时间轴可视化编排动画 | 复杂场景/手工关键帧，学习成本高 |

\* three 的 dev ESM（module+core）gzip ~422KB，生产压缩后约 150KB。

## 选型规则（重要）

1. **默认只上 2 个**：GSAP + Lenis；加 AOS 也够。超过 3 个基本是堆料。
2. **首屏 JS 预算 ≤ 150KB gzip**。p5 / pixi / three / lottie / paper 都 > 100KB → 必须 `IntersectionObserver` + 动态 `import()` 懒加载，不进首屏。
3. **尊重 `prefers-reduced-motion`**：`@media (prefers-reduced-motion: reduce)` 里把 transform/动画关掉，JS 里也要判断。
4. **动效服务内容**：首屏先让内容可见（文章/标题/CTA），动画是加分不是门槛。不要靠动画遮挡内容。
5. **别为了动画改路由**：SEO 要 SSR/预渲染，不要 hash 路由。动效别影响 LCP（不要把首图放 canvas 里）。
6. **生产用 min 版**；快速原型可直接引 `node_modules/...` 下的 UMD/min 文件，线上用 esm.sh / jsdelivr。

## 最小可用片段

**GSAP + Lenis（首选组合）**
```html
<script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/lenis@1/dist/lenis.min.js"></script>
<script>
  const lenis = new Lenis({ lerp: 0.1 });
  (function raf(t){ lenis.raf(t); requestAnimationFrame(raf); })(0);
  gsap.from('.hero h1', { y: 30, opacity: 0, duration: .7, ease: 'power2.out' });
  gsap.registerPlugin(ScrollTrigger);
  lenis.on('scroll', ScrollTrigger.update);
</script>
```

**AOS**
```html
<link rel="stylesheet" href="aos.css">
<script src="aos.js"></script><script>AOS.init({ duration: 600, once: true });</script>
<div data-aos="fade-up" data-aos-delay="100">…</div>
```

**Swiper**
```html
<link rel="stylesheet" href="swiper-bundle.min.css">
<div class="swiper"><div class="swiper-wrapper">
  <div class="swiper-slide">A</div><div class="swiper-slide">B</div>
</div><div class="swiper-pagination"></div></div>
<script src="swiper-bundle.min.js"></script>
<script>new Swiper('.swiper', { slidesPerView: 1.2, spaceBetween: 16, pagination: { el: '.swiper-pagination' } });</script>
```

**Typed.js**：`new Typed('.typed', { strings: ['…','…'], typeSpeed: 60, backSpeed: 30, loop: true });`

**p5（实例模式，懒加载）**
```js
const el = document.querySelector('#art');
if (el) new IntersectionObserver((es, o) => es.forEach(e => {
  if (!e.isIntersecting) return;
  import('https://cdn.jsdelivr.net/npm/p5@2/lib/p5.esm.min.js').then(({ default: p5 }) => {
    new p5(p => { p.setup = () => p.createCanvas(600, 200);
      p.draw = () => { p.background(247,245,239); p.circle((p.frameCount % 600), 100, 6); }; }, el);
  }); o.disconnect();
}), { rootMargin: '200px' }).observe(el);
```

**Matter.js（必须有 Render 才会画）**
```js
const eng = Matter.Engine.create();
Matter.World.add(eng.world, Matter.Bodies.rectangle(260, 180, 520, 20, { isStatic: true }));
Matter.Runner.run(Matter.Runner.create(), eng);
const render = Matter.Render.create({ element: el, engine: eng, options: { width: 520, height: 180, wireframes: false } });
Matter.Render.run(render);
```

**Three.js（r188 只走 ESM）**
```html
<script type="module">
  import * as THREE from './node_modules/three/build/three.module.js';
  // 或线上: import * as THREE from 'https://esm.sh/three@0.188';
  const r = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  // …scene / camera / mesh / loop…
</script>
```

更多 10 个库的完整片段（Barba、Theatre、Paper、Lottie、R3F、Motion、Pixi、Anime 等）见 `references/snippets.md`。

## 坑（踩过）

- **anime.js v5 API 变了**：用 `anime.animate(targets, params)` / `anime.createTimeline()`，老写法 `anime({ targets: … })` 不再适用；UMD 全局名 `anime`。
- **three r188 没有 `three.min.js`**：只有 ESM（`three.module.js` + `three.core.js`）；不要引 `build/three.min.js`，会 404。
- **Swiper 14 必须引 CSS**（`swiper-bundle.min.css` 或模块化 `swiper/css`），否则布局全乱。
- **Lenis 要自己起 RAF**（`lenis.raf(t)` 在 `requestAnimationFrame` 里）；和 GSAP ScrollTrigger 要 `lenis.on('scroll', ScrollTrigger.update)`。
- **AOS 要引 CSS + init + data-aos** 三件套；建议 `once: true` 避免来回闪。
- **p5 2.x**：`new p5(sketch, container)` 实例模式避免全局污染；体积 301KB，别放首屏。
- **Matter.js** 只建 Body 不渲染，要 `Matter.Render.create({ element, engine })` + `Render.run`。
- **PixiJS 8** 初始化是 async：`const app = new Application(); await app.init({ resizeTo: container })`。
- **React Three Fiber** 需要 React 19 + three，`<Canvas>` 包场景；只用在 React 项目。
- **Theatre.js**：`@theatre/studio` 只在开发环境引，生产只引 `@theatre/core`。
- **Barba.js** 需要多页面 + `data-barba="wrapper"` / `data-barba="container"`，和 hash 路由/SPA 冲突。
- **Lottie** 要 bodymovin JSON 素材，298KB 播放器；能用 CSS/SVG 动画就别用。
- **Motion v15**：vanilla 用 `import { animate } from 'motion'`，React 用 `motion/react`；UMD 全局 `Motion`。
- **固定像素 canvas 会撑出横向滚动**：`createCanvas(520,180)` 这类宽 canvas 在窄屏上让 `scrollWidth > innerWidth`；给 `canvas { max-width:100%; height:auto; }` + `html,body{overflow-x:hidden}`，验收时用 `document.documentElement.scrollWidth === innerWidth` 确认。
- **Typed / AOS 这类小库别做花活**：标题打字 + 满屏淡入已经是"AI 味道"的典型，克制使用。

## 内容站最小组合（如个人内容站）

- 首选：**CSS transition + IntersectionObserver（0 依赖）**
- 想要质感：**Lenis 6KB + AOS 4KB**
- 预算允许再加 **GSAP ScrollTrigger 27KB**
- 不要上：three / pixi / p5 / lottie / paper（首屏直接翻倍，SEO 无收益）

## 验证方式（改完必须做）

1. 起静态服务 `python3 -m http.server 8899`（在 /root/weblibs 下）
2. 浏览器打开 `demo.html`，确认无 console error、canvas 数量对、滚动有动效
3. 手机宽度（390）无横向滚动（`document.documentElement.scrollWidth === innerWidth`）
4. 开 `prefers-reduced-motion` 时动效应关闭
5. 做完页面要**逐屏截图 + vision 打分**（hero → 每个 section → finale），每轮只修 2–3 项最高收益问题，2–3 轮收手。截图循环的具体写法、`about:blank` 丢页、rAF 被暂停导致 loader 卡住、`captureBeyondViewport` 造出的假硬切边、以及 WebGL 过曝/硬边/暗块的调参经验，见 `references/visual-qa-headless.md`。
6. 改完用 `node --check js/x.js` 校验；**含 `import` 的 ES module 用 `node --input-type=module --check < js/x.js`**（`node --check` 不支持 import）。

## 批量改已生成文件的安全规则

用 `str.replace(old, new)` 改自己的产物时，**先 `assert src.count(old) == 1`**。
`src.index(a)`→`src.index(b)` 切片在 b 出现在 a 之前时会得到空串，而 `src.replace("", new)` 会在**每个字符之间**插入内容，把文件撑成 MB 级乱码。误伤后可用 `ruined.replace(inserted, "")` 精确复原——先别重写文件。

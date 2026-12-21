# 16 个库的最小片段合集（与本机 /root/weblibs 版本一致）

版本（2026-12 实测）：barba 2.10.3 / theatre 0.7.2 / paper 0.17.0 / typed.js 3.0.0 / lenis 1.3.32
/ matter-js 0.20.0 / p5 2.4.0 / aos 2.3.4 / gsap 3.15.1 / lottie-web 5.13.0 / motion 15.0.3
/ swiper 14.5.0 / pixi.js 8.24.0 / animejs 5.1.0 / three 0.188.0 / @react-three/fiber 9.8.2

---

## 1. Barba.js — 页面切换（PJAX）

```html
<div data-barba="wrapper">
  <main data-barba="container" id="main">…</main>
</div>
<script src="@barba/core/dist/barba.umd.js"></script>
<script>
  barba.init({
    transitions: [{
      async leave(data) { await gsap.to(data.current.container, { opacity: 0, duration: .3 }); },
      enter(data) { gsap.from(data.next.container, { opacity: 0, duration: .3 }); }
    }]
  });
</script>
```
注意：需要真实多页面（每个页面有自己的 URL/HTML），SPA/hash 路由用不了。`prevent` 钩子可跳过某些链接。

## 2. Theatre.js — 时间轴编辑器

```js
import * as core from '@theatre/core';
import studio from '@theatre/studio';            // 仅开发环境
studio.initialize();
const project = core.getProject('MyProject', { state: ./state.json });
const sheet = project.sheet('Scene');
const obj = sheet.object('Box', { x: 0, y: 0, rotation: 0 });
obj.onValuesChange(v => { box.style.transform = `translate(${v.x}px,${v.y}px) rotate(${v.rotation}deg)`; });
project.ready.then(() => sheet.sequence.play({ iterationCount: Infinity }));
```

## 3. Paper.js — 矢量图形

```html
<script src="paper-core.min.js"></script>
<canvas id="c" width="400" height="400"></canvas>
<script>
  paper.setup('c');
  const path = new paper.Path.Circle({ center: [200,200], radius: 80, fillColor: '#2f6b45' });
  path.onFrame = () => { path.rotate(0.5); };
</script>
```

## 4. Typed.js — 打字标题

```js
new Typed('.typed', { strings: ['把植物养好。', '是一件小事。'], typeSpeed: 60, backSpeed: 30, loop: true });
```

## 5. Lenis — 平滑滚动

```js
const lenis = new Lenis({ lerp: 0.1, smoothWheel: true });
function raf(t){ lenis.raf(t); requestAnimationFrame(raf); } requestAnimationFrame(raf);
// 与 GSAP:
// lenis.on('scroll', ScrollTrigger.update);
// gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0);
```

## 6. Matter.js — 物理

```js
const { Engine, World, Bodies, Runner, Render } = Matter;
const engine = Engine.create(), world = engine.world;
World.add(world, [Bodies.rectangle(260, 180, 520, 20, { isStatic: true }),
  Bodies.rectangle(5, 90, 10, 180, { isStatic: true }), Bodies.rectangle(515, 90, 10, 180, { isStatic: true })]);
Runner.run(Runner.create(), engine);
setInterval(() => World.add(world, Bodies.circle(260, 10, 12, { restitution: .7 })), 400);
Render.run(Render.create({ element: el, engine, options: { width: 520, height: 180, wireframes: false } }));
```

## 7. p5.js — 生成艺术

```js
import p5 from 'p5';   // 或 <script src="p5.min.js"></script> + new p5(...)
new p5(p => {
  p.setup = () => p.createCanvas(600, 200);
  p.draw = () => { p.background(247,245,239); p.circle(p.frameCount % 600, 100, 6); };
}, document.getElementById('art'));
```

## 8. AOS — 滚动进场

```html
<link rel="stylesheet" href="aos.css">
<div data-aos="fade-up" data-aos-delay="100">…</div>
<script src="aos.js"></script><script>AOS.init({ duration: 600, once: true, offset: 60 });</script>
```

## 9. GSAP

```js
gsap.registerPlugin(ScrollTrigger);
gsap.from('.card', { y: 40, opacity: 0, stagger: .08, scrollTrigger: { trigger: '.grid', start: 'top 80%' } });
// SplitText（3.13+ 全免费）: gsap.from(new SplitText('.t').chars, { y: 20, opacity: 0, stagger: .02 });
```

## 10. Lottie

```js
lottie.loadAnimation({ container: el, renderer: 'svg', loop: true, autoplay: true, path: '/anim.json' });
```

## 11. React Three Fiber

```jsx
import { Canvas } from '@react-three/fiber';
<Canvas><ambientLight intensity={1.2} /><directionalLight position={[2,3,4]} />
  <mesh><icosahedronGeometry args={[1,1]} /><meshStandardMaterial color="#2f6b45" /></mesh>
</Canvas>
```

## 12. Motion (motion.dev)

```js
import { animate, scroll, inView } from 'motion';
animate('.box', { x: 100 }, { duration: 1 });
inView('.card', () => animate('.card', { opacity: [0, 1], y: [20, 0] }));
```

## 13. Swiper 14

```js
new Swiper('.swiper', { slidesPerView: 1.2, spaceBetween: 16, loop: true,
  pagination: { el: '.swiper-pagination', clickable: true },
  breakpoints: { 640: { slidesPerView: 3 } } });
```

## 14. PixiJS 8（async init）

```js
const app = new PIXI.Application();
await app.init({ resizeTo: container, backgroundAlpha: 0 });
container.appendChild(app.canvas);
const g = new PIXI.Graphics().circle(60, 60, 30).fill(0x2f6b45);
app.stage.addChild(g);
app.ticker.add(t => { g.x += 2; });
```

## 15. Anime.js v5

```js
anime.animate('.box', { x: 120, rotate: '1turn', duration: 800, ease: 'outExpo' });
const tl = anime.createTimeline({ defaults: { duration: 600 } });
tl.add('.a', { x: 100 }).add('.b', { y: 40 }, '-=400');
```

## 16. Three.js（ESM）

```js
import * as THREE from 'three';
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setSize(w, h); el.appendChild(renderer.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(45, w / h, .1, 100);
cam.position.z = 4;
const mesh = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshStandardMaterial({ color: 0x2f6b45 }));
scene.add(mesh, new THREE.AmbientLight(0xffffff, 1.2));
(function loop(){ mesh.rotation.y += .006; renderer.render(scene, cam); requestAnimationFrame(loop); })();
```

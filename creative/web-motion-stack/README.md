# 16 个前端动效库选型手册

> GSAP / Lenis / AOS / Swiper / p5 / Three 等 16 个库的用途、体积、选型与踩坑。

**仓库路径**：`creative/web-motion-stack`

## 何时用

写网站要「看起来高级 / 有设计感」、做 landing page / 作品集 / 内容站质感。

## 核心要点

- 默认只上 2 个：GSAP + Lenis；超过 3 个基本是堆料
- 首屏 JS 预算 ≤ 150KB gzip；>100KB 的库必须懒加载
- 尊重 prefers-reduced-motion；动效服务内容
- 内容站最小组合：CSS + IntersectionObserver（或 Lenis + AOS）
- 踩过的坑：anime v5 API 变了、three r188 没有 three.min.js、Swiper 14 必须引 CSS…

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |
| `references/snippets.md` | 参考文档 |
| `references/visual-qa-headless.md` | 参考文档 |

## 安装

```bash
cp -r creative/web-motion-stack ~/.hermes/skills/creative/
```

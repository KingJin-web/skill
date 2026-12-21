# 被拦页面抓取恢复（403 / 429 / 付费墙 / WAF）

> 抓取失败时的降级阶梯、证据链纪律，以及哪些「成功」是假的。

**仓库路径**：`web/blocked-page-recovery`

## 何时用

网页抓取 403 / 429、付费墙、WAF、bot 拦截。

## 核心要点

- 阶梯：直连 → 换 UA → 代理 → Wayback / 缓存
- provenance 纪律：每个来源必须可追溯、标明抓取时间
- 警惕 fake success：200 但返回的是验证页 / 登录页
- 附 scripts/recover_page.py 可直接用

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |
| `scripts/recover_page.py` | 脚本 |

## 安装

```bash
cp -r web/blocked-page-recovery ~/.hermes/skills/web/
```

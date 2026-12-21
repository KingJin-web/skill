# 个人 skill 仓库同步（KingJin-web/skill）

> 把自写 skill 打包成带文档的 GitHub 仓库，并每天自动 commit / push。

**仓库路径**：`github/skill-repo-sync`

## 何时用

上传 / 同步 skill 到 GitHub 仓库、新写 skill 要进仓库、同步失败排查。

## 核心要点

- SKILLS 白名单 + 自动生成 README + git push
- cron 8948079d020e 每天 04:30 自动同步
- ssh-agent + askpass 处理带口令的部署 key
- public 仓库：上传前按 SCRUB 列表脱敏

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |

## 安装

```bash
cp -r github/skill-repo-sync ~/.hermes/skills/github/
```

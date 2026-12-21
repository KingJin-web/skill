# nginx vhost 故障诊断与恢复

> nginx -t 失败、reload 后端口消失、vhost 目录丢失的诊断与恢复（宝塔环境）。

**仓库路径**：`devops/nginx-vhost-troubleshooting`

## 何时用

nginx -t 报错、reload 后端口消失、vhost 目录/文件丢失。

## 核心要点

- 动 reload 之前先存证（配置备份 + 当前监听端口）
- [emerg] mkdir() ... failed 的排查路径
- 从面板 / 备份恢复被删或被面板改写掉的 vhost
- references/ 记录宝塔面板 nginx 的目录与坑

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |
| `references/baota-panel-nginx.md` | 参考文档 |

## 安装

```bash
cp -r devops/nginx-vhost-troubleshooting ~/.hermes/skills/devops/
```

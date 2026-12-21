# 服务器磁盘清理 + OOM 刷屏排查

> 磁盘 100%、/var/log 涨到数 GB、messages 被 "Out of memory" 刷屏时的安全清理与取证流程。

**仓库路径**：`devops/server-cleanup-oom-triage`

## 何时用

磁盘爆满、日志爆炸、OOM 刷屏、发现伪装进程（假 kswapd0 / 零宽字符）。

## 核心要点

- 先摸底（df / du / journalctl）再动手，绝不先删
- 安全清理清单：journal vacuum、apt 缓存、docker prune、旧内核
- 假 kswapd0 → cgroup → 容器 的木马定位手法
- 验证步骤与常见陷阱（删了文件空间没释放等）

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |

## 安装

```bash
cp -r devops/server-cleanup-oom-triage ~/.hermes/skills/devops/
```

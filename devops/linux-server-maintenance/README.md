# Linux 服务器清理与诊断

> 服务器清理类任务的完整工作流：摸底 → 分类 → 征得同意 → 执行 → 验证 → 找根因。

**仓库路径**：`devops/linux-server-maintenance`

## 何时用

用户说「清理服务器 / 磁盘满了 / 空间不足 / 日志太大 / 内存一直被杀 / OOM」。

## 核心要点

- 六步纪律：先摸底、再分类、经同意、后执行、验结果、找根因
- Docker 空间回收、系统缓存清理
- OOM / 伪装进程取证：假 kswapd0（零宽字符）→ cgroup → 容器 的木马定位手法
- 验证步骤与常见陷阱（删了文件空间没释放、硬链接重复计数等）

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |
| `references/case-oom-spam-fake-kswapd.md` | 参考文档 |
| `references/hermes-disk-cleanup.md` | 参考文档 |

## 安装

```bash
cp -r devops/linux-server-maintenance ~/.hermes/skills/devops/
```

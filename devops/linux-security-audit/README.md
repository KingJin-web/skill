# Linux 服务器安全审计（后门排查 + SSH 加固）

> 13 项只读取证清单 + SSH「先放公钥再关密码」防锁死加固流程。

**仓库路径**：`devops/linux-security-audit`

## 何时用

查杀后门 / 安全检查 / 排查入侵 / 加固 SSH / 关掉密码登录 / 换密钥登录。

## 核心要点

- 全程只读取证，不动任何东西；先对照本机基线再定性异常
- 公网机 btmp 几万条爆破是常态噪音，有 fail2ban 不必紧张
- 改配置硬顺序：先放公钥 → 验证能登录 → 再关密码
- OpenSSH 先出现的值生效：改前先查 /etc/ssh/sshd_config.d/*.conf

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |
| `references/server-baseline.md` | 参考文档 |

## 安装

```bash
cp -r devops/linux-security-audit ~/.hermes/skills/devops/
```

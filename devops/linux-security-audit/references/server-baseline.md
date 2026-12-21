# 已知良好基线：华为云 ECS <server-name>（宝塔 + Vaultwarden 机）

2026-11-23 全面查杀审计结论：未发现后门/木马（13 项检查全过）。本文件供下次审计 diff 定性，新出现的组件要对照这里判断是否本来就有。

## 官方/已知组件（不算可疑）
- 华为云插件：ces-uniagent、uniagentd（外连 100.125.255.x 内网段）、telescope、hostguard（→100.125.255.100:10180）、cloudResetPwdAgent
- 宝塔：BT-Panel（监听 24519）、BT-Task、BT-FirewallServices、fail2ban（/www/server/panel/pyenv 内）
- Hermes：/root/.hermes/hermes-agent、hermes-gateway.service（外连 43.163.x 腾讯 API）
- cron：root 仅一条 `/www/server/cron/3ab48c27ec99cb9787749c362afae517`（每日 19:39，内容 = acme_v2.py 证书续签，LE 短周期证书）

## 对外监听（全部可归属）
| 端口 | 进程 | 说明 |
|---|---|---|
| 22 | sshd | root 仅密钥登录（11-23 00:22 起 PasswordAuthentication no） |
| 80/443 | nginx | 站点（IP 直访 <server-ip>） |
| 888 | nginx | 宝塔 phpMyAdmin 端口，当前 404 |
| 24519 | BT-Panel | 面板 |
| 16210 | docker-proxy | Vaultwarden，绕过 UFW 直接暴露（UFW 规则里无此端口） |

## 审计时发现（2026-11-23 状态）
- SSH：`permitrootlogin yes` + `passwordauthentication yes`，btmp 累计 44,878 次爆破（TOP 117.250.209.243 / 181.39.31.202 各上万）；fail2ban sshd jail 正常，封 6 个 IP。→ 用户选定方案 1：加公钥 → 验证 → 关密码登录。执行时注意 sshd_config.d 覆盖问题。
- authorized_keys 当时为空文件；仅 root 一个可用账号。
- UFW：default deny，放行 22/80/443/24519，logging off。
- 主人常用登录 IP：223.150.200.120、223.150.119.99（湖南电信）。陌生 IP 出现在 Accepted 里即异常。
- 历史遗留：bash_history 里有 linuxserver/chrome 容器运行痕迹（曾因此 OOM），容器已不在。

## 加固后基线（2026-12-05 复审）
- SSH：`permitrootlogin without-password` + `passwordauthentication no`（主配置与 50-cloud-init.conf 双改）；authorized_keys 仅主人 ed25519 `SHA256:Z+YWbKc4…Muohc`。
- 密码登录成功共 4 次，**全部是 11-22 加固前、全部来自主人 IP 223.150.200.120**；11-23 00:22 之后密码成功 0 次、密码尝试（Failed password）0 次。
- 密钥登录 17 次，全部同一指纹，来源 223.150.200.120 / 223.150.252.78 / 223.150.252.121（均湖南郴州电信，动态 IP）。
- 加固后仍有约 2,700 次/周“Invalid user + preauth disconnect”探测，止于协议层，属常态噪音；`Failed password` 计数应长期为 0，**一旦出现即为异常**。
- 账号面：UID0 仅 root；多余账号 `springboot`（UID1001、/bin/sh、密码锁定、无 home、从未登录，12-01 00:10 由 root useradd，来源未确认），复核时先确认是否主人自建。
- UFW 放行已扩大到 22/80/443/24519/18090；对外监听另有 nginx 888/18081/18091、docker Vaultwarden 16210。
- auth.log 仅保留约 5 周（当前最早 11-03），回溯窗口有限。
- 取证产物：/root/security/audit_20261205/（原始日志 + 简报）。
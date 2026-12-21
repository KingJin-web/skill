---
name: linux-security-audit
description: Linux 服务器漏洞/后门排查与 SSH 加固。当用户说"查杀后门/有没有漏洞/安全检查/排查入侵/查杀木马/加固SSH/关掉密码登录/换密钥登录"时使用。含伪装进程、持久化、SSH后门、篡改校验、登录审计、网络暴露面的全套只读取证命令，以及"先放公钥再关密码"的防锁死加固流程。
category: devops
---

# Linux Security Audit（服务器查杀后门/漏洞排查）

核心纪律：**全程只读取证，不动任何东西；先对照本机已知基线再定性异常**。公网机 btmp 里几万条爆破是常态噪音，有 fail2ban 就不必紧张，别见到爆破计数就宣布沦陷。

## 一、只读取证清单（按顺序跑，输出可留档）

### 1. 伪装进程 / 挖矿
```bash
# 假内核线程：真内核线程 PPID=2，非 2 的都是用户态伪装
ps -eo pid,ppid,comm | awk '$3 ~ /swapd|kworker|migration|rcu_/ && $2 != 2'
# 进程名混零宽字符（U+200B/200C/200D/FEFF）
ps -eo comm --no-headers | sort -u | grep -P "[\x{200B}-\x{200D}\x{FEFF}]"
# 挖矿/落地关键词
ps -eo args --no-headers | grep -iE "minerd|xmrig|stratum|kdevtmpfsi|kinsing|/tmp/|/dev/shm" | grep -v grep
```

### 2. 持久化
```bash
cat /etc/ld.so.preload 2>/dev/null   # 存在即高度可疑（rootkit 挂钩点）
crontab -l; cat /etc/crontab; ls /etc/cron.d/; cat /var/spool/cron/crontabs/*
systemctl list-unit-files --type=service --state=enabled; systemctl list-timers --all
cat /etc/rc.local 2>/dev/null
```
面板机注意：宝塔的 crontab 有一条 hash 文件名脚本属正常，但要 `head` 看内容定性——证书续签脚本内容是 `acme_v2.py --renew_v2=1`。

### 3. SSH 后门 / 账号
```bash
for d in /root /home/*; do [ -f "$d/.ssh/authorized_keys" ] && echo "--- $d ---" && cat "$d/.ssh/authorized_keys"; done
awk -F: '$3==0 {print $1}' /etc/passwd                    # UID=0 只应有 root
grep -vE "(nologin|false|sync)$" /etc/passwd              # 有 shell 的账号逐个认
sshd -T | grep -iE "^(permitrootlogin|passwordauthentication|port |x11forwarding|allowtcpforwarding|permitemptypasswords)"
```

### 4. 核心命令篡改校验
```bash
dpkg -V openssh-server coreutils bash sudo login openssl nginx   # 无输出 = 未被篡改
```

### 5. 登录审计
```bash
grep "Accepted password" /var/log/auth.log | grep -oE "from [0-9.]+" | sort | uniq -c | sort -rn
grep -E "useradd|usermod|groupadd|chpasswd" /var/log/auth.log | tail
last -a -n 15
lastb | awk '{print $3}' | sort | uniq -c | sort -rn | head    # 爆破 IP TOP
```
成功登录 IP 应全部是主人自己的常用 IP（对照 last 历史记录）。

### 6. 网络暴露面
```bash
ss -tulpn | grep -v "127.0.0.1\|::1\|\[::1\]"             # 每个监听端口都要能归属
ss -tnp state established | grep -v "127.0.0.1\|::1"
ufw status verbose; fail2ban-client status sshd; docker ps -a
```
**关键陷阱：Docker 绕过 UFW。** docker-proxy 在 iptables DOCKER 链直接放行，`ufw status` 里根本没列的端口照样可能公网可达（本机 Vaultwarden 16210 即如此）。评估暴露面以 `ss -tulpn` + 端口归属为准，不能只信 UFW 规则。

### 7. 文件落地
```bash
ls -laR /tmp /dev/shm
find /etc /usr/local/bin /usr/bin -type f -mtime -7
```
宝塔机注意：`/etc/ufw/btsh/*.sh`（按国家代码命名 LT/TR/ID...）是宝塔屏蔽国家脚本，正常，别当可疑项。

## 二、判定基线（全部满足才算干净）
- 假内核线程 = 0，零宽字符进程 = 0
- 成功登录 IP 全是主人常用 IP；无 useradd/sudo 异常记录
- dpkg -V 无输出；ld.so.preload 不存在
- 每个监听端口都能归属已知服务；外连只有云厂商插件和自家 API
- 云厂商 agent 的常驻进程/内网外连不算可疑（华为云 uniagentd/telescope/hostguard → 100.125.x）

## 三、SSH 加固（关密码登录）防锁死流程
顺序绝对不能反：**先放公钥 → 用户验证密钥能登录 → 再关密码**。authorized_keys 是空文件很常见，先加钥匙再拆密码。
1. 写入公钥：
   ```bash
   mkdir -p ~/.ssh && chmod 700 ~/.ssh
   echo "<公钥整行>" >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys
   ```
2. 让用户开新终端确认密钥能登录（不可跳过）。
3. 改配置前先查 `/etc/ssh/sshd_config.d/*.conf`——OpenSSH **先出现的值生效**，Include 在文件头，sshd_config.d 里的设置会覆盖主文件后面的行，改主文件不生效是经典锁死原因。
4. 设 `PermitRootLogin prohibit-password` + `PasswordAuthentication no`，`sshd -t && systemctl reload ssh`（reload 不踢现有会话；当前会话保持别退，直到新连接验证过）。
5. 复核：`sshd -T | grep -iE "permitrootlogin|passwordauthentication"`。

### 引导用户生成密钥（用户本地是 Windows PowerShell）
- PowerShell 不认 `%USERPROFILE%`（会按字面量拼路径报错），要用 `type ~\.ssh\id_ed25519.pub`
- 生成：`ssh-keygen -t ed25519 -C "备注"` → 三连回车
- 只让用户发 .pub 那一行；私钥（无后缀文件）不外发

## Pitfalls
- hash 文件名的 cron 先看内容再定性，文件名本身不能说明问题。
- 改 SSH 配置前必须确认回滚路径：公钥已放、当前会话保持、新会话验证通过。
- 被审批系统拦下的命令（如 curl 外网可达性测试）停下汇报，不换姿势重试。
- 本机历史基线见 references/server-baseline.md，下次审计先 diff 再定性。
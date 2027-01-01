---
name: linux-server-maintenance
description: Linux 服务器清理与诊断：磁盘满、日志爆炸、OOM 刷屏排查、Docker 空间回收、缓存清理、伪装进程取证。当用户说"清理服务器/磁盘满了/空间不足/日志太大/内存一直被杀/OOM"，或发现 /var/log 巨大、docker 占用高、磁盘 100% 时使用。
category: devops
metadata:
  hermes:
    related_skills: [linux-security-audit, docker-selfhost-service]
---

# Linux Server Maintenance（服务器清理与诊断）

清理类任务的核心纪律：**先摸底、再分类、经同意、后执行、验结果、找根因**。磁盘 100% 满时跳过摸底直接删，最容易误删用户数据。

## Workflow

### 1. Survey（只读摸底，绝不先删）

```bash
df -h /                                    # 哪个分区满
du -h --max-depth=1 / 2>/dev/null | sort -rh | head -12   # 顶层大头
du -h --max-depth=1 /var/log /root 2>/dev/null | sort -rh  # 常见嫌疑目录
ls -lhS /var/log/ | head -15               # /var/log 散文件（子目录 du 加起来对不上时看这里）
journalctl --disk-usage                    # journal 占用
docker system df                           # docker 四类占用 + reclaimable
docker ps -a --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"   # 在跑什么容器
docker images                              # 哪些镜像没有容器引用
free -h                                    # 内存/swap 状态
```

注意：`du /var/log` 与子目录之和对不上时，大头在散文件里（messages、syslog、btmp 等）。

### 2. Classify（分类，向用户展示表格）

安全项（可删）：

| 项目 | 操作 |
|---|---|
| 正在写入的巨型日志 | `truncate -s 0 <file>`（不要 rm！） |
| 已轮转日志 *.1 / *.gz | `rm`（先 `ls` 确认） |
| journal | `journalctl --vacuum-size=100M` |
| 无容器引用的镜像 | `docker image prune -a -f`（先确认 running 容器列表） |
| npm 缓存 | `npm cache clean --force` |
| apt 缓存 | `apt-get clean` |
| pnpm | `pnpm store prune`（只清未引用部分） |

绝不能动：Hermes 本体（`~/.hermes/hermes-agent` 含 .git/venv）、用户项目目录、用户文档、在跑容器所依赖的镜像。

Hermes 宿主机的专门清理清单（`~/.hermes/tools` 旧版本、pnpm/uv 缓存、venv 判活）见 `references/hermes-disk-cleanup.md`。

### 3. Consent（破坏性操作先拿用户点头）

- 把计划按"项 + 大小 + 风险"列成表格给用户选：全部清 / 只清缓存 / 自定义。
- **destructive 命令批量合并成一条**并说清楚内容；被审批系统拦截时停下汇报，等用户明确同意再继续，不要换姿势重试同一操作。

### 4. Execute + Verify

```bash
truncate -s 0 /var/log/messages   # 活跃日志用 truncate
rm -f /var/log/syslog.1 /var/log/kern.log.1 ...   # 轮转文件才 rm
journalctl --vacuum-size=100M
docker image prune -a -f
npm cache clean --force; apt-get clean
df -h /                            # 验证，对比前后给用户表格
```

### 5. Root Cause（清完必须回答：为什么会长回来？）

日志膨胀几乎总有推手：OOM 刷屏、服务报错循环、调试级别日志。不清根因，几天后原样复发。排查方法见下节和 `references/case-oom-spam-fake-kswapd.md`。

## OOM / 伪装进程取证（日志被内核消息刷爆时）

1. `grep -c "Out of memory" /var/log/messages` + `tail -3` 看频率与被杀进程名。
2. **看 oom-kill 注释行归因**：

```bash
grep "oom-kill" /var/log/messages | tail -1 | grep -o "cpuset=[^,]*"   # cpuset=docker-<hash>.scope → 在容器里
docker ps -q --no-trunc | grep <hash前12位>                             # hash 即容器完整 ID
```

3. **识别伪装**：真内核线程 kswapd0 特征是 PPID=2、名字恒定纯 ASCII。名字里混入零宽不可见字符（U+200B/200C/200D/FEFF，如 `k​swa‍pd0`，每次重生位置还变）= 用户态木马伪装签名（常见于挖矿，占几百 MB 被 OOM 反复杀掉又拉起）。验证：

```bash
grep "Out of memory" /var/log/messages | tail -1 | grep -o "([^)]*)" | hexdump -C | head
```

4. 找用户态假货：`ps -eo pid,ppid,comm | awk '$3 ~ /swapd/ && $2 != 2'`（真内核线程 PPID=2，被排除）。
5. 若在容器里：删掉该容器即断宿主（先和用户确认容器可弃；同时检查它挂载的 volume 和宿主机 cron 有没有被写入）。若在宿主机上，查重生机制：`crontab -l`、`/etc/cron.d/`、`/var/spool/cron/crontabs/`、`systemctl list-timers`、`/etc/rc.local`、`/proc/<PID>/exe` 抓落点。
6. 验证：等 1–2 分钟再查

```bash
grep "Out of memory" /var/log/messages | tail -1          # 时间应停在操作之前
ps -eo pid,ppid,comm | awk '$3 ~ /swapd/ && $2 != 2' | wc -l   # 应为 0
ls -lh /var/log/messages; df -h /                          # 大小稳定、空间回来
```

## Pitfalls

- **服务被 SIGKILL 但 dmesg 里没有 `Out of memory` 行**：看 `journalctl -u earlyoom`（`mem avail: 8 of 1775 MiB`）和 journald 的 `Under memory pressure, flushing caches`，再看该 unit 的 `memory swap peak` —— 若是 `0B`、earlyoom 报 `swap free: 100%`，说明 swap 压根没被用过。
- **swap 从不使用 → 先查 `/proc/sys/vm/swappiness`，不要只看 `/etc/sysctl.d/*.conf`**：`/etc/sysctl.conf` 在 `sysctl.d` 之后应用，里面残留的 `vm.swappiness=0` 会覆盖 drop-in 里刚写的 60，内存一紧就直接杀服务。改 `/etc/sysctl.conf` 本身（先 cp 备份），`sysctl -w vm.swappiness=60` 后回读 `/proc/sys/vm/swappiness` 验证。
- **活跃日志用 rm 不释放空间**：进程仍持有 fd，必须 `truncate -s 0`。
- **docker 的 reclaimable 虚高**：共享层被重复计算，实际回收可能只有报告值的 ~40%。向用户汇报预期时要打折。
- **`du` 会重复计硬链接**：pnpm store 与 `~/.hermes/cache/pnpm`、npm `_cacache` 之间有硬链接，逐目录相加再加进总量会虚高（`du -xh --max-depth=1` 报 86M 而 `du -sh` 报 459M 属正常）。要单目录真实值用 `du -sh`，合并总量用 `du -shc A B`；报"可回收"前复核，并写成估计而非承诺。
- **删版本目录前先看锁定文件**：`~/.hermes/tools/facts.json` 记录当前锁定的工具版本（chromium / node / cua-driver 等），只有在它之外的旧版本目录才是候选——删掉在用的那一版会直接弄坏浏览器工具。
- **`pkill -f '<pattern>'` 会杀掉自己**：在 `bash -c` 里执行时整条命令行都含这个 pattern，pkill 会先给自己发 SIGTERM（表现为 `exit_code -15`、无输出）。按端口找 PID（`ss -lntp | grep :PORT`、`fuser -k PORT/tcp`）或先 `pgrep -af` 记 PID 再 `kill <pid>`。
- **bash 一行式复杂循环容易引号炸掉**（`unexpected EOF while looking for matching quote`）：带嵌套引号的逻辑先写成脚本文件再执行。
- **抓伪装进程要蹲守循环**：它被 OOM 杀后 9 秒重生，单次 ps 可能恰好扑空；用 `for i in $(seq 1 30); do ... sleep 1; done` 轮询，配合日志时间戳判断。
- **内存 ≤2G 的机器跑浏览器类容器（brave/chrome）极易 OOM**：给容器加 `--memory=512m` 可把 OOM 限制在容器内。
- **SSH 爆破记录（Invalid user）在公网机上是常态噪音**：有 fail2ban 时不必紧张。
- 清理报告用表格 + 前后对比数字；本机用户偏好中文。

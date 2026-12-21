---
name: server-cleanup-oom-triage
description: 服务器磁盘爆满清理 + OOM 日志刷屏排查。当磁盘 100%、/var/log 达数 GB、messages 被 "Out of memory" 刷屏、或发现伪装进程(假 kswapd0/零宽字符)时使用。含安全清理清单、挖矿木马定位手法(cgroup→容器)、验证步骤与陷阱。
---

# 服务器磁盘清理 + OOM 刷屏排查

## 标准流程

### 第一步:摸底(全部只读,不动任何东西)

```bash
df -h /
du -h --max-depth=1 / 2>/dev/null | sort -rh | head
du -h --max-depth=1 /var/log | sort -rh | head
ls -lhS /var/log/ | head -15
free -h
docker system df 2>/dev/null; docker ps -a --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"
```

判断技巧:/var/log 子目录之和远小于总大小时,大头在根下的散文件(如 messages)。

### 第二步:向用户汇报 + 确认后再清理

先给出「项/大小/说明/风险」表格和预计释放总量,让用户选方案。用户拒绝某条命令后停下来等明确同意,不要换个命令变相重试。

### 第三步:安全清理清单

| 项 | 命令 | 注意 |
|---|---|---|
| 活跃写入的大日志 | `truncate -s 0 /var/log/messages` | 不要 rm,rsyslog 持有 fd,rm 不释放空间 |
| 已轮转旧日志 | `rm -f /var/log/syslog.[0-9]* /var/log/kern.log.* /var/log/btmp.1` | 先 ls 确认 |
| systemd journal | `journalctl --vacuum-size=100M` | 保留最近日志便于排查 |
| Docker 未用镜像 | `docker image prune -a -f` | 先核对 `docker ps` 容器用的镜像;"reclaimable" 数字因共享层重复计算偏大,实际回收少 |
| npm 缓存 | `npm cache clean --force` | |
| pnpm | `pnpm store prune` | 只清未引用部分 |
| apt | `apt-get clean` | |

不要动:/root/.hermes/hermes-agent(Hermes 本体)、用户项目文件、运行中容器及其镜像。

### 第四步:OOM 元凶定位(实战路径)

1. 看被杀进程名:
   ```bash
   grep "Out of memory" /var/log/messages | tail -3
   ```
2. **零宽字符检测**:伪装进程名里掺了 U+200B/200C/200D/FEFF 等不可见字符,每次重生位置还会变(如 `k‌swapd0` / `kswa​pd0`)。验证:
   ```bash
   grep "Out of memory" /var/log/messages | tail -1 | grep -o "([^)]*)" | hexdump -C | head
   ```
   真内核线程 kswapd0 名字固定纯 ASCII。
3. **cgroup 定位宿主**:oom-kill 注释行带 `cpuset=docker-<64位hash>.scope`,hash 就是容器完整 ID:
   ```bash
   grep "oom-kill" /var/log/messages | tail -1 | grep -o "cpuset=[^,]*"
   docker ps -q --no-trunc | grep <hash前12位>
   ```
   木马藏在容器里时,删容器+镜像即断根(挖矿进程被 OOM 杀后几秒重生,宿主没了就不再重生)。
4. 若木马在宿主机上,查重生机制:`crontab -l`、`/etc/cron.d/`、`/var/spool/cron/crontabs/`、`systemctl list-timers`、`/etc/rc.local`、`/proc/<PID>/exe` 抓落点。
5. 区分真假 kswapd:
   ```bash
   ps -eo pid,ppid,comm | awk '$3 ~ /swapd/ && $2 != 2'
   ```
   PPID=2 是真内核线程;非 2 的都是用户态伪装。

### 第五步:验证

操作后等 1-2 分钟:

```bash
grep "Out of memory" /var/log/messages | tail -1        # 时间应停在操作之前
ps -eo pid,ppid,comm | awk '$3 ~ /swapd/ && $2 != 2' | wc -l   # 应为 0
df -h /
ls -lh /var/log/messages                                 # 应稳定不再增长
```

## 陷阱

- `rm` 正在被写的日志文件不释放磁盘空间,必须 truncate。
- 内存 ≤2G 的机器跑浏览器类容器(brave/chrome)极易 OOM;给容器加 `--memory=512m` 可把 OOM 限制在容器内。
- 容器是长期被入侵的载体时,除了删容器,还要检查它挂载的 volume 和宿主机 cron 是否被写入。
- SSH 爆破记录(Invalid user)在公网机器上是常态噪音,有 fail2ban 时不用紧张。
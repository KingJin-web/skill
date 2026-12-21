# Case：9.3G messages 刷屏 → 容器内伪装 kswapd0 挖矿木马（2026-11-22，腾讯云 1.7G 内存 ECS）

## 现象链
- `/` 40G 用了 38G（100%，仅剩 125M），`/var/log` 12G，但子目录合计 <1G → 大头是散文件。
- `/var/log/messages` 单文件 9.3G，内容几乎全是内核 OOM 消息，每 9~10 秒一轮（杀掉→重生→再杀）。
- 被杀进程名为 `kswapd0`，但每次出现的隐形字符位置不同：`k⁠swa​pd0` / `ksw‍ap⁠d0` / `ks﻿wa‍pd0`（零宽空格 U+200B、U+200C、U+200D、U+FEFF 等混入）。

## 判定为伪装的三条铁证
1. 真内核线程 kswapd0 名字恒定、PPID=2；此物是用户态进程（UID=0、有 exe、可被 OOM 杀、total-vm≈2.5G、anon-rss≈670M）。
2. 名字含零宽不可见字符且逐次变化 —— 典型的避开 `ps | grep kswapd0` 精确匹配的伪装手法。
3. OOM 注释行 `task_memcg=/system.slice/docker-28a508ec....scope` —— 宿主在容器里。

## 定位容器
```bash
grep "oom-kill" /var/log/messages | tail -1 | grep -o "cpuset=[^,]*"
# cpuset=docker-28a508ecdba0....scope
docker ps -q --no-trunc | grep 28a508ecdba   # 前 12 位即可匹配
```

## 处置与验证
- 用户确认容器可弃后：`docker rm -f brave && docker rmi lscr.io/linuxserver/brave:latest`（容器+镜像共回收 ~4.6G）。
- 宿主消失 → 无重生 → 伪装进程绝迹，无需主机侧持久化清理（cron/systemd/rc.local 均干净，宝塔 cron 为正常证书续期）。
- 验证：`grep "Out of memory" /var/log/messages | awk '时间戳>删除时刻' | wc -l` 为 0；文件大小稳定不再增长；`ps -eo pid,ppid,comm | awk '$3 ~ /swapd/ && $2 != 2'` 无输出。

## 教训
- 磁盘爆满的表象（日志 9.3G）只是症状，根因（容器内挖矿木马触发 OOM 循环）藏在 oom-kill 注释行里 —— **truncate 之前先读日志内容**。
- 1.7G 小内存机 + 浏览器类容器 = OOM 高危组合；此类容器应加 `--memory` 限制。
- 顺带噪音：`messages` 里同时混有正常 UFW BLOCK 和 sshd 爆破记录（有 fail2ban），不要误判为入侵扩大化。

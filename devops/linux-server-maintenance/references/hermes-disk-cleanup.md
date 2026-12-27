# Hermes 宿主机磁盘清理对照表

量级来自一次实扫（40G 盘已用 25G 时），数字会漂，但「什么能删、什么别动」的结论稳定。

## 大头分布与处置

| 路径 | 量级 | 处置 |
|---|---|---|
| `~/.npm/_cacache` | 1.1G | 纯缓存，`npm cache clean --force` |
| `~/.hermes/cache/pnpm` + `~/.local/share/pnpm` | 459M + 988M（硬链接共享，`du -shc` 合并 1.5G） | 清 cache 目录；store 用 `pnpm store prune` |
| `~/.hermes/cache/uv` | 397M | 可删，用时重下 |
| `~/.hermes/tools` | 2.2G | 只删旧版本（见下），当前版本别动 |
| `~/.hermes/hermes-agent` | 3.0G | 只删 `venv`（见下）；`.git` 928M / 111,114 commits，shallow 会坏 update，gc 收益小 |
| `~/.hermes/node` | 868M | hermes-web-ui 的 Node 运行时，进程在用，保留 |
| `~/.hermes/installs` | 584M | 当前托管 Python 环境（最新 mtime），保留 |
| `/var/log/hostguard` | 111M | 华为云官方日志，轮转文件各 11M，可删旧轮转 |
| `/var/log/journal` | 103M | `journalctl --vacuum-size=30M` |
| `/www/backup/panel` | 134M | 宝塔每日备份 8.7M/份，留最近 7 份 |
| `/.Recycle_bin` | 58M | 宝塔回收站，可清 |
| `/CloudrResetPwdAgent` | 398M | 华为云官方重置密码 Agent，删了控制台「重置密码」失效，建议留 |
| `/path/to` | 206M | 一次写错路径的残留，删前先 ls |

## 怎么判断 tools 旧版本能删

`~/.hermes/tools/facts.json` 的 `packages.<name>.entry` 是当前 pin 的目录名（如 chromium-1254、
node-26.15.1）。`ls -ld --time-style=+%m-%d ~/.hermes/tools/*` 里 mtime 更早、不在 facts.json 的
同名旧版本（chromium-1248、node-26.12.1、cua-driver-0.52.0）就是上一代残留，约 700M；
删前 `ps aux | grep -E 'chromium|chrome'` 确认没有进程在跑。

## 怎么判断 hermes-agent/venv 是否还在用

launcher 才是真相：

```bash
head -1 ~/.hermes/hermes-agent/.hermes/bin/hermes   # exec ~/.hermes/tools/python-3.14.9.../python3
ps aux | grep -E 'venv/bin/python' | grep -v grep   # 空 = 没人用
```

launcher 走 tools python、没有 venv 进程引用时，`hermes-agent/venv`（mtime 很旧）就是历史遗留，
可删（约 1.1G）。

## 硬链接导致的 du 误读

du 在**同一次遍历内**对硬链接去重：`du -xh --max-depth=1 ~/.hermes` 会把 pnpm 目录报成 86M，
而 `du -sh ~/.hermes/cache/pnpm` 报 459M —— 因为文件与 `~/.local/share/pnpm` 共享 inode，
已在遍历前部计过。要看单个目录真实占用用 `du -sh <dir>`，要合并总量用 `du -shc A B`。

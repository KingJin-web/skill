---
name: nginx-vhost-troubleshooting
description: nginx -t 失败、reload 后端口消失、vhost 目录丢失的诊断与恢复。
category: devops
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [nginx, vhost, baota, aapanel, ssl, troubleshooting]
    related_skills: [linux-server-maintenance, linux-security-audit]
---

# nginx vhost 故障诊断与恢复

## When to Use

- `nginx -t` 报 syntax 成功但 `[emerg]` 失败，nginx 起不来
- reload/restart 之后某个端口或站点静默消失
- vhost 指向的站点根目录、证书、缓存目录被删了
- 502/404 排查，怀疑反代目标或站点配置被改
- 在宝塔/aaPanel 等面板托管的机器上改 nginx 配置

不适用：纯磁盘空间/OOM 问题（用 `linux-server-maintenance`），后门与入侵排查（用 `linux-security-audit`）。

在面板（宝塔/aaPanel）托管的环境里，**磁盘上的配置和正在跑的配置经常不一致**——这是本类任务最大的坑。

## 铁律：动 reload 之前先存证

panel 托管的机器上，长期运行的 nginx master 内存里可能一直拿着一份**磁盘上已经被面板删掉或改写**的配置在服务。你一 reload，就切到磁盘配置，原来只在内存里活着的端口/站点会直接消失，而且是静默消失。

所以任何 reload/restart 之前，先在同一批命令里存证：

```bash
ss -ltnp | grep nginx                        # reload 前哪些端口在监听
ps -eo pid,etime,cmd | grep 'nginx: master' # master 运行了多久
ls -lt /www/server/panel/vhost/nginx/*.conf  # 配置文件最后修改时间
for u in http://IP/ https://IP/ http://IP:PORT/; do \
  printf "%-38s %s\n" "$u" "$(curl -sk -o /dev/null -w '%{http_code}' -m 8 $u)"; done
```

判据：**master 的 etime 远大于最新 vhost 的 mtime → 内存与磁盘已分叉**。此时 reload 等于把磁盘现状强加给线上，必须先弄清旧配置在服务什么。

找出旧配置服务过什么（关键取证手法）：

```bash
lsof -p <master_pid> | grep deleted
```

出现 `(deleted)` 的日志/证书 fd，说明当前进程引用的文件在磁盘上已不存在，也就证明它跑的不是磁盘上的那份配置。从这些路径能反推出旧配置的站点名和端口。之后再 `grep` 面板备份里的同名 conf 还原旧配置内容。

reload 后必做回归：端口清单 + 每个站点 curl 状态码，与 reload 前存证逐项对比。**少了任何一个端口，就是自己造成的故障，立刻补回来再继续排查原问题。** 防火墙里放行了某端口（`ufw status`）而 `ss` 里没人监听，说明该端口本该在用，不能当残留服务顺手清掉。

## 诊断 `[emerg] mkdir() ... failed`

这类报错几乎都不是语法问题，而是指令里写的路径父目录不存在。

nginx 在**加载配置时**就会创建 `proxy_cache_path` / `fastcgi_cache_path` / `*_temp_path` 指定的目录。父目录不存在 → `mkdir()` 失败 → 整个配置 fatal，**全站起不来**，不是只有那个站点坏。

步骤：

1. 定位是哪份配置声明的：
   ```bash
   grep -rn "proxy_cache_path\|fastcgi_cache_path\|_temp_path" /www/server/nginx/conf/ /www/server/panel/vhost/nginx/
   ```
2. 搞清楚这个缓存区到底有没有人用：
   ```bash
   grep -rn "^\s*proxy_cache " /www/server/panel/vhost/nginx/ /www/server/nginx/conf/
   ```
   **没有任何 `proxy_cache <zone>` 引用该 keys_zone → 缓存从未启用，这行是死配置。** 面板建反代站时会自动生成 `proxy_cache_path`（site.db 里 `project_config.default_cache` 模板），即使用户没开缓存也会写。
3. 死配置就**注释掉，不要 mkdir 兜底**：补目录只是把故障推迟到下次目录被删，注释掉才是根因修复。注释时写清停用原因，避免下一个人再加回来。注释前把原文件备份一份并加 `.bak-<日期>` 后缀。
4. 站点还要用、只是根目录被删 → 重建目录，属主对齐 nginx worker 用户：
   ```bash
   grep -E '^\s*user\s' /www/server/nginx/conf/nginx.conf   # 例如 user www www;
   mkdir -p <site_root> && chown -R www:www <site_root> && chmod 755 <site_root>
   ```
5. 递归验证同一故障不再复现（比 -t 通过更有说服力）：
   ```bash
   mv <site_root> /tmp/_t_<name> && /www/server/nginx/sbin/nginx -t && \
     /www/server/nginx/sbin/nginx -s reload && mv /tmp/_t_<name> <site_root>
   ```
   移走目录后 `-t` 仍成功，才算真正修好。

## 恢复被删/被面板改写掉的 vhost

面板会按自己的模板重写 vhost，可能把 SSL 段、反代段整个丢掉（例如把 80+443 反代站重写成纯 80 静态站）。恢复顺序：

1. 先看面板备份里的原始配置（宝塔：`/www/backup/panel/`，每日 zip）。zip 内是一层日期目录，取成员要写全路径：
   ```bash
   unzip -l /www/backup/panel/<YYYY-MM-DD>.zip | grep 'vhost/nginx/'
   unzip -o -q /www/backup/panel/<YYYY-MM-DD>.zip "<YYYY-MM-DD>/vhost/nginx/*" -d /tmp/vh
   ```
   同包里 `<date>/data/db/site.db` 是站点表（含 `project_config`），可查站点原本是反代还是静态、反代目标端口。
2. 恢复前核对依赖项都存在（include 的 rewrite/well-known/extension、证书、缓存目录），避免补了配置又因缺 include 起不来。
3. 证书可用性自查：`openssl x509 -noout -dates`，并比对 cert 与 key 是否配对：
   ```bash
   openssl x509 -in fullchain.pem -noout -modulus | md5sum
   openssl rsa  -in privkey.pem  -noout -modulus 2>/dev/null | md5sum
   ```
   两个 md5 必须一致。之后 `echo | openssl s_client -connect IP:443 -servername IP` 看 `Verify return code: 0 (ok)`。
4. **不要直接覆盖面板正在管理的同名 conf**：面板下次保存会再把它改回去，两边打架。要么在面板界面里把配置做对（首选，让配置回到面板统一管理），要么另起一个不同名的 conf 承载面板丢掉的部分，并向用户说明这个文件不受面板管理、以后面板操作可能造成 443 冲突。
5. 收尾确认没有重复监听（同一端口两个 server 块）。

## 给公网 IP 签发/续签 Let's Encrypt 证书（宝塔 acme_v2 CLI）

纯域名证书对 IP 无效，必须拿一张带 `IP Address:` SAN 的证书。宝塔的 LE 对纯 IP 走 short-lived profile（有效期约 6 天）。证书过期或续签卡住时不必重装 certbot——直接调面板自带的 acme_v2 CLI 重签：

```bash
cd /www/server/panel && PYTHONPATH=/www/server/panel:/www/server/panel/class \
  /www/server/panel/pyenv/bin/python3 -u class/acme_v2.py \
  --domain <IP> --type http --path /www/wwwroot/<IP>
```

- 参数是 `--domain`（单数，逗号分隔多域名），写 `--domains` 会 `unrecognized arguments`。
- **必须带 `PYTHONPATH`**（面板根 + `class/`），否则 `get_auths` 里 `import mod` 失败：`ModuleNotFoundError: No module named 'mod'`；常见报错还有尾部的 `KeyError: 'cert_timeout'`（拿到证书后格式化日志时崩，不影响仍成功的签发——去看证书文件而不是看退出码）。
- `--path` 是 HTTP-01 的 webroot，要等于 80 端口那个站的 root（宝塔布局 ` /www/wwwroot/<IP>`），`/.well-known/acme-challenge` 必须能经 nginx 访问到。
- 证书已经过期时 `--renew_v2=1` 可能静默什么都不做（不打印也没日志），别在它上面反复试；直接按上面 apply 一次。
- 续签记录在 `/www/server/panel/data/db/ssl_data.db` 的 `ssl_info` 表：`select id,dns,not_after,ps from ssl_info order by id desc limit 3`。`ps = renewed` 的行被 `--renew_v2` 跳过；刚签出来 `ps` 为空。
- 签发成功后证书会写到 `vhost/cert/<IP>/`（另有 `vhost/ssl/<IP>/`、`panel/ssl` 副本），面板自动替换并 reload。
- 验证：`openssl x509 -in .../fullchain.pem -noout -issuer -subject -dates -ext subjectAltName`（预期 `IP Address:<IP>`）；`curl -sS -o /dev/null -w '%{ssl_verify_result}\n' https://<IP>/` 必须是 0。**以 `openssl -enddate` 为准**，CLI 打印的「证书到期时间」那行可能把旧值/异常值打出来。
- 短期证书必须确认面板的续签 cron 接得上（`/www/server/cron/` 里那条跑 acme_v2 的，看它 `.log` 末尾有没有正常刷续签结果；切到新证书后 `not_after - 3 天` 应成为下次续签日）。

## 其他常见坑

- **reload 后日志文件重建属主变 root**：nginx worker 以 `www` 跑，写不进去。`chown www:www /www/wwwlogs/<site>*.log`（目录权限也要看，宝塔的 `/www/wwwlogs` 常常是 `drwx-----x www www`）。
- **`nginx -t` 通过 ≠ 线上正常**：必须逐站 curl，并跟 reload 前的存证对比。
- **面板数据库里没有的 vhost 文件仍然生效**：`vhost/nginx/*.conf` 是通配 include 的，面板删了站点但文件还在就会被加载。反过来说，确认某端口/站点是否还需要，要同时看文件和面板站点表（`data/db/site.db` 的 `sites` 表）。
- **准备临时解压目录时用 `mkdir -p <唯一目录>`，不要在命令里写 `rm -rf`**：带删除动作的管道会被审批拦截，超时未确认就整条命令不执行，白等一轮。解压到全新目录名即可，不需要先清空。
- 排查时区分「nginx 的日志」和「站点的日志」：`/www/server/nginx/logs/error.log` 是全局的，`/www/wwwlogs/<site>.error.log` 是站点的，`[emerg]` 出现在全局日志里说明是加载期失败而非请求期。
- 面板会定期（cron）跑 `acme_v2.py --renew_v2=1` 续签证书；续签本身会触发 `nginx -t`，所以配置坏了会在续签时间点留下密集的 `[emerg]` 记录——可以据此判断故障开始时间。

面板内部细节（site.db 表结构、project_config 模板字段、备份包布局）见 `references/baota-panel-nginx.md`。

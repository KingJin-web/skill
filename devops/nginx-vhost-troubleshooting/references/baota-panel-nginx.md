# 宝塔面板（BT Panel）nginx 内部结构速查

## 路径

| 用途 | 路径 |
|---|---|
| 主配置 | `/www/server/nginx/conf/nginx.conf`（末尾 `include /www/server/panel/vhost/nginx/*.conf;`） |
| 站点 vhost | `/www/server/panel/vhost/nginx/<site>.conf` |
| 站点扩展 | `/www/server/panel/vhost/nginx/extension/<site>/*.conf` |
| ACME 验证 | `/www/server/panel/vhost/nginx/well-known/<site>.conf` |
| 伪静态 | `/www/server/panel/vhost/rewrite/<site>.conf` |
| 证书 | `/www/server/panel/vhost/cert/<site>/{fullchain.pem,privkey.pem,info.json}` |
| 站点根 | `/www/wwwroot/<site>/` |
| 站点日志 | `/www/wwwlogs/<site>.log`、`.error.log`（目录权限常常是 `drwx-----x www www`） |
| nginx 本机日志 | `/www/server/nginx/logs/error.log` |
| 面板站点库 | `/www/server/panel/data/db/site.db` |
| 面板备份 | `/www/backup/panel/<YYYY-MM-DD>.zip`（旧版还有 `/www/backup/panel/<date>/` 目录形式） |
| 面板任务日志 | `/www/server/panel/logs/task.log`、`logs/error.log` |
| 面板内 python | `/www/server/panel/pyenv/bin/python3` |

## site.db 关键表

`sites` 表（有用的列）：

- `name` 站点名（通常等于域名或 IP）
- `path` 站点根目录，或 Java 站点的 jar 路径
- `status` `'1'` 启用
- `project_type` `proxy` / `html` / `Java` / `php` 等
- `project_config` JSON 字符串，含反代目标、SSL 模板、`default_cache` 等

`domain` 表：`(id, site_id, name, port, addtime)`，看某站点绑定了哪些域名/端口。

读法（列名 `index` 是 SQL 保留字，写查询要加引号，或先 `pragma table_info` 取列名）：

```bash
/www/server/panel/pyenv/bin/python3 - <<'EOF'
import sqlite3
c = sqlite3.connect('/www/server/panel/data/db/site.db')
for r in c.execute('select id,name,path,status,project_type from sites'):
    print(r)
EOF
```

## project_config 里的自动生成物

反代站点的 `project_config` 里带一组模板字段，面板在保存站点/改反代设置时会拿模板重新渲染 vhost，这就是配置被「改回去」的机制。常踩的字段：

- `default_cache`：
  `proxy_cache_path /www/wwwroot/{site_name}/proxy_cache_dir levels=1:2 keys_zone={cache_name}_cache:20m inactive=1d max_size=5g;`
  —— **即使 `cache_status` 为 `false`，这行也会被渲染进 conf**。站点根目录一被删，nginx 加载期 mkdir 失败，全站 nginx 起不来。
- `ssl_info.ssl_status` / `force_https`：决定 SSL 段和强制跳转段是否存在。`ssl_status: false` 时面板重写会把整个 `#SSL-START ... #SSL-END` 段清空，443 从配置里消失。
- `proxy_info` / `http_block` / `server_block`：反代目标与自定义块。

判断「配置是不是面板重写的」：看 `project_config` 里的模板渲染结果和磁盘上的 conf 是否一致；再结合 conf 与 site.db 的 mtime 是否同一秒（面板一次保存会同时改两者）。

## vhost 文件骨架（面板生成）

带 `#XXX START ... #XXX END` 的段落标记，可以直接定位和替换：

```
#CERT-APPLY-CHECK--START ... #CERT-APPLY-CHECK--END   ACME 验证 include
#SSL-START ... #SSL-END                                证书与 TLS 参数
#REDIRECT START ... #REDIRECT END
#ERROR-PAGE-START ... #ERROR-PAGE-END
#PHP-INFO-START ... #PHP-INFO-END
#IP-RESTRICT-START ... #IP-RESTRICT-END
#BASICAUTH START ... #BASICAUTH END
#GZIP START ... #GZIP END
#GLOBAL-CACHE START ... #GLOBAL-CACHE END
#WEBSOCKET-SUPPORT START ... #WEBSOCKET-SUPPORT END
#PROXY-CONF-START ... #PROXY-CONF-END                  反代 location
#SERVER-BLOCK START ... #SERVER-BLOCK END
#LOG START ... #LOG END                                access_log / error_log
```

面板管理的库（如 `proxy_cache_path`、SSL 证书路径）用 `{site_name}` 等占位符渲染；手工改这些段落，下次面板保存会被覆盖。

## 从备份恢复

```bash
unzip -l /www/backup/panel/<YYYY-MM-DD>.zip | grep -E 'vhost/nginx/|data/db/site.db'
unzip -o -q /www/backup/panel/<YYYY-MM-DD>.zip "<YYYY-MM-DD>/vhost/nginx/*" -d /tmp/vh
unzip -o -q /www/backup/panel/<YYYY-MM-DD>.zip "<YYYY-MM-DD>/data/db/site.db" -d /tmp/vh
```

注意 zip 里成员带一层日期目录，`unzip` 不写全路径会报 `filename not matched`（别误以为包坏了）。

## 证书续签

`crontab -l` 里有一条形如 `39 19 * * * /www/server/cron/<hash>` 的任务，脚本内容是 `acme_v2.py --renew_v2=1`。Le 短周期 IP 证书依赖它每天续。续签脚本内部会调用 nginx 做验证，**配置坏了会在该时间点持续输出 `[emerg]`**，可据此定位故障起始时间。续签成功后会同时更新 `vhost/cert/`、`vhost/ssl/`、`panel/ssl` 下同名证书。

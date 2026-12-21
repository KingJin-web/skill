# 定时报告发邮件（agently-cli + cron）

黄金晨报/日报、事件速评这类“定时生成 → 邮件投递”的管线。发信工具是 `agently-cli`，完整的命令行规范在 `agently-mail` skill 里；这里只写把它接进 cron 的部分。

## 任务配置形状

| 字段 | 取值 | 原因 |
|---|---|---|
| `skills` | `[]` | 挂 `agently-mail` 会被 cron 的 prompt 扫描器判成注入，Job 直接 BLOCKED |
| `script` | `gold_market_brief.py` | stdout 注入 prompt，数字来自脚本而不是模型记忆 |
| `deliver` | `local` | 交付物是邮件，不必再往聊天推一遍 |
| `timezone` | `Asia/Shanghai` | 否则 `weekdays at 8pm` 按 UTC 解释 |
| `prompt` | 自包含：数字纪律 + 正文版式 + 发送命令 + 核对步骤 | cron 是全新会话，没有聊天上下文 |

两个任务不要互相覆盖：08:00 晨报看隔夜与当日日历，20:00 日报看当日 OHLC/技术位/明日关注。

## prompt 里必须内联的发送段

```
cd /root/.hermes/cache/scratch/mail
第一步：agently-cli message +send --to <收件人> --subject '<主题>' --body-file ./report_<YYYYMMDD>.html [--attachment ./chart.png]
从返回 JSON 取 data.confirmation_token（ctk_xxx）。
第二步：用完全相同的参数加 --confirmation-token <ctk_xxx> 再调用一次完成投递。
第三步：agently-cli message +list --dir sent --limit 1 核对主题与收件人。
```

- 正文用 `--body-file` 传 HTML。塞进 `--body` 会被引号、尖括号和中文标点折磨，`$` 与反引号还可能被 shell 展开。
- 附件只能相对路径（`./chart.png`，最多 3 个），所以同一行先 `cd` 到文件目录。
- cron 里无法等人回复，第一步拿到 ctk 后**当轮**就带上发送；用户对“定时发到这个地址”的授权就是那一次确认。

## 自测的正确做法

- `cronjob run` 的临时 prompt **不会**传到子会话：写“本轮改发给自己”没用，会照原配置真发。
- 因此要么接受真发并在主题标 `【自测】`，要么只验证前半段（取数、写 HTML、`+send` 拿到 ctk）而不发送。
- 用 `+list --dir sent --limit 1` 的 `subject` / `to` / `has_attachments` 作为投递证据；cron 的 `status=ok` 只代表进程退出。
- `exit 3` / `invalid_grant` = OAuth 失效，必须让用户重新授权，不能静默失败。

## 已投递即不可撤

邮件发出后才发现口径错误（指标值与数据包不一致、编造了一个研报目标）只能补发更正。所以数字纪律必须写进生成环节的 prompt，而不是指望事后校验：

1. 价格/均线/RSI/汇率/利率只取数据包；
2. TIPS 只用 FRED `DFII10` 的值，不换源、不补小数位；
3. ETF 流向、央行购金、PCE/GDP 具体值必须有带日期的搜索结果，否则不写或标“待核实”；
4. “创新低/跌破前低”先对现实时区间与 `meta.fiftyTwoWeekLow` 再落笔；
5. 脚本里硬编码的历史价位只能作参考并标注“参考区间，非实时”。

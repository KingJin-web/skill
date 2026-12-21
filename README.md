# skill

我在 Hermes Agent 里自己总结、沉淀的 skill 合集。每个 skill 一个文件夹，
含 `SKILL.md`（agent 读的原文）和 `README.md`（人读的说明文档）。

## 目录

| 分类 | skill | 说明 |
|---|---|---|
| — | [给 coding-agent CLI 接第三方模型网关](./agent-cli-model-providers/) | 把 Claude Code / Codex / OpenCode 指向 GLM、DeepSeek、Kimi、OpenRouter、自建端点。 |
| — | [城市历年气温对比与冷暖异常归因](./climate-temperature-comparison/) | 用 Open-Meteo 的 ERA5 历史数据做城市间对比，并解释「今年为什么这么冷 / 热」。 |
| creative | [16 个前端动效库选型手册](./creative/web-motion-stack/) | GSAP / Lenis / AOS / Swiper / p5 / Three 等 16 个库的用途、体积、选型与踩坑。 |
| devops | [Linux 服务器安全审计（后门排查 + SSH 加固）](./devops/linux-security-audit/) | 13 项只读取证清单 + SSH「先放公钥再关密码」防锁死加固流程。 |
| devops | [Linux 服务器清理与诊断](./devops/linux-server-maintenance/) | 服务器清理类任务的完整工作流：摸底 → 分类 → 征得同意 → 执行 → 验证 → 找根因。 |
| devops | [nginx vhost 故障诊断与恢复](./devops/nginx-vhost-troubleshooting/) | nginx -t 失败、reload 后端口消失、vhost 目录丢失的诊断与恢复（宝塔环境）。 |
| devops | [服务器磁盘清理 + OOM 刷屏排查](./devops/server-cleanup-oom-triage/) | 磁盘 100%、/var/log 涨到数 GB、messages 被 "Out of memory" 刷屏时的安全清理与取证流程。 |
| devops | [Spring Boot jar 部署（systemd + H2）](./devops/spring-boot-deploy-systemd/) | 把 Spring Boot jar 装成 systemd 服务的标准步骤与卸载流程。 |
| finance | [基金 / ETF 与指数估值分析](./finance/fund-etf-analysis/) | 基金 / ETF 值不值得买、同类对比、买入排名与分红评估。 |
| github | [个人 skill 仓库同步（KingJin-web/skill）](./github/skill-repo-sync/) | 把自写 skill 打包成带文档的 GitHub 仓库，并每天自动 commit / push。 |
| — | [黄金价格监控与宏观分析](./gold-price-monitor/) | 实时金价、宏观格局判断、趋势预测、定时推送与邮件日报。 |
| web | [被拦页面抓取恢复（403 / 429 / 付费墙 / WAF）](./web/blocked-page-recovery/) | 抓取失败时的降级阶梯、证据链纪律，以及哪些「成功」是假的。 |

## 使用

```bash
# 把某个 skill 拷进 Hermes 的 skills 目录即可（保留分类层级）
cp -r devops/linux-security-audit ~/.hermes/skills/devops/
```

# 黄金价格监控与宏观分析

> 实时金价、宏观格局判断、趋势预测、定时推送与邮件日报。

**仓库路径**：`gold-price-monitor`

## 何时用

黄金价格查询 / 黄金日报 / 宏观局势分析 / 买卖点判断。

## 核心要点

- API 集成：金价、汇率、TIPS 实际利率、DXY
- 投资建议逻辑与 Fed 利率路径定价
- cron 定时任务与邮件日报模板
- scripts/ 有 validate_apis.py 与 gold_dashboard.py

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |
| `references/api-integration.md` | 参考文档 |
| `references/cron-email-jobs.md` | 参考文档 |
| `references/fed-rate-path-pricing.md` | 参考文档 |
| `references/market-analysis-workflow.md` | 参考文档 |
| `references/session-implementation.md` | 参考文档 |
| `scripts/gold_dashboard.py` | 脚本 |
| `scripts/validate_apis.py` | 脚本 |
| `templates/gold_price_report_template.py` | 模板 |

## 安装

```bash
cp -r gold-price-monitor ~/.hermes/skills/
```

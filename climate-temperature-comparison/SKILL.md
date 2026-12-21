---
name: climate-temperature-comparison
description: "城市间历年气温对比、冷暖异常归因（今年为什么这么冷/热）。"
version: "1.0.0"
author: Hermes Agent
license: MIT
tags: ["weather", "climate", "temperature", "open-meteo", "era5", "china"]
metadata:
  hermes:
    tags: ["weather", "climate", "temperature", "open-meteo", "era5", "china"]
---

# 城市历年气温对比与冷暖异常

回答「对比 A 和 B 的历年温度」「今年为什么这么冷/这么热」「这周是不是史上最冷」这类问题。核心是 Open-Meteo 的再分析数据（ERA5），不需要 API key。

## When to Use

- 「对比一下湖南和广东的历年温度」「北京和上海哪个冬天更冷」
- 「今年为什么这么冷啊」「12 月是不是破纪录了」「这周冷不冷」
- 顺带：旅行前的季节判断（「下周末去洛阳穿什么」）
- Not for: 实时逐小时预报（Open-Meteo forecast API 的 hourly 即可，不需要本 skill 的统计流程）。

## Data sources（stdlib urllib 即可，无需 key）

- **历史/常年**：`https://archive-api.open-meteo.com/v1/archive?latitude=<lat>&longitude=<lon>&start_date=1991-01-01&end_date=<last full year>-12-31&daily=temperature_2m_mean,temperature_2m_max,temperature_2m_min&timezone=Asia%2FShanghai`
  - 1991 起 35 年是「气候常年」的常用窗口（常年值用 1991–2020）；一次取回约 13k 行，一次调用即可。
- **最近两周（含未来几天）**：`https://api.open-meteo.com/v1/forecast?latitude=..&longitude=..&daily=temperature_2m_max,temperature_2m_min,temperature_2m_mean&timezone=Asia%2FShanghai&past_days=14&forecast_days=5`
  - archive 有约 5 天滞后，最新几天用 forecast 的 `past_days` 补；把两份拼起来。
- 常用坐标（decimal，经度东经为正）：长沙 28.23/112.94，广州 23.13/113.26，深圳 22.54/114.06，北京 39.90/116.40，上海 31.23/121.47，武汉 30.59/114.31，成都 30.57/104.07，洛阳 34.62/112.45。
- 成因叙述：`web_search`「2026年12月 寒潮 湖南 广东 断崖式降温 原因」→ 读中国天气网 `news.weather.com.cn` 或中国气象局发布会 `scio.gov.cn` 的稿子；**播报成因时照抄稿子里的环流名称**（如超强厄尔尼诺 → 副高偏强偏北 → 冷空气难下 → 环流反转），不要自己编「北极涡旋/拉尼娜」之类的解释。

## Workflow

### 1. 常年对比（A vs B）
用 1991–2020 算：年均温、最冷月（1 月）与最热月（7 月）均温、12 月均温、年较差（最热月−最冷月）、全年日均 <5℃ 与 <0℃ 的天数。表格式：`指标 | A | B | 差距`。一句话总结两地的气候差异（如：差在冬天，广州 1 月比长沙暖 8℃）。

### 2. 今年逐段对比（关键：拆窗口）
**只报月均值会把断崖式降温抹平**。必须把当月拆成前后两段（如 1–10 日 / 11–21 日）再和常年同窗口比：

| 时段 | 2026 | 常年 | 距平 |
|---|---:|---:|---:|
| 12/1–10 | 14.9 | 9.5 | +5.4 |
| 12/11–21 | 3.3 | 7.9 | -4.6 |
| 12/1–21 累计 | 8.8 | 8.7 | +0.2 |

- 常年窗口均值 = 31 年（1991–2025）同窗口（同起止日）均值的平均；可同时算 sd 给 z 分。
- 「史上最冷」要说清口径：对某个 7 天窗口算逐年均值排序（如 12/15–21：长沙 1.7℃ 为 35 年第 1 冷；广州 11.7℃ 第 6）。不要只说「感觉最冷」。
- 同时给极端值：时段内最低气温。

### 3. 为什么
- 先讲环流背景（引官方稿）+ 前期基础温度高放大了降温幅度 + 冷空气补充路径 + 湿冷/阴雨加成。
- 给出未来趋势（官方 10 天展望 / 预警，如中央气象台低温蓝色预警）。

### 4. 报告结构（用户偏好）
结论先行一句话 → 常年对比表 → 今年分段表 + 关键排名 → 气象成因（3–4 条，带出处）→ 提醒（穿衣/健康）→ 数据来源与日期。中文，表格化。

## 常见坑

- **空值**：archive/forecast 的 `daily` 数组里可能有 `None`，所有统计先 `if v is not None`。
- **`statistics.mean` 遇空列表会抛 StatisticsError**：广州有些年份整天都没有 <5℃ 的日 —— 统计 `<0℃ 天数` 先 `sum/len` 或 `yrs` 过滤，别直接 mean。
- **archive 滞后 5 天**：查「今天/昨天」必须叠 forecast 的 `past_days`，否则最后几天是 `None`。
- **时间戳转日期差一天**：`timezone=Asia/Shanghai` 已是当地日期字符串（`YYYY-MM-DD`），直接用字符串切片取月/日，别再用 UTC 时间戳换算。
- **数据是再分析（ERA5 格点）不是站点观测**：报数时写「约 / 再分析」，并注明与气象站实况会有小差异；「35 年」是按 1991 起算的口径。
- **月均值接近常年 ≠ 不冷**：这正是断崖式年的典型特征 —— 一定分段说，别让月均数把用户实际挨的冻抵消掉。

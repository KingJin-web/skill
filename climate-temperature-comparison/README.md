# 城市历年气温对比与冷暖异常归因

> 用 Open-Meteo 的 ERA5 历史数据做城市间对比，并解释「今年为什么这么冷 / 热」。

**仓库路径**：`climate-temperature-comparison`

## 何时用

「湖南和广东历年温度对比」「今年为什么这么冷」。

## 核心要点

- 数据源：Open-Meteo archive / forecast API，无需 key，stdlib urllib 即可
- 同窗口距平对比、历史排名、极端值
- 成因归因查中国天气网 / 气象局

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |

## 安装

```bash
cp -r climate-temperature-comparison ~/.hermes/skills/
```

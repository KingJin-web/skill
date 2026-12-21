# 给 coding-agent CLI 接第三方模型网关

> 把 Claude Code / Codex / OpenCode 指向 GLM、DeepSeek、Kimi、OpenRouter、自建端点。

**仓库路径**：`agent-cli-model-providers`

## 何时用

配置 Claude Code 用非 Anthropic 模型、问网关的 Anthropic 兼容端点、遇到 unrecognized model / auth 报错。

## 核心要点

- Claude Code 的持久化配置面：~/.claude/settings.json、环境变量、命令行 flag
- 网关端点路径差异（带 / 不带 /v1）与 auth header 差异
- context window 的坑
- 端到端验证（真实调用一次）
- 附 templates/claude-settings-glm.json 与两个 references

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |
| `references/gateway-endpoint-probing.md` | 参考文档 |
| `references/zhipu-glm-setup.md` | 参考文档 |
| `templates/claude-settings-glm.json` | 模板 |

## 安装

```bash
cp -r agent-cli-model-providers ~/.hermes/skills/
```

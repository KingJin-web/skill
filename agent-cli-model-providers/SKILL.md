---
name: agent-cli-model-providers
description: "Wire coding-agent CLIs (Claude Code, Codex, OpenCode) to third-party model providers/gateways — Zhipu GLM, DeepSeek, Kimi, OpenRouter, self-hosted endpoints. Env vars, settings.json, auth header differences, context-window pitfalls, end-to-end verification."
version: 1.0.0
tags: [Coding-Agent, Claude-Code, Gateway, Model-Provider, Config]
---

# Coding-Agent CLIs on Third-Party Model Providers

**Trigger when:** the user asks to install/configure Claude Code (or Codex/OpenCode) on a non-Anthropic model ("用智谱/DeepSeek/Kimi 跑 Claude Code", "配成和你一样的模型"), asks where a gateway's Anthropic-compatible endpoint is, or hits "unrecognized model" / auth errors after pointing `ANTHROPIC_BASE_URL` at a gateway.

Scope note: the bundled `claude-code` skill covers *orchestration* (print mode, tmux, flags, hooks). This skill covers only *provider wiring* — making the CLI talk to a non-Anthropic model backend.

## Claude Code: persistent config surfaces

1. `~/.claude/settings.json` `env` block — global, survives upgrades. **Preferred.** `chmod 600`.
2. Shell env vars (`export ANTHROPIC_BASE_URL=…`) — session-only, good for testing.

### Env-var matrix

| Variable | Purpose |
|---|---|
| `ANTHROPIC_BASE_URL` | Gateway endpoint (see references for known provider endpoints) |
| `ANTHROPIC_AUTH_TOKEN` | Sent as `Authorization: Bearer` — what most gateways expect |
| `ANTHROPIC_API_KEY` | Sent as `x-api-key` — native Anthropic style |
| `ANTHROPIC_MODEL` | Default session model ID |
| `ANTHROPIC_DEFAULT_HAIKU_MODEL` / `_SONNET_MODEL` / `_OPUS_MODEL` | Map built-in aliases to gateway IDs |
| `CLAUDE_CODE_MAX_CONTEXT_TOKENS` | Declare context window for an unrecognized model ID — **only if** the auto-assumed 1M is wrong |
| `API_TIMEOUT_MS` | Raise for slow gateways (e.g. `600000`) |

## Steps

1. **Find the Anthropic-compatible endpoint.** Many CN providers ship one specifically for Claude Code (Zhipu: `https://open.bigmodel.cn/api/anthropic`). Don't use the OpenAI-compatible chat URL.
2. **Reuse an existing key.** If Hermes/other tooling already holds a key for that provider, source it from there instead of asking the user. Write config via a small script so the key never prints to screen or lands in shell history.
3. **Probe before configuring.** One cheap curl to `/v1/messages` (~50 max_tokens) confirms endpoint + key + model ID in one shot.
4. **Write settings**, then **verify end-to-end**: `claude -p "reply OK"` — confirm both the reply and which model answered (ask it, or check the warning line echoes your ID). Print mode (`-p`) skips trust/permission dialogs, ideal for verification.
5. **Map all three alias vars.** Claude Code's background/haiku-tier calls use the alias vars; unmapped they go to real `api.anthropic.com` and fail on a gateway-only key.
6. Set `API_TIMEOUT_MS` — gateway latency differs from Anthropic's.

## Pitfalls

- **"Claude Code doesn't recognize the model X, so it assumes a context window of 1m tokens"** — cosmetic by default. Check the model's REAL window first (provider spec page); only set `CLAUDE_CODE_MAX_CONTEXT_TOKENS` if the assumption is wrong. Do not reflexively pin it.
- **"There's an issue with the selected model (X). It may not exist or you may not have access to it" is usually a base-URL path error, not a model error.** Claude Code appends `/v1/messages` to `ANTHROPIC_BASE_URL`; a gateway that only answers on `/v1/messages` needs the base to include `/v1`, one that answers on `/messages` needs it bare. Probe both with curl (`x-api-key`) before touching settings, and set the base to whatever prefix returns 200. A 404 `Path Not Allowed: /v1/v1/messages` means the base already carried `/v1`. See `references/gateway-endpoint-probing.md`.
- **Do not trust a provider's hand-written base_url instruction blindly** — the same host often has different paths for its OpenAI (`/v1`) and Anthropic (`/v1/messages`) surfaces. Probe each surface separately and configure it from its own probe result; never reuse one base_url for both.
- **Setting only `ANTHROPIC_MODEL` is insufficient** — see step 5. Alias mapping is what keeps 100% of traffic on the gateway.
- **Auth headers differ**: `ANTHROPIC_AUTH_TOKEN` → Bearer; `ANTHROPIC_API_KEY` → x-api-key. Zhipu accepts both; follow the provider's documented var to avoid silent 401s.
- **First interactive run shows a workspace-trust dialog** — Enter accepts the default. `-p` skips all dialogs.
- **Codex/OpenCode use different config surfaces** (Codex: `~/.codex/config.toml` `model_providers`; OpenCode: `opencode.json`). Same principles — probe endpoint, map fallback models, verify with a one-shot prompt — different files.

## Support files

- `references/zhipu-glm-setup.md` — live-verified Zhipu/bigmodel recipe (endpoint, key sourcing from Hermes config, probe curl, verification)
- `templates/claude-settings-glm.json` — known-good `~/.claude/settings.json` starter, copy and substitute key/model
- `references/gateway-endpoint-probing.md` — one-minute curl probe to discover a gateway's Anthropic/OpenAI paths before writing settings; fixes the misleading "model may not exist" error

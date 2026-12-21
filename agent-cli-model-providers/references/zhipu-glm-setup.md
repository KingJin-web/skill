# Zhipu GLM via Claude Code — live-verified recipe (2026-11 install)

Verified working: Claude Code v2.1.330 on glm-5.3-flash, node 22, npm global install.

## Endpoint

`https://open.bigmodel.cn/api/anthropic` — Zhipu's Anthropic-compatible endpoint, purpose-built for Claude Code. NOT the OpenAI-compatible `/api/paas/v4` that Hermes uses for the same key. Both endpoints accept the same key.

## Auth

Provider docs recommend `ANTHROPIC_AUTH_TOKEN` (Bearer). The endpoint also accepts `x-api-key`. Probe with either:

```bash
curl -sS -m 60 https://open.bigmodel.cn/api/anthropic/v1/messages \
  -H "x-api-key: $KEY" -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  -d '{"model":"glm-5.3-flash","max_tokens":50,"messages":[{"role":"user","content":"reply OK"}]}'
```

## Key sourcing in Hermes environments

Hermes stores provider keys in its private env file; the Zhipu key is exposed as `GLM_API_KEY` (there is no `ZAI_API_KEY` var despite the provider being named `zai` in config.yaml). Source the key inside a script — never echo it to screen:

```python
# parse the env file into a dict, take GLM_API_KEY, json.dump settings, chmod 600
```

This keeps the key out of tool output / conversation context. See templates/claude-settings-glm.json for the resulting shape.

## Verification

```
claude -p "用中文回复:收到" 
→ prints warning "doesn't recognize the model glm-5.3-flash ... assumes 1m tokens"
→ then the model's reply
```

The warning line doubles as confirmation the session is pinned to the right model ID.

## Context window finding

GLM-5.3-Flash spec card (docs.bigmodel.cn): context window **1M**, matching Claude Code's auto-assumption for unrecognized IDs. Therefore no `CLAUDE_CODE_MAX_CONTEXT_TOKENS` needed — the warning is cosmetic. GLM-5.3 (non-flash) also documents 1M. If a provider model has a smaller real window (e.g. 128K/200K), set the var to that real value so auto-compaction triggers correctly.

## Model quirks observed

- glm-5.3-flash is a thinking/multimodal model: raw API responses include `thinking` content blocks before text. Claude Code handles this transparently.
- Aliases `sonnet`/`opus`/`haiku` all mapped to glm-5.3-flash in settings — verified no stray calls to real Anthropic.

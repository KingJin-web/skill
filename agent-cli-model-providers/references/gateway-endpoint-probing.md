# Probing a gateway's Anthropic-compatible endpoint

Run this probe before writing the Claude Code settings. It distinguishes "wrong path" from "wrong key" from "wrong model" in one minute.

## Probe loop

Try both prefixes; exactly one should return 200. Substitute the placeholder key inline (do not echo the key).

```bash
for base in "https://HOST" "https://HOST/v1"; do
  printf '%s -> ' "$base"
  curl -s -m 60 -o /tmp/probe.json -w '%{http_code}\n' "$base/messages" \
    -H "x-api-key: PLACEHOLDER_KEY" -H "anthropic-version: 2023-06-01" \
    -H 'content-type: application/json' \
    -d '{"model":"MODEL_ID","max_tokens":32,"messages":[{"role":"user","content":"say ok"}]}'
  head -c 300 /tmp/probe.json; echo
done
```

List model ids and context windows from the OpenAI surface of the same host:

```bash
curl -s "https://HOST/v1/models" | head -c 800
```

For the OpenAI chat surface used by Hermes, one more probe confirms the shape: `POST /v1/chat/completions` should return `choices[0].message` (=> `api_mode: chat_completions`), not a `responses` envelope.

## Reading the result

| Observation | Meaning |
|---|---|
| `base/messages` -> 200, `base/v1/messages` -> 404 `path_not_allowed` | Set `ANTHROPIC_BASE_URL` to the bare host (`base`) |
| `base/messages` -> 404, `base/v1/messages` -> 200 | Set `ANTHROPIC_BASE_URL` to `base/v1` |
| Both 404 | Wrong host, or the gateway has no Anthropic surface |
| 401/403 | Key wrong for this surface, or the other header style is required (`x-api-key` vs `Authorization: Bearer`) |
| 200 but body says model not found | Path is right, model id wrong — list ids from `/v1/models` |

## After writing the settings

```bash
claude -p "reply with exactly: OK"    # prints OK on stdout when wiring works
```

- Claude Code prints `unrecognized model` + `assumes a context window of 1m` on stderr — harmless; only pin `CLAUDE_CODE_MAX_CONTEXT_TOKENS` if the real window differs.
- `There's an issue with the selected model (X). It may not exist...` almost always means the base path is off, not the model: re-run the probe loop, fix the base, retry once.

## Hermes side (same gateway, OpenAI protocol)

- `base_url: https://HOST/v1`, `api_mode: chat_completions` (verify `/v1/chat/completions` returns `choices[0].message`), not `codex_responses`.
- The two surfaces can need different base strings — probe each; never assume the Anthropic and OpenAI bases are the same.

## Known verified hosts

| Host | Claude Code `ANTHROPIC_BASE_URL` | Hermes `base_url` | Notes |
|---|---|---|---|
| `maas-api.antdigital.com` | bare host (no `/v1`) | `https://maas-api.antdigital.com/v1` | `/v1/chat/completions` -> `choices[0].message` (200); bare `/messages` 200, `/v1/v1/messages` 404 `path_not_allowed`; ids include `deepseek-v4.1-flash-1214`, `glm-5.4`, `kimi-k3.1-pro`, `qwen4-max`, `minimax-m4` (context 1M). The key for Claude Code and the key for Hermes are different strings from the same account. |
| `open.bigmodel.cn/api/anthropic` | that path as-is | n/a (use Zhipu's OpenAI URL) | see `zhipu-glm-setup.md` |


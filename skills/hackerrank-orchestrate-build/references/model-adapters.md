# Model adapters

Never hardcode a provider or model. Read both from env vars (`LLM_PROVIDER`, `LLM_MODEL`, optionally `LLM_MODEL_STRONG`) and keep one thin adapter per provider behind a common interface:

```python
class Adapter(Protocol):
    def step(self, messages, tools, force_tool: bool) -> StepResult: ...  # one model turn
    # StepResult: tool_calls[{id, name, args}], text, usage{input, output, cache_read, cache_write}, stop
```

The loop, schema and engine never import a provider SDK.

The Protocol earns its place only with **two implementations**: the live provider adapter and the cache-replay adapter that `--from-cache` and the offline tests use (both shipped). With only one, use a plain function instead; `code_quality.py` flags a Protocol or ABC with one implementation as `over_abstraction` (`code-quality.md` §3). Check the provider's current docs on the day: the notes below describe shapes as of late 2026 and do change.

## Tool calling and structured output

| Concern | Anthropic (Messages API) | OpenAI (Responses / Chat Completions) | Gemini (generateContent) |
|---|---|---|---|
| Tool declaration | `tools=[{name, description, input_schema}]` | `tools=[{type:"function", name, description, parameters}]` | `tools=[{function_declarations:[{name, description, parameters}]}]` |
| Force a tool call | `tool_choice={"type":"any"}` or `{"type":"tool","name":…}` | `tool_choice="required"` or a named function | `tool_config.function_calling_config.mode="ANY"` (+ `allowed_function_names`) |
| Strict schemas | validate yourself; keep `additionalProperties:false` in the schema | `strict: true` on functions enforces the schema (supported subset of JSON Schema) | `response_schema` / function schema; supported subset, validate yourself |
| Returning results | `tool_result` content block with `tool_use_id` | function call output item with `call_id` | `function_response` part with the name |
| Stop signal | `stop_reason == "tool_use"` vs `"end_turn"` | presence of tool/function calls | presence of `function_call` parts |

Rule regardless of provider: **validate every submit against your own `schema.py`**. Provider-side strictness is a bonus, not the check.

## Prompt caching (verify, don't assume)

- Put the stable prefix (system prompt, tool definitions, examples) first and identical across rows.
- Anthropic: mark the prefix with `cache_control`; verify `usage.cache_read_input_tokens > 0` from the second row on.
- OpenAI: automatic for long shared prefixes; verify `usage.prompt_tokens_details.cached_tokens > 0` (field names vary by API).
- Gemini: implicit caching on supported models, or explicit cached content; verify the cached-token count in usage metadata.
- Log cache read/write tokens per call. "Caching is on" without a non-zero count is UNKNOWN.

## Temperature and determinism

- Use temperature 0 (or the lowest allowed) where supported. Some reasoning models ignore or reject temperature/top_p: catch the error, omit the parameter, and record in `CONSTANTS.md` that determinism then comes **only from the cache**.
- Never claim "deterministic" without the boundary: "deterministic given the cached model records; fresh calls vary — measured noise floor N/M rows".

## Cost tracking

Per call log: provider, model, input/output/cached tokens, latency, row id, request id → `runs/usage.jsonl`. Price table in `CONSTANTS.md` (provenance SPEC with the pricing page date). Hard budget in env (`MAX_COST_USD`); the runner stops calling once reached. If the edition requires a usage report (September did), build it from this log.

## Model tiering (only after the first full CSV is banked)

Cheap model for rows the engine marks easy (all observations high-confidence on the first pass), strong model for the rest. Measure: accuracy and cost on samples, both tiers vs single model, in `experiments.md`.

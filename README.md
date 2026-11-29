# llm-caps-probe

A small, reproducible capability probe for an LLM provider endpoint.

The suite drives a model through eight tasks (multi-step tool use, file editing,
bug fixing, long-text retrieval, streaming, JSON output) and records raw evidence
next to the results, so an independent verifier can recompute every number.

## Layout

| path | purpose |
|---|---|
| `TEST-PLAN.md` | the exact instructions given to the model under test |
| `fixture/` | inputs: broken code, CSV, long text, demo shell script |
| `out/` | model artifacts and `results.json` |
| `out/RESULTS.md` | report produced from the raw evidence |
| `build_results.py` | renders `RESULTS.md` from `results.json` |

Keep the token budget in mind: the plan is sized for ~50–80k tokens.

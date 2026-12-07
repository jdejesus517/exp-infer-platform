# evals

Evaluation suites for the LLM behind the inference API.

> **Status:** planned. Nothing is implemented yet. There's nothing to
> evaluate until `/predict` calls a real model; today it echoes the prompt.

## Planned scope

- Quality evals: a set of prompts with expected behavior, scored automatically.
- Regression evals: run on changes to the model, prompts, or inference code, to
  catch quality drops before they ship.
- Results reported alongside the platform's other metrics, so they can appear
  in the [dashboards](../dashboards/).

## Conventions

- A Python project with its own `pyproject.toml` and `uv.lock`, using the same
  tooling as [`app/`](../app/): uv, Ruff, strict mypy, and pytest.
- Its own CI workflow, filtered to `evals/**`.

## Open questions

- Which eval framework to use, if any, and how results are scored.
- Whether evals run against a deployed API or call the model directly.

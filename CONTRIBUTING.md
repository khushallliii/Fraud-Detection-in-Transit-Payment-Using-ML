# Contributing

## Adding packages

To add a Python package:

```bash
uv add <package-name>
```

Then re-sync your environment:

```bash
uv sync --group notebooks
```

Commit both `pyproject.toml` and `uv.lock` together so teammates get the same versions.

## Running notebooks

```bash
uv run jupyter lab
```

Always launch Jupyter through `uv run` so it uses the project's pinned dependencies rather than anything installed globally.

## Project structure

```
notebooks/          # Jupyter notebooks — your main working area
src/
  fraud_detection_lab/   # Shared Python code (importable from notebooks)
tests/              # Tests for any shared code in src/
```

Put reusable functions and classes in `src/fraud_detection_lab/` so they can be imported cleanly from any notebook:

```python
from fraud_detection_lab.my_module import my_function
```

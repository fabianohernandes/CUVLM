# Getting Started

Python 3.10 or later is required. Create an isolated environment, then install
the package and the development and documentation extras from the project root.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev,docs]"
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m mkdocs build --strict
```

On Unix-like systems, use `python3` to create the environment and
`.venv/bin/python` to run the remaining commands. Run
`python -m mkdocs serve` from an activated environment to preview the site.
The optional `app` extra runs the [local laboratory](laboratory.md).
Use Python 3.13 and `python -m pip install -r requirements.txt` for the
version-pinned lab install. The numeric library does not require the app.

The documentation uses MathJax from a public CDN, which requires network access
in the browser. The documentation build itself does not fetch MathJax.

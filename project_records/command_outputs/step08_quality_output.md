# Step 08 Quality Output

## Environment Note

Direct `uv run ...` initially used the default mirror
`https://pypi.tuna.tsinghua.edu.cn/simple/` and failed with TLS handshake EOF before
code checks ran. The final commands were run with a temporary per-command setting:

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'
```

No project configuration was changed.

## uv run python -m src.main --smoke

```text
Smoke check passed: project scaffold is ready.
```

## uv run ruff check .

```text
All checks passed!
```

## uv run pytest -q

```text
.....................................................s.................. [ 91%]
.......                                                                  [100%]
78 passed, 1 skipped in 5.38s
```

## Step 8 Safety Checks

- H2 `ModelCompareService` defaults to mock mode and rejects `mock_mode=False`.
- H2 tests verify multiple model results and single-model failure isolation.
- H3/H4 stubs raise controlled NotImplemented exceptions.
- H5 `ToolRegistry` only registers/lists tool metadata and rejects dangerous tool names.
- No real API, OCR, speech, Web framework, or external tool execution dependency was
  added.

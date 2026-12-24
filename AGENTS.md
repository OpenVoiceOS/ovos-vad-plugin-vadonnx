# ovos-vad-plugin-vadonnx

An OpenVoiceOS VAD plugin that runs the models of
[vadonnx](https://github.com/TigreGotico/vadonnx). The `model` config key selects the model.

## Map

| Path | Content |
|------|---------|
| `ovos_vad_plugin_vadonnx/__init__.py` | `VadonnxVAD`, the whole plugin |
| `ovos_vad_plugin_vadonnx/version.py` | The version block that the release automation writes |
| `pyproject.toml` | Dependencies, the `fsmn` extra and the `opm.VAD` entry point |
| `test/test_plugin.py` | The tests |
| `test/fixtures/command.wav` | 16000 Hz mono speech recording for the tests |
| `docs/` | User pages. Start at `docs/index.md` |
| `.github/workflows/` | CI, which calls the workflows of `OpenVoiceOS/gh-automations` |

The model code, the model registry and the downloads are in vadonnx, not here.

## Setup, test and lint

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/pytest test -v      # build_tests.yml and coverage.yml run test/
ruff check .                  # lint.yml
python3 docs/check_examples.py
```

The tests load `silero` and `silero-8k` only, which come in the vadonnx package.

To compare the model table in `docs/models.md` with the vadonnx source, run the check
with `.venv/bin/python`, or set `VADONNX_SRC` to a vadonnx checkout.

## Rules that a test enforces

- The default model is `silero`, and its threshold is 0.5.
- A chunk with speech is speech, also when its last part is silence.
- `reset()` clears the sample buffer of the model.
- For speech between silence, `extract_speech` returns a shorter part of the audio that is
  not empty, and it leaves the sample buffer of the model empty.
- An unknown model name raises `KeyError`.
- `runtime_requirements` sets `internet_before_load` and `network_before_load`.
- `ovos-plugin-manager` loads the class from the `ovos-vad-plugin-vadonnx` entry point.

## Workflows on a pull request

- `build_tests.yml`: builds, installs and tests the package.
- `opm-check.yml`: reports if ovos-plugin-manager finds the plugin, if the class imports and
  if it matches the VAD interface. Read the report: a failed check does not fail the job.
- `license_check.yml`, `pip_audit.yml`, `repo-health.yml`, `release-preview.yml`,
  `coverage.yml`, `lint.yml` and `conventional-label.yml`.

A merge to `dev` runs `release_workflow.yml`, which changes `version.py` and
`CHANGELOG.md`. Do not edit these two files by hand.

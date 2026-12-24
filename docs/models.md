# Models
<!-- agent-hint
covers: the model names, default thresholds, downloads, licences and custom ONNX files
source: ovos_vad_plugin_vadonnx/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: speech-detection.md
-->

This page helps you select a value for the `model` config key.

## Select a model

```json
{
  "listener": {
    "VAD": {
      "module": "ovos-vad-plugin-vadonnx",
      "ovos-vad-plugin-vadonnx": {
        "model": "marblenet"
      }
    }
  }
}
```

The names come from the registry of the installed vadonnx package. This command prints
them. Run it in the environment that has the plugin:

```bash
python -c "import vadonnx; print(vadonnx.list_models())"
```

A package that adds models to vadonnx through the `vadonnx.models` entry point adds its
names to this list, and you can use them as `model` values.

## Model list

The frame is the length of audio that one decision of the model covers. A model with a
block reads several frames at one time, so its answer comes later. Read
[Models that work in blocks](speech-detection.md#models-that-work-in-blocks).

| Model | Frame | Block | Default threshold | Licence |
|-------|-------|-------|-------------------|---------|
| `silero` | 32 ms | none | 0.5 | MIT |
| `silero-8k` | 32 ms | none | 0.5 | MIT |
| `silero-op15` | 32 ms | none | 0.5 | MIT |
| `ten` | 16 ms | none | 0.5 | Apache-2.0 with additional conditions |
| `fsmn` | 10 ms | 0.16 s | 0.8 | FunASR Model Open Source License |
| `fsmn-quant` | 10 ms | 0.16 s | 0.8 | FunASR Model Open Source License |
| `marblenet` | 20 ms | 0.5 s | 0.5 | NVIDIA Open Model License |
| `marblenet-int8` | 20 ms | 0.5 s | 0.5 | NVIDIA Open Model License |
| `speechbrain` | 10 ms | 0.5 s | 0.7 | Apache-2.0 |
| `pyannote` | 17 ms | 10 s | 0.5 | MIT |
| `pyannote-int8` | 17 ms | 10 s | 0.5 | MIT |
| `pulsevad` | 200 ms | none | 0.5 | MIT |
| `pulsevad-fp32` | 200 ms | none | 0.5 | MIT |
| `pulsevad-81k` | 200 ms | none | 0.5 | MIT |

- The `pulsevad` models need vadonnx 0.2.0a1 or later.
- The 0.8 threshold of the `fsmn` models applies to vadonnx 0.2.2a1 and later.
- `silero-8k` reads audio at 8000 Hz. The plugin resamples the audio for it.
- `silero-op15` is an opset 15 export for older ONNX Runtime versions.
- `marblenet` is multilingual.
- A name that ends in `-int8` or `-quant` is a quantized export.
- `pulsevad` is an int8 export, `pulsevad-fp32` is the float32 export, and
  `pulsevad-81k` is a larger model.
- `fsmn` and `fsmn-quant` need the `fsmn` extra. Without it, the plugin loads, but it
  raises `ImportError` on the first block of audio.

Read the licence before you use these models:

- [TEN VAD](https://github.com/TEN-framework/ten-vad/blob/main/LICENSE). It is not a
  permissive licence. It limits how you can deploy the model.
- [FunASR](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE), for the `fsmn`
  models. It requires attribution.

For the terms of each model, read the
[vadonnx licensing notes](https://github.com/TigreGotico/vadonnx/blob/dev/docs/licensing.md).

## Downloads

`silero` and `silero-8k` use a file that comes in the vadonnx package. Each other model
name downloads its file when the plugin loads for the first time. The device must have
internet access at that time. The `pulsevad` models download from GitHub, and the other
models download from Hugging Face.

The files stay in `cache_dir`. Its default is `$XDG_DATA_HOME/vadonnx`, or
`~/.local/share/vadonnx` when `XDG_DATA_HOME` is not set.

To load a different VAD plugin when this plugin fails to load, set `fallback_module` in
the plugin section to the name of that plugin. The `VAD` section must also have a section
with the name of that plugin, which can be empty (`{}`). ovos-plugin-manager ignores the
key when that section is missing.

## Custom ONNX files

Set `model` to the full path of a `.onnx` file, or to an `http(s)` URL. vadonnx must know
the inputs and outputs of the file. Give them in the `signature` key:

```json
{
  "listener": {
    "VAD": {
      "module": "ovos-vad-plugin-vadonnx",
      "ovos-vad-plugin-vadonnx": {
        "model": "/opt/models/my_vad.onnx",
        "signature": {
          "sample_rate": 16000,
          "frame_size": 512,
          "audio_input": "input",
          "audio_layout": "BT",
          "prob_output": "output",
          "prob_extract": "scalar"
        }
      }
    }
  }
}
```

A local file can have a `<model>.signature.json` or `signature.json` file in the same
directory instead of the key. A URL needs the key. The default threshold of a custom
file is 0.5. The vadonnx page
[Custom models](https://github.com/TigreGotico/vadonnx/blob/dev/docs/custom_models.md)
describes each signature field.

## Load errors

The plugin raises an error when it cannot load the model:

| Config | Error |
|--------|-------|
| A model name that vadonnx does not know | `KeyError` |
| A `.onnx` path with no file | `FileNotFoundError` |
| A custom file or URL with no signature | `ValueError` |

---

[Home](index.md) · [Next →](speech-detection.md)

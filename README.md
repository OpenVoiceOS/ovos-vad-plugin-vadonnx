# vadonnx VAD
<!-- agent-hint
covers: what the plugin does, install, the config block, the config keys and one Python example
source: ovos_vad_plugin_vadonnx/__init__.py, pyproject.toml, test/test_plugin.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) voice activity detection (VAD) plugin
runs the models of [vadonnx](https://github.com/TigreGotico/vadonnx). A VAD plugin tells
the listener if a chunk of audio contains speech. The listener uses this answer to find
the start and the end of your voice command.

The `model` config key selects the model. The models run on ONNX Runtime, so PyTorch is
not necessary. The default model, `silero`, comes in the vadonnx package and works offline.

## Install

PyPI has no release of this plugin. Install it from a clone of the repository, in the
environment that runs OpenVoiceOS:

```bash
git clone https://github.com/OpenVoiceOS/ovos-vad-plugin-vadonnx
uv pip install --prerelease=allow ./ovos-vad-plugin-vadonnx
```

The plugin needs `vadonnx>=0.1.1a1`, and every vadonnx release that meets this requirement
is a prerelease. `--prerelease=allow` lets uv install prereleases.

The `fsmn` and `fsmn-quant` models need the `fsmn` extra:

```bash
uv pip install --prerelease=allow "./ovos-vad-plugin-vadonnx[fsmn]"
```

## Configuration

Set the plugin as the VAD module in `mycroft.conf`, then restart OpenVoiceOS:

```json
{
  "listener": {
    "VAD": {
      "module": "ovos-vad-plugin-vadonnx",
      "ovos-vad-plugin-vadonnx": {}
    }
  }
}
```

Put the keys below in the `ovos-vad-plugin-vadonnx` section. All of them are optional.

| Key | Default | Effect |
|-----|---------|--------|
| `model` | `silero` | A vadonnx model name, the path of a `.onnx` file, or an `http(s)` URL |
| `threshold` | set by the model | A chunk is speech when its speech probability is this value or more |
| `revision` | set by vadonnx | The Hugging Face revision of the model file, for a model that downloads from Hugging Face |
| `cache_dir` | `$XDG_DATA_HOME/vadonnx` | The download directory. Write a full path, because `~` is not expanded |
| `providers` | `["CPUExecutionProvider"]` | The list of ONNX Runtime execution providers |
| `signature` | none | The description of the inputs and outputs of a custom `.onnx` file |

The keys that control silence trimming are in
[Speech detection](docs/speech-detection.md#silence-trimming).

## Example

This code loads the default model and checks a chunk of digital silence:

```python
from ovos_vad_plugin_vadonnx import VadonnxVAD

vad = VadonnxVAD({}, sample_rate=16000)
print(vad.model_name)                  # silero
print(vad.threshold)                   # 0.5
print(vad.is_silence(b"\x00" * 4096))  # True
```

## Documentation

| Page | What you get there |
|------|--------------------|
| [Models](docs/models.md) | Each model, its threshold, its delay, its download and its licence |
| [Speech detection](docs/speech-detection.md) | How the plugin decides that a chunk is speech, and how it trims silence |
| [Use from Python](docs/python.md) | The `VadonnxVAD` class and its methods |
| [VAD plugins in the OVOS technical manual](https://openvoiceos.github.io/beta-technical-manual/vad-plugins/) | What VAD does in OpenVoiceOS, and the other VAD plugins |

## Related projects

- [vadonnx](https://github.com/TigreGotico/vadonnx), the VAD library that this plugin runs.
- [ovos-dinkum-listener](https://github.com/OpenVoiceOS/ovos-dinkum-listener), the OpenVoiceOS listener that loads VAD plugins.
- [ovos-plugin-manager](https://github.com/OpenVoiceOS/ovos-plugin-manager), which defines the `VADEngine` class that this plugin implements.
- [ovos-vad-plugin-silero](https://github.com/OpenVoiceOS/ovos-vad-plugin-silero), a VAD plugin for the Silero model only.

## License

The plugin code is [Apache-2.0](LICENSE). Each model keeps the licence of its source.
Read [the licence of each model](docs/models.md#model-list) and the
[vadonnx licensing notes](https://github.com/TigreGotico/vadonnx/blob/dev/docs/licensing.md).

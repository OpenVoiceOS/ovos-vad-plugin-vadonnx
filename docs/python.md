# Use from Python
<!-- agent-hint
covers: the VadonnxVAD class, its methods, and examples that load it
source: ovos_vad_plugin_vadonnx/__init__.py, pyproject.toml, test/test_plugin.py
generated: no
verify: python3 docs/check_examples.py
see: speech-detection.md
-->

This page is for programs that call the plugin without a listener.

## Trim a WAV file

The WAV file must hold 16-bit mono PCM at 16000 Hz. The example adds silence before and
after the speech, so that `extract_speech` finds the start and the end.

```python
import wave

from ovos_vad_plugin_vadonnx import VadonnxVAD

vad = VadonnxVAD({"model": "silero"}, sample_rate=16000)
with wave.open("test/fixtures/command.wav") as wf:
    speech = wf.readframes(wf.getnframes())

audio = b"\x00" * 16000 + speech + b"\x00" * 32000
trimmed = vad.extract_speech(audio)
print(0 < len(trimmed) < len(audio))  # True
```

Run it from the root of a clone, which has the test recording.

## Load it through the plugin manager

```python
from ovos_plugin_manager.vad import OVOSVADFactory

vad = OVOSVADFactory.create({
    "module": "ovos-vad-plugin-vadonnx",
    "ovos-vad-plugin-vadonnx": {"model": "silero-8k"},
})
print(vad.model_name)  # silero-8k
```

The plugin is registered in the `opm.VAD` entry point group with the name
`ovos-vad-plugin-vadonnx`.

## The VadonnxVAD class

`VadonnxVAD(config=None, sample_rate=None)` is a subclass of `VADEngine`. `config` is the
plugin section of `mycroft.conf`. `sample_rate` is the rate of the audio that you give to
it. When you give no rate, the class reads `listener.sample_rate`, and then uses 16000.

| Member | What it does |
|--------|--------------|
| `is_silence(chunk)` | Returns `True` when the chunk of 16-bit PCM bytes is silence |
| `extract_speech(audio)` | Returns the first section of speech as bytes, or `None` |
| `reset()` | Clears the stream state of the model |
| `available_models()` | Static method. Returns the model names of the installed vadonnx |
| `model_name` | The model that the config selected |
| `threshold` | The threshold in use |
| `runtime_requirements` | Class property. It asks for the network before the plugin loads |

---

[← Prev](speech-detection.md) · [Home](index.md)

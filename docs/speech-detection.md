# Speech detection
<!-- agent-hint
covers: the decision for each chunk, block delay, stream state and silence trimming
source: ovos_vad_plugin_vadonnx/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: models.md, python.md
-->

This page tells you how the plugin decides that a chunk of audio is speech, and when that
answer comes late.

## The decision for each chunk

The listener calls `is_silence(chunk)`. The chunk is 16-bit mono PCM at the listener
sample rate, `listener.sample_rate`, which is 16000 Hz by default.

```mermaid
flowchart LR
    A[PCM chunk] --> B[Resample to the model rate]
    B --> C[Run the model on each frame]
    C --> D[Take the highest probability]
    D --> E{Below the threshold?}
    E -- yes --> F[Silence]
    E -- no --> G[Speech]
```

A chunk that has speech in one frame and silence in its last frame is speech. This applies
to the models without a block.

A recurrent model keeps its state from one chunk to the next. The plugin also keeps the
samples that do not fill a frame, and adds them to the next chunk. `reset()` clears both. The
ovos-dinkum-listener calls `reset()` after each voice command.

## Models that work in blocks

The `fsmn`, `marblenet`, `speechbrain` and `pyannote` models collect a block of audio
before they run:

| Model family | Block |
|--------------|-------|
| `fsmn` | 0.16 s |
| `marblenet` | 0.5 s |
| `speechbrain` | 0.5 s |
| `pyannote` | 10 s |

For these models, the probability has these properties:

- A block gives one probability, that of its last frame. The other frames of the block
  do not change it.
- The model holds that probability until the next block is complete.
- The answer is silence before the first block is complete, after a load or a `reset()`.

The `pulsevad` models read windows of 200 ms. Their answer is silence before the first
window is complete.

Do not use `pyannote` for live listening. Its first answer needs 10 s of audio. When
`listener.vad_pre_wake_enabled` is true, the listener looks for the wake word only after
the VAD reports speech, so a late answer also delays the wake word.

## Silence trimming

`extract_speech(audio)` returns the first section of speech in a longer recording. The
ovos-dinkum-listener calls it when `listener.remove_silence` is true, the STT plugin is not
a streaming plugin and the recording is longer than 1 second. When there is no result, or
the result is shorter than 1 second, the listener uses the full recording.

The method resets the model before and after the pass. It splits the audio into trimming
frames and keeps a window of the last `padding_duration_ms` of them. Speech starts when
more than the `thresh` fraction of the window is speech. Speech ends when more than the
`thresh` fraction of the window is silence.

The method returns `None` when it does not find the start and the end of speech. Speech
after the first end is not in the result.

`VADEngine`, the base class from ovos-plugin-manager, reads these keys from the plugin
section:

| Key | Default | Effect |
|-----|---------|--------|
| `padding_duration_ms` | 300 | The length of the window |
| `frame_duration_ms` | 30 | The length of one trimming frame. It is not the model frame |
| `thresh` | 0.8 | The fraction of the window that starts or ends the speech |

---

[← Prev](models.md) · [Home](index.md) · [Next →](python.md)

# AIVideoAdherenceGate

**Post-render semantic + motion health gate for AI-generated video.**

AIVideoAdherenceGate catches the failures that `ffprobe` cannot see: a clip that
rendered but is *static*, *jittery*, *desynced*, *morphed*, or simply does not
honor your creative contract. It completes the madebysaira `AIVideo*` safety net:

```
prompt ──▶ [CreditGuard: pre-gen] ──▶ render ──▶ [QualityGate: technical ffprobe]
                                                       │
                                                       ▼
                                  [AdherenceGate: semantic + motion health]  ◀── NEW
```

## What it checks

| Check | What it does | Severity when bad |
|-------|--------------|-------------------|
| `motion_health` | Compares consecutive downscaled grayscale frames; detects **STATIC** clips and **JITTER** (high motion variance) | `fail` / `warn` |
| `morph_drift` | Detects a sudden diff **SPIKE** after a stable run (likely morph / scene change) | `warn` |
| `lipsync_health` | Compares audio-active RMS windows vs frame motion; flags **LIKELY_DESYNC** | `warn` |
| `technical` | Reuses ffprobe: resolution, codec, fps, duration, audio stream | `fail` |
| `vision_adherence` | *(optional)* Scores prompt↔clip contract via an OpenAI-compatible vision model | `warn`/`fail` |

> **Note:** `lipsync_health` is explicitly **approximate** and `vision_adherence`
> is **optional** and off by default. The core offline heuristics always run.

## Install

- Python 3.8+
- `ffmpeg` + `ffprobe` on `PATH`
- Pip optional: `pip install openai` **only** if you want vision scoring (lazy import)

No other pip dependencies are required to run.

## Usage

Single clip (human-readable markdown report):

```bash
python3 -m adherencegate.cli render.mp4
```

JSON report:

```bash
python3 -m adherencegate.cli render.mp4 --json
```

With the optional vision contract scorer:

```bash
python3 -m adherencegate.cli render.mp4 --prompt "a woman waving at the camera, dolly-in" \
  --vision-key "$OPENAI_API_KEY" --vision-base-url http://localhost:20128/v1
```

Batch via shell:

```bash
for f in renders/*.mp4; do
  python3 -m adherencegate.cli "$f" --json >> report.jsonl || echo "FAILED: $f"
done
```

### Key flags

- `--frames N` — number of frames to sample (default `24`)
- `--strict` — treat warnings as failures (exit code `2`)
- `--no-vision` — force-skip vision scoring
- `--markdown FILE` — write the markdown report to a file
- `--vision-key`, `--vision-base-url`, `--vision-model`, `--prompt`

## Exit codes

| Code | Meaning |
|------|---------|
| `0`  | PASS — all checks ok |
| `1`  | WARN — at least one warn, no fail |
| `2`  | FAIL — at least one fail (or a warn with `--strict`) |

## n8n

See `examples/n8n.json` for a minimal workflow: an *Execute Command* node runs the
CLI, and an *IF* node routes on the exit code (`0` pass / `1` warn / `2` fail).
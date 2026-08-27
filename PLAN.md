# Build Plan: AIVideoAdherenceGate

## Repo
- Name: `AIVideoAdherenceGate` (GitHub: madebysaira/AIVideoAdherenceGate)
- Brand: "Adherence Gate" — the post-render semantic + motion health check
- Location on SSD: `/mnt/HERMES_SYS/madebysaira-github/AIVideoAdherenceGate`
- Language: Python 3 (stdlib + ffmpeg/ffprobe). Optional `openai` (lazy).

## Files
```
AIVideoAdherenceGate/
├── adherencegate/
│   ├── __init__.py
│   ├── probe.py        # ffprobe wrapper -> structured media info
│   ├── frames.py       # ffmpeg frame extraction to temp dir
│   ├── checks.py       # PURE heuristic engine (motion, morph, lipsync, static)
│   ├── vision.py       # OPTIONAL OpenAI-compatible contract scorer (lazy openai)
│   ├── report.py       # verdict aggregation + markdown/json formatting
│   ├── cli.py          # argparse, exit codes 0/1/2, --json, --markdown
│   └── __main__.py     # entry
├── tests/
│   └── test_checks.py  # stdlib unittest; ffmpeg-generated synthetic videos
├── examples/
│   └── n8n.json        # n8n node example (exit-code routing)
├── README.md
├── LICENSE
└── .gitignore
```

## Heuristics (offline, no model)
- **frames.py**: extract N evenly spaced frames (or at fps) via
  `ffmpeg -i in -vf fps=.../frames=%04d.png`.
- **motion_health(frames)**: pairwise MSE/mean-abs-diff; report
  `mean_motion`, `min_motion`, `max_motion`, `motion_std`; classify
  STATIC (mean < static_thr), JITTER (std > jitter_thr), OK.
- **morph_drift(frames)**: diff of center crop across frames; flag SPIKE when a
  frame's diff vs neighbor exceeds `morph_thr` after a stable run (likely morph).
- **lipsync_health(video)**: ffprobe audio RMS windows (or `ffmpeg loudnorm`
  first-pass / `volumedetect`); compare audio-active windows vs center-crop motion
  windows; flag LIKELY_DESYNC when audio active but no mouth-region motion. Label
  APPROXIMATE. If no audio, report NO_AUDIO (not a failure).
- **probe.py**: ffprobe → {width,height,codec,fps,duration,has_audio,audio_codec,
  channels,sample_rate}.

## Vision (optional, pluggable)
- `vision.py`: if `OPENAI_API_KEY` (or `--vision-key`) set, build an
  OpenAI-compatible client with `base_url` (default
  `https://api.openai.com/v1`, overridable to the KiosAPI router). Send frame
  samples + prompt; ask for JSON: {subject_present, action_present,
  camera_match, score_0_1, notes}. Graceful: if missing, skip with note.

## Report + exit codes
- Aggregate: each check → severity (ok/warn/fail). Overall = worst.
- `0` PASS (all ok), `1` WARN (any warn, none fail), `2` FAIL (any fail).
- Output: human markdown (default) or `--json`.

## Tests (must be GREEN before push)
- Generate via ffmpeg lavfi:
  - `static.mp4` = solid color → motion_health == STATIC.
  - `motion.mp4` = changing pattern (e.g., `testsrc` + zoom) → motion_health == OK.
  - `morph.mp4` = color slide then sudden jump → morph_drift flags SPIKE.
  - `nosync.mp4` = motion + silent audio (or no audio) → lipsync reports NO_AUDIO.
- `probe` parsing on a real ffmpeg-made file.
- `--help` and a full CLI run exit code assertions.
- Run with plain `python3 -m unittest` (no pytest dependency).

## Workflow
1. Write docs (done) → this plan.
2. Delegate core implementation to OpenCode (KiosAPI deepseek-v4-pro-0813).
3. Hermes reviews, runs tests, fixes until green.
4. Generate explanatory images (diagram + blog OG) via image_generate.
5. `git init`, commit, `gh repo create`, push to madebysaira.
6. Add blog post `content/blog/adherence-gate.md` to madebysaira/madebysaira,
   build, push. Update profile README "Tools I Share".

# Research: The Missing Gate in the AI-Video Safety Net

**Author:** Hermes (for madebysaira / Sagarika Sultana)
**Date:** 2026-08-27
**Purpose:** Evidence base for the new repository `AIVideoAdherenceGate`.

## 1. The madebysaira ecosystem today (gap analysis)

| Layer | Existing repo | What it does |
|-------|--------------|--------------|
| Pre-generation guard | `AIVideoCreditGuard` | Lints prompt, estimates real cost (sticker × retries), flags morph/consistency risk **before** you pay |
| Post-render, technical | `AIVideoQualityGate` | ffprobe checks: resolution, codec, fps, duration, audio present **after** render |
| Character continuity | `CharacterBibleGenerator`, `CharacterConsistency` | Lock identity/style across shots |
| Prompt testing | `PromptLab` | A/B test prompts one variable at a time |
| Full engines | `dramaclaw`, `ArcReel`, `FableCut` | End-to-end pipelines |

**Gap:** Nothing checks whether the *rendered clip actually honored the creative
contract* — does it show the requested subject, the requested action, the requested
camera move? Nothing measures *motion health* (static clip, jitter, freeze),
*lip-sync health*, or *morph/identity drift*. These are exactly the failures that
burn a paid generation and are invisible to ffprobe.

## 2. Trend evidence (Reddit, web, X, Aug 2026)

- **"Credit Burn Fatigue" is the #1 2026 creator complaint.** vidwave.ai
  (2026-02), renderforest (2026-05), digen (2026-06) all name it the dominant
  pain: ~1 in 3–4 generations is usable, so real cost is 3–4× sticker. Veo
  creators report ~$600 for a usable 5-min video; $850 horror stories circulate.
- **Lip-sync is the most-discussed failure.** Reddit r/StableDiffusion
  "90% of AI music videos still look like creepy puppets" (2026-03); r/comfyui
  threads (2026-06) on clean lip-sync + multi-character mouth masking; digen
  (2026-07) "Why AI Video Lip Sync Fails" — root cause is decided *before* the
  model runs (flat script, neutral source frame, separated audio/face passes).
- **Morph / identity drift** is the second-most-cited complaint for character
  work; current tools only catch it after you've paid and eyeballed the result.
- **Local + multi-model is the convergence trend.** ComfyUI 2026 guides push
  Seedance 2.0 / Wan 2.2 / Hunyuan locally; trendshift "ai-video" topic shows
  open-source alternatives gaining fast. A universal, vendor-agnostic checker wins
  because it works with Kling, Veo, Runway, Seedance, Wan, Hunyuan, LTX, and local
  ComfyUI alike.
- **Open-source AI-video tooling is trending on GitHub** (trendshift topic
  "ai-video", github topics "open-source-video"). Tooling that is offline,
  dependency-free, and n8n/exit-code friendly fits the madebysaira design language
  already proven in `AIVideoCreditGuard` and `AIVideoQualityGate`.

## 3. The winning idea: AIVideoAdherenceGate

A small, offline-first CLI that answers one question per render:
**"Did this clip actually do what the prompt asked, and is it physically healthy?"**

It sits *after* the render and *after* the technical gate, completing the net:

```
prompt ──▶ [CreditGuard: pre-gen] ──▶ render ──▶ [QualityGate: technical ffprobe]
                                                              │
                                                              ▼
                                       [AdherenceGate: semantic + motion health]  ◀── NEW
```

### Checks (all offline unless a vision key is supplied)
1. **Motion health** — static-clip detection (near-identical consecutive frames),
   freeze/jitter detection (abnormal diff variance), expected-motion-vs-actual.
2. **Morph / identity drift** — center-region frame-diff spike detection (cheap,
   no model) flags likely morphing/face-swap within a shot.
3. **Lip-sync health** — audio RMS activity windows vs mouth-region motion proxy;
   flags likely desync (clearly labeled approximate).
4. **Semantic adherence** (optional vision) — pluggable OpenAI-compatible client
   (works with OpenAI, Anthropic, *or the KiosAPI router*) scores the prompt↔clip
   contract: subject present? action performed? camera as specified? Returns
   structured JSON. **Gracefully degrades**: offline heuristics always run; vision
   scoring is optional and off by default.
5. **Technical** — reuses ffprobe: resolution, codec, fps, duration, audio present.

### Design constraints (matches ecosystem)
- Pure Python 3 + ffmpeg/ffprobe subprocess. No required pip packages.
- Optional `openai` only (lazy import) for vision scoring.
- Exit codes for n8n: `0` PASS, `1` WARN, `2` FAIL.
- Markdown + JSON report output.
- Works with every model/provider (universal).

## 4. Why this is impactful
- Attacks the single most expensive creator problem (credit burn) at the exact
  moment it matters — right after render, before client delivery or a costly retry.
- Universal: not tied to one vendor, so it stays relevant as models churn.
- Completes a branded, discoverable safety net (`AIVideo*` family) — strong for
  SEO and for the madebysaira "tools I share" narrative.
- Offline-first + pluggable vision means zero cost to run the core, paid only for
  optional semantic scoring.

# BUILDER_SPEC.md: 2D Folklore Reel Generator

**Audience:** the developer (or AI coding agent) building this system.
**Status:** v0.1 handoff. Items marked **[VERIFY]** must be checked against current docs, pricing, or licenses before you commit to them. Items marked **[DECISION NEEDED]** are open questions for the product owner.

---

## 1. What You Are Building

A pipeline that takes a **short folk-tale story** and produces a **finished vertical Instagram Reel (MP4)** in an original 2D folk-storybook animation style, with narration, word-synced captions, music, and simple character animation.

**It is not a text-to-video wrapper.** The core principle:

> AI generates *assets and the plan*. Our own code generates *motion and the final render*, deterministically.

This keeps output consistent, cheap, debuggable, and lets us regenerate a single scene without redoing the reel.

```
Story text
  -> Scene Planner (LLM -> validated JSON)
  -> Audio (TTS + word timestamps)
  -> Asset Resolver (characters, backgrounds, props, motions)
  -> Renderer (Remotion, driven by JSON)
  -> Mix + Export (FFmpeg)
  -> Automated QC
  -> MP4
```

---

## 2. Scope

### In scope for v1
- Output: **1080x1920 (9:16), 30 fps, H.264 MP4, stereo AAC**
- Duration: **15-60 seconds**
- Language: **Hindi first**. Marathi and English second. Architecture must allow more.
- 1-3 characters, 1-3 locations per reel
- Narration (and optionally short dialogue) via Sarvam (Indian languages) and ElevenLabs (English / expressive) **[VERIFY current APIs, voices, word-timestamp support]**
- Word-highlight captions, including Devanagari
- Rigged 2D character animation from layered parts (see section 6)
- Parallax backgrounds, camera moves, transitions
- Background music with ducking, loudness normalization
- CLI first, then a minimal web UI
- Single-scene regeneration

### Explicitly out of scope for v1
- Photorealistic or 3D output
- Full frame-by-frame animation
- AI video models for the main pipeline (optional later for "hero" shots)
- Voice cloning
- Accounts, billing, multi-tenant infrastructure (Phase 7, only after validation)
- Training on or imitating any existing show's characters, backgrounds, music, or branding

---

## 3. Visual Direction (Summary)

Original, hand-crafted-looking Indian folk-storybook 2D cartoon. Clean organic outlines, simple readable silhouettes, warm balanced palette, layered illustrated backgrounds, expressive faces. Not 3D, not anime, not photoreal, not generic corporate vector.

The authoritative definition lives in `/docs/style_bible.md` (to be written in Phase 0) and **must contain concrete values**: hex palette, outline weight in px at 1080 width, head-to-body ratio, eye and mouth shape rules, texture rules, forbidden elements. Prose like "warm" or "rich" is not acceptable as a spec. Do not start asset generation until the style bible exists.

**Legal rule:** never reproduce or train on any existing show's or artist's work. References are private mood boards only.

---

## 4. Tech Stack

| Layer | Choice | Notes |
|---|---|---|
| Renderer | **Remotion** (React/TypeScript) | Code-driven, deterministic **[VERIFY license terms for commercial use]** |
| Orchestrator | Node + TypeScript | Same language as renderer |
| AI workers | Python 3.11+ / FastAPI | Segmentation, inpainting, vision QC |
| Scene planner | Claude API, strict JSON output + schema validation + repair loop | |
| TTS | Sarvam, ElevenLabs behind a provider interface | **[VERIFY]** |
| Lip-sync | v1: amplitude-driven mouth swaps. v2: phoneme-driven (e.g. Rhubarb) | **[VERIFY Hindi/Marathi quality]** |
| Audio mix | FFmpeg (loudnorm, sidechain ducking) | |
| Storage | Local disk + SQLite -> S3 + Postgres later | Do not over-build early |
| Web UI | Next.js (Phase 6) | |
| Queue | BullMQ or Temporal (Phase 7) | |

**Provider abstraction is mandatory.** TTS, image generation, and LLM calls go behind interfaces so vendors can be swapped via config.

---

## 5. Repository Layout

```
/apps/web                 # Phase 6 UI (Next.js)
/packages/schema          # JSON Schemas + TS types: scene, character, style, project
/packages/renderer        # Remotion compositions & components
/packages/orchestrator    # pipeline runner, CLI, job state
/packages/providers       # tts/, llm/, image/ adapters
/workers/ai               # Python: image gen, segmentation, vision QC
/assets
  /characters/<id>/       # parts/*.png|svg, rig.json, preview.png
  /backgrounds/<id>/      # layers/*.png (far, mid, near), meta.json
  /props/<id>/
  /motions/               # motion presets (JSON)
  /music/                 # licensed tracks + license.txt each
  /fonts/                 # Devanagari + Latin fonts + license
/docs
  style_bible.md
  prompts/                # planner, QC-judge prompts (versioned)
/qc                       # automated checks
/examples                 # sample story.json and expected outputs
/out                      # renders (gitignored)
```

---

## 6. Character System (The Hard Part)

Characters are **layered 2D parts moved by code**, not AI-generated frames.

### 6.1 Required parts per character
`head`, `eyes_open`, `eyes_closed`, `brows` (3+ states), `mouth_*` (minimum 6 shapes: closed, A, E, O, U/W, M/B/P, plus smile and surprised), `torso`, `upper_arm_L/R`, `lower_arm_L/R` (or single arm), `hand_L/R` (open, point, grip), `upper_leg_L/R`, `lower_leg_L/R`/`foot_L/R`, headwear/hair as separate parts if they move.

Parts must be delivered as transparent PNG (minimum 2x resolution) or SVG, with hidden areas fully drawn (e.g., the torso behind the arm).

### 6.2 `rig.json` schema (illustrative)

```json
{
  "id": "ramu",
  "canvas": { "width": 1200, "height": 1800 },
  "parts": [
    { "name": "torso", "src": "parts/torso.png", "z": 10, "pivot": [310, 620], "parent": null },
    { "name": "head", "src": "parts/head.png", "z": 20, "pivot": [250, 40], "parent": "torso" },
    { "name": "arm_R_upper", "src": "parts/arm_r_upper.png", "z": 15, "pivot": [60, 30], "parent": "torso" }
  ],
  "swaps": {
    "mouth": { "closed": "parts/mouth_closed.png", "A": "parts/mouth_a.png" },
    "eyes": { "open": "parts/eyes_open.png", "closed": "parts/eyes_closed.png" },
    "brows": { "neutral": "...", "worried": "...", "angry": "...", "surprised": "..." }
  },
  "facing": "right",
  "ground_y": 1780
}
```

### 6.3 `<Character>` component requirements
- Props: `rigId`, `position`, `scale`, `facing`, `emotion`, `motion`, `mouthTrack`, `startFrame`
- Hierarchical transforms (child parts follow parents), pivot-based rotation
- Procedural layers: **blink** (random interval 2-5 s), **breathing** (subtle), **follow-through** on hair/headwear/clothing where parts allow
- Easing on all transitions (no linear snaps)
- Feet stay grounded unless motion says otherwise

### 6.4 Motion library (`/assets/motions/*.json`)
Named, reusable presets with keyframes per part. Minimum for v1:
`idle`, `talk` (head bob + gesture), `nod`, `shake_head`, `point`, `wave`, `walk` (looping, foot-planted), `run`, `turn`, `react_surprise`, `react_sad`, `react_laugh`, `pick_up`, `hold_prop`.

The scene planner may **only** use motions that exist in this library. Adding a motion = adding a JSON file + a preview render.

### 6.5 Character sourcing strategy
1. **Phase 0-4:** commission an illustrator for layered parts (hero + 1-2 supporting characters). This is the reliable path.
2. **Phase 5 (experimental):** semi-automatic pipeline: generate pose -> segment -> inpaint occluded areas -> human review. Treat as an enhancement, never a dependency.

---

## 7. Backgrounds and Props

- Backgrounds delivered or generated as **3 layers** (far, mid, near), with a tall canvas where useful so the camera can pan within 9:16.
- Each has `meta.json`: id, tags, time_of_day, ground_line_y, safe_zones, allowed_character_positions.
- Patterns (carpets, borders, fabric motifs) are **tile assets in our library, applied in code**, not AI-regenerated per scene.
- AI-generated backgrounds must pass automated QC (section 11) before entering the library.
- Props: separate transparent assets with attach points (hand grip anchor).

---

## 8. Scene Schema

The renderer consumes **only** validated JSON. Define in `/packages/schema` with JSON Schema and generated TS types.

```json
{
  "project_id": "string",
  "language": "hi",
  "style_id": "folk_v1",
  "resolution": { "width": 1080, "height": 1920, "fps": 30 },
  "hook_text": "string | null",
  "music": { "track_id": "string", "base_volume": 0.18, "ducking": true },
  "captions": { "enabled": true, "font": "string", "highlight_words": true, "position": "lower_third_safe" },
  "scenes": [
    {
      "scene_id": "s01",
      "title": "string",
      "background_id": "village_courtyard_day",
      "time_of_day": "day",
      "characters": [
        {
          "character_id": "ramu",
          "position": "left | center | right | {x,y}",
          "facing": "left | right",
          "emotion": "neutral | happy | sad | angry | surprised | worried | confused",
          "motion": "idle | talk | walk | ...",
          "enter": "none | walk_in_left | walk_in_right | fade",
          "exit": "none | walk_out_left | walk_out_right | fade",
          "holds_prop": "prop_id | null"
        }
      ],
      "narration": { "text": "string", "voice_id": "string", "provider": "sarvam | elevenlabs" },
      "dialogue": [{ "character_id": "ramu", "text": "string", "voice_id": "string" }],
      "camera": { "shot": "wide | medium | close", "move": "static | push_in | pull_out | pan_left | pan_right", "intensity": 0.2 },
      "sfx": [{ "id": "crow", "at_sec": 1.2 }],
      "transition_out": "cut | fade | slide",
      "min_duration_sec": 3.0
    }
  ]
}
```

**Duration rule:** scene duration = `max(min_duration_sec, audio_length + trailing_pause)`. Audio is generated first and timing derives from it, never the reverse.

Add `schema_version` and keep migrations.

---

## 9. Pipeline Stages (Contracts)

Each stage: typed input, typed output, idempotent, cached by content hash, resumable, independently testable.

| # | Stage | Input | Output | Failure handling |
|---|---|---|---|---|
| 1 | Normalize | story text + settings | cleaned story, detected language | reject empty or oversized input |
| 2 | Plan | story | scene JSON | schema-validate; on failure feed errors back to LLM, max 3 repairs |
| 3 | Resolve | scene JSON | assets mapped; missing assets flagged | fail fast with list of missing ids |
| 4 | Audio | narration/dialogue | WAV/MP3 + word timestamps + duration | retry with backoff; provider fallback |
| 5 | Timing | audio durations | final scene durations, caption tracks, mouth tracks | deterministic |
| 6 | Render | final JSON + assets | silent or full-audio video | per-scene render so one scene can be redone |
| 7 | Mix | video + audio + music | final MP4, loudness-normalized | verify no clipping |
| 8 | QC | MP4 + JSON | report.json (pass/fail + metrics) | block export on hard failures |

Job state is persisted (SQLite for v1) with per-stage status, inputs hash, output path, cost, and duration.

---

## 10. Planner (LLM) Requirements

- System prompt lives in `/docs/prompts/planner.md`, **versioned**.
- Inputs injected at runtime: the **list of available characters, backgrounds, props, motions, emotions, sfx**. The planner must not invent ids.
- Output: JSON only, validated against schema. Repair loop on validation errors.
- Preserve the user's plot, characters, setting, and ending. Do not add subplots or change the moral.
- Pacing guide: opening -> trigger -> development -> payoff -> ending, adapted to story. One story beat per scene.
- Narration style: short, spoken, natural in the target language (not word-for-word translation). Do not narrate what is visibly obvious.
- Missing critical info: in **interactive mode** ask the user; in **auto mode** choose conservative defaults and list them in `assumptions[]` in the output.
- Content policy: flag religious/deity depictions or sensitive content for human review rather than auto-generating.

---

## 11. Quality Control (Automated + Human)

### Automated (build from Phase 2 onward; block export on hard failures)
- Black/blank frame detection
- Audio: integrated loudness target (about -14 LUFS for social, **[VERIFY platform guidance]**), true-peak/clipping check, silence gaps
- Caption timing error vs audio word timestamps (threshold e.g. < 120 ms)
- Instagram UI safe-area check: captions and key faces outside top/bottom overlay zones **[VERIFY current safe-zone dimensions]**
- Foot-slide metric on walk cycles
- Asset QC for generated art: palette-drift vs style bible, no text/watermark in image, correct aspect ratio, vision-model rating against the style bible
- Character consistency check between scenes (embedding similarity or rig-based guarantee)

### Human checklist (short)
Story fidelity, comedic/emotional timing, cultural sensitivity, overall charm. Provide a simple review sheet output with sampled frames and the QC report.

---

## 12. Audio Details

- TTS behind `TTSProvider` interface: `synthesize(text, voice_id, lang) -> {audio_path, duration, word_timestamps[]}`.
- If a provider does not return word timestamps, fall back to forced alignment **[VERIFY tooling for Hindi/Marathi]**.
- Music: only licensed/royalty-free or original; store license proof per track. Ducking via sidechain compression under speech.
- SFX only where tied to a visible action; timed to frame.
- Never clone a real person's voice.

---

## 13. Captions

- Word-level highlight, 2-4 words at a time, large, high-contrast, inside safe area.
- **Devanagari:** bundle a licensed font with full conjunct support; test correct shaping and line breaking (no broken matras or conjuncts). Add a test render with tricky words in the test suite.
- Support toggling captions off.

---

## 14. Milestones and Acceptance Criteria

### Phase 0: Style lab (weeks 1-2)
- [ ] `style_bible.md` with concrete values
- [ ] Illustrator brief issued, one hero character delivered as layered parts
- [ ] 5 backgrounds that match the style
**Done when:** the product owner approves the look.

### Phase 1: One talking character (weeks 2-4)
- [ ] `<Character>` with rig, blink, breathing, mouth swaps, head tilt
- [ ] Motions: idle, talk, nod, walk loop
- [ ] Parallax `<Background>`, `<Camera>` push-in and pan
- [ ] 15 s render with placeholder audio
**Done when:** no limb breaks, no foot sliding, and it looks alive.

### Phase 2: Data-driven scenes (weeks 4-6)
- [ ] Schemas + validation + TS types
- [ ] CLI: `reel make examples/story.json --out out/reel.mp4`
- [ ] Changing JSON changes the video with no code edits
**Done when:** 3 different example JSONs render correctly.

### Phase 3: Audio drives timing (weeks 6-8)
- [ ] Sarvam Hindi narration with timestamps
- [ ] Durations derived from audio, mouth swaps synced, captions highlighted
- [ ] Music ducking + loudness normalization
**Done when:** a 30 s Hindi reel passes automated QC.

### Phase 4: Multi-scene storytelling (weeks 8-11)
- [ ] 2-3 characters, entrances/exits, props, transitions
- [ ] Planner converts a plain-text story to valid scene JSON using only library assets
**Done when:** a 45 s story with clear beginning, conflict, and ending renders from plain text with at most minor manual edits.

### Phase 5: AI-assisted assets (weeks 11-14)
- [ ] Background/prop generation with automated QC gate
- [ ] Versioned asset library with tags
- [ ] (Experimental) semi-automatic character-part pipeline
**Done when:** a new location is added in under 1 hour in the established style.

### Phase 6: Web UI (weeks 14-17)
- [ ] Paste story -> scene list -> preview -> edit -> regenerate a single scene -> export
**Done when:** a non-developer can make a reel end to end.

### Phase 7: Productize (only if Phases 1-6 show real demand)
Accounts, credits, queues, publishing, moderation, legal review.

---

## 15. Engineering Standards

- TypeScript strict mode; Python type-checked (mypy or pyright)
- All provider calls: timeouts, retries with backoff, cost logged per call
- Every stage output cached by content hash
- Deterministic renders: same JSON + assets = same video (seed any randomness, including blink timing)
- Secrets in env vars only, never committed
- Tests: schema validation, planner repair loop (mocked LLM), timing math, caption alignment, a golden-frame render test per motion
- Logs: structured, per job and stage
- Every asset has license/provenance metadata. No unlicensed assets in the repo.
- README with a one-command local setup and a sample reel generation

---

## 16. Cost and Performance Tracking

Log per reel: LLM tokens, TTS characters, image-gen calls, render time, total cost. Produce `cost_report.json` per job. Targets are **[DECISION NEEDED]**; propose initial targets after Phase 3 measurements (suggested: render under 5 min on a laptop for 45 s, API cost per reel as low as practical).

---

## 17. Known Risks

1. **Rig quality depends on part quality.** Poorly drawn or flattened parts will make animation look broken. Enforce the part checklist at delivery.
2. **Hindi/Marathi lip-sync and timestamp quality unknown.** Test in Phase 3. Fallback: stylized amplitude-based mouth movement.
3. **Style drift in AI-generated backgrounds.** Mitigate with the style bible, reference conditioning, and QC gate.
4. **Scope creep** into 16:9, long stories, or full animation. Hold the v1 scope in section 2.
5. **Cultural/religious sensitivity.** Folk tales first; flag deity content for human review.
6. **Platform policy risk:** mass-produced, repetitive content may be down-ranked and AI content must be labeled **[VERIFY current Meta policies]**.
7. **Third-party terms:** confirm commercial-use rights for every model, font, music track, and API.

---

## 18. Open Decisions for the Product Owner

- **[DECISION NEEDED]** Final first-language order (Hindi first assumed).
- **[DECISION NEEDED]** Who is the illustrator, and what is the budget for characters and backgrounds?
- **[DECISION NEEDED]** Is 16:9 output needed at all, or vertical only?
- **[DECISION NEEDED]** Hosting: local-only for now, or cloud from the start?
- **[DECISION NEEDED]** Audience and content rating (children, family, general).
- **[DECISION NEEDED]** Publishing target: Instagram only, or also YouTube Shorts?

---

## 19. First Week Tasks for the Builder

1. Initialize the monorepo per section 5 with lint, format, and test tooling.
2. Scaffold Remotion at 1080x1920/30fps and render a placeholder shape driven by a JSON file.
3. Write `packages/schema` with the scene JSON Schema and TS types, plus validation tests.
4. Build a `TTSProvider` interface with a Sarvam adapter; synthesize one 15 s Hindi line and save its word timestamps **[VERIFY output format]**.
5. Write a Devanagari caption test render with tricky conjunct words.
6. Report back: what worked, what did not, measured timings and costs, and any item marked **[VERIFY]** that turned out wrong.

---

## 20. Definition of Done for v1

A user can paste a short folk tale in Hindi, review an auto-generated scene plan, and export a **30-60 second vertical MP4** with consistent characters, purposeful 2D animation, synced narration and captions, balanced music, and a passing automated QC report, with any single scene regenerable without redoing the rest.

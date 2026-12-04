# MythicReel Studio — Personal AI Storytelling Reel Studio

A 100% free, local-first automated video creation pipeline for producing high-definition (1080x1920, 9:16) animated mythological storytelling reels for Instagram Reels and YouTube Shorts.

---

## 🌟 Key Capabilities

1. **Local Scene Planning**: Uses local Ollama (`qwen2.5:7b` or other models) to plan cinematic hooks, scene breakdowns, narration scripts, and image prompts.
2. **Multi-Lingual Neural TTS**: Leverages `edge-tts` with high-quality Indian neural voices (Hindi, Marathi, English) and exact millisecond-accurate word boundary timestamps.
3. **Illustrated Visuals**: Procedural / AI image engine designed for flat 2D graphic novel & mythological aesthetics.
4. **Cinematic Camera Motion**: Ken Burns dynamic panning, zooming, and parallax layer shifts per scene.
5. **Cross-Fade & Dissolve Scene Transitions**: Seamless FFmpeg `xfade` transition filters between story segments.
6. **Floating Particle / Ember Overlays**: Procedurally generated floating dust and ember particles composited with alpha blending.
7. **Synchronized Devanagari Kinetic Captions**: ASS subtitle generator with karaoke word highlights (`\kf`), proper ligature shaping, and custom typography.
8. **Ambient Music & Auto-Ducking**: Procedural Indian tanpura/ambient harmonic drones mixed using FFmpeg `sidechaincompress` so music lowers when narration plays.
9. **Interactive Web Dashboard**: Local FastAPI + HTML5/CSS dark-gold UI with real-time progress, live 9:16 video preview player, scene regeneration, and project history.

---

## 🚀 Quick Start

### 1. Start the Web Dashboard
```bash
python app.py
```
Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser.

- Enter any story concept in Hindi, Marathi, or English.
- Select voice, number of scenes, transitions, and particle effects.
- Watch progress live and preview/download the rendered 1080x1920 reel.
- Browse past projects and regenerate individual scenes.

---

### 2. Command Line (CLI) Usage

#### Create a New Reel
```bash
python studio.py create --story "भगवान हनुमान ने बचपन में सूर्य को फल समझकर निगलने की कोशिश की..." --lang hi --scenes 3
```

#### Re-render an Existing Project
```bash
python studio.py rerender --project output/hanuman_and_the_sun_fruit
```

#### Regenerate a Single Scene
```bash
python studio.py regen --project output/hanuman_and_the_sun_fruit --scene 2 --motion pan_left
```

#### List All Projects
```bash
python studio.py list
```

---

## 📂 Architecture Overview

```
VIDEO_G/
├── app.py             # FastAPI interactive web studio dashboard (http://127.0.0.1:8000)
├── studio.py          # Master CLI and pipeline orchestrator
├── planner.py         # Ollama scene planner with JSON extraction
├── audio_engine.py    # Edge-TTS neural voiceover and word alignment
├── image_engine.py    # Visual art generation with fallback styler
├── effects.py         # Crossfades (FFmpeg xfade) & floating particle overlay
├── music_engine.py    # Procedural ambient drone generator & audio ducking mixer
├── renderer.py        # Video compositor: camera motion, transitions, subtitles, music
└── output/            # Generated reels, assets, and project plans
```

---

## 🎨 Supported Voices

- **Hindi Male**: `hi-IN-MadhurNeural`
- **Hindi Female**: `hi-IN-SwaraNeural`
- **Marathi Male**: `mr-IN-ManoharNeural`
- **Marathi Female**: `mr-IN-AarohiNeural`
- **English (India) Male**: `en-IN-PrabhatNeural`
- **English (India) Female**: `en-IN-NeerjaNeural`

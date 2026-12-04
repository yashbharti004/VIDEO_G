# PROMPT: Build a Personal AI Storytelling Reel Studio

## 1. Your Role

You are a **principal creative technologist and video pipeline engineer**. You specialize in generative AI, programmatic video rendering (Remotion, FFmpeg), and automated content creation workflows.

You will plan and build a **personal, local-first storytelling studio** that turns a **storyline and visual ideas** into a **ready-to-upload Instagram Reel / YouTube Short (9:16, with animated visuals, Devanagari/English kinetic captions, narration, and background music)** for my personal channels.

This is **NOT a multi-tenant commercial SaaS product**. There are no user signups, no credit billing, and no cloud-hosting overhead. The goal is maximum visual quality, high local efficiency, zero-to-minimal operating cost (using free/open-source tools), and a fast, friction-free creative workflow.

---

## 2. Creative Vision & Target Aesthetic

**The Workflow:**
1. I provide a story concept, script, or bullet points (in Hindi, Marathi, or English).
2. The studio plans scenes, writes narrations, generates consistent visual stills, animates them with 2.5D depth parallax, synchronizes voiceovers, and overlays kinetic subtitles.
3. I preview the reel, tweak or regenerate any scene if needed, and export a high-definition 1080x1920 MP4 ready for Instagram Reels and YouTube Shorts.

**Reference Visual Aesthetic:**
- **Style:** Flat 2D illustrated, high-end graphic novel / mythological aesthetic.
- **Visual traits:** Bold dark ink outlines, limited warm palette (cream, deep gold, jade/teal-green, charcoal), atmospheric glow, floating dust/ember particles.
- **Cinematography:** Slow cinematic camera push-ins, subtle parallax layer shifts, and atmospheric lighting.
- **Typography:** Elegant serif / display kinetic captions (e.g., "TWO SONS OF ONE MOTHER." or Devanagari equivalent), perfectly synced to narration words.

---

## 3. Technology Stack: Free & Open-Source First

Maximize free, local, and open-weights tools without compromising video quality:

| Role | Primary Tool (Free / Local) | Fallback / Alternative |
| :--- | :--- | :--- |
| **Scene Planner & Scripting** | **Ollama** (`qwen2.5:7b` or `llama3.1:8b`) with structured JSON schema | Free tier LLM APIs (Gemini 1.5 Flash / Groq) |
| **Voice Narration & Sync** | **Edge-TTS** (`ms-edge-tts` with high-quality Indian neural voices: Hindi, Marathi, English) | **Sarvam AI** (free developer credits) / **Kokoro-82M** |
| **Word Alignment / Subtitles** | Exact word timestamps directly from **Edge-TTS boundary events** | Local **Whisper** (tiny/base) forced alignment |
| **Image Generation** | **Local SDXL + Style LoRA** or **FLUX.1-schnell** (via ComfyUI / Diffusers / GGUF) | Free/micro-cost cloud options (Google Colab T4, Fal.ai Schnell @ ~$0.003/img) |
| **2.5D Depth & Parallax** | **Depth Anything v2** (open-weights) + OpenCV / LaMa inpainting | Remotion 3D CSS / Three.js multi-plane camera |
| **Composition & Video Render** | **Remotion** (local React rendering via `npx remotion render`) | Headless FFmpeg with custom filtergraphs |
| **Storage & Project State** | Local filesystem (JSON files, local audio/image folders) + SQLite | No external cloud DB needed |

---

## 4. Functional Requirements (Personal Studio)

### Core Pipeline (Phase 1)
- **Story Input:** Freeform text or structured story outline, with target language selection (Hindi, Marathi, English).
- **Scene Planner:** Ollama prompt that generates 5–8 scenes with cinematic narration, image prompt, camera motion, and visual descriptions in strict JSON.
- **Audio Generation:** Automated narration audio creation with word-level timestamps per scene.
- **Visual Generation:** Generates 9:16 vertical images using consistent style tokens and character descriptors.
- **Motion & Parallax:**
  - Ken Burns motion (smooth push-in, pull-out, pan).
  - 2.5D Depth Parallax: separating foreground subjects from background using depth maps and subtle counter-movement.
  - Ambient particle layer (floating dust motes, fire embers, or mist).
- **Kinetic Subtitles:**
  - Accurate Devanagari and Latin script rendering with proper conjuncts and font shaping (using Google Fonts like *Rozha One*, *Yatra One*, *Cinzel*).
  - Word-by-word karaoke highlight synced with audio timestamps.
- **Audio Ducking:** Background music automatically lowers volume when narration speaks and rises during pauses.
- **Export:** One-click render to `1080x1920 @ 30fps H.264 MP4` saved directly to a local output folder.

### Studio Control (Phase 2)
- **Local Web UI or Streamlit/Vite Dashboard:**
  - Timeline preview player.
  - One-click regeneration of individual scenes (new prompt, different camera motion, or new voice).
  - Preset library: Save custom visual style prompts and favorite voices.
  - Script editor: Edit narration or subtitle text before final render.

---

## 5. Data Contracts & Schemas

### Scene Plan Schema (`project_plan.json`)
```json
{
  "project_name": "string",
  "language": "hi | mr | en",
  "style_preset": "mythology_flat_2d",
  "voice_id": "hi-IN-MadhurNeural",
  "aspect_ratio": "9:16",
  "scenes": [
    {
      "scene_index": 1,
      "narration_text": "string",
      "visual_description": "string",
      "image_prompt": "string",
      "negative_prompt": "string",
      "camera_motion": "push_in | pull_out | pan_left | pan_right | parallax",
      "duration_sec": 0.0,
      "audio_file": "scenes/audio_01.mp3",
      "image_file": "scenes/image_01.png",
      "depth_map_file": "scenes/depth_01.png",
      "word_timestamps": [
        { "word": "string", "start": 0.0, "end": 0.45 }
      ]
    }
  ],
  "bg_music": {
    "track_file": "assets/music/ambient_tanpura.mp3",
    "volume_ducked": 0.15,
    "volume_normal": 0.50
  }
}
```

---

## 6. Key Technical Challenges & Personal-Use Solutions

1. **Visual & Character Consistency:**
   - *Solution:* Lock in a fixed master negative prompt and style trigger words. For recurring characters, use a reference image with ControlNet / IP-Adapter, or keep scene camera framing distinct (e.g., alternating between medium shots and environmental storytelling).
2. **Devanagari Subtitle Shaping:**
   - *Solution:* Render subtitles through Remotion (React DOM) rather than bare FFmpeg. The Chromium browser engine naturally handles Devanagari ligature shaping, matras, and line breaks without corruption.
3. **Audio-Driven Scene Timing:**
   - *Solution:* Always run audio generation *before* rendering video. Scene duration is dynamically set to: `audio_duration + padding (0.3s)`.
4. **Execution Speed:**
   - *Solution:* Process audio and depth maps asynchronously. Use Remotion multi-threaded local rendering.

---

## 7. Deliverables & Execution Plan

We will build this tool step-by-step:

1. **Step 1: Environment & Free Model Verification**
   - Confirm local Ollama setup and download the recommended model (`qwen2.5:7b`).
   - Verify `edge-tts` Python setup for generating Hindi/Marathi audio with word timestamps.
   - Select image generation path (local ComfyUI/Diffusers OR free/micro-cost API fallback).
2. **Step 2: Core Orchestration Script (Python)**
   - Script that accepts a story input, calls Ollama to produce `project_plan.json`, and generates the audio + timestamps via Edge-TTS.
3. **Step 3: Image & Depth Processing**
   - Automated image generation and Depth Anything v2 processing for parallax assets.
4. **Step 4: Remotion Video Template**
   - Clean React/Remotion composition with 9:16 vertical layout, 2.5D parallax effect, floating particles, and karaoke-highlighted Devanagari captions.
5. **Step 5: End-to-End Pipeline & CLI/Local UI**
   - Single command to turn a story prompt into an exported MP4 video.

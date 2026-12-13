"""
app.py — MythicReel Studio: Local interactive web dashboard.

Features:
  - Story input with language/voice/scene/transition controls
  - Live generation status with progress tracking
  - 9:16 vertical video preview player with unmuted audio support
  - Project browser (list past reels)
  - Scene-level editor: view/regenerate individual scenes & 1-click re-render
  - Direct download link
"""
import os
import sys
import json
import uvicorn
from fastapi import FastAPI, BackgroundTasks, HTTPException, Query
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List

from studio import create_reel, create_reel_from_script, regenerate_scene, rerender_project, list_projects
from audio_engine import DEFAULT_VOICES

app = FastAPI(title="MythicReel Studio")

os.makedirs("output", exist_ok=True)
app.mount("/media", StaticFiles(directory="output"), name="media")

# ─── In-Memory Status ─────────────────────────────────────────────────────────

STATUS = {
    "status": "idle",
    "step": "",
    "progress": 0,
    "last_video_url": "",
    "last_project_dir": "",
    "error": None,
}


class GenerateRequest(BaseModel):
    story: Optional[str] = None
    script: Optional[str] = None
    mode: str = "concept"  # "concept" or "script"
    title: Optional[str] = None
    language: str = "hi"
    voice: Optional[str] = None
    scenes: int = 5
    enable_particles: bool = True
    enable_transitions: bool = True
    transition_type: str = "fade"


class RegenRequest(BaseModel):
    project_dir: str
    scene_index: int
    narration: Optional[str] = None
    image_prompt: Optional[str] = None
    voice: Optional[str] = None
    motion: Optional[str] = None


class RerenderRequest(BaseModel):
    project_slug: str


def _status_callback(step: str, progress: int):
    STATUS["step"] = step
    STATUS["progress"] = progress


OUTPUT_ROOT = os.path.realpath("output")


def _resolve_project_dir(slug_or_dir: str) -> str:
    """Resolve a project slug or relative output path safely inside OUTPUT_ROOT."""
    if not slug_or_dir or "\x00" in slug_or_dir:
        raise HTTPException(400, "Invalid project path.")
    cleaned = slug_or_dir.replace("\\", "/").strip("/")
    if cleaned.startswith("output/"):
        cleaned = cleaned[len("output/"):]
    if not cleaned or "/" in cleaned or cleaned in (".", ".."):
        raise HTTPException(400, "Invalid project identifier.")
    resolved = os.path.realpath(os.path.join(OUTPUT_ROOT, cleaned))
    if os.path.dirname(resolved) != OUTPUT_ROOT:
        raise HTTPException(400, "Invalid project path.")
    return resolved


def _run_generation(req: GenerateRequest):
    global STATUS
    try:
        STATUS["status"] = "running"
        STATUS["error"] = None
        STATUS["step"] = "Starting pipeline..."
        STATUS["progress"] = 5

        if req.mode == "script" or (req.script and req.script.strip()):
            final_mp4 = create_reel_from_script(
                script=req.script or req.story or "",
                title=req.title,
                language=req.language,
                voice=req.voice,
                num_scenes=req.scenes,
                enable_particles=req.enable_particles,
                enable_transitions=req.enable_transitions,
                transition_type=req.transition_type,
                status_callback=_status_callback,
            )
        else:
            final_mp4 = create_reel(
                story=req.story or "",
                language=req.language,
                voice=req.voice,
                num_scenes=req.scenes,
                enable_particles=req.enable_particles,
                enable_transitions=req.enable_transitions,
                transition_type=req.transition_type,
                status_callback=_status_callback,
            )

        rel = os.path.relpath(final_mp4, "output").replace("\\", "/")
        STATUS["last_video_url"] = f"/media/{rel}"
        STATUS["last_project_dir"] = os.path.dirname(final_mp4)
        STATUS["status"] = "completed"
        STATUS["step"] = "Reel exported successfully!"
        STATUS["progress"] = 100

    except Exception as e:
        STATUS["status"] = "error"
        STATUS["error"] = str(e)
        STATUS["step"] = f"Error: {e}"


def _run_regen(req: RegenRequest):
    global STATUS
    try:
        STATUS["status"] = "running"
        STATUS["step"] = f"Regenerating scene {req.scene_index}..."
        STATUS["progress"] = 30
        STATUS["error"] = None

        regenerate_scene(
            project_dir=req.project_dir,
            scene_index=req.scene_index,
            new_narration=req.narration,
            new_image_prompt=req.image_prompt,
            new_voice=req.voice,
            new_camera_motion=req.motion,
        )

        STATUS["step"] = "Re-rendering full video..."
        STATUS["progress"] = 70
        final_mp4 = rerender_project(project_dir=req.project_dir)
        rel = os.path.relpath(final_mp4, "output").replace("\\", "/")
        STATUS["last_video_url"] = f"/media/{rel}"
        STATUS["last_project_dir"] = req.project_dir
        STATUS["status"] = "completed"
        STATUS["step"] = "Scene regenerated & re-rendered!"
        STATUS["progress"] = 100

    except Exception as e:
        STATUS["status"] = "error"
        STATUS["error"] = str(e)
        STATUS["step"] = f"Error: {e}"


def _run_rerender(project_dir: str):
    global STATUS
    try:
        STATUS["status"] = "running"
        STATUS["step"] = "Re-rendering full reel with latest assets & effects..."
        STATUS["progress"] = 25
        STATUS["error"] = None

        final_mp4 = rerender_project(project_dir=project_dir)
        rel = os.path.relpath(final_mp4, "output").replace("\\", "/")
        STATUS["last_video_url"] = f"/media/{rel}"
        STATUS["last_project_dir"] = project_dir
        STATUS["status"] = "completed"
        STATUS["step"] = "Reel re-rendered successfully!"
        STATUS["progress"] = 100

    except Exception as e:
        STATUS["status"] = "error"
        STATUS["error"] = str(e)
        STATUS["step"] = f"Error: {e}"


# ─── API Endpoints ─────────────────────────────────────────────────────────────

@app.post("/api/generate")
async def api_generate(req: GenerateRequest, bg: BackgroundTasks):
    if STATUS["status"] == "running":
        raise HTTPException(400, "A job is already running.")
    bg.add_task(_run_generation, req)
    return {"message": "Generation started"}


@app.post("/api/regenerate")
async def api_regenerate(req: RegenRequest, bg: BackgroundTasks):
    if STATUS["status"] == "running":
        raise HTTPException(400, "A job is already running.")
    req.project_dir = _resolve_project_dir(req.project_dir)
    if not os.path.isdir(req.project_dir):
        raise HTTPException(404, "Project directory not found.")
    bg.add_task(_run_regen, req)
    return {"message": "Regeneration started"}


@app.post("/api/rerender")
async def api_rerender_endpoint(req: RerenderRequest, bg: BackgroundTasks):
    if STATUS["status"] == "running":
        raise HTTPException(400, "A job is already running.")
    project_dir = _resolve_project_dir(req.project_slug)
    if not os.path.isdir(project_dir):
        raise HTTPException(404, "Project directory not found.")
    bg.add_task(_run_rerender, project_dir)
    return {"message": "Re-rendering started"}


@app.get("/api/status")
async def api_status():
    return STATUS


@app.get("/api/projects")
async def api_projects():
    return list_projects()


@app.get("/api/project/{slug}")
async def api_project_detail(slug: str):
    project_dir = _resolve_project_dir(slug)
    plan_file = os.path.join(project_dir, "project_plan.json")
    if not os.path.exists(plan_file):
        raise HTTPException(404, "Project not found")
    with open(plan_file, "r", encoding="utf-8") as f:
        plan = json.load(f)
    for sc in plan.get("scenes", []):
        if sc.get("image_file"):
            rel = os.path.relpath(sc["image_file"], "output").replace("\\", "/")
            sc["image_url"] = f"/media/{rel}"
        if sc.get("audio_file"):
            rel = os.path.relpath(sc["audio_file"], "output").replace("\\", "/")
            sc["audio_url"] = f"/media/{rel}"
    # Final video url if exists
    for fn in os.listdir(project_dir):
        if fn.endswith("_final.mp4"):
            plan["final_video_url"] = f"/media/{os.path.basename(project_dir)}/{fn}"
            break
    return plan


# ─── Web Dashboard ──────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    return HTMLResponse(content=DASHBOARD_HTML)


DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>MythicReel Studio — Personal AI Reel Creator</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #08090c;
      --surface: #11131a;
      --surface2: #181b25;
      --border: #252a38;
      --gold: #d4af37;
      --gold-dim: #9a7b20;
      --gold-glow: rgba(212,175,55,0.18);
      --cream: #f5eedc;
      --teal: #1a6b5a;
      --teal-dim: #134d40;
      --text: #e0e4f0;
      --text-muted: #7a8098;
      --red: #e74c3c;
      --radius: 14px;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'Inter', system-ui, sans-serif;
      min-height: 100vh;
    }

    header {
      display: flex; align-items: center; justify-content: space-between;
      padding: 16px 32px;
      border-bottom: 1px solid var(--border);
      background: rgba(8,9,12,0.9);
      backdrop-filter: blur(16px);
      position: sticky; top: 0; z-index: 50;
    }
    .brand { display: flex; align-items: center; gap: 14px; }
    .brand h1 {
      font-family: 'Cinzel', serif;
      font-size: 1.25rem; font-weight: 800;
      background: linear-gradient(135deg, var(--gold), var(--cream));
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
      letter-spacing: 1.8px;
    }
    .badge {
      font-size: 0.68rem; font-weight: 700;
      background: var(--gold-glow); color: var(--gold);
      border: 1px solid var(--gold-dim);
      padding: 3px 10px; border-radius: 20px;
      text-transform: uppercase; letter-spacing: 0.5px;
    }
    .stack-info { font-size: 0.78rem; color: var(--text-muted); }

    .tabs {
      display: flex; gap: 0; border-bottom: 1px solid var(--border);
      padding: 0 32px; background: var(--surface);
    }
    .tab {
      padding: 12px 24px; font-size: 0.88rem; font-weight: 600;
      color: var(--text-muted); cursor: pointer; border-bottom: 2px solid transparent;
      transition: all 0.2s;
    }
    .tab:hover { color: var(--cream); }
    .tab.active { color: var(--gold); border-bottom-color: var(--gold); }

    .page { display: none; }
    .page.active { display: block; }

    .create-layout {
      display: grid; grid-template-columns: 1fr 380px; gap: 28px;
      max-width: 1360px; margin: 0 auto; padding: 28px 32px;
    }
    .panel {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: var(--radius); padding: 24px;
      display: flex; flex-direction: column; gap: 18px;
    }
    .panel h2 {
      font-family: 'Cinzel', serif;
      font-size: 1.05rem; color: var(--cream); letter-spacing: 0.3px;
    }

    .mode-nav {
      display: flex; background: var(--bg); border: 1px solid var(--border);
      border-radius: 12px; padding: 4px; gap: 6px;
    }
    .mode-nav-btn {
      flex: 1; display: flex; align-items: center; justify-content: center; gap: 8px;
      padding: 10px 14px; font-size: 0.85rem; font-weight: 700;
      color: var(--text-muted); background: transparent; border: 1px solid transparent;
      border-radius: 9px; cursor: pointer; transition: all 0.2s;
    }
    .mode-nav-btn:hover { color: var(--cream); }
    .mode-nav-btn.active {
      background: var(--surface2); color: var(--gold);
      box-shadow: 0 2px 10px rgba(0,0,0,0.5);
      border-color: rgba(212,175,55,0.3);
    }

    label {
      display: block; font-size: 0.78rem; font-weight: 700;
      color: var(--text-muted); text-transform: uppercase;
      letter-spacing: 0.8px; margin-bottom: 5px;
    }
    textarea, select, input[type="text"] {
      width: 100%; background: var(--bg); border: 1px solid var(--border);
      border-radius: 10px; color: var(--text); font-family: inherit;
      font-size: 0.92rem; padding: 12px 14px; outline: none;
      transition: border-color 0.2s, box-shadow 0.2s;
    }
    textarea:focus, select:focus, input:focus {
      border-color: var(--gold); box-shadow: 0 0 0 3px var(--gold-glow);
    }
    textarea { height: 120px; resize: vertical; line-height: 1.5; }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }

    .toggle-row {
      display: flex; align-items: center; justify-content: space-between;
      padding: 10px 14px; background: var(--bg);
      border: 1px solid var(--border); border-radius: 10px;
      cursor: pointer;
    }
    .toggle-row span { font-size: 0.85rem; font-weight: 500; }
    .toggle {
      width: 44px; height: 24px; border-radius: 12px;
      background: var(--border); cursor: pointer;
      position: relative; transition: background 0.2s;
    }
    .toggle.on { background: var(--teal); }
    .toggle::after {
      content: ''; position: absolute; top: 3px; left: 3px;
      width: 18px; height: 18px; border-radius: 50%;
      background: var(--cream); transition: transform 0.2s;
    }
    .toggle.on::after { transform: translateX(20px); }

    .btn {
      display: flex; align-items: center; justify-content: center; gap: 8px;
      font-weight: 700; font-size: 0.95rem; letter-spacing: 0.3px;
      border: none; border-radius: 12px; padding: 15px 20px;
      cursor: pointer; transition: all 0.25s;
    }
    .btn-gold {
      background: linear-gradient(135deg, #d4af37, #b8860b);
      color: #0a0b0e;
      box-shadow: 0 4px 20px rgba(212,175,55,0.3);
    }
    .btn-gold:hover:not(:disabled) {
      transform: translateY(-2px);
      box-shadow: 0 6px 28px rgba(212,175,55,0.5);
    }
    .btn-gold:disabled { opacity: 0.45; cursor: not-allowed; transform: none; }
    .btn-teal {
      background: var(--teal); color: var(--cream);
      border: 1px solid rgba(255,255,255,0.08);
    }
    .btn-teal:hover { background: var(--teal-dim); }
    .btn-sm { padding: 8px 14px; font-size: 0.8rem; border-radius: 8px; }

    .progress-wrap {
      background: var(--bg); border: 1px solid var(--border);
      border-radius: 10px; overflow: hidden; height: 8px;
    }
    .progress-bar {
      height: 100%; background: linear-gradient(90deg, var(--gold-dim), var(--gold));
      border-radius: 10px; transition: width 0.4s ease;
    }
    .status-text {
      font-size: 0.85rem; color: var(--gold); font-weight: 600; margin-top: 6px;
    }

    .preview-wrap {
      display: flex; flex-direction: column; align-items: center; gap: 14px;
    }
    .phone-frame {
      background: #060709; border: 2px solid var(--border);
      border-radius: 20px; overflow: hidden;
      width: 100%; max-width: 340px; aspect-ratio: 9/16;
      display: flex; align-items: center; justify-content: center;
      position: relative;
    }
    .phone-frame video { width: 100%; height: 100%; object-fit: cover; }
    .placeholder {
      color: var(--text-muted); text-align: center;
      font-size: 0.85rem; padding: 20px; line-height: 1.5;
    }
    .placeholder svg { margin-bottom: 12px; opacity: 0.4; }

    .sound-overlay {
      position: absolute; bottom: 20px; left: 50%; transform: translateX(-50%);
      background: rgba(12,14,20,0.92); border: 1px solid var(--gold);
      border-radius: 30px; padding: 10px 20px; cursor: pointer;
      color: var(--cream); font-size: 0.82rem; font-weight: 700;
      display: flex; align-items: center; gap: 8px; z-index: 10;
      box-shadow: 0 4px 25px rgba(0,0,0,0.7);
      animation: pulse 2s infinite;
    }
    @keyframes pulse {
      0%, 100% { box-shadow: 0 0 0 0 rgba(212,175,55,0.4); }
      50% { box-shadow: 0 0 0 10px rgba(212,175,55,0); }
    }

    .projects-grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 18px; max-width: 1360px; margin: 0 auto; padding: 28px 32px;
    }
    .project-card {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: var(--radius); padding: 20px;
      display: flex; flex-direction: column; gap: 10px;
      cursor: pointer; transition: border-color 0.2s, transform 0.2s;
    }
    .project-card:hover { border-color: var(--gold-dim); transform: translateY(-2px); }
    .project-card h3 {
      font-size: 1rem; font-weight: 700; color: var(--cream);
      overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    }
    .project-card .meta {
      display: flex; gap: 12px; font-size: 0.78rem; color: var(--text-muted);
    }
    .project-card .hook {
      font-size: 0.85rem; color: var(--text-muted);
      line-height: 1.4; max-height: 3.2em; overflow: hidden;
    }

    .scene-cards { display: flex; flex-direction: column; gap: 14px; }
    .scene-card {
      background: var(--surface2); border: 1px solid var(--border);
      border-radius: 12px; padding: 16px;
      display: grid; grid-template-columns: 80px 1fr auto; gap: 14px;
      align-items: start;
    }
    .scene-card img {
      width: 80px; height: 142px; object-fit: cover;
      border-radius: 8px; border: 1px solid var(--border);
    }
    .scene-info { display: flex; flex-direction: column; gap: 6px; }
    .scene-info .scene-title { font-weight: 700; font-size: 0.9rem; color: var(--cream); }
    .scene-info .scene-narration { font-size: 0.82rem; color: var(--text-muted); line-height: 1.4; }
    .scene-meta { font-size: 0.75rem; color: var(--gold-dim); }
  </style>
</head>
<body>

<header>
  <div class="brand">
    <h1>MYTHICREEL STUDIO</h1>
    <span class="badge">100% Local & Free</span>
  </div>
  <div class="stack-info">Ollama &bull; Edge-TTS &bull; FFmpeg Motion &bull; Glowing Particles &bull; Auto-Ducking</div>
</header>

<div class="tabs">
  <div class="tab active" onclick="showPage('create')">Create Reel</div>
  <div class="tab" onclick="showPage('projects')">My Projects</div>
  <div class="tab" onclick="showPage('editor')" id="editorTab" style="display:none;">Scene Editor</div>
</div>

<!-- ═══ CREATE PAGE ═══ -->
<div class="page active" id="page-create">
  <div class="create-layout">
    <div class="panel">
      <h2>New Storytelling Reel</h2>

      <div class="mode-nav">
        <button type="button" class="mode-nav-btn active" id="btnModeConcept" onclick="switchInputMode('concept')">
          💡 Story Concept (AI Assists)
        </button>
        <button type="button" class="mode-nav-btn" id="btnModeScript" onclick="switchInputMode('script')">
          📜 Full Script (Your Exact Words)
        </button>
      </div>

      <!-- Mode A: Story Concept -->
      <div id="secConcept">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <label style="margin:0;">Storyline / Concept</label>
          <span style="font-size:11px; color:#d4af37; font-weight:600;">Authentic Canon Grounded</span>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px;">
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('महाभारत: चक्रव्यूह में अभिमन्यु और अर्जुन की प्रतिज्ञा')">महाभारत: अभिमन्यु वध</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('भगवान हनुमान ने बचपन में सूर्य को फल समझकर निगलने की कोशिश की। इंद्र ने वज्र से प्रहार किया। क्रोधित पवनदेव ने सृष्टि की प्राणवायु रोक ली।')">बाल हनुमान & सूर्य</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('श्री कृष्ण और गोवर्धन पर्वत: इंद्र का मानमर्दन और गिरिराज धारण')">श्री कृष्ण & गोवर्धन</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('पंचतंत्र: चतुर खरगोश और अहंकारी शेर भासुरक की कथा')">पंचतंत्र: खरगोश & शेर</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('रामायण: प्रभु श्री राम का वनवास और केवट प्रसंग')">श्री राम & केवट</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('पौराणिक गाथा: समुद्र मंथन, कालकूट हलाहल विष और नीलकंठ महादेव')">समुद्र मंथन & नीलकंठ</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('श्रीमद्भागवत: भक्त प्रह्लाद और भगवान नरसिंह अवतार')">प्रह्लाद & नरसिंह</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #d4af37;" onclick="setStory('श्रीमद्भागवत: भगवान श्री हरि विष्णु के दिव्य दशावतार')">विष्णु के दशावतार</button>
        </div>
        <textarea id="storyInput" placeholder="Enter your mythological or historical storyline...">भगवान हनुमान ने बचपन में सूर्य को फल समझकर निगलने की कोशिश की। इंद्र ने वज्र से प्रहार किया। क्रोधित पवनदेव ने सृष्टि की प्राणवायु रोक ली।</textarea>
      </div>

      <!-- Mode B: Full Script Mode -->
      <div id="secScript" style="display:none;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <label style="margin:0;">Project Title / Topic (Optional)</label>
          <span style="font-size:11px; color:#1a6b5a; font-weight:700; background:rgba(26,107,90,0.25); padding:2px 8px; border-radius:12px;">Verbatim Narration Mode</span>
        </div>
        <input type="text" id="scriptTitleInput" placeholder="e.g. भगवान विष्णु के दिव्य अवतार (Leave blank to auto-detect)" style="margin-bottom:12px;">

        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <label style="margin:0;">Full Script Text</label>
          <span style="font-size:11px; color:#d4af37; font-weight:600;">100% Exact Words Used</span>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px;">
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #1a6b5a;" onclick="setSampleScript('vishnu')">Sample: विष्णु के 4 अवतार</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #1a6b5a;" onclick="setSampleScript('kevat')">Sample: प्रभु राम और केवट</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #1a6b5a;" onclick="setSampleScript('abhimanyu')">Sample: अभिमन्यु चक्रव्यूह</button>
          <button type="button" class="btn" style="padding:3px 7px; font-size:11px; background:#1b2234; border:1px solid #1a6b5a;" onclick="setSampleScript('karna_en')">Sample: Karna's Sacrifice (English)</button>
        </div>
        <textarea id="fullScriptInput" style="height:190px;" placeholder="Paste your entire script here. You can separate scenes with blank lines or write continuous narration. The system will use your exact words, find matching images from the internet, and create a presentation reel with perfection."></textarea>
      </div>

      <div class="row">
        <div>
          <label>Language</label>
          <select id="langSelect">
            <option value="hi" selected>Hindi (Devanagari)</option>
            <option value="mr">Marathi (Devanagari)</option>
            <option value="en">English (Indian)</option>
          </select>
        </div>
        <div>
          <label>Voice</label>
          <select id="voiceSelect">
            <option value="hi-IN-MadhurNeural" selected>Madhur (Hindi Male)</option>
            <option value="hi-IN-SwaraNeural">Swara (Hindi Female)</option>
            <option value="mr-IN-ManoharNeural">Manohar (Marathi Male)</option>
            <option value="mr-IN-AarohiNeural">Aarohi (Marathi Female)</option>
            <option value="en-IN-PrabhatNeural">Prabhat (English Male)</option>
            <option value="en-IN-NeerjaExpressiveNeural">Neerja (English Female)</option>
          </select>
        </div>
      </div>

      <div class="row">
        <div>
          <label>Video Length & Scene Count (Multi-Shot Cinema)</label>
          <select id="sceneCount">
            <option value="5" selected>5 Scenes (~65s - Deep Folklore Arc • 10 Images)</option>
            <option value="6">6 Scenes (~80s - Extended Narrative • 12 Images)</option>
            <option value="7">7 Scenes (~95s - Full Epic Tale • 14 Images)</option>
            <option value="8">8 Scenes (~115s - Grand Mythic Saga • 16 Images)</option>
          </select>
        </div>
        <div>
          <label>Scene Transition</label>
          <select id="transType">
            <option value="fade" selected>Smooth Crossfade</option>
            <option value="dissolve">Dissolve</option>
            <option value="circlecrop">Circle Crop</option>
          </select>
        </div>
      </div>

      <div class="row">
        <div class="toggle-row" onclick="toggleEl('tglParticles')">
          <span>Floating Particles</span>
          <div class="toggle on" id="tglParticles"></div>
        </div>
        <div class="toggle-row" onclick="toggleEl('tglTransitions')">
          <span>Scene Transitions</span>
          <div class="toggle on" id="tglTransitions"></div>
        </div>
      </div>

      <button class="btn btn-gold" id="genBtn" onclick="startGeneration()">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
        Generate Cinematic Reel
      </button>

      <div>
        <div class="progress-wrap"><div class="progress-bar" id="progressBar" style="width: 0%;"></div></div>
        <div class="status-text" id="statusText">Ready to create</div>
      </div>
    </div>

    <div class="panel preview-wrap">
      <h2>9:16 Reel Preview</h2>
      <div class="phone-frame">
        <video id="reelVideo" controls loop playsinline style="display:none;"></video>
        <div class="sound-overlay" id="soundOverlay" style="display:none;" onclick="unmuteReel()">
          🔊 Click to Unmute & Listen
        </div>
        <div class="placeholder" id="videoPlaceholder">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <rect x="4" y="2" width="16" height="20" rx="3"></rect>
            <polygon points="10 8 16 12 10 16 10 8"></polygon>
          </svg><br>
          Your cinematic reel will preview here with full motion and voiceover.
        </div>
      </div>
      <a class="btn btn-teal" id="downloadLink" href="#" download style="display:none; width: 100%; text-decoration: none; text-align: center;">
        Download MP4
      </a>
    </div>
  </div>
</div>

<!-- ═══ PROJECTS PAGE ═══ -->
<div class="page" id="page-projects">
  <div class="projects-grid" id="projectsGrid">
    <p style="color: var(--text-muted); grid-column: 1/-1; text-align: center; padding: 40px;">
      Loading projects...
    </p>
  </div>
</div>

<!-- ═══ EDITOR PAGE ═══ -->
<div class="page" id="page-editor">
  <div style="max-width: 960px; margin: 0 auto; padding: 28px 32px; display:flex; flex-direction:column; gap:20px;">
    <div class="panel" style="flex-direction:row; justify-content:space-between; align-items:center;">
      <div>
        <h2 id="editorTitle">Scene Editor</h2>
        <span id="editorMeta" style="font-size:0.8rem; color:var(--text-muted);"></span>
      </div>
      <button class="btn btn-gold btn-sm" id="btnRerender" onclick="rerenderCurrentProject()">
        ⚡ Re-render Full Reel
      </button>
    </div>
    <div class="panel">
      <div class="scene-cards" id="sceneCards"></div>
    </div>
  </div>
</div>

<script>
  let pollInterval = null;
  let currentProjectSlug = null;
  let currentInputMode = 'concept';

  const SAMPLE_SCRIPTS = {
    vishnu: `Scene 1: मत्स्य अवतार
भगवान विष्णु ने अपने प्रथम अवतार में मत्स्य रूप धारण किया। प्रलय की भयानक बाढ़ से उन्होंने समस्त वेदों और राजा सत्यव्रत की नौका की रक्षा की।

Scene 2: कूर्म अवतार
क्षीरसागर मंथन के समय मंदराचल पर्वत को डूबने से बचाने के लिए श्री हरि ने विशाल कूर्म कच्छप अवतार धारण कर पर्वत को अपनी पीठ पर सहारा दिया।

Scene 3: वराह अवतार
दैत्य हिरण्याक्ष जब पृथ्वी को रसातल के अंधकार में डुबो ले गया, तब भगवान वराह ने अपने स्वर्ण दंतों पर धरा को उठाकर पुनः स्थापित किया।

Scene 4: भगवान नरसिंह
अहंकारी दैत्यराज हिरण्यकश्यप के संहार और भक्त प्रह्लाद की रक्षा हेतु श्री हरि ने पाषाण खंभे को फाड़कर नरसिंह रूप में प्राकट्य लिया।`,

    kevat: `Scene 1: गंगा तट आगमन
चौदह वर्ष के वनवास हेतु प्रभु श्री राम, माता सीता और लक्ष्मण जी अयोध्या त्याग कर पावन सुरसरि गंगा के तट पर पहुंचे।

Scene 2: भक्त केवट की शर्त
अनन्य भक्त केवट ने हाथ जोड़कर कहा: 'प्रभु! आपकी चरण रज से अहिल्या पत्थर से नारी बन गई। पहले मुझे आपके चरण पखारने दीजिए।'

Scene 3: दिव्य चरणामृत
केवट ने काठ के कठौते में गंगाजल भरकर प्रेम और श्रद्धा से प्रभु राम के पवित्र चरण धोए और समस्त परिवार सहित चरणोदक का पान किया।

Scene 4: भवसागर पार
असीम आनंद पाकर केवट ने प्रभु को गंगा पार कराया; श्री राम ने उसे गले लगाकर भवसागर से मुक्ति और अनन्य भक्ति का वरदान दिया।`,

    abhimanyu: `Scene 1: चक्रव्यूह की रचना
कुरुक्षेत्र के तेरहवें दिन गुरु द्रोणाचार्य ने अभेद्य चक्रव्यूह रचा। केवल 16 वर्षीय वीर बालक अभिमन्यु ही इसमें प्रवेश का रहस्य जानता था।

Scene 2: चक्रव्यूह भेदन
अभिमन्यु ने अकेले ही चक्रव्यूह भेदकर भीतर हाहाकार मचा दिया और कौरव महारथियों के दिव्यास्त्र काटकर अकेले युद्ध किया।

Scene 3: रथ के पहिये से महायुद्ध
जयद्रथ के वरदान से पांडव रुक गए। सातों महारथियों ने घेरकर निहत्थे अभिमन्यु पर वार किया; तब वीर ने रथ का पहिया उठाकर अंतिम श्वास तक युद्ध किया।

Scene 4: गांडीवधारी की प्रतिज्ञा
पुत्र वध से विह्वल होकर अर्जुन ने त्रैलोक्य को कंपाने वाली भीषण प्रतिज्ञा ली: 'कल सूर्यास्त से पूर्व जयद्रथ का वध करूंगा।'`,

    karna_en: `Scene 1: The Sacred Dawn Offering
At sunrise on the holy banks of river Ganga, Danveer Karna stood waist-deep in the shimmering water offering prayers to Lord Surya.

Scene 2: Indra in Disguise
Devraj Indra appeared disguised as a humble hermit Brahmin, asking for the immortal golden armor and divine earrings Karna was born with.

Scene 3: The Supreme Sacrifice
Even knowing the deceitful request, Karna smiled serenely, drew his golden dagger, and carved the celestial armor from his flesh without a flinch.

Scene 4: Immortal Cosmic Glory
Moved to tears by Karna's peerless charity, Lord Indra bestowed the invincible Vasavi Shakti dart, engraving Karna's honor forever into eternity.`
  };

  function switchInputMode(mode) {
    currentInputMode = mode;
    document.getElementById('btnModeConcept').classList.toggle('active', mode === 'concept');
    document.getElementById('btnModeScript').classList.toggle('active', mode === 'script');
    document.getElementById('secConcept').style.display = mode === 'concept' ? 'block' : 'none';
    document.getElementById('secScript').style.display = mode === 'script' ? 'block' : 'none';
    resetBtn();
  }

  function setSampleScript(type) {
    if (SAMPLE_SCRIPTS[type]) {
      document.getElementById('fullScriptInput').value = SAMPLE_SCRIPTS[type];
      if (type === 'karna_en') {
        document.getElementById('langSelect').value = 'en';
        document.getElementById('voiceSelect').value = 'en-IN-PrabhatNeural';
        document.getElementById('scriptTitleInput').value = "The Legend of Danveer Karna";
      } else {
        document.getElementById('langSelect').value = 'hi';
        document.getElementById('voiceSelect').value = 'hi-IN-MadhurNeural';
        if (type === 'vishnu') document.getElementById('scriptTitleInput').value = "भगवान विष्णु के अवतार";
        if (type === 'kevat') document.getElementById('scriptTitleInput').value = "प्रभु श्री राम और भक्त केवट";
        if (type === 'abhimanyu') document.getElementById('scriptTitleInput').value = "चक्रव्यूह में वीर अभिमन्यु";
      }
    }
  }

  function showPage(name) {
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.getElementById('page-' + name).classList.add('active');
    document.querySelector(`.tab[onclick="showPage('${name}')"]`)?.classList.add('active');
    if (name === 'projects') loadProjects();
  }

  function toggleEl(id) {
    document.getElementById(id).classList.toggle('on');
  }

  function unmuteReel() {
    const v = document.getElementById('reelVideo');
    v.muted = false;
    v.volume = 1.0;
    v.play();
    document.getElementById('soundOverlay').style.display = 'none';
  }

  function setStory(text) {
    document.getElementById('storyInput').value = text;
  }

  async function startGeneration() {
    const btn = document.getElementById('genBtn');
    let payload = {
      mode: currentInputMode,
      language: document.getElementById('langSelect').value,
      voice: document.getElementById('voiceSelect').value,
      scenes: parseInt(document.getElementById('sceneCount').value),
      transition_type: document.getElementById('transType').value,
      enable_particles: document.getElementById('tglParticles').classList.contains('on'),
      enable_transitions: document.getElementById('tglTransitions').classList.contains('on'),
    };

    if (currentInputMode === 'script') {
      const scriptText = document.getElementById('fullScriptInput').value.trim();
      if (!scriptText) { alert('Please enter or paste your script.'); return; }
      payload.script = scriptText;
      payload.title = document.getElementById('scriptTitleInput').value.trim() || null;
    } else {
      const storyText = document.getElementById('storyInput').value.trim();
      if (!storyText) { alert('Enter a storyline prompt.'); return; }
      payload.story = storyText;
    }

    btn.disabled = true;
    btn.innerHTML = currentInputMode === 'script' ? 'Collecting Images & Building Reel...' : 'Generating Reel...';
    document.getElementById('statusText').innerText = 'Dispatching to pipeline...';
    document.getElementById('progressBar').style.width = '5%';

    try {
      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (!res.ok) {
        const e = await res.json();
        alert(e.detail || 'Failed'); resetBtn(); return;
      }
      pollInterval = setInterval(pollStatus, 2000);
    } catch (err) { alert('Error: ' + err); resetBtn(); }
  }

  function resetBtn() {
    const btn = document.getElementById('genBtn');
    btn.disabled = false;
    if (currentInputMode === 'script') {
      btn.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg> Build Reel from Script (Collect Images & Render)';
    } else {
      btn.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg> Generate Cinematic Reel';
    }
  }

  async function pollStatus() {
    try {
      const res = await fetch('/api/status');
      const d = await res.json();
      document.getElementById('statusText').innerText = d.step || d.status;
      document.getElementById('progressBar').style.width = d.progress + '%';

      if (d.status === 'completed') {
        clearInterval(pollInterval);
        resetBtn();
        if (d.last_video_url) {
          playVideoUrl(d.last_video_url);
        }
      } else if (d.status === 'error') {
        clearInterval(pollInterval);
        resetBtn();
        document.getElementById('statusText').innerText = 'Error: ' + (d.error || 'Failed');
      }
    } catch (e) { console.error(e); }
  }

  function playVideoUrl(url) {
    const v = document.getElementById('reelVideo');
    v.src = url + '?t=' + Date.now();
    v.style.display = 'block';
    document.getElementById('videoPlaceholder').style.display = 'none';
    v.muted = false;
    v.volume = 1.0;
    const playPromise = v.play();
    if (playPromise !== undefined) {
      playPromise.catch(() => {
        // Browser blocked unmuted autoplay — show overlay
        document.getElementById('soundOverlay').style.display = 'flex';
      });
    }
    const dl = document.getElementById('downloadLink');
    dl.href = url; dl.style.display = 'block';
  }

  async function loadProjects() {
    const grid = document.getElementById('projectsGrid');
    try {
      const res = await fetch('/api/projects');
      const projects = await res.json();
      if (!projects.length) {
        grid.innerHTML = '<p style="color: var(--text-muted); grid-column:1/-1; text-align:center; padding:40px;">No projects yet. Create your first reel!</p>';
        return;
      }
      grid.innerHTML = projects.map(p => `
        <div class="project-card" onclick="openEditor('${p.slug}')">
          <h3>${p.name}</h3>
          <div class="meta">
            <span>${p.language.toUpperCase()}</span>
            <span>${p.scenes} scenes</span>
            <span>${p.has_video ? '🎬 Ready' : '⏳ No video'}</span>
          </div>
          <div class="hook">${p.hook || ''}</div>
        </div>
      `).join('');
    } catch (e) { grid.innerHTML = '<p style="color:var(--red);">Failed to load projects.</p>'; }
  }

  async function openEditor(slug) {
    try {
      currentProjectSlug = slug;
      const res = await fetch('/api/project/' + slug);
      const plan = await res.json();
      const tab = document.getElementById('editorTab');
      tab.style.display = 'block';
      document.getElementById('editorTitle').innerText = plan.project_name || slug;
      document.getElementById('editorMeta').innerText = `${plan.language.toUpperCase()} • ${plan.scenes.length} Scenes • Voice: ${plan.voice_id || 'default'}`;
      
      const cards = document.getElementById('sceneCards');
      cards.innerHTML = plan.scenes.map(sc => `
        <div class="scene-card">
          <img src="${sc.image_url || ''}" alt="Scene ${sc.scene_index}" onerror="this.style.background='var(--surface)'">
          <div class="scene-info">
            <div class="scene-title">Scene ${sc.scene_index} &bull; Motion: ${sc.camera_motion || 'push_in'}</div>
            <div class="scene-narration">${sc.narration_text || ''}</div>
            <div class="scene-meta">${(sc.duration_sec || 0).toFixed(1)}s &bull; ${(sc.word_timestamps || sc.words || []).length} words</div>
          </div>
          <div style="display:flex; flex-direction:column; gap:8px;">
            ${sc.audio_url ? `<button class="btn btn-teal btn-sm" onclick="new Audio('${sc.audio_url}').play()">▶ Voice</button>` : ''}
            <button class="btn btn-sm" style="background:var(--border);" onclick="triggerRegenScene(${sc.scene_index})">Regen</button>
          </div>
        </div>
      `).join('');

      showPage('editor');
    } catch (e) { alert('Failed to load project: ' + e); }
  }

  async function rerenderCurrentProject() {
    if (!currentProjectSlug) return;
    const btn = document.getElementById('btnRerender');
    btn.disabled = true;
    btn.innerText = 'Re-rendering...';
    try {
      const res = await fetch('/api/rerender', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_slug: currentProjectSlug }),
      });
      if (!res.ok) {
        const e = await res.json();
        alert(e.detail || 'Failed');
        btn.disabled = false;
        btn.innerText = '⚡ Re-render Full Reel';
        return;
      }
      showPage('create');
      document.getElementById('statusText').innerText = 'Re-rendering in progress...';
      pollInterval = setInterval(pollStatus, 2000);
    } catch (e) { alert('Error: ' + e); btn.disabled = false; btn.innerText = '⚡ Re-render Full Reel'; }
  }

  async function triggerRegenScene(idx) {
    if (!currentProjectSlug) return;
    const narration = prompt('Enter new narration (leave blank to keep current):');
    const promptText = prompt('Enter new image prompt (leave blank to keep current):');
    try {
      const res = await fetch('/api/regenerate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_dir: 'output/' + currentProjectSlug,
          scene_index: idx,
          narration: narration || null,
          image_prompt: promptText || null,
        }),
      });
      if (res.ok) {
        showPage('create');
        pollInterval = setInterval(pollStatus, 2000);
      }
    } catch (e) { alert('Error: ' + e); }
  }
</script>
</body>
</html>
"""

if __name__ == "__main__":
    print("Starting MythicReel Studio on http://127.0.0.1:8000 ...")
    uvicorn.run(app, host="127.0.0.1", port=8000)

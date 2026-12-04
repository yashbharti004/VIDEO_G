"""
studio.py — Master pipeline orchestrator for the AI Storytelling Reel Studio.

Supports:
  - Full end-to-end reel creation (story → MP4)
  - Scene-level regeneration (re-generate one scene's audio, image, or both)
  - Re-rendering an existing project from its saved project_plan.json
  - CLI interface with argparse
"""
import os
import sys
import re
import json
import time
import argparse
from typing import Optional, Dict, Any, List

from planner import plan_reel, plan_from_script
from audio_engine import generate_scene_audio, DEFAULT_VOICES
from image_engine import generate_scene_image, build_scene_shots
from renderer import compose_final_reel

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


def _make_project_slug(name: str) -> str:
    slug = name.replace(" ", "_").lower()
    ascii_slug = "".join(c for c in slug if ('a' <= c <= 'z' or '0' <= c <= '9' or c in ("_", "-")))
    ascii_slug = re.sub(r'_+', '_', ascii_slug).strip('_')
    return ascii_slug or f"mythic_reel_{int(time.time())}"


def create_reel(
    story: str,
    language: str = "hi",
    voice: Optional[str] = None,
    num_scenes: int = 4,
    output_filename: Optional[str] = None,
    enable_particles: bool = True,
    enable_transitions: bool = True,
    transition_type: str = "fade",
    transition_duration: float = 0.5,
    bg_music_path: Optional[str] = None,
    status_callback=None,
) -> str:
    """
    End-to-End Orchestrator:
    Story → Ollama Scene Plan → Edge-TTS Audio → Visuals → Particles →
    Transitions → Subtitles → Music Ducking → 1080x1920 MP4 Reel
    """
    def update_status(step: str, progress: int = 0):
        if status_callback:
            status_callback(step, progress)
        print(f"  {step}")

    start_time = time.time()
    print("=" * 65)
    print("   AI STORYTELLING REEL STUDIO — Full Production Pipeline")
    print("=" * 65)
    print(f"  Language: {language}")
    print(f"  Story: {story[:90]}...")

    if not voice:
        voice = DEFAULT_VOICES.get(f"{language}_male", "hi-IN-MadhurNeural")
    print(f"  Voice: {voice}")
    print(f"  Particles: {'ON' if enable_particles else 'OFF'}")
    print(f"  Transitions: {transition_type if enable_transitions else 'OFF'}")

    # ── Step 1: Plan Scenes via Ollama ────────────────────────────────────
    update_status("[Step 1/5] Planning scenes with Ollama...", 10)
    plan = plan_reel(story, language=language, num_scenes=num_scenes)
    scenes = plan.get("scenes", [])
    project_slug = _make_project_slug(plan.get("project_name", "mythology_reel"))

    project_dir = os.path.join("output", project_slug)
    os.makedirs(project_dir, exist_ok=True)
    print(f"  Project: {plan.get('project_name')}")
    print(f"  Hook: {plan.get('hook')}")
    print(f"  Scenes: {len(scenes)}")

    # Store voice_id in plan
    plan["voice_id"] = voice

    # ── Step 2: Audio & Word-Sync Generation ──────────────────────────────
    update_status("[Step 2/5] Generating narration & word timestamps...", 25)
    for sc in scenes:
        idx = sc["scene_index"]
        text = sc["narration_text"]
        audio_file = os.path.join(project_dir, f"audio_{idx:02d}.mp3")
        print(f"    Scene {idx}: '{text[:45]}...'")
        audio_res = generate_scene_audio(text, audio_file, voice=voice)
        sc["audio_file"] = audio_file
        sc["duration_sec"] = audio_res["duration_sec"]
        sc["words"] = audio_res["words"]

    # ── Step 3: Visual Artwork Generation (Multi-Shot Architecture) ───────
    update_status("[Step 3/5] Generating character-accurate multi-shot artwork...", 45)
    used_images = set()
    for sc in scenes:
        shots = build_scene_shots(sc, project_dir, used_images=used_images)
        sc["shots"] = shots
        sc["image_file"] = shots[0]["image_path"]
        sc["image_file_b"] = shots[-1]["image_path"]

    # ── Save Project Plan ─────────────────────────────────────────────────
    plan_file = os.path.join(project_dir, "project_plan.json")
    # Store words as word_timestamps for schema compliance
    for sc in scenes:
        sc["word_timestamps"] = sc.get("words", [])
    with open(plan_file, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    # ── Step 4-5: Full Video Render Pipeline ──────────────────────────────
    update_status("[Step 4/5] Rendering video with effects...", 60)
    final_mp4 = output_filename or os.path.join(project_dir, f"{project_slug}_final.mp4")
    compose_final_reel(
        scenes, final_mp4,
        series_title=plan.get("series_title", "MYTHIC CHRONICLES"),
        bg_music_path=bg_music_path,
        enable_particles=enable_particles,
        enable_transitions=enable_transitions,
        transition_type=transition_type,
        transition_duration=transition_duration,
    )

    total_time = time.time() - start_time
    total_dur = sum(s["duration_sec"] for s in scenes)
    update_status(f"[Done] Reel complete in {total_time:.0f}s ({total_dur:.0f}s duration)", 100)
    print(f"\n  Exported to: {os.path.abspath(final_mp4)}")
    return final_mp4


def create_reel_from_script(
    script: str,
    title: Optional[str] = None,
    language: Optional[str] = None,
    voice: Optional[str] = None,
    num_scenes: Optional[int] = None,
    output_filename: Optional[str] = None,
    enable_particles: bool = True,
    enable_transitions: bool = True,
    transition_type: str = "fade",
    transition_duration: float = 0.5,
    bg_music_path: Optional[str] = None,
    status_callback=None,
) -> str:
    """
    Pure Script-to-Reel Production Pipeline:
      - Takes user's exact script without any hallucination or rewriting.
      - Segments into structured presentation scenes.
      - Generates high-quality Edge-TTS narration audio and word timestamps.
      - Collects matching images from the internet across all art styles with universal relevance.
      - Renders 1080x1920 presentation reel with transitions, progress bar, particles, and ducked audio.
    """
    def update_status(step: str, progress: int = 0):
        if status_callback:
            status_callback(step, progress)
        print(f"  {step}")

    start_time = time.time()
    print("=" * 65)
    print("   AI STORYTELLING REEL STUDIO — Full Script Pipeline")
    print("=" * 65)
    print(f"  Title: {title or 'User Script'}")
    print(f"  Script Length: {len(script)} chars ({len(script.split())} words)")

    # ── Step 1: Parse & Structure Script ──────────────────────────────────
    update_status("[Step 1/5] Structuring user script into cinematic scenes...", 10)
    plan = plan_from_script(script, language=language, num_scenes=num_scenes, title=title)
    scenes = plan.get("scenes", [])
    lang = plan.get("language", "hi")
    project_slug = _make_project_slug(plan.get("project_name", "custom_script_reel"))

    project_dir = os.path.join("output", project_slug)
    os.makedirs(project_dir, exist_ok=True)

    if not voice:
        voice = DEFAULT_VOICES.get(f"{lang}_male", "hi-IN-MadhurNeural")
    plan["voice_id"] = voice

    print(f"  Project: {plan.get('project_name')}")
    print(f"  Language: {lang} | Voice: {voice}")
    print(f"  Hook: {plan.get('hook')}")
    print(f"  Scenes: {len(scenes)}")

    # ── Step 2: Audio & Word-Sync Generation ──────────────────────────────
    update_status("[Step 2/5] Generating narration & word timestamps...", 25)
    for sc in scenes:
        idx = sc["scene_index"]
        text = sc["narration_text"]
        audio_file = os.path.join(project_dir, f"audio_{idx:02d}.mp3")
        print(f"    Scene {idx}: '{text[:45]}...'")
        audio_res = generate_scene_audio(text, audio_file, voice=voice)
        sc["audio_file"] = audio_file
        sc["duration_sec"] = audio_res["duration_sec"]
        sc["words"] = audio_res["words"]

    # ── Step 3: Visual Artwork Collection (Multi-Shot Architecture) ───────
    update_status("[Step 3/5] Collecting matching images from the internet...", 45)
    used_images = set()
    for sc in scenes:
        shots = build_scene_shots(sc, project_dir, used_images=used_images)
        sc["shots"] = shots
        sc["image_file"] = shots[0]["image_path"]
        sc["image_file_b"] = shots[-1]["image_path"]

    # ── Save Project Plan ─────────────────────────────────────────────────
    plan_file = os.path.join(project_dir, "project_plan.json")
    for sc in scenes:
        sc["word_timestamps"] = sc.get("words", [])
    with open(plan_file, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    # ── Step 4-5: Full Video Render Pipeline ──────────────────────────────
    update_status("[Step 4/5] Rendering presentation video with effects...", 65)
    final_mp4 = output_filename or os.path.join(project_dir, f"{project_slug}_final.mp4")
    compose_final_reel(
        scenes, final_mp4,
        series_title=plan.get("series_title", "MYTHIC CHRONICLES"),
        bg_music_path=bg_music_path,
        enable_particles=enable_particles,
        enable_transitions=enable_transitions,
        transition_type=transition_type,
        transition_duration=transition_duration,
    )

    total_time = time.time() - start_time
    total_dur = sum(s["duration_sec"] for s in scenes)
    update_status(f"[Done] Script reel complete in {total_time:.0f}s ({total_dur:.0f}s duration)", 100)
    print(f"\n  Exported to: {os.path.abspath(final_mp4)}")
    return final_mp4


def regenerate_scene(
    project_dir: str,
    scene_index: int,
    new_narration: Optional[str] = None,
    new_image_prompt: Optional[str] = None,
    new_voice: Optional[str] = None,
    new_camera_motion: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Regenerate a single scene within an existing project.
    Only re-processes what changed (audio, image, or both).
    Returns the updated scene dict.
    """
    plan_file = os.path.join(project_dir, "project_plan.json")
    if not os.path.exists(plan_file):
        raise FileNotFoundError(f"No project_plan.json found in {project_dir}")

    with open(plan_file, "r", encoding="utf-8") as f:
        plan = json.load(f)

    scenes = plan.get("scenes", [])
    target_scene = None
    for sc in scenes:
        if sc["scene_index"] == scene_index:
            target_scene = sc
            break

    if target_scene is None:
        raise ValueError(f"Scene index {scene_index} not found in project.")

    voice = new_voice or plan.get("voice_id", "hi-IN-MadhurNeural")

    # Regenerate audio if narration changed
    if new_narration:
        target_scene["narration_text"] = new_narration
        audio_file = os.path.join(project_dir, f"audio_{scene_index:02d}.mp3")
        print(f"  Re-generating audio for scene {scene_index}...")
        audio_res = generate_scene_audio(new_narration, audio_file, voice=voice)
        target_scene["audio_file"] = audio_file
        target_scene["duration_sec"] = audio_res["duration_sec"]
        target_scene["words"] = audio_res["words"]
        target_scene["word_timestamps"] = audio_res["words"]

    # Regenerate image if prompt changed
    if new_image_prompt:
        target_scene["image_prompt"] = new_image_prompt
        print(f"  Re-generating character-accurate shots for scene {scene_index}...")
        shots = build_scene_shots(target_scene, project_dir)
        target_scene["shots"] = shots
        target_scene["image_file"] = shots[0]["image_path"]
        target_scene["image_file_b"] = shots[-1]["image_path"]

    if new_camera_motion:
        target_scene["camera_motion"] = new_camera_motion

    # Save updated plan
    with open(plan_file, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(f"  Scene {scene_index} regenerated successfully.")
    return target_scene


def rerender_project(project_dir: str, output_filename: Optional[str] = None) -> str:
    """
    Re-render an existing project from its saved project_plan.json.
    Useful after regenerating individual scenes.
    """
    plan_file = os.path.join(project_dir, "project_plan.json")
    if not os.path.exists(plan_file):
        raise FileNotFoundError(f"No project_plan.json found in {project_dir}")

    with open(plan_file, "r", encoding="utf-8") as f:
        plan = json.load(f)

    scenes = plan.get("scenes", [])
    # Restore words from word_timestamps
    for sc in scenes:
        if "words" not in sc and "word_timestamps" in sc:
            sc["words"] = sc["word_timestamps"]

    # Defensive check: ensure every scene has existing image files
    used_images = set()
    plan_updated = False
    for sc in scenes:
        needs_shots = False
        shots = sc.get("shots", [])
        if not shots:
            needs_shots = True
        else:
            for s in shots:
                if not s.get("image_path") or not os.path.exists(s["image_path"]):
                    needs_shots = True
                    break
        if needs_shots:
            print(f"  [Re-render] Generating missing image shots for scene {sc.get('scene_index', 1)}...")
            sc["shots"] = build_scene_shots(sc, project_dir, used_images=used_images)
            sc["image_file"] = sc["shots"][0]["image_path"]
            sc["image_file_b"] = sc["shots"][-1]["image_path"]
            plan_updated = True

    if plan_updated:
        with open(plan_file, "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)

    project_slug = _make_project_slug(plan.get("project_name", "reel"))
    final_mp4 = output_filename or os.path.join(project_dir, f"{project_slug}_final.mp4")

    print(f"\n[Re-render] Re-rendering project from {project_dir}...")
    compose_final_reel(scenes, final_mp4, series_title=plan.get("series_title", "MYTHIC CHRONICLES"))
    return final_mp4


def list_projects() -> List[Dict[str, Any]]:
    """List all existing projects in the output directory."""
    projects = []
    output_dir = "output"
    if not os.path.exists(output_dir):
        return projects

    for entry in os.listdir(output_dir):
        entry_path = os.path.join(output_dir, entry)
        plan_file = os.path.join(entry_path, "project_plan.json")
        if os.path.isdir(entry_path) and os.path.exists(plan_file):
            try:
                with open(plan_file, "r", encoding="utf-8") as f:
                    plan = json.load(f)
                # Find the final MP4
                final_files = [
                    fn for fn in os.listdir(entry_path)
                    if fn.endswith("_final.mp4")
                ]
                projects.append({
                    "slug": entry,
                    "name": plan.get("project_name", entry),
                    "language": plan.get("language", "?"),
                    "scenes": len(plan.get("scenes", [])),
                    "hook": plan.get("hook", ""),
                    "has_video": len(final_files) > 0,
                    "video_file": final_files[0] if final_files else None,
                    "dir": entry_path,
                })
            except Exception:
                pass

    return projects


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="AI Storytelling Reel Studio — Generate 9:16 Instagram Reels for free"
    )
    sub = parser.add_subparsers(dest="command", help="Command to run")

    # create command
    create_parser = sub.add_parser("create", help="Create a new reel from a story prompt")
    create_parser.add_argument("--story", type=str, required=True, help="Storyline prompt")
    create_parser.add_argument("--lang", type=str, default="hi", choices=["hi", "mr", "en"])
    create_parser.add_argument("--scenes", type=int, default=4)
    create_parser.add_argument("--voice", type=str, default=None)
    create_parser.add_argument("--no-particles", action="store_true")
    create_parser.add_argument("--no-transitions", action="store_true")
    create_parser.add_argument("--transition", type=str, default="fade",
                               choices=["fade", "dissolve", "wipeleft", "slidedown", "circlecrop"])

    # regen command
    regen_parser = sub.add_parser("regen", help="Regenerate a single scene")
    regen_parser.add_argument("--project", type=str, required=True, help="Project directory path")
    regen_parser.add_argument("--scene", type=int, required=True, help="Scene index to regenerate")
    regen_parser.add_argument("--narration", type=str, default=None)
    regen_parser.add_argument("--image-prompt", type=str, default=None)
    regen_parser.add_argument("--voice", type=str, default=None)
    regen_parser.add_argument("--motion", type=str, default=None)

    # rerender command
    rerender_parser = sub.add_parser("rerender", help="Re-render an existing project")
    rerender_parser.add_argument("--project", type=str, required=True, help="Project directory path")

    # script command (create reel directly from full user script)
    script_parser = sub.add_parser("script", help="Create a presentation reel from a user-provided script")
    script_parser.add_argument("--text", type=str, default=None, help="Verbatim script text")
    script_parser.add_argument("--file", type=str, default=None, help="Path to text file containing script")
    script_parser.add_argument("--title", type=str, default=None, help="Optional title for the reel")
    script_parser.add_argument("--lang", type=str, default=None, choices=["hi", "mr", "en"])
    script_parser.add_argument("--scenes", type=int, default=None, help="Target scene count")
    script_parser.add_argument("--voice", type=str, default=None)
    script_parser.add_argument("--no-particles", action="store_true")
    script_parser.add_argument("--no-transitions", action="store_true")
    script_parser.add_argument("--transition", type=str, default="fade",
                               choices=["fade", "dissolve", "wipeleft", "slidedown", "circlecrop"])

    # list command
    sub.add_parser("list", help="List all existing projects")

    args = parser.parse_args()

    if args.command == "create":
        create_reel(
            story=args.story,
            language=args.lang,
            voice=args.voice,
            num_scenes=args.scenes,
            enable_particles=not args.no_particles,
            enable_transitions=not args.no_transitions,
            transition_type=args.transition,
        )
    elif args.command == "script":
        script_content = args.text
        if not script_content and args.file:
            with open(args.file, "r", encoding="utf-8") as f:
                script_content = f.read()
        if not script_content:
            print("Error: Provide script text via --text or --file")
            sys.exit(1)
        create_reel_from_script(
            script=script_content,
            title=args.title,
            language=args.lang,
            voice=args.voice,
            num_scenes=args.scenes,
            enable_particles=not args.no_particles,
            enable_transitions=not args.no_transitions,
            transition_type=args.transition,
        )
    elif args.command == "regen":
        regenerate_scene(
            project_dir=args.project,
            scene_index=args.scene,
            new_narration=args.narration,
            new_image_prompt=args.image_prompt,
            new_voice=args.voice,
            new_camera_motion=args.motion,
        )
    elif args.command == "rerender":
        rerender_project(project_dir=args.project)
    elif args.command == "list":
        projects = list_projects()
        if not projects:
            print("No projects found.")
        else:
            print(f"\n{'Name':<35} {'Lang':<6} {'Scenes':<8} {'Video?':<8}")
            print("-" * 60)
            for p in projects:
                print(f"{p['name']:<35} {p['language']:<6} {p['scenes']:<8} {'Yes' if p['has_video'] else 'No':<8}")
    else:
        parser.print_help()

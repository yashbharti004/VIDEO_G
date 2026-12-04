"""
renderer.py — Production presentation video renderer with:
  1. Multi-layer documentary presentation layout (framed visual cards, gold filigree)
  2. Animated golden story progress bar across top
  3. Contained Ken Burns camera motion within presentation card
  4. Cross-fade transitions with frame-perfect audio-video sync
  5. Glowing floating particle overlay via lighten-blend
  6. Multi-layer presentation subtitles (Chapter Title, Character Badge, Kinetic Karaoke)
  7. High-fidelity voice narration with intelligent tanpura music auto-ducking
"""
import os
import sys
import subprocess
import json
from typing import List, Dict, Any, Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from presentation_engine import (
    generate_presentation_card_overlay,
    build_presentation_ass_subtitles,
    render_presentation_scene_clip,
)
from effects import (
    apply_crossfade_transitions,
    generate_particle_overlay_video,
    overlay_particles_on_video,
)
from music_engine import generate_ambient_drone, mix_narration_with_music


def compose_final_reel(
    scenes: List[Dict[str, Any]],
    output_mp4: str,
    series_title: str = "MYTHOLOGY CHRONICLES",
    bg_music_path: Optional[str] = None,
    enable_particles: bool = True,
    enable_transitions: bool = True,
    transition_type: str = "fade",
    transition_duration: float = 0.5,
) -> str:
    """
    Full presentation-grade production render pipeline:
      1. Generate presentation card overlay template
      2. Render each scene inside the framed presentation card with camera motion
      3. Apply seamless crossfade transitions between scenes
      4. Add animated golden story progress bar across top
      5. Composite floating particle overlay (lighten blend)
      6. Burn multi-layer presentation subtitles (Chapter titles, Character badges, Kinetic captions)
      7. Mix narration with background music (broadcast volume + auto-ducking)
      8. Export final 1080x1920 MP4
    """
    abs_output = os.path.abspath(output_mp4)
    os.makedirs(os.path.dirname(abs_output), exist_ok=True)
    temp_dir = os.path.join(os.path.dirname(abs_output), "temp")
    os.makedirs(temp_dir, exist_ok=True)

    total_duration = sum(s.get("duration_sec", 3.0) for s in scenes)

    # ── Step 1: Generate Presentation Overlay ─────────────────────────────
    print("\n[Presentation Renderer] Building presentation canvas overlay...")
    overlay_png = os.path.join(temp_dir, "card_overlay.png")
    generate_presentation_card_overlay(overlay_png)

    # ── Step 2: Render Presentation Scene Clips ───────────────────────────
    clip_paths = []
    print(f"\n[Presentation Renderer] Rendering {len(scenes)} presentation scenes...")
    for i, sc in enumerate(scenes):
        clip_path = os.path.join(temp_dir, f"clip_{i+1:02d}.mp4")
        dur = sc.get("duration_sec", 3.0)
        motion = sc.get("camera_motion", "push_in")
        ch_title = sc.get("chapter_title", f"Scene {i+1}")
        badge = sc.get("character_badge", "")
        print(f"  Scene {i+1}/{len(scenes)} ({dur:.1f}s, {motion}) -> '{ch_title}' {badge}")

        render_presentation_scene_clip(
            image_path=sc["image_file"],
            audio_path=sc["audio_file"],
            duration_sec=dur,
            motion=motion,
            output_clip_path=clip_path,
            card_overlay_png=overlay_png,
            image_path_b=sc.get("image_file_b"),
            shots=sc.get("shots"),
            scene_data=sc,
            scene_idx=i,
            total_scenes=len(scenes),
            series_title=series_title,
        )
        clip_paths.append(clip_path)

    # ── Step 3: Scene Transitions ─────────────────────────────────────────
    stitched_path = os.path.join(temp_dir, "stitched.mp4")
    if enable_transitions and len(clip_paths) > 1:
        print(f"\n[Renderer] Applying {transition_type} transitions ({transition_duration}s)...")
        apply_crossfade_transitions(
            clip_paths, stitched_path,
            transition_duration=transition_duration,
            transition_type=transition_type,
        )
    else:
        concat_list_file = os.path.join(temp_dir, "concat_list.txt")
        with open(concat_list_file, "w", encoding="utf-8") as f:
            for p in clip_paths:
                f.write(f"file '{p.replace(chr(92), '/')}'\n")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list_file, "-c", "copy", stitched_path],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        try: os.remove(concat_list_file)
        except: pass

    # ── Step 4: Add Top Animated Progress Bar ─────────────────────────────
    # Progress bar line animates dynamically from left to right: w='(t/total_duration)*1000'
    print("\n[Presentation Renderer] Injecting animated top story progress bar...")
    with_progress_path = os.path.join(temp_dir, "with_progress.mp4")
    # Total actual duration of stitched video
    dur_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", stitched_path]
    dur_res = subprocess.run(dur_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    real_total_dur = float(dur_res.stdout.strip()) if dur_res.stdout.strip() else total_duration

    prog_filter = (
        f"drawbox=x=40:y=18:w=1000:h=6:color=0x252a38@1:t=fill,"
        f"drawbox=x=40:y=18:w='min(1000, (t/{real_total_dur:.2f})*1000)':h=6:color=0xd4af37@1:t=fill"
    )
    cmd_prog = [
        "ffmpeg", "-y",
        "-i", stitched_path,
        "-vf", prog_filter,
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        with_progress_path
    ]
    subprocess.run(cmd_prog, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # ── Step 5: Floating Particle Overlay ─────────────────────────────────
    particles_composited = os.path.join(temp_dir, "with_particles.mp4")
    if enable_particles:
        print("\n[Renderer] Generating and compositing floating glowing particles...")
        particle_file = os.path.join(temp_dir, "particles.mp4")
        generate_particle_overlay_video(
            particle_file,
            duration_sec=min(real_total_dur + 2, 90),
            num_particles=80,
            seed=42,
        )
        overlay_particles_on_video(with_progress_path, particle_file, particles_composited)
    else:
        particles_composited = with_progress_path

    # ── Step 6: Presentation ASS Subtitles & Badges ───────────────────────
    # Subtitles, chapter titles, and lore badges are baked per-scene directly in Step 2,
    # guaranteeing frame-locked audio sync and seamless crossfade transitions without drift.
    print("\n[Presentation Renderer] Archiving synchronized presentation subtitles...")
    ass_path = os.path.join(temp_dir, "presentation_reel.ass")
    build_presentation_ass_subtitles(
        scenes, ass_path,
        series_title=series_title,
        enable_transitions=enable_transitions,
        transition_duration=transition_duration,
    )
    subtitled_path = particles_composited

    # ── Step 7: Background Music with Auto-Ducking ────────────────────────
    if bg_music_path is None:
        print("\n[Renderer] Generating ambient background drone...")
        bg_music_path = os.path.join(temp_dir, "bg_music.mp3")
        generate_ambient_drone(bg_music_path, duration_sec=real_total_dur + 5)

    print("[Renderer] Mixing narration with background music (auto-ducking)...")
    narration_audio = os.path.join(temp_dir, "narration_track.aac")
    subprocess.run(
        ["ffmpeg", "-y", "-i", subtitled_path, "-vn", "-c:a", "aac", "-b:a", "192k", narration_audio],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )

    mixed_audio = os.path.join(temp_dir, "mixed_audio.aac")
    mix_narration_with_music(narration_audio, bg_music_path, mixed_audio)

    # ── Step 8: Final Mux ─────────────────────────────────────────────────
    print("\n[Renderer] Muxing final video + ducked audio...")
    final_cmd = [
        "ffmpeg", "-y",
        "-i", subtitled_path,
        "-i", mixed_audio,
        "-map", "0:v",
        "-map", "1:a",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        abs_output
    ]
    subprocess.run(final_cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    file_size_mb = os.path.getsize(abs_output) / (1024 * 1024)
    print(f"\n{'='*60}")
    print(f"SUCCESS! Exported presentation reel: {abs_output}")
    print(f"Duration: {real_total_dur:.1f}s | Size: {file_size_mb:.2f} MB")
    print(f"{'='*60}")
    return abs_output

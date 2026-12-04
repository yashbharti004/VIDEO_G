"""
effects.py — Cinematic transition effects and floating particle overlay generation.

Provides:
1. Cross-fade / dissolve transitions between scene clips via FFmpeg xfade filter.
2. Floating particle (dust/ember) overlay generated on black and composited via
   lighten blend mode (guaranteeing 100% underlying video visibility without alpha bugs).
"""
import os
import sys
import math
import random
import subprocess
from PIL import Image, ImageDraw, ImageFilter
from typing import List, Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


# ─── Floating Particle System ────────────────────────────────────────────────

class Particle:
    """A floating dust / fire ember particle with natural sinusoidal drift."""
    def __init__(self, width: int, height: int, rng: random.Random):
        self.x = rng.uniform(0, width)
        self.y = rng.uniform(0, height)
        self.radius = rng.uniform(2.0, 5.5)
        self.brightness = rng.uniform(0.6, 1.0)
        self.drift_x = rng.uniform(-0.5, 0.5)
        self.drift_y = rng.uniform(-1.2, -0.3)   # upward drift
        self.wobble_amp = rng.uniform(0.8, 2.5)
        self.wobble_freq = rng.uniform(0.8, 2.0)
        self.phase = rng.uniform(0, math.tau)
        # Gold or warm cream colors
        if rng.random() > 0.30:
            # Radiant Gold
            r = int(212 * self.brightness)
            g = int(175 * self.brightness)
            b = int(55 * self.brightness)
        else:
            # Warm Cream
            r = int(245 * self.brightness)
            g = int(238 * self.brightness)
            b = int(200 * self.brightness)
        self.color = (r, g, b)

    def update(self, t: float, width: int, height: int):
        self.x += self.drift_x + self.wobble_amp * math.sin(self.wobble_freq * t + self.phase)
        self.y += self.drift_y
        if self.y < -15:
            self.y = height + 15
        if self.x < -15:
            self.x = width + 15
        elif self.x > width + 15:
            self.x = -15


def generate_particle_overlay_video(
    output_path: str,
    width: int = 1080,
    height: int = 1920,
    duration_sec: float = 15.0,
    fps: int = 30,
    num_particles: int = 90,
    seed: int = 42,
) -> str:
    """
    Generate an animated video of glowing floating particles on a pure black background.
    Composited later using blend=all_mode=lighten (100% immune to VP9 alpha channel bugs).
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    rng = random.Random(seed)
    particles = [Particle(width, height, rng) for _ in range(num_particles)]

    frame_dir = os.path.join(os.path.dirname(os.path.abspath(output_path)), "particle_frames")
    os.makedirs(frame_dir, exist_ok=True)

    loop_dur = min(duration_sec, 6.0)
    n_frames = int(loop_dur * fps)
    frame_step = 2  # render every 2nd frame, interpolate at 30fps
    frame_paths = []

    for fi in range(0, n_frames, frame_step):
        t = fi / fps
        # Pure black canvas
        img = Image.new("RGB", (width, height), (0, 0, 0))
        draw = ImageDraw.Draw(img)

        for p in particles:
            p.update(t, width, height)
            r = p.radius
            # Soft glowing halo
            halo_r = r * 3.5
            halo_col = (p.color[0] // 3, p.color[1] // 3, p.color[2] // 3)
            draw.ellipse([p.x - halo_r, p.y - halo_r, p.x + halo_r, p.y + halo_r], fill=halo_col)
            # Bright core
            draw.ellipse([p.x - r, p.y - r, p.x + r, p.y + r], fill=p.color)

        frame_path = os.path.join(frame_dir, f"f_{fi:05d}.png")
        img.save(frame_path)
        frame_paths.append(frame_path)

    effective_fps = fps / frame_step
    # Encode as standard MP4 on black
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(effective_fps),
        "-i", os.path.join(frame_dir, "f_%05d.png"),
        "-vf", f"fps={fps},format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-t", str(loop_dur),
        output_path
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # Clean up frames
    for fp in frame_paths:
        try: os.remove(fp)
        except: pass
    try: os.rmdir(frame_dir)
    except: pass

    print(f"  [Effects] Generated particle overlay: {output_path}")
    return output_path


def overlay_particles_on_video(
    video_path: str,
    particle_path: str,
    output_path: str,
) -> str:
    """
    Composite glowing floating particles onto video using blend=all_mode=lighten in RGB space (gbrp).
    Operating in planar RGB (gbrp) prevents YUV chroma degradation, ensuring that golden titles,
    badges, and kinetic karaoke captions maintain 100% color brilliance and saturation.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-stream_loop", "-1", "-i", particle_path,
        "-filter_complex", (
            "[0:v]format=gbrp[v0];"
            "[1:v]format=gbrp[v1];"
            "[v0][v1]blend=all_mode=lighten:shortest=1[blended];"
            "[blended]format=yuv420p[out]"
        ),
        "-map", "[out]",
        "-map", "0:a?",
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-shortest",
        output_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print(f"  [Effects] Particle blend failed, using original video: {res.stderr[-200:]}")
        # Fallback to copy
        subprocess.run(["ffmpeg", "-y", "-i", video_path, "-c", "copy", output_path], check=True)
    else:
        print(f"  [Effects] Successfully composited glowing particles on video.")
    return output_path


# ─── Scene Transitions ────────────────────────────────────────────────────────

def apply_crossfade_transitions(
    clip_paths: List[str],
    output_path: str,
    transition_duration: float = 0.5,
    transition_type: str = "fade",
) -> str:
    """
    Apply seamless crossfade/dissolve transitions between scene clips.
    Synchronizes audio and video crossfades so neither clips nor drops out.
    """
    if len(clip_paths) < 2:
        if clip_paths:
            subprocess.run(
                ["ffmpeg", "-y", "-i", clip_paths[0], "-c", "copy", output_path],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
        return output_path

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # 1. Get accurate duration of each clip
    durations = []
    for cp in clip_paths:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            cp
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        dur = float(res.stdout.strip()) if res.stdout.strip() else 4.0
        durations.append(dur)

    td = min(transition_duration, min(durations) * 0.4)
    xfade_type = transition_type if transition_type in [
        "fade", "dissolve", "wipeleft", "wiperight", "slidedown", "slideup", "circlecrop"
    ] else "fade"

    inputs = []
    for cp in clip_paths:
        inputs.extend(["-i", cp])

    # Calculate xfade offsets
    offsets = []
    cumulative = 0.0
    for i in range(len(durations) - 1):
        cumulative += durations[i]
        offset = cumulative - td * (i + 1)
        offsets.append(max(0.1, offset))

    # Video filter chain
    filter_parts = []
    curr_v = "[0:v]"
    for i in range(len(clip_paths) - 1):
        next_v = f"[{i+1}:v]"
        out_v = f"[v{i}]"
        filter_parts.append(
            f"{curr_v}{next_v}xfade=transition={xfade_type}:duration={td}:offset={offsets[i]:.3f}{out_v}"
        )
        curr_v = out_v

    # Audio crossfade chain (acrossfade keeps audio perfectly synced to video)
    curr_a = "[0:a]"
    for i in range(len(clip_paths) - 1):
        next_a = f"[{i+1}:a]"
        out_a = f"[a{i}]"
        filter_parts.append(
            f"{curr_a}{next_a}acrossfade=d={td}:c1=tri:c2=tri{out_a}"
        )
        curr_a = out_a

    filter_complex = ";".join(filter_parts)

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", curr_v,
        "-map", curr_a,
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        output_path
    ]

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print(f"  [Effects] xfade failed ({res.stderr[-200:]}), falling back to concat.")
        concat_list = output_path + ".txt"
        with open(concat_list, "w") as f:
            for cp in clip_paths:
                f.write(f"file '{cp.replace(chr(92), '/')}'\n")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", output_path],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        try: os.remove(concat_list)
        except: pass
    else:
        print(f"  [Effects] Applied {xfade_type} transitions ({td:.2f}s) across {len(clip_paths)} clips.")

    return output_path

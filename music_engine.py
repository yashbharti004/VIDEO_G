"""
music_engine.py — Background music generation and intelligent audio ducking.

Generates a warm ambient drone track procedurally (tanpura-like sine wave harmonics)
and mixes it with narration audio using FFmpeg sidechaincompress + amix(normalize=0)
for broadcast-quality auto-ducking without reducing voice volume.
"""
import os
import sys
import math
import wave
import struct
import subprocess
from typing import Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


def generate_ambient_drone(
    output_path: str,
    duration_sec: float = 60.0,
    sample_rate: int = 44100,
    base_freq: float = 130.81,   # C3 — warm root
) -> str:
    """
    Procedurally generate a warm, tanpura-like ambient drone.
    Layered sine harmonics with gentle amplitude breathing modulation.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    n_samples = int(sample_rate * duration_sec)

    harmonics = [
        (1.0,   0.35),   # root fundamental
        (2.0,   0.22),   # octave
        (3.0,   0.10),   # fifth above octave
        (1.498, 0.16),   # pancham (perfect fifth)
        (4.0,   0.05),   # 2nd octave
        (0.5,   0.12),   # sub-octave warmth
    ]

    samples = []
    for i in range(n_samples):
        t = i / sample_rate
        sample = 0.0

        for ratio, amp in harmonics:
            freq = base_freq * ratio
            mod_freq = 0.08 + 0.03 * math.sin(2 * math.pi * 0.015 * t + ratio)
            modulation = 0.7 + 0.3 * math.sin(2 * math.pi * mod_freq * t + ratio * 1.2)
            sample += amp * modulation * math.sin(2 * math.pi * freq * t)

        fade_in = min(1.0, t / 1.5)
        fade_out = min(1.0, (duration_sec - t) / 2.5) if t > duration_sec - 2.5 else 1.0
        sample *= fade_in * fade_out

        sample = max(-1.0, min(1.0, sample * 0.75))
        samples.append(int(sample * 32767))

    wav_path = output_path.replace('.mp3', '.wav') if output_path.endswith('.mp3') else output_path
    with wave.open(wav_path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack(f'<{len(samples)}h', *samples))

    if output_path.endswith('.mp3'):
        cmd = [
            "ffmpeg", "-y", "-i", wav_path,
            "-codec:a", "libmp3lame", "-b:a", "128k", "-ar", "44100",
            output_path
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try: os.remove(wav_path)
        except: pass

    print(f"  [Music Engine] Generated ambient drone: {output_path} ({duration_sec:.1f}s)")
    return output_path


def mix_narration_with_music(
    narration_path: str,
    music_path: str,
    output_path: str,
    music_vol_normal: float = 0.30,
    music_vol_ducked: float = 0.08,
) -> str:
    """
    Mix narration audio with background music using sidechaincompress:
    - Narration is kept at 100% full broadcast volume (never cut in half).
    - Music automatically lowers to ~8% when speech is active.
    - Music rises to ~30% during dramatic pauses.
    - normalize=0 in amix prevents volume halving.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # Sidechain filter graph:
    # [1:a] is music -> adjust to base level -> compress using [0:a] as sidechain key -> ducked
    # amix with normalize=0 keeps voice at full 1.0 volume!
    filter_complex = (
        f"[1:a]volume={music_vol_normal}[music];"
        f"[music][0:a]sidechaincompress="
        f"threshold=0.03:ratio=10:attack=50:release=450:level_sc=1[ducked];"
        f"[0:a]volume=1.15[voice];"
        f"[voice][ducked]amix=inputs=2:duration=first:normalize=0[out]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", narration_path,
        "-i", music_path,
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-c:a", "aac", "-b:a", "192k",
        output_path
    ]

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        # Fallback to simple volume mixing
        print(f"  [Music Engine] Sidechain fallback mix used.")
        filter_simple = (
            f"[0:a]volume=1.15[narr];"
            f"[1:a]volume={music_vol_ducked}[mus];"
            f"[narr][mus]amix=inputs=2:duration=first:normalize=0[out]"
        )
        subprocess.run([
            "ffmpeg", "-y",
            "-i", narration_path,
            "-i", music_path,
            "-filter_complex", filter_simple,
            "-map", "[out]",
            "-c:a", "aac", "-b:a", "192k",
            output_path
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    return output_path

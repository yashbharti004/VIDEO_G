import asyncio
import os
import re
import sys
import subprocess
from typing import List, Dict, Any, Optional
import edge_tts

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Default Indian Neural Voices
DEFAULT_VOICES = {
    "hi_male": "hi-IN-MadhurNeural",
    "hi_female": "hi-IN-SwaraNeural",
    "mr_male": "mr-IN-ManoharNeural",
    "mr_female": "mr-IN-AarohiNeural",
    "en_male": "en-IN-PrabhatNeural",
    "en_female": "en-IN-NeerjaExpressiveNeural",
}


def get_audio_file_duration(file_path: str) -> float:
    """Retrieve precise media duration using ffprobe."""
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            file_path
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return float(res.stdout.strip())
    except Exception:
        return 0.0


def interpolate_word_timestamps(sentence_text: str, start_sec: float, end_sec: float) -> List[Dict[str, Any]]:
    """
    Interpolate word-level timestamps within a sentence boundary based on character count / weight.
    Used as an emergency fallback if WordBoundary events are unavailable.
    """
    words = sentence_text.strip().split()
    if not words:
        return []
    
    total_duration = max(0.05, end_sec - start_sec)
    total_chars = sum(len(w) for w in words)
    if total_chars == 0:
        total_chars = len(words)
    
    word_timings = []
    current_time = start_sec
    
    for w in words:
        char_weight = len(w) / total_chars
        w_duration = total_duration * char_weight
        w_end = round(current_time + w_duration, 3)
        word_timings.append({
            "word": w,
            "start": round(current_time, 3),
            "end": w_end
        })
        current_time = w_end
        
    return word_timings


async def generate_scene_audio_async(
    text: str,
    output_path: str,
    voice: str = "hi-IN-MadhurNeural",
    rate: str = "-8%",
) -> Dict[str, Any]:
    """
    Generate audio file and native word-level timestamps using Edge-TTS with:
      - Measured speech pacing (default rate='-8%') for clear, dignified narration
      - Native WordBoundary timestamps directly from speech synthesizer
      - Post-speech safety buffer (0.6s to 0.8s) guaranteeing clean transition crossfades
        without cutting off or drowning spoken words.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    
    # Request native WordBoundary events from Edge-TTS
    communicate = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    sentences = []
    
    with open(output_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                # offset and duration are in hundreds of nanoseconds (10^-7 sec)
                start_sec = chunk["offset"] / 10_000_000.0
                dur_sec = chunk["duration"] / 10_000_000.0
                words.append({
                    "word": chunk["text"],
                    "start": round(start_sec, 3),
                    "end": round(start_sec + dur_sec, 3)
                })
            elif chunk["type"] == "SentenceBoundary":
                start_sec = chunk["offset"] / 10_000_000.0
                dur_sec = chunk["duration"] / 10_000_000.0
                sentences.append({
                    "text": chunk["text"],
                    "start": round(start_sec, 3),
                    "end": round(start_sec + dur_sec, 3)
                })

    # Robust fallback if WordBoundary was not emitted
    if not words:
        if sentences:
            for s in sentences:
                words.extend(interpolate_word_timestamps(s["text"], s["start"], s["end"]))
        else:
            file_size = os.path.getsize(output_path)
            est_duration = max(1.5, file_size / 6000.0)
            words = interpolate_word_timestamps(text, 0.0, est_duration)

    # Determine real file duration via ffprobe
    file_dur = get_audio_file_duration(output_path)
    if file_dur <= 0.0:
        file_dur = words[-1]["end"] + 0.6 if words else 3.0

    # Ensure audio has a clean trailing pause of 0.6s - 0.8s for transition crossfade headroom
    if words:
        last_word_end = words[-1]["end"]
        trailing_silence = file_dur - last_word_end

        # If speech was too close to the end, pad with 0.6s silence
        if trailing_silence < 0.5:
            pad_path = output_path + ".padded.mp3"
            cmd_pad = ["ffmpeg", "-y", "-i", output_path, "-af", "apad=pad_dur=0.6", pad_path]
            res_pad = subprocess.run(cmd_pad, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if res_pad.returncode == 0 and os.path.exists(pad_path):
                try:
                    os.replace(pad_path, output_path)
                    file_dur = get_audio_file_duration(output_path)
                except Exception:
                    pass

        # If there is excessive trailing dead air (>1.3s), trim cleanly to last_word_end + 0.8s
        elif trailing_silence > 1.3:
            target_dur = round(last_word_end + 0.8, 3)
            trim_path = output_path + ".trimmed.mp3"
            cmd_trim = ["ffmpeg", "-y", "-i", output_path, "-t", str(target_dur), "-c", "copy", trim_path]
            res_trim = subprocess.run(cmd_trim, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if res_trim.returncode == 0 and os.path.exists(trim_path):
                try:
                    os.replace(trim_path, output_path)
                    file_dur = get_audio_file_duration(output_path)
                except Exception:
                    pass

    return {
        "audio_file": output_path,
        "duration_sec": round(file_dur, 3),
        "sentences": sentences,
        "words": words
    }


def generate_scene_audio(
    text: str,
    output_path: str,
    voice: str = "hi-IN-MadhurNeural",
    rate: str = "-8%",
) -> Dict[str, Any]:
    """Synchronous wrapper for generate_scene_audio_async."""
    return asyncio.run(generate_scene_audio_async(text, output_path, voice, rate=rate))


if __name__ == "__main__":
    test_text = "दो नाग भाई, एक सुनहरा और एक गहरा हरा, पाताल लोक के प्राचीन रक्षक थे।"
    out_file = "output/test_audio.mp3"
    res = generate_scene_audio(test_text, out_file)
    print(f"Generated {out_file} (Duration: {res['duration_sec']}s)")
    print(f"Total words: {len(res['words'])}")
    for w in res['words'][:6]:
        print(f"  {w['word']} -> [{w['start']}s : {w['end']}s]")

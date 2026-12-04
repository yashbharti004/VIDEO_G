import os
import sys
import subprocess

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def create_ass_subtitle(words, output_ass_path: str, title: str = "Reel"):
    """
    Generate an Advanced SubStation Alpha (.ass) subtitle file.
    ASS format natively supports word-by-word karaoke highlighting (\\k tags),
    drop shadows, border outlines, and exact millisecond timing.
    """
    # PrimaryColor: Gold (&H0037AFD4 in BGR)
    # SecondaryColor (highlighted karaoke): Cream (&H00DCEDF5 in BGR)
    # OutlineColor: Dark Charcoal (&H00181818)
    # BackColor: Semi-transparent black (&H80000000)
    
    header = f"""[Script Info]
Title: {title}
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.601
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Nirmala UI,72,&H00FFFFFF,&H0037AFD4,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,3,2,60,60,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    def sec_to_ass(s):
        hrs = int(s // 3600)
        mins = int((s % 3600) // 60)
        secs = int(s % 60)
        csecs = int((s - int(s)) * 100)
        return f"{hrs:d}:{mins:02d}:{secs:02d}.{csecs:02d}"

    lines = []
    # Group words into chunks of 4-6 words for dynamic reel captions
    chunk_size = 5
    for i in range(0, len(words), chunk_size):
        chunk = words[i:i + chunk_size]
        if not chunk:
            continue
        start_time = sec_to_ass(chunk[0]["start"])
        end_time = sec_to_ass(chunk[-1]["end"] + 0.2)
        
        # Build karaoke text: {\k<duration_in_centisecs>}Word
        k_text = ""
        for w in chunk:
            dur_cs = max(10, int((w["end"] - w["start"]) * 100))
            k_text += f"{{\\k{dur_cs}}}{w['word']} "
            
        lines.append(f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{k_text.strip()}")

    os.makedirs(os.path.dirname(os.path.abspath(output_ass_path)), exist_ok=True)
    with open(output_ass_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(lines))
    print(f"Created ASS subtitle: {output_ass_path} ({len(lines)} caption events)")
    return output_ass_path


if __name__ == "__main__":
    from audio_engine import generate_scene_audio
    text = "दो नाग भाई, एक सुनहरा और एक गहरा हरा, पाताल लोक के प्राचीन रक्षक थे।"
    audio_res = generate_scene_audio(text, "output/test_audio.mp3")
    create_ass_subtitle(audio_res["words"], "output/test_subs.ass")

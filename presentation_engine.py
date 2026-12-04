"""
presentation_engine.py — Presentation-Grade Storytelling Canvas Generator.

Transforms simple image panning into high-retention documentary presentation content:
  1. Top Animated Golden Progress Bar (0% → 100% across the reel)
  2. Series Branding Badge ("⚡ MYTHIC CHRONICLES ⚡")
  3. Chapter/Scene Headline Title in bold display font
  4. Framed Central Graphic Novel Card (960x1080) with gold filigree borders & corner brackets
  5. Contained Camera Motion (smooth zoom/pan inside the card without blurring screen edges)
  6. Character / Lore Badge ("॥ बाल हनुमान ॥ • अंजनी पुत्र")
  7. Key Stat / Action Callout Pill
  8. Kinetic Karaoke Subtitles in high-contrast Devanagari display font
"""
import os
import sys
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from typing import List, Dict, Any, Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


CARD_X = 40
CARD_Y = 190
CARD_W = 1000
CARD_H = 1240


def generate_presentation_card_overlay(output_png: str, width: int = 1080, height: int = 1920) -> str:
    """
    Generates a transparent 1080x1920 PNG overlay containing:
      - The outer canvas background (slate-charcoal with textured vignette)
      - A transparent cutout window for the central enlarged card (1000x1240)
      - Gold filigree double borders & corner ornamental brackets
      - Series header pill background
      - Subtitle container box
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_png)), exist_ok=True)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Background fill everywhere EXCEPT the card window
    bg_top = (12, 14, 20, 255)
    bg_bottom = (18, 22, 32, 255)

    # Top area (0 to CARD_Y)
    for y in range(CARD_Y):
        fac = y / height
        r = int(bg_top[0] * (1 - fac) + bg_bottom[0] * fac)
        g = int(bg_top[1] * (1 - fac) + bg_bottom[1] * fac)
        b = int(bg_top[2] * (1 - fac) + bg_bottom[2] * fac)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Bottom area (CARD_Y + CARD_H to height)
    for y in range(CARD_Y + CARD_H, height):
        fac = y / height
        r = int(bg_top[0] * (1 - fac) + bg_bottom[0] * fac)
        g = int(bg_top[1] * (1 - fac) + bg_bottom[1] * fac)
        b = int(bg_top[2] * (1 - fac) + bg_bottom[2] * fac)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Left & Right margins
    for y in range(CARD_Y, CARD_Y + CARD_H):
        draw.line([(0, y), (CARD_X, y)], fill=(15, 18, 26, 255))
        draw.line([(CARD_X + CARD_W, y), (width, y)], fill=(15, 18, 26, 255))

    # 2. Gold Card Frame (outer double border)
    gold = (212, 175, 55, 255)
    dim_gold = (140, 110, 30, 255)
    bright_gold = (255, 225, 90, 255)

    draw.rectangle([CARD_X, CARD_Y, CARD_X + CARD_W, CARD_Y + CARD_H], outline=gold, width=4)
    draw.rectangle([CARD_X - 6, CARD_Y - 6, CARD_X + CARD_W + 6, CARD_Y + CARD_H + 6], outline=dim_gold, width=1)
    draw.rectangle([CARD_X + 6, CARD_Y + 6, CARD_X + CARD_W - 6, CARD_Y + CARD_H - 6], outline=dim_gold, width=1)

    # 3. Corner Ornamental Brackets
    cw = 40
    for cx, cy, dx, dy in [
        (CARD_X, CARD_Y, 1, 1),
        (CARD_X + CARD_W, CARD_Y, -1, 1),
        (CARD_X, CARD_Y + CARD_H, 1, -1),
        (CARD_X + CARD_W, CARD_Y + CARD_H, -1, -1)
    ]:
        draw.line([(cx, cy), (cx + dx * cw, cy)], fill=bright_gold, width=6)
        draw.line([(cx, cy), (cx, cy + dy * cw)], fill=bright_gold, width=6)

    # 4. Series Header Pill Background
    pill_w, pill_h = 380, 38
    pill_x = width // 2 - pill_w // 2
    pill_y = 38
    draw.rounded_rectangle([pill_x, pill_y, pill_x + pill_w, pill_y + pill_h], radius=19, fill=(22, 26, 36, 240), outline=gold, width=2)

    # 5. Presentation Subtitle Container Box (Lower Third)
    sub_box_y = 1545
    sub_box_h = 280
    draw.rounded_rectangle(
        [CARD_X, sub_box_y, CARD_X + CARD_W, sub_box_y + sub_box_h],
        radius=20, fill=(12, 14, 20, 235), outline=(45, 50, 68, 255), width=2
    )

    img.save(output_png)
    return output_png


def build_scene_ass_subtitles(
    scene: Dict[str, Any],
    output_ass: str,
    scene_idx: int = 0,
    total_scenes: int = 1,
    series_title: str = "MYTHIC CHRONICLES",
) -> str:
    """
    Generates presentation ASS subtitles tailored for an INDIVIDUAL scene clip.
    Because this is burned into the clip before stitching, video, audio,
    and karaoke captions remain in 100% mathematically flawless frame-level sync
    regardless of transitions, crossfades, or durations.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_ass)), exist_ok=True)
    dur = scene.get("duration_sec", 4.0)

    header = f"""[Script Info]
Title: Presentation Scene Subtitles
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.601
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: SeriesHeader,Cinzel,24,&H00E8E4F0,&H0037AFD4,&H000A0B0E,&H80000000,-1,0,0,0,100,100,2,0,1,3,2,8,20,20,44,1
Style: ChapterTitle,Nirmala UI,50,&H0037AFD4,&H00FFFFFF,&H00101216,&HB0000000,-1,0,0,0,100,100,0,0,1,5,3,8,30,30,96,1
Style: CharacterBadge,Yatra One,40,&H00F5EEDC,&H0037AFD4,&H000E1014,&HA0000000,-1,0,0,0,100,100,0,0,1,4,3,8,30,30,1445,1
Style: CalloutFact,Nirmala UI,28,&H0037AFD4,&H00E8E4F0,&H000A0B0E,&H90000000,-1,0,0,0,100,100,0,0,1,3,2,8,30,30,1498,1
Style: SubtitleKaraoke,Nirmala UI,56,&H0037AFD4,&H00FFFFFF,&H000A0B0E,&HC0000000,-1,0,0,0,100,100,0,0,1,6,4,2,50,50,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []

    def to_ass(t):
        hrs = int(t // 3600)
        mins = int((t % 3600) // 60)
        secs = int(t % 60)
        cs = int(round((t - int(t)) * 100))
        if cs >= 100: secs += 1; cs -= 100
        return f"{hrs:d}:{mins:02d}:{secs:02d}.{cs:02d}"

    s_start = "0:00:00.00"
    s_end = to_ass(dur)

    # 1. Series Header Pill Text
    pill_txt = f"{series_title.upper()} • EP.{scene_idx+1:02d}"
    events.append(f"Dialogue: 1,{s_start},{s_end},SeriesHeader,,0,0,0,,{{\\fad(200,200)}}{pill_txt}")

    # 2. Chapter Headline
    ch_title = scene.get("chapter_title") or f"भाग {scene_idx+1}: पौराणिक गाथा"
    events.append(f"Dialogue: 2,{s_start},{s_end},ChapterTitle,,0,0,0,,{{\\fad(300,200)}}{ch_title}")

    # 3. Character / Lore Badge
    char_badge = scene.get("character_badge") or "॥ दिव्य पौराणिक प्रसंग ॥"
    events.append(f"Dialogue: 2,{s_start},{s_end},CharacterBadge,,0,0,0,,{{\\fad(350,200)}}{char_badge}")

    # 4. Callout Fact
    callout = scene.get("callout_fact") or scene.get("hook_text") or ""
    if callout:
        events.append(f"Dialogue: 2,{s_start},{s_end},CalloutFact,,0,0,0,,{{\\fad(400,200)}}{callout}")

    # 5. Millisecond-accurate Kinetic Presentation Karaoke Subtitles
    words = scene.get("words", [])
    if not words:
        raw_words = scene.get("narration_text", "").split()
        per_w = max(0.2, (dur - 0.8) / max(1, len(raw_words)))
        words = [{"word": w, "start": round(i * per_w, 3), "end": round((i + 1) * per_w, 3)} for i, w in enumerate(raw_words)]

    chunk_size = 4
    chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]

    for i, chunk in enumerate(chunks):
        if not chunk: continue
        c_start = max(0.0, chunk[0]["start"] - 0.04)

        if i < len(chunks) - 1:
            next_first_word = chunks[i+1][0]["start"]
            c_end = min(dur, next_first_word)
        else:
            c_end = min(dur, chunk[-1]["end"] + 0.35)

        if c_end <= c_start:
            c_end = min(dur, c_start + 0.5)

        k_parts = []
        lead_gap = chunk[0]["start"] - c_start
        lead_cs = int(round(lead_gap * 100))
        if lead_cs >= 4:
            k_parts.append(f"{{\\kf{lead_cs}}}")

        for j, w in enumerate(chunk):
            w_dur = max(0.10, w["end"] - w["start"])
            dur_cs = int(round(w_dur * 100))
            k_parts.append(f"{{\\kf{dur_cs}}}{w['word']}")

            if j < len(chunk) - 1:
                gap = chunk[j+1]["start"] - w["end"]
                if gap >= 0.04:
                    gap_cs = int(round(gap * 100))
                    k_parts.append(f"{{\\kf{gap_cs}}} ")
                else:
                    k_parts.append(" ")

        line_text = "".join(k_parts)
        events.append(
            f"Dialogue: 3,{to_ass(c_start)},{to_ass(c_end)},SubtitleKaraoke,,0,0,0,,"
            f"{{\\fad(60,60)}}{line_text}"
        )

    with open(output_ass, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))

    return output_ass


def build_presentation_ass_subtitles(
    scenes: List[Dict[str, Any]],
    output_ass: str,
    series_title: str = "MYTHIC CHRONICLES",
    enable_transitions: bool = True,
    transition_duration: float = 0.5,
) -> str:
    """
    Generates unified ASS subtitles with multiple styled layers:
      - Layer 1: Series Header Tag
      - Layer 2: Chapter Title (Devanagari, with smooth fade)
      - Layer 3: Character Badge & Callout (under the card)
      - Layer 4: Kinetic Karaoke Captions (lower third container with gold fill)
    Corrects for transition overlap duration offsets so captions never drift out of sync.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_ass)), exist_ok=True)

    header = f"""[Script Info]
Title: Presentation Reel
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.601
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: SeriesHeader,Cinzel,24,&H00E8E4F0,&H0037AFD4,&H000A0B0E,&H80000000,-1,0,0,0,100,100,2,0,1,3,2,8,20,20,44,1
Style: ChapterTitle,Nirmala UI,50,&H0037AFD4,&H00FFFFFF,&H00101216,&HB0000000,-1,0,0,0,100,100,0,0,1,5,3,8,30,30,96,1
Style: CharacterBadge,Yatra One,40,&H00F5EEDC,&H0037AFD4,&H000E1014,&HA0000000,-1,0,0,0,100,100,0,0,1,4,3,8,30,30,1445,1
Style: CalloutFact,Nirmala UI,28,&H0037AFD4,&H00E8E4F0,&H000A0B0E,&H90000000,-1,0,0,0,100,100,0,0,1,3,2,8,30,30,1498,1
Style: SubtitleKaraoke,Nirmala UI,56,&H0037AFD4,&H00FFFFFF,&H000A0B0E,&HC0000000,-1,0,0,0,100,100,0,0,1,6,4,2,50,50,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    global_time = 0.0

    def to_ass(t):
        hrs = int(t // 3600)
        mins = int((t % 3600) // 60)
        secs = int(t % 60)
        cs = int(round((t - int(t)) * 100))
        if cs >= 100: secs += 1; cs -= 100
        return f"{hrs:d}:{mins:02d}:{secs:02d}.{cs:02d}"

    for sc_idx, sc in enumerate(scenes):
        dur = sc.get("duration_sec", 4.0)
        
        # Account for cumulative transition shrinkage in global ASS timeline
        transition_offset = (sc_idx * transition_duration) if (enable_transitions and sc_idx > 0) else 0.0
        t_start = max(0.0, global_time - transition_offset)
        t_end = t_start + dur
        s_start = to_ass(t_start)
        s_end = to_ass(t_end)

        # 1. Series Header Pill Text
        pill_txt = f"{series_title.upper()} • EP.{sc_idx+1:02d}"
        events.append(f"Dialogue: 1,{s_start},{s_end},SeriesHeader,,0,0,0,,{{\\fad(200,200)}}{pill_txt}")

        # 2. Chapter Headline
        ch_title = sc.get("chapter_title") or f"भाग {sc_idx+1}: पौराणिक गाथा"
        events.append(f"Dialogue: 2,{s_start},{s_end},ChapterTitle,,0,0,0,,{{\\fad(300,200)}}{ch_title}")

        # 3. Character / Lore Badge
        char_badge = sc.get("character_badge") or "॥ दिव्य पौराणिक प्रसंग ॥"
        events.append(f"Dialogue: 2,{s_start},{s_end},CharacterBadge,,0,0,0,,{{\\fad(350,200)}}{char_badge}")

        # 4. Callout Fact
        callout = sc.get("callout_fact") or sc.get("hook_text") or ""
        if callout:
            events.append(f"Dialogue: 2,{s_start},{s_end},CalloutFact,,0,0,0,,{{\\fad(400,200)}}{callout}")

        # 5. Kinetic Presentation Karaoke Subtitles
        words = sc.get("words", [])
        if not words:
            raw_words = sc.get("narration_text", "").split()
            per_w = max(0.2, (dur - 0.8) / max(1, len(raw_words)))
            words = [{"word": w, "start": round(i * per_w, 3), "end": round((i + 1) * per_w, 3)} for i, w in enumerate(raw_words)]

        chunk_size = 4
        chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]

        for i, chunk in enumerate(chunks):
            if not chunk: continue
            cw_start = t_start + max(0.0, chunk[0]["start"] - 0.04)

            if i < len(chunks) - 1:
                next_first_word = t_start + chunks[i+1][0]["start"]
                cw_end = min(t_end, next_first_word)
            else:
                cw_end = min(t_end, t_start + chunk[-1]["end"] + 0.35)

            if cw_end <= cw_start:
                cw_end = min(t_end, cw_start + 0.5)

            k_parts = []
            lead_gap = (t_start + chunk[0]["start"]) - cw_start
            lead_cs = int(round(lead_gap * 100))
            if lead_cs >= 4:
                k_parts.append(f"{{\\kf{lead_cs}}}")

            for j, w in enumerate(chunk):
                w_dur = max(0.10, w["end"] - w["start"])
                dur_cs = int(round(w_dur * 100))
                k_parts.append(f"{{\\kf{dur_cs}}}{w['word']}")

                if j < len(chunk) - 1:
                    gap = chunk[j+1]["start"] - w["end"]
                    if gap >= 0.04:
                        gap_cs = int(round(gap * 100))
                        k_parts.append(f"{{\\kf{gap_cs}}} ")
                    else:
                        k_parts.append(" ")

            line_text = "".join(k_parts)
            events.append(
                f"Dialogue: 3,{to_ass(cw_start)},{to_ass(cw_end)},SubtitleKaraoke,,0,0,0,,"
                f"{{\\fad(60,60)}}{line_text}"
            )

        global_time += dur

    with open(output_ass, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events))

    return output_ass


def render_presentation_scene_clip(
    image_path: str,
    audio_path: str,
    duration_sec: float,
    motion: str,
    output_clip_path: str,
    card_overlay_png: str,
    image_path_b: Optional[str] = None,
    shots: Optional[List[Dict[str, Any]]] = None,
    scene_data: Optional[Dict[str, Any]] = None,
    scene_idx: int = 0,
    total_scenes: int = 1,
    series_title: str = "MYTHIC CHRONICLES",
) -> str:
    """
    Renders an individual presentation scene clip with professional multi-shot pacing:
      - If `shots` (list of multi-shots) is provided with >= 2 shots:
        Renders a dynamic sequence of character-accurate cuts (each 3.0 to 5.0s),
        animating each shot with cinematic camera motions (push_in, pan_right, pull_out, pan_left)
        and seamlessly concatenating with setsar=1.
      - Fallback: If image_path_b is provided, creates a 2-shot cut.
      - Single shot fallback with continuous camera motion.
      - Composites under the 1000x1240 golden card frame with narration audio.
      - Burns scene-specific presentation typography & kinetic subtitles in the SAME pass,
        guaranteeing zero drift and seamless crossfading between scenes.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_clip_path)), exist_ok=True)
    frames = max(30, int(duration_sec * 30))

    # Defensive image resolution: ensure image_path is guaranteed to exist
    if not image_path or not os.path.exists(image_path) or os.path.getsize(image_path) < 1000:
        donor = None
        if shots:
            for s in shots:
                sp = s.get("image_path")
                if sp and os.path.exists(sp) and os.path.getsize(sp) > 1000:
                    donor = sp
                    break
        if donor:
            image_path = donor
        else:
            emergency_card = os.path.join(os.path.dirname(os.path.abspath(output_clip_path)), "emergency_card.png")
            if not os.path.exists(emergency_card):
                from image_engine import _generate_thematic_folklore_card
                _generate_thematic_folklore_card(emergency_card, title="Folklore Chronicle")
            image_path = emergency_card

    if image_path_b and (not os.path.exists(image_path_b) or os.path.getsize(image_path_b) < 1000):
        image_path_b = None

    # Prepare per-scene ASS subtitle filter for frame-locked synchronization
    sub_filter = ""
    if scene_data:
        scene_ass = os.path.splitext(output_clip_path)[0] + ".ass"
        sc_copy = dict(scene_data)
        sc_copy["duration_sec"] = duration_sec
        build_scene_ass_subtitles(
            sc_copy,
            scene_ass,
            scene_idx=scene_idx,
            total_scenes=total_scenes,
            series_title=series_title,
        )
        clean_ass = scene_ass.replace("\\", "/").replace(":", "\\:")
        clean_fonts = "assets/fonts".replace("\\", "/")
        sub_filter = f",ass='{clean_ass}':fontsdir='{clean_fonts}'"

    # ── Path A: Professional Multi-Shot Sequence (3 to 5 cuts per scene) ─────
    if shots and len(shots) >= 2:
        valid_shots = [s for s in shots if s.get("image_path") and os.path.exists(s["image_path"])]
        if len(valid_shots) >= 2:
            num_shots = len(valid_shots)
            shot_filters = []
            concat_inputs = []

            # Calculate frame counts per shot proportionally
            total_shot_dur = sum(s.get("duration_sec", duration_sec / num_shots) for s in valid_shots)
            accum_frames = 0
            shot_frames_list = []
            for i, s in enumerate(valid_shots):
                if i == num_shots - 1:
                    sf = max(15, frames - accum_frames)
                else:
                    prop = s.get("duration_sec", duration_sec / num_shots) / total_shot_dur
                    sf = max(15, int(prop * frames))
                    accum_frames += sf
                shot_frames_list.append(sf)

            for i, (s, sf) in enumerate(zip(valid_shots, shot_frames_list)):
                mot = s.get("motion", motion)
                if mot == "pull_out":
                    expr = f"z='max(1.20-(on/{sf})*0.16,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                elif mot == "pan_right":
                    expr = f"z='1.14':x='(on/{sf})*(iw-iw/zoom)':y='ih/2-(ih/zoom/2)'"
                elif mot == "pan_left":
                    expr = f"z='1.14':x='(1-(on/{sf}))*(iw-iw/zoom)':y='ih/2-(ih/zoom/2)'"
                else:  # push_in (default)
                    expr = f"z='min(1.0+(on/{sf})*0.16,1.20)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"

                shot_filters.append(
                    f"[{i}:v]scale={CARD_W}:{CARD_H}:force_original_aspect_ratio=increase,"
                    f"crop={CARD_W}:{CARD_H},"
                    f"zoompan={expr}:d={sf}:s={CARD_W}x{CARD_H}:fps=30,setsar=1[v{i}]"
                )
                concat_inputs.append(f"[v{i}]")

            concat_str = "".join(concat_inputs) + f"concat=n={num_shots}:v=1:a=0[card_video]"
            full_filter = (
                ";".join(shot_filters) + ";" +
                concat_str + ";" +
                f"color=c=0x0a0c10:s=1080x1920:d={duration_sec}[canvas];"
                f"[canvas][card_video]overlay={CARD_X}:{CARD_Y}[with_card];"
                f"[with_card][{num_shots + 1}:v]overlay=0:0{sub_filter}[out]"
            )

            cmd = ["ffmpeg", "-y"]
            for s in valid_shots:
                cmd.extend(["-loop", "1", "-i", s["image_path"]])
            cmd.extend([
                "-i", audio_path,
                "-loop", "1", "-i", card_overlay_png,
                "-filter_complex", full_filter,
                "-map", "[out]",
                "-map", f"{num_shots}:a",
                "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k",
                "-t", str(duration_sec),
                output_clip_path
            ])

            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if res.returncode == 0:
                return output_clip_path
            else:
                print(f"  [Presentation Engine] Notice: Multi-shot render fallback ({res.stderr[-200:]})")

    # ── Path B: 2-Shot Cut (Shot A + Shot B) ──────────────────────────────────
    has_two_shots = (image_path_b is not None and os.path.exists(image_path_b) and image_path_b != image_path)

    if has_two_shots:
        half_dur = duration_sec / 2.0
        frames_a = max(15, int(half_dur * 30))
        frames_b = frames - frames_a

        expr_a = f"z='min(1.0+(on/{frames_a})*0.16,1.20)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        if motion == "pan_left":
            expr_b = f"z='1.15':x='(1-(on/{frames_b}))*(iw-iw/zoom)':y='ih/2-(ih/zoom/2)'"
        elif motion == "pan_right":
            expr_b = f"z='1.15':x='(on/{frames_b})*(iw-iw/zoom)':y='ih/2-(ih/zoom/2)'"
        else:
            expr_b = f"z='max(1.20-(on/{frames_b})*0.16,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"

        filter_complex = (
            f"[0:v]scale={CARD_W}:{CARD_H}:force_original_aspect_ratio=increase,crop={CARD_W}:{CARD_H},"
            f"zoompan={expr_a}:d={frames_a}:s={CARD_W}x{CARD_H}:fps=30,setsar=1[vA];"
            f"[1:v]scale={CARD_W}:{CARD_H}:force_original_aspect_ratio=increase,crop={CARD_W}:{CARD_H},"
            f"zoompan={expr_b}:d={frames_b}:s={CARD_W}x{CARD_H}:fps=30,setsar=1[vB];"
            f"[vA][vB]concat=n=2:v=1:a=0[card_video];"
            f"color=c=0x0a0c10:s=1080x1920:d={duration_sec}[canvas];"
            f"[canvas][card_video]overlay={CARD_X}:{CARD_Y}[with_card];"
            f"[with_card][3:v]overlay=0:0{sub_filter}[out]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", image_path,
            "-loop", "1", "-i", image_path_b,
            "-i", audio_path,
            "-loop", "1", "-i", card_overlay_png,
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-map", "2:a",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-t", str(duration_sec),
            output_clip_path
        ]
    else:
        # ── Path C: Single Shot with Smooth Zoompan ───────────────────────────
        if motion == "pull_out":
            zoom_expr = f"z='max(1.22-(on/{frames})*0.22,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        elif motion == "pan_left":
            zoom_expr = f"z='1.16':x='(1-(on/{frames}))*(iw-iw/zoom)':y='ih/2-(ih/zoom/2)'"
        elif motion == "pan_right":
            zoom_expr = f"z='1.16':x='(on/{frames})*(iw-iw/zoom)':y='ih/2-(ih/zoom/2)'"
        else:  # push_in (default)
            zoom_expr = f"z='min(1.0+(on/{frames})*0.20,1.22)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"

        filter_complex = (
            f"[0:v]scale={CARD_W}:{CARD_H}:force_original_aspect_ratio=increase,"
            f"crop={CARD_W}:{CARD_H},"
            f"zoompan={zoom_expr}:d={frames}:s={CARD_W}x{CARD_H}:fps=30,setsar=1[card_video];"
            f"color=c=0x0a0c10:s=1080x1920:d={duration_sec}[canvas];"
            f"[canvas][card_video]overlay={CARD_X}:{CARD_Y}[with_card];"
            f"[with_card][2:v]overlay=0:0{sub_filter}[out]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", image_path,
            "-i", audio_path,
            "-loop", "1", "-i", card_overlay_png,
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-map", "1:a",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-t", str(duration_sec),
            output_clip_path
        ]

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg error rendering presentation scene: {res.stderr[-500:]}")

    return output_clip_path

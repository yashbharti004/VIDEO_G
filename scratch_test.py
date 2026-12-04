import os
import sys
import subprocess
from PIL import Image

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from studio import rerender_project

project_dir = "output/custom_reel_1793692934"
final_mp4 = rerender_project(project_dir)
print(f"Rerendered: {final_mp4}")

# Extract frames to verify both gold and white subtitle pixels
for t, name in [(1.0, 'sc1_1s'), (8.0, 'sc2_8s')]:
    img_path = f"output/test_verify_{name}.png"
    subprocess.run(["ffmpeg", "-y", "-ss", str(t), "-i", final_mp4, "-vframes", "1", img_path], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    im = Image.open(img_path)
    sub = im.crop((40, 1540, 1040, 1840))
    cols = sorted(sub.getcolors(maxcolors=200000), key=lambda x: x[0], reverse=True)
    gold = sum(cnt for cnt, (r, g, b) in cols if r > 180 and g > 130 and b < 100)
    white = sum(cnt for cnt, (r, g, b) in cols if r > 210 and g > 210 and b > 210)
    print(f"At {t}s ({name}): Gold (active highlight)={gold} px | White (upcoming text)={white} px")

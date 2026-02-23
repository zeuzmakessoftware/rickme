import subprocess
import os

filters = []
for i in range(2):
    with open(f"temp_sub_{i}.txt", "w", encoding="utf-8") as f:
        f.write(f"Speaker {i}: Hello world {i}!")
    
    start_sec = i * 2.0
    end_sec = start_sec + 2.0
    
    filtercmd = f"drawtext=fontfile='/System/Library/Fonts/Supplemental/Arial.ttf':textfile='temp_sub_{i}.txt':enable='between(t,{start_sec:.2f},{end_sec:.2f})':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=h-150:box=1:boxcolor=black@0.5:boxborderw=5"
    filters.append(filtercmd)

vf_string = ",".join(filters)

cmd = [
    "ffmpeg", "-y",
    "-f", "lavfi", "-i", "color=c=black:s=1280x720:d=4",
    "-vf", vf_string,
    "-c:v", "libx264",
    "outputs/test_vid2.mp4"
]

os.makedirs("outputs", exist_ok=True)
subprocess.run(cmd)

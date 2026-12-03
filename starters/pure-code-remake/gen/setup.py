"""Register a reference clip: probe it, write src/remake.config.json, copy it to public/, extract frames.

usage: python3 gen/setup.py path/to/reference.mp4
"""
import json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1]
probe = json.loads(subprocess.check_output([
    'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
    '-show_entries', 'stream=width,height,r_frame_rate,nb_read_frames', '-of', 'json', src]))['streams'][0]
num, den = map(int, probe['r_frame_rate'].split('/'))
cfg_path = os.path.join(ROOT, 'src', 'remake.config.json')
cfg = json.load(open(cfg_path))
cfg.update(width=probe['width'], height=probe['height'], fps=round(num / den), frames=int(probe['nb_read_frames']))
json.dump(cfg, open(cfg_path, 'w'), indent=2)
shutil.copy(src, os.path.join(ROOT, 'public', 'reference.mp4'))
frames = os.path.join(ROOT, 'ref', 'frames')
os.makedirs(frames, exist_ok=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, os.path.join(frames, '%03d.png')], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', 'fps=10,scale=240:-1,tile=6x5', '-frames:v', '1',
                os.path.join(ROOT, 'ref', 'contact-sheet.png')], check=True)
print(json.dumps(cfg))

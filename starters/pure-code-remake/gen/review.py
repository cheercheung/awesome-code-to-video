"""Second opinion from a vision model (Gemini-native generateContent API).

Sends full-resolution side-by-side stills of the first, middle and last frame plus a 4x slowed
side-by-side video. Sending video alone, the model may sample only ~3 frames and give generic advice.
Scores vary run to run (we saw 6.3-7.2 on one version): run it several times and average, and measure
any size or position claim before acting on it.

env: VISION_API_KEY (required)
     VISION_ENDPOINT (default: EvoLink's Gemini-native endpoint; Google's
       https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent also works)
usage: python3 gen/review.py <tag>     (writes iter/<tag>/review.md and review.usage.json)
"""
import base64, glob, json, os, subprocess, sys, urllib.request
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1]
endpoint = os.environ.get('VISION_ENDPOINT', 'https://direct.evolink.ai/v1beta/models/gemini-3.8-flash:generateContent')
key = os.environ['VISION_API_KEY']
d = os.path.join(ROOT, 'iter', tag)
R = sorted(glob.glob(os.path.join(ROOT, 'ref', 'frames', '*.png')))
O = sorted(glob.glob(os.path.join(d, 'frames', '*.png')))
parts = []
for i in (0, len(O) // 2, len(O) - 1):
    a, b = cv2.imread(R[i]), cv2.imread(O[i])
    ok, buf = cv2.imencode('.png', np.hstack([a, np.full((a.shape[0], 6, 3), 255, np.uint8), b]))
    parts.append({'inlineData': {'mimeType': 'image/png', 'data': base64.b64encode(buf).decode()}})
    parts.append({'text': f'(frame {i}: A left, B right)'})
ab = os.path.join(d, 'ab.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(ROOT, 'public', 'reference.mp4'), '-i', os.path.join(ROOT, 'out', f'{tag}.mp4'),
                '-filter_complex', '[0:v][1:v]hstack=inputs=2,scale=1280:-2,setpts=4*PTS', '-an', '-c:v', 'libx264', '-crf', '20',
                '-pix_fmt', 'yuv420p', ab], check=True)
parts.append({'inlineData': {'mimeType': 'video/mp4', 'data': base64.b64encode(open(ab, 'rb').read()).decode()}, 'videoMetadata': {'fps': 10}})
parts.append({'text': '(side-by-side video, slowed 4x, A left, B right)'})
parts.append({'text': open(os.path.join(ROOT, 'gen', 'review_prompt.txt'), encoding='utf-8').read()})
body = {'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': {'temperature': 0.2, 'maxOutputTokens': 16000}}
headers = {'Content-Type': 'application/json'}
if 'googleapis.com' in endpoint:
    headers['x-goog-api-key'] = key
else:
    headers['Authorization'] = f'Bearer {key}'
req = urllib.request.Request(endpoint, data=json.dumps(body).encode(), method='POST', headers=headers)
resp = json.load(urllib.request.urlopen(req, timeout=600))
text = ''.join(p.get('text', '') for p in resp['candidates'][0]['content']['parts'])
open(os.path.join(d, 'review.md'), 'w').write(text)
json.dump(resp.get('usageMetadata', {}), open(os.path.join(d, 'review.usage.json'), 'w'), indent=2)
print(text)

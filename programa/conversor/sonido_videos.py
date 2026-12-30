#!/usr/bin/env python3
"""El sonido de las cinematicas y videos.txt (que sala usa cual), como hk3ds/tools/build_video.py pero sin los videos en JPEG de la
3DS: los de la Wii U los hace herramientas/hd720/videos.py. Uso: python sonido_videos.py <carpeta de hk3ds/tools> <romfs>"""
import sys, os, subprocess
sys.path.insert(0, sys.argv[1]); R = sys.argv[2]
import build_video as V
os.makedirs(f'{R}/video', exist_ok=True); os.makedirs(f'{R}/music', exist_ok=True); refs = V.ref_assets()
if not refs: raise SystemExit('esta copia del juego no trae los videos (ex/VideoClip)')
for n, (clip, snd) in sorted(refs.items()):
    s = snd or (clip if V.has_audio(clip) else None); o = f'{R}/music/video_{n}.ogg'
    if s:
        subprocess.run([V.ffmpeg(), '-v', 'error', '-y', '-i', s, '-vn', '-ac', '2', '-ar', str(V.AUDIO_RATE), '-c:a', 'libvorbis', '-q:a', '3', o + '.tmp.ogg'], check=True); os.replace(o + '.tmp.ogg', o)
    elif os.path.exists(o): os.remove(o)
    print(n, 'con sonido' if s else 'sin sonido', flush=True)
with open(f'{R}/video/videos.txt', 'w', encoding='utf-8', newline='\n') as f:
    for sala, ns in V.scene_videos(sorted(refs)): f.write(sala + ' ' + ' '.join(ns) + '\n')

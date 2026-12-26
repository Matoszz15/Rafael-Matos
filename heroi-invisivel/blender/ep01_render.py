"""
Render do episodio 1 em partes: cada execucao faz quadros por alguns minutos e para; a proxima continua.
  blender -b episodio01/EP01_heroi_invisivel.blend --python blender/ep01_render.py -- --modo previa
  --modo previa  540x960, 16 amostras        --modo final  1080x1920, 48 amostras
  --minutos 9    tempo por execucao          --quadros 1,50,90-120  refaz so estes quadros
  --video        junta os quadros prontos com o som (arquivo de audio do ep 01 na pasta audio) e grava o MP4
"""
import argparse
import glob
import os
import sys
import time

import bpy

ap = argparse.ArgumentParser()
ap.add_argument("--modo", choices=("previa", "final"), default="previa")
ap.add_argument("--minutos", type=float, default=9)
ap.add_argument("--quadros", default="")
ap.add_argument("--fim", type=int, default=0)
ap.add_argument("--video", action="store_true")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
t0 = time.time()
aqui = os.path.dirname(bpy.data.filepath)
pasta = os.path.join(aqui, "quadros_" + a.modo)
os.makedirs(pasta, exist_ok=True)
c = bpy.data.scenes["EP01"]
fim = a.fim or c.frame_end
arq = lambda q: os.path.join(pasta, f"{q:04}.png")
pct, amostras = (50, 16) if a.modo == "previa" else (100, 48)

if a.video:
    falta = [q for q in range(1, fim + 1) if not os.path.exists(arq(q))]
    if falta:
        sys.exit(f"[ERRO] faltam {len(falta)} quadros, o primeiro e o {falta[0]}")
    som = sorted(glob.glob(os.path.join(os.path.dirname(aqui), "audio", "ep*01*audio*")))
    v = bpy.data.scenes.new("VIDEO")
    ed = v.sequence_editor_create()
    st = ed.strips if hasattr(ed, "strips") else ed.sequences
    im = st.new_image("Quadros", arq(1), 2, 1)
    for q in range(2, fim + 1):
        im.elements.append(f"{q:04}.png")
    im.frame_final_duration = fim
    if som:
        st.new_sound("Audio", som[0], 1, 1)
    r = v.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080 * pct // 100, 1920 * pct // 100, 100
    r.fps, v.frame_start, v.frame_end = c.render.fps, 1, fim
    v.view_settings.view_transform = "Standard"          # os quadros ja tem a cor final
    r.use_sequencer = True
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    f = r.ffmpeg
    f.format, f.codec, f.constant_rate_factor = "MPEG4", "H264", "HIGH" if a.modo == "final" else "MEDIUM"
    f.audio_codec, f.audio_bitrate = "AAC", 192
    r.filepath = os.path.join(aqui, f"EP01_{a.modo}.mp4")
    r.use_file_extension = False
    bpy.ops.render.render(animation=True, scene="VIDEO")
    print("[OK] video:", r.filepath, "| som:", som[0] if som else "NENHUM")
    sys.exit(0)

r = c.render
r.resolution_percentage, r.use_overwrite, r.use_persistent_data = pct, True, True
c.eevee.taa_render_samples = amostras
marcas = sorted(c.timeline_markers, key=lambda m: m.frame)
quais = range(1, fim + 1)
if a.quadros:                                            # "1,50,200" ou intervalos "1-130"
    quais = [q for x in a.quadros.split(",") for q in range(int(x.split("-")[0]), int(x.split("-")[-1]) + 1)]
feitos = 0
for q in quais:
    if not a.quadros and os.path.exists(arq(q)):
        continue
    if time.time() - t0 > a.minutos * 60:
        break
    c.frame_set(q)
    c.camera = [m for m in marcas if m.frame <= q][-1].camera
    tmp = arq(q)[:-4] + "_tmp.png"
    r.filepath = tmp
    bpy.ops.render.render(write_still=True, scene="EP01")
    os.replace(tmp, arq(q))                              # so fica com o nome final se terminou
    feitos += 1
prontos = sum(os.path.exists(arq(q)) for q in range(1, fim + 1))
print(f"[OK] {feitos} quadros em {time.time() - t0:.0f} s; prontos {prontos} de {fim}")

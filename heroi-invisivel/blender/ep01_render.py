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

# legendas: (inicio s, fim s, quem fala, texto do roteiro); tempos medidos no audio
LEGENDAS = [
    (0.00, 1.10, "N", "Naquela escola,"), (1.12, 2.95, "N", "ninguém perguntava\no seu nome."),
    (3.25, 5.10, "N", "Perguntavam\na sua posição."),
    (5.55, 6.62, "N", "Quem estava no topo"), (6.64, 7.70, "N", "vestia ouro."),
    (7.92, 8.86, "N", "Quem estava\nembaixo..."), (8.88, 10.25, "N", "nem era visto."),
    (10.50, 12.40, "N", "No topo,\nestava Gabriel."), (12.66, 13.76, "N", "O mais forte."),
    (13.94, 14.92, "N", "O mais rápido."), (15.06, 16.45, "N", "O que nunca errava."),
    (16.54, 17.30, "G", "Próximo!"),
    (17.44, 18.85, "N", "Antes de cada luta,"), (18.90, 20.80, "N", "ele procurava alguém\nna multidão."),
    (21.08, 23.00, "N", "Todos achavam\nque era arrogância."),
    (23.24, 24.30, "N", "E, no último lugar..."), (24.60, 25.65, "N", "estava Ravi."), (25.90, 26.95, "N", "O irmão mais novo."),
    (27.16, 27.96, "R", "Eu..."), (27.98, 29.15, "R", "eu não consigo."),
    (29.45, 30.45, "N", "Ravi travou."), (30.66, 32.42, "N", "E a escola\ninteira riu."),
    (32.54, 33.82, "N", "Mas, naquela noite,"), (33.84, 36.19, "N", "uma luz se acendeu\nna garagem."),
    (36.20, 37.25, "G", "Alguém te viu?"), (37.38, 38.80, "R", "Ninguém nunca\nme vê."),
    (38.90, 39.70, "N", "E ali,"), (39.72, 40.64, "N", "os dois irmãos"), (40.66, 42.40, "N", "guardavam\num segredo."),
]
CORES = {"N": (1, 1, 1, 1), "G": (1, .80, .30, 1), "R": (.55, .85, 1, 1)}   # narrador, Gabriel, Ravi

ap = argparse.ArgumentParser()
ap.add_argument("--modo", choices=("previa", "final"), default="previa")
ap.add_argument("--minutos", type=float, default=9)
ap.add_argument("--quadros", default="")
ap.add_argument("--fim", type=int, default=0)
ap.add_argument("--video", action="store_true")
ap.add_argument("--sem-legendas", action="store_true")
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
    if bpy.app.version < (5, 0, 0) or im.frame_final_duration != fim:
        im.frame_final_duration = fim
    if som:
        so = st.new_sound("Audio", som[0], 1, 1)
        so.volume = 2 ** .5 if so.sound.channels == "MONO" else 1   # mono em estereo perde 3 dB; devolve o volume original
    r = v.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080 * pct // 100, 1920 * pct // 100, 100
    r.fps, v.frame_start, v.frame_end = c.render.fps, 1, fim
    alt = r.resolution_y
    pasta_f = bpy.utils.system_resource("DATAFILES", path="fonts") or ""
    fontes = [f for f in sorted(glob.glob(os.path.join(pasta_f, "Inter*"))) if f.lower().endswith((".ttf", ".otf", ".woff2"))]
    fonte = bpy.data.fonts.load(fontes[0]) if fontes else None
    for n, (t0_, t1_, quem, txt) in enumerate([] if a.sem_legendas else LEGENDAS):
        q0, q1 = round(1 + t0_ * r.fps), min(round(1 + t1_ * r.fps), fim + 1)
        if q1 <= q0:
            continue
        k = dict(length=q1 - q0) if bpy.app.version >= (5, 0, 0) else dict(frame_end=q1)
        t = st.new_effect(f"Legenda_{n:02}", "TEXT", 3, q0, **k)
        t.text, t.font_size, t.use_bold, t.color = txt, alt * .043, True, CORES[quem]
        if fonte:
            t.font = fonte
        t.location, t.wrap_width, t.alignment_x = (.5, .29), 0, "CENTER"   # acima dos botoes dos aplicativos
        t.anchor_x, t.anchor_y = "CENTER", "CENTER"
        t.use_outline, t.outline_color, t.outline_width = True, (.02, .02, .03, 1), .10
        t.use_shadow, t.shadow_color, t.shadow_offset, t.shadow_blur = True, (0, 0, 0, .7), .05, .06
        if 5 < t0_ < 10.3:                               # sobre o painel de nomes: faixa escura atras do texto
            t.use_box, t.box_color, t.box_margin, t.box_roundness = True, (.01, .01, .015, .88), .018, .35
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

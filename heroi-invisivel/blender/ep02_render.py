"""
Render do episodio 2 em partes: cada execucao faz quadros por alguns minutos e para; a proxima continua.
  blender -b episodio02/EP02_eu_vejo_voce.blend --python blender/ep02_render.py -- --modo previa
  --modo previa  540x960, 16 amostras        --modo final  1080x1920, 48 amostras
  --minutos 9    tempo por execucao          --quadros 313,400-420  refaz so estes quadros
  --video        flashback (quadros do ep. 1) + transicao + quadros prontos + som + legendas -> MP4
  --som          grava so a trilha EP02_som.wav
Audios: arquivos dos eps. 01 e 02 na pasta audio. Os efeitos sao sintetizados aqui, sem material de terceiros.
"""
import argparse
import glob
import os
import sys
import time
import wave

import bpy
import numpy as np

FPS, INICIO, FIM = 24, 313, 1524
# flashback: (inicio no ep. 2, inicio no ep. 1, duracao) em segundos
FLASH = [(0.0, 10.30, 1.90), (1.90, 14.95, 1.55), (3.45, 23.15, 2.35), (5.80, 30.68, 1.62), (7.42, 36.13, 2.58)]
# falas: (inicio, fim no audio do ep. 2, deslocamento para o episodio); os mesmos de ep02_episodio.py
FALAS = [(0.00, 1.30, 11.20), (1.66, 5.25, 11.74), (5.45, 8.05, 13.65), (8.20, 11.00, 16.30), (11.20, 13.10, 18.40), (13.22, 15.32, 18.25),
         (15.42, 18.60, 19.44), (18.95, 21.30, 21.82), (21.50, 24.10, 21.88), (24.18, 25.75, 23.60), (25.80, 27.30, 23.83), (27.50, 31.45, 25.30),
         (31.55, 33.90, 26.20), (34.02, 35.24, 26.72)]
# legendas: (inicio s, fim s no audio, deslocamento, quem fala, texto do roteiro)
LEG = [(10.50, 12.18, -10.30, "N", "No topo,\nestava Gabriel."), (15.06, 16.45, -13.05, "N", "O que nunca errava."),
       (23.24, 24.30, -19.70, "N", "E, no último lugar..."), (24.60, 25.45, -19.70, "N", "estava Ravi."), (30.74, 32.26, -24.88, "N", "E a escola\ninteira riu."),
       (36.20, 37.25, -28.71, "G", "Alguém te viu?"), (37.38, 38.68, -28.71, "R", "Ninguém nunca\nme vê."),
       (0.00, 1.40, 11.20, "N", "Ele estava errado."),
       (1.74, 2.72, 11.74, "N", "Naquela manhã,"), (2.80, 5.25, 11.74, "N", "alguém riscou o nome\ndo primeiro lugar."),
       (5.54, 6.80, 13.65, "C", "Responde, Gabriel..."), (6.96, 8.05, 13.65, "C", "quem te ensinou?"),
       (8.30, 9.70, 16.30, "C", "E você,\núltimo lugar?"), (9.86, 11.05, 16.30, "C", "Sabe de alguma\ncoisa?"),
       (11.26, 12.40, 18.40, "R", "Me devolve..."), (12.48, 13.25, 18.40, "R", "por favor."), (13.62, 15.35, 18.25, "C", "Pede pro seu irmão."),
       (15.50, 17.00, 19.44, "N", "Gabriel viu tudo."), (17.38, 18.70, 19.44, "N", "E abaixou os olhos."),
       (19.02, 20.10, 21.82, "C", "Esse chute..."), (20.30, 21.30, 21.82, "C", "é do Gabriel."),
       (21.56, 22.86, 21.88, "C", "Mas foi desenhado..."), (22.94, 24.20, 21.88, "C", "antes da luta."),
       (24.26, 25.80, 23.60, "R", "Por que você\nnão fez nada?"), (25.88, 27.35, 23.83, "G", "Porque tem alguém\nolhando."),
       (27.60, 28.62, 25.30, "N", "Naquela noite,"), (28.70, 31.45, 25.30, "N", "alguém passou um bilhete\npor baixo da porta."),
       (31.68, 32.12, 26.20, "R", "Eu..."), (32.20, 33.00, 26.20, "R", "vejo..."), (33.10, 33.95, 26.20, "R", "você."), (34.12, 35.20, 26.72, "G", "Apaga a luz.")]
CORES = {"N": (1, 1, 1, 1), "G": (1, .80, .30, 1), "R": (.55, .85, 1, 1), "C": (1, .50, .42, 1)}   # narrador, Gabriel, Ravi, Caio

ap = argparse.ArgumentParser()
ap.add_argument("--modo", choices=("previa", "final"), default="previa")
ap.add_argument("--minutos", type=float, default=9)
ap.add_argument("--quadros", default="")
ap.add_argument("--video", action="store_true")
ap.add_argument("--som", action="store_true")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
t0 = time.time()
aqui = os.path.dirname(bpy.data.filepath)
raiz = os.path.dirname(aqui)
pasta = os.path.join(aqui, "quadros_" + a.modo)
os.makedirs(pasta, exist_ok=True)
arq = lambda q: os.path.join(pasta, f"{q:04}.png")
pct, amostras = (50, 16) if a.modo == "previa" else (100, 48)


def acha_audio(n):
    fs = [f for f in sorted(glob.glob(os.path.join(raiz, "audio", "*"))) if f.lower().endswith((".mp3", ".mpeg", ".wav", ".m4a"))]
    fs = [f for f in fs if any(k in os.path.basename(f).lower() for k in (f"ep {n:02}", f"ep{n:02}", f"ep_{n:02}", f"ep {n} ", f"episodio {n}", f"episodio {n:02}"))]
    if not fs:
        sys.exit(f"[ERRO] nao achei o audio do ep. {n:02} na pasta audio")
    return fs[0]


# ================================================================== TRILHA
SR = 48000


def trilha(destino):
    import aud
    g = np.random.default_rng(7)
    N = round(FIM / FPS * SR)
    voz, fx = np.zeros(N), np.zeros(N)

    def le(n):
        s = aud.Sound.file(acha_audio(n))
        d, r = np.asarray(s.data(), float), s.specs[0]
        d = d.mean(1) if d.ndim > 1 else d
        return np.interp(np.arange(int(len(d) * SR / r)) * r / SR, np.arange(len(d)), d)

    def poe(alvo, x, t, v=1.0):
        i = round(t * SR)
        x = x[max(0, -i):N - i]
        alvo[max(0, i):max(0, i) + len(x)] += x * v

    def corta(x, t0_, t1_):
        y = x[round(t0_ * SR):round(t1_ * SR)].copy()
        k = min(len(y) // 2, int(.018 * SR))             # entrada e saida suaves: sem estalos
        y[:k] *= np.linspace(0, 1, k)
        y[-k:] *= np.linspace(1, 0, k)
        return y

    t = lambda d: np.arange(int(d * SR)) / SR

    def suave(x, fc):                                    # passa-baixa por FFT
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(len(x), 1 / SR)
        return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 6), len(x))

    def impacto(d=1.6, f0=95, f1=34):
        x = t(d)
        fase = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-x * 14)) / SR
        return np.sin(fase) * np.exp(-x * 3.2) + suave(g.normal(size=len(x)), 900) * np.exp(-x * 30) * 1.2

    def grave(d, fs=(41, 61.5, 82.6)):
        x = t(d)
        y = sum(np.sin(2 * np.pi * f * x + i) * (1 + .5 * np.sin(2 * np.pi * (.13 + .05 * i) * x)) / (i + 1) for i, f in enumerate(fs))
        y += suave(g.normal(size=len(x)), 160) * 2.5
        k = np.minimum(1, np.minimum(x / 1.2, (d - x) / .6))
        return y * k / 3

    v1, v2 = le(1), le(2)
    for ini, de, dur in FLASH:
        poe(voz, corta(v1, de, de + dur), ini)
    for t0_, t1_, d in FALAS:
        poe(voz, corta(v2, t0_, t1_), t0_ + d)
    for i, (ini, _, _) in enumerate(FLASH):
        poe(fx, impacto(1.1), ini, .20 if i else .12)
    x = t(1.4)                                           # subida que e cortada no preto
    poe(fx, suave(g.normal(size=len(x)), 2600) * (x / 1.4) ** 3, 8.6, .22)
    poe(fx, impacto(1.4, 70, 28), 10.0, .30)
    poe(fx, impacto(2.4, 110, 30), 13.0, .42)            # a frase vermelha aparece
    poe(fx, grave(11.0), 13.0, .055)
    poe(fx, impacto(1.4), 23.3, .22)                     # Caio percebe o olhar
    x = t(.35)                                           # empurrao e queda do caderno
    poe(fx, suave(g.normal(size=len(x)), 420) * np.exp(-x * 16), 27.45, 1.1)
    for q, v in ((28.36, 1.0), (28.48, .45)):
        poe(fx, (suave(g.normal(size=len(x)), 1500) * np.exp(-x * 34) + .5 * np.sin(2 * np.pi * 120 * x) * np.exp(-x * 28)), q, .42 * v)
    poe(fx, grave(5.0, (36, 54, 73)), 34.7, .07)
    poe(fx, impacto(1.8, 60, 26), 38.3, .26)             # o vulto na torre
    for q in (39.65, 40.25):                             # folhas do caderno
        x = t(.42)
        poe(fx, (g.normal(size=len(x)) - suave(g.normal(size=len(x)), 1800)) * np.sin(np.pi * x / .42) ** 2, q, .016)
    poe(fx, grave(4.2, (38, 57, 80)), 43.2, .07)
    poe(fx, impacto(1.8, 60, 26), 46.3, .28)
    for q in (51.55, 51.98, 52.41):                      # tres batidas na porta de metal
        x = t(.5)
        b = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * k) * w for f, k, w in ((92, 17, 1), (171, 24, .55), (388, 34, .22), (640, 45, .10)))
        poe(fx, b + suave(g.normal(size=len(x)), 1200) * np.exp(-x * 70) * .8, q, .50)
    poe(fx, grave(9.2, (35, 52, 70)), 52.6, .075)
    x = t(.62)                                           # papel no cimento
    poe(fx, (g.normal(size=len(x)) - suave(g.normal(size=len(x)), 1500)) * np.sin(np.pi * x / .62), 54.95, .022)
    x = t(.05)
    poe(fx, g.normal(size=len(x)) * np.exp(-x * 160), 62.0, .22)      # estalo do interruptor
    poe(fx, impacto(1.4, 60, 25), 62.03, .34)
    fx *= .62                                            # os efeitos ficam abaixo da voz
    y = voz + fx
    y *= min(1, .89 / np.abs(y).max())
    pcm = (np.repeat(y[:, None], 2, 1) * 32767).astype("<i2")
    with wave.open(destino, "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    db = lambda z: 20 * np.log10(np.abs(z).max() + 1e-9)
    print(f"[OK] som: {destino} | {N / SR:.2f} s | pico voz {db(voz):.1f} dB, efeitos {db(fx):.1f} dB, total {db(y):.1f} dB")


wav = os.path.join(aqui, "EP02_som.wav")
if a.som:
    trilha(wav)
    sys.exit(0)
if a.video:
    falta = [q for q in range(INICIO, FIM + 1) if not os.path.exists(arq(q))]
    ep1 = os.path.join(raiz, "episodio01", "quadros_final")
    trechos = [(round(i * FPS) + 1, [round(d * FPS) + 1 + k for k in range(round((i + n) * FPS) - round(i * FPS))]) for i, d, n in FLASH]
    falta += [q for _, qs in trechos for q in qs if not os.path.exists(os.path.join(ep1, f"{q:04}.png"))]
    if falta:
        sys.exit(f"[ERRO] faltam {len(falta)} quadros, o primeiro e o {falta[0]}")
    trilha(wav)
    v = bpy.data.scenes.new("VIDEO")
    r = v.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080 * pct // 100, 1920 * pct // 100, 100
    r.fps, v.frame_start, v.frame_end = FPS, 1, FIM
    ed = v.sequence_editor_create()
    st = ed.strips if hasattr(ed, "strips") else ed.sequences
    alt = r.resolution_y

    def imagens(nome, dir_, qs, canal, onde, escala):
        im = st.new_image(nome, os.path.join(dir_, f"{qs[0]:04}.png"), canal, onde, fit_method="ORIGINAL")
        for q in qs[1:]:
            im.elements.append(f"{q:04}.png")
        if im.frame_final_duration != len(qs):
            im.frame_final_duration = len(qs)
        im.transform.scale_x = im.transform.scale_y = escala
        return im

    k5 = bpy.app.version >= (5, 0, 0)
    for i, (onde, qs) in enumerate(trechos):             # cortes secos com leve aproximacao e um clarao curto
        im = imagens(f"Flash_{i}", ep1, qs, 2, onde, pct / 100)
        im.color_saturation = .72
        for q, z in ((onde, 1.0), (onde + len(qs), 1.07)):
            for p in ("scale_x", "scale_y"):
                setattr(im.transform, p, pct / 100 * z)
                im.transform.keyframe_insert(p, frame=q)
        cl = st.new_effect(f"Clarao_{i}", "COLOR", 4, onde, **(dict(length=4) if k5 else dict(frame_end=onde + 4)))
        cl.color, cl.blend_type = (1, .95, .88), "ALPHA_OVER"
        for q, z in ((onde, .75 if i else 1), (onde + 4, 0)):
            cl.blend_alpha = z
            cl.keyframe_insert("blend_alpha", frame=q)
    imagens("Quadros", pasta, list(range(INICIO, FIM + 1)), 2, INICIO, 1)
    st.new_sound("Som", wav, 1, 1)
    pasta_f = bpy.utils.system_resource("DATAFILES", path="fonts") or ""
    fontes = [f for f in sorted(glob.glob(os.path.join(pasta_f, "Inter*"))) if f.lower().endswith((".ttf", ".otf", ".woff2"))]
    fonte = bpy.data.fonts.load(fontes[0]) if fontes else None
    for n, (t0_, t1_, d, quem, txt) in enumerate(LEG):
        q0, q1 = round(1 + (t0_ + d) * FPS), min(round(1 + (t1_ + d) * FPS), FIM + 1)
        t = st.new_effect(f"Legenda_{n:02}", "TEXT", 5, q0, **(dict(length=q1 - q0) if k5 else dict(frame_end=q1)))
        t.text, t.font_size, t.use_bold, t.color = txt, alt * .043, True, CORES[quem]
        if fonte:
            t.font = fonte
        t.location, t.wrap_width, t.alignment_x = (.5, .29), 0, "CENTER"   # acima dos botoes dos aplicativos
        t.anchor_x, t.anchor_y = "CENTER", "CENTER"
        t.use_outline, t.outline_color, t.outline_width = True, (.02, .02, .03, 1), .10
        t.use_shadow, t.shadow_color, t.shadow_offset, t.shadow_blur = True, (0, 0, 0, .7), .05, .06
        if 13 < t0_ + d < 19:                            # sobre o painel de nomes: faixa escura atras do texto
            t.use_box, t.box_color, t.box_margin, t.box_roundness = True, (.01, .01, .015, .88), .018, .35
    v.view_settings.view_transform = "Standard"          # os quadros ja tem a cor final
    r.use_sequencer = True
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    f = r.ffmpeg
    f.format, f.codec, f.constant_rate_factor = "MPEG4", "H264", "HIGH" if a.modo == "final" else "MEDIUM"
    f.audio_codec, f.audio_bitrate = "AAC", 192
    r.filepath, r.use_file_extension = os.path.join(aqui, f"EP02_{a.modo}.mp4"), False
    bpy.ops.render.render(animation=True, scene="VIDEO")
    print("[OK] video:", r.filepath)
    sys.exit(0)

c = bpy.data.scenes["EP02"]
r = c.render
r.resolution_percentage, r.use_overwrite, r.use_persistent_data = pct, True, True
c.eevee.taa_render_samples = amostras
marcas = sorted(c.timeline_markers, key=lambda m: m.frame)
quais = range(INICIO, FIM + 1)
if a.quadros:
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
    bpy.ops.render.render(write_still=True, scene="EP02")
    os.replace(tmp, arq(q))                              # so fica com o nome final se terminou
    feitos += 1
prontos = sum(os.path.exists(arq(q)) for q in range(INICIO, FIM + 1))
print(f"[OK] {feitos} quadros em {time.time() - t0:.0f} s; prontos {prontos} de {FIM - INICIO + 1}")

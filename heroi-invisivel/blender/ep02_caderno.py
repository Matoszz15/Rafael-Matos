"""
O HEROI INVISIVEL - Ep. 2: CADERNO DO RAVI, Blender 5.x

  blender -b --factory-startup --python blender/ep02_caderno.py

Cria caderno/Caderno_do_Ravi.blend com a colecao CADERNO (desenhos embutidos).
Para usar numa cena: File > Append > Collection > CADERNO.

Mova e gire pelo objeto CADERNO. Nele ha tres controles animaveis (0 a 1):
  abre     0 fechado, 1 aberto
  folha1   vira a primeira folha (Guarda/Soco  -> Pes/Olhar antes)
  folha2   vira a segunda folha  (Pes/Olhar antes -> pagina do CHUTE)
O arquivo tem um teste nos quadros 1 a 120. Medidas em metros (A5).
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "caderno")
LARG, ALT = .148, .210                 # pagina
CAPA, ABA = .0022, .0035               # espessura da capa e sobra em volta
E_ESQ, E_DIR = .0050, .0060            # espessura dos dois blocos de folhas
PIVO = (2 * CAPA + E_ESQ + E_DIR) / 2
PASSOS = 12                            # formas intermediarias de cada giro

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
cena = bpy.context.scene
cena.name = "CADERNO"
col = bpy.data.collections.new("CADERNO")
cena.collection.children.link(col)
raiz = bpy.data.objects.new("CADERNO", None)
raiz.empty_display_size = .12
col.objects.link(raiz)
for nome, v, dica in (("abre", 1.0, "0 fechado, 1 aberto"), ("folha1", 1.0, "vira a primeira folha"),
                      ("folha2", 1.0, "vira a segunda folha")):
    raiz[nome] = v
    raiz.id_properties_ui(nome).update(min=0, max=1, soft_min=0, soft_max=1, description=dica)


def suave(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ materiais
def material(nome, cor=(1, 1, 1), rug=.8, imagem=None, linhas=False):
    m = bpy.data.materials.new(f"Caderno_{nome}")
    if hasattr(m, "use_nodes") and not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*cor, 1)
    p.inputs["Roughness"].default_value = rug
    p.inputs["Specular IOR Level"].default_value = .25
    if imagem:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(PASTA, imagem))
        t.image.pack()
        t.extension = "EXTEND"
        nt.links.new(t.outputs[0], p.inputs["Base Color"])
    if linhas:                                           # bordas das folhas empilhadas
        c, s = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeSeparateXYZ")
        n, r = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
        k = nt.nodes.new("ShaderNodeCombineXYZ")
        f = nt.nodes.new("ShaderNodeMath")
        f.operation, f.inputs[1].default_value = "MULTIPLY", 60
        n.inputs["Scale"].default_value = 1
        nt.links.new(c.outputs[0], s.inputs[0])
        nt.links.new(s.outputs[1], f.inputs[0])
        nt.links.new(f.outputs[0], k.inputs[1])
        nt.links.new(k.outputs[0], n.inputs["Vector"])
        nt.links.new(n.outputs[0], r.inputs[0])
        e = r.color_ramp.elements
        e[0].position, e[0].color = .35, (.45, .40, .31, 1)
        e[1].position, e[1].color = .62, (.80, .75, .63, 1)
        nt.links.new(r.outputs[0], p.inputs["Base Color"])
    return m


PAG = [material(f"Pagina_{i}", imagem=f"pagina_{i}.jpg", rug=.9) for i in range(6)]
M_BORDA = material("Bordas", linhas=True, rug=.9)
M_CAPA = material("Capa", imagem="capa.jpg", rug=.62)
M_TECIDO = material("Tecido", (.026, .036, .072), .7)
M_GUARDA = material("Folha_de_guarda", (.55, .50, .40), .9)


# ------------------------------------------------------------------ geometria
def perfil(x, esp):
    """Altura das folhas: mergulha junto da costura, como num caderno de verdade."""
    return esp * (.30 + .70 * suave(x, -.002, .020)) + .0012 * np.exp(-((x - .030) / .018) ** 2)


NX, NY = 40, 24
XS = np.linspace(0, 1, NX) ** 1.35 * LARG
YS = np.linspace(-ALT / 2, ALT / 2, NY)


def giro(P, a):
    """Gira em torno da lombada (0 = lado direito, pi = lado esquerdo)."""
    x, z = P[:, 0], P[:, 2] - PIVO
    return np.c_[x * math.cos(a) - z * math.sin(a), P[:, 1], PIVO + x * math.sin(a) + z * math.cos(a)]


def objeto(nome, formas, faces, mats, idx, uv, exprs):
    """formas[0] = repouso; as demais entram por drivers que so usam expressao simples."""
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(p) for p in formas[0]], [], faces)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", idx)
    ul = me.uv_layers.new(name="UVMap")
    ul.data.foreach_set("uv", np.array(uv, float).ravel())
    o = bpy.data.objects.new(nome, me)
    o.parent = raiz
    col.objects.link(o)
    if len(formas) > 1:
        o.shape_key_add(name="0", from_mix=False)
        n = len(formas) - 1
        for k in range(1, n + 1):
            s = o.shape_key_add(name=str(k), from_mix=False)
            s.data.foreach_set("co", np.asarray(formas[k], np.float32).ravel())
            d = s.driver_add("value").driver
            d.type = "SCRIPTED"
            for i, prop in enumerate(exprs):
                v = d.variables.new()
                v.name = "ab"[i]
                v.targets[0].id = raiz
                v.targets[0].data_path = f'["{prop}"]'
            d.expression = f"max(0,1-abs({'*'.join('ab'[:len(exprs)])}*{n}-{k}))"
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(35))
    return o


def chapa(cima, baixo, m_cima, m_baixo, m_lado, espelha=False):
    """Fecha um solido entre duas superficies em grade NX x NY."""
    n = NX * NY
    F, I, U = [], [], []
    g = lambda i, j: j * NX + i
    u = lambda i: i / 1.0
    X = XS / LARG
    Y = np.linspace(0, 1, NY)
    for j in range(NY - 1):
        for i in range(NX - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            F.append([g(*p) for p in q]); I.append(0)
            U += [(X[a], Y[b]) for a, b in q]
            r = q[::-1]
            F.append([n + g(*p) for p in r]); I.append(1)
            U += [(1 - X[a], Y[b]) for a, b in r]        # verso: espelhado na horizontal
    borda = ([(i, 0) for i in range(NX)] + [(NX - 1, j) for j in range(1, NY)]
             + [(i, NY - 1) for i in range(NX - 2, -1, -1)] + [(0, j) for j in range(NY - 2, 0, -1)])
    for a, b in zip(borda, borda[1:] + borda[:1]):
        F.append([g(*b), g(*a), n + g(*a), n + g(*b)]); I.append(2)
        U += [(0, 1), (1, 1), (1, 0), (0, 0)]
    return F, [m_cima, m_baixo, m_lado], I, U


def grade(fz):
    X, Y = np.meshgrid(XS, YS)
    return np.c_[X.ravel(), Y.ravel(), fz(X.ravel())]


# bloco da direita (parado) e da esquerda (gira com a capa)
topo_d = grade(lambda x: CAPA + perfil(x, E_DIR))
base_d = grade(lambda x: np.full_like(x, CAPA))
objeto("Caderno_Bloco_Direito", [np.r_[topo_d, base_d]], *chapa(0, 0, PAG[5], M_GUARDA, M_BORDA), [])
fundo_e = grade(lambda x: np.full_like(x, 2 * PIVO - CAPA))      # encosta na capa da frente
face_e = grade(lambda x: 2 * PIVO - CAPA - perfil(x, E_ESQ))     # pagina 0, virada para baixo quando fechado
A = [math.pi * k / PASSOS for k in range(PASSOS + 1)]
B = np.r_[fundo_e, face_e]
objeto("Caderno_Bloco_Esquerdo", [giro(B, a) for a in A], *chapa(0, 0, M_GUARDA, PAG[0], M_BORDA), ["abre"])


def folha(t, sobe):
    """Folha solta: a raiz sai primeiro e a ponta vem atrasada, com curva de papel."""
    s = np.linspace(0, LARG - .0012, 400)
    atraso = .42
    a = math.pi * suave(t * (1 + atraso) - atraso * s / LARG, 0, 1)
    ds = s[1] - s[0]
    x = np.r_[0, np.cumsum(np.cos(a[:-1]) * ds)]
    z = np.r_[0, np.cumsum(np.sin(a[:-1]) * ds)]
    alto = CAPA + (1 - t) * perfil(s, E_DIR) + t * perfil(s, E_ESQ)
    X = np.interp(XS, s, x)
    Z = np.interp(XS, s, z + alto)
    n = np.c_[np.interp(XS, s, -np.sin(a)), np.interp(XS, s, np.cos(a))]
    out = []
    # 'sobe' separa as folhas nos dois montes sem que uma atravesse a outra
    d, e = sobe
    base = (1 - t) * d + t * e
    for h in (.00007, -.00007):
        px = np.tile(X + n[:, 0] * h, NY)
        pz = np.tile(Z + n[:, 1] * h + base, NY)
        out.append(np.c_[px, np.repeat(YS * .996, NX), pz])
    return np.r_[tuple(out)]


T = [k / PASSOS for k in range(PASSOS + 1)]
objeto("Caderno_Folha_1", [folha(t, (.0008, .0004)) for t in T], *chapa(0, 0, PAG[1], PAG[2], M_BORDA), ["folha1", "abre"])
objeto("Caderno_Folha_2", [folha(t, (.0004, .0008)) for t in T], *chapa(0, 0, PAG[3], PAG[4], M_BORDA), ["folha2", "abre"])


def capa(z0, z1, frente):
    """Capa dura com cantos arredondados."""
    r, x0, x1, y = .006, .0012, LARG + ABA, ALT / 2 + ABA
    P = [(x0, -y)] + [(x1 - r + r * math.sin(t), -y + r - r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 8)]
    P += [(x1 - r + r * math.cos(t), y - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 8)] + [(x0, y)]
    P, n = np.array(P), len(P)
    c = .0005                                            # quina levemente chanfrada
    m = P.mean(0)
    Q = m + (P - m) * (1 - c / np.abs(P - m).max(0))
    V = np.r_[np.c_[Q, np.full(n, z0)], np.c_[P, np.full(n, z0 + c)], np.c_[P, np.full(n, z1 - c)], np.c_[Q, np.full(n, z1)]]
    F = [list(range(n))[::-1], list(range(3 * n, 4 * n))]
    I = [1, 0] if frente else [0, 1]
    uv = lambda p: ((p[0] - x0) / (x1 - x0), (p[1] + y) / (2 * y))
    U = [uv(V[i]) for i in F[0]] + [uv(V[i]) for i in F[1]]
    for k in range(3):
        for i in range(n):
            j = (i + 1) % n
            f = [k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i]
            F.append(f); I.append(2); U += [(0, 0)] * 4
    return V, F, I, U


V, F, I, U = capa(0, CAPA, False)
objeto("Caderno_Capa_Tras", [V], F, [M_TECIDO, M_GUARDA, M_TECIDO], I, U, [])
V, F, I, U = capa(2 * PIVO - CAPA, 2 * PIVO, True)
objeto("Caderno_Capa_Frente", [giro(V, a) for a in A], F, [M_CAPA, M_GUARDA, M_TECIDO], I, U, ["abre"])


def lombada(t):
    """Fechado: em pe na lateral. Aberto: deitada embaixo da costura."""
    a = math.pi / 2 * (1 - t)
    cx, cz = -.0010 * (1 - t), PIVO * (1 - t) + .0004 * t
    m = PIVO + .0004 * (1 - t)
    P = []
    for y in (-ALT / 2 - ABA, ALT / 2 + ABA):
        for s, h in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            u, v = s * m, h * (.0011 * (1 - t) + .0003 * t)
            P.append((cx + u * math.cos(a) - v * math.sin(a), y, cz + u * math.sin(a) + v * math.cos(a)))
    return np.array(P)


F = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(k, k + 4, (k + 1) % 4 + 4, (k + 1) % 4) for k in range(4)]
objeto("Caderno_Lombada", [lombada(t) for t in T], F, [M_TECIDO], [0] * 6, [(0, 0)] * 24, ["abre"])

# ------------------------------------------------------------------ teste: abre, vira duas folhas e para no chute
for nome, q in (("abre", ((1, 0), (10, 0), (34, 1))), ("folha1", ((1, 0), (42, 0), (62, 1))),
                ("folha2", ((1, 0), (68, 0), (90, 1)))):
    for f, v in q:
        raiz[nome] = float(v)
        raiz.keyframe_insert(f'["{nome}"]', frame=f)
raiz.animation_data.action.name = "Teste_Caderno"

# estudio simples, fora da colecao
est = bpy.data.collections.new("CADERNO_Estudio")
cena.collection.children.link(est)
me = bpy.data.meshes.new("Mesa")
me.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)])
me.materials.append(material("Mesa", (.075, .050, .036), .55))
est.objects.link(bpy.data.objects.new("Mesa", me))


def poe(nome, dado, loc, alvo):
    o = bpy.data.objects.new(nome, dado)
    o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    est.objects.link(o)
    return o


for nome, loc, en, tam, cor in (("Luz_Principal", (-.55, .45, .75), 16, .35, (1, .90, .76)),
                                ("Luz_Fria", (.8, -.3, .5), 6, .6, (.62, .76, 1))):
    d = bpy.data.lights.new(nome, "AREA")
    d.energy, d.size, d.color = en, tam, cor
    poe(nome, d, loc, (0, 0, 0))
for nome, loc, alvo, lente in (("CAM_Caderno", (.05, -.44, .62), (0, -.005, 0), 42),
                               ("CAM_Chute", (.090, -.17, .40), (.076, .004, .005), 50)):
    d = bpy.data.cameras.new(nome)
    d.lens, d.clip_start = lente, .01
    o = poe(nome, d, loc, alvo)
    cena.timeline_markers.new(nome, frame=1 if nome == "CAM_Caderno" else 100).camera = o
cena.camera = bpy.data.objects["CAM_Caderno"]
w = bpy.data.worlds.new("Caderno_Mundo")
if not w.node_tree:
    w.use_nodes = True
b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
b.inputs[0].default_value, b.inputs[1].default_value = (.20, .26, .40, 1), .25
cena.world = w
r = cena.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.fps = 1080, 1920, 24
cena.eevee.taa_render_samples = 64
if hasattr(cena.eevee, "use_raytracing"):
    cena.eevee.use_raytracing = True
cena.view_settings.view_transform = "AgX"
cena.view_settings.look = "AgX - Medium High Contrast"
cena.frame_start, cena.frame_end = 1, 120
cena.frame_set(1)
arq = os.path.join(PASTA, "Caderno_do_Ravi.blend")
bpy.ops.wm.save_as_mainfile(filepath=arq, compress=True)
print("[OK] CADERNO pronto:", len(col.objects), "objetos ->", arq)

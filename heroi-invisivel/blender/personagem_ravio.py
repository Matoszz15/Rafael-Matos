"""
O HEROI INVISIVEL - Personagem RAVIO (modelo 3D em A-Pose), Blender 4.x / 5.x

COMO USAR: Blender > aba Scripting > Open > este arquivo > Run Script.
Espere terminar (a janela parece travada enquanto calcula).
O script cria a cena RAVIO e nao apaga nada do arquivo aberto.

Cameras: mude o quadro da timeline -> 1 frente, 2 lateral, 3 tres quartos,
4 costas, 5 rosto. Numpad 0 olha pela camera; F12 renderiza.
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ------------------------------------------------------------------ ajustes
CENA = "RAVIO"
QUALIDADE = 1.0        # 1 = final; 1.6 = rascunho mais rapido e leve
SALVAR_BLEND = True    # salva uma copia em ARQUIVO
ARQUIVO = os.path.join(os.path.expanduser("~"), "Ravio_personagem.blend")

COR = {
    "pele": (.60, .325, .20), "cabelo": (.012, .013, .019),
    "branco": (.80, .81, .84), "preto": (.016, .017, .022),
    "calca": (.021, .022, .028), "couro": (.014, .014, .017),
}
rng = random.Random(11)


# ================================================================== CENA
def limpar():
    velha = bpy.data.scenes.get(CENA)
    if not velha:
        return
    if len(bpy.data.scenes) == 1:
        bpy.data.scenes.new("Scene")
    for o in list(velha.collection.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(velha.collection.children_recursive):
        bpy.data.collections.remove(c)
    bpy.data.scenes.remove(velha)


limpar()
cena = bpy.data.scenes.new(CENA)
if bpy.context.window:
    bpy.context.window.scene = cena
COL = {}
raiz = bpy.data.collections.new("RAVIO_Personagem")
cena.collection.children.link(raiz)
for n in ("Corpo", "Rosto", "Cabelo", "Uniforme", "Calcados"):
    COL[n] = bpy.data.collections.new(f"RAVIO_{n}")
    raiz.children.link(COL[n])
COL["Estudio"] = bpy.data.collections.new("RAVIO_Estudio")
cena.collection.children.link(COL["Estudio"])
RAIZ = bpy.data.objects.new("RAVIO", None)
RAIZ.empty_display_size = .3
raiz.objects.link(RAIZ)


def para_fora(nome, V, F):
    lado = -1 if nome.endswith("_D") else 1
    eixo = (.101 * lado if nome.startswith("Bota") else 0, .03)
    if nome.startswith("Unhas"):
        eixo = (PULSO[0] * lado * .8, 0)
    saida = []
    for f in F:
        q = V[list(f)]
        n = np.cross(q[1] - q[0], q[2] - q[0]) + (np.cross(q[2] - q[0], q[3] - q[0]) if len(f) > 3 else 0)
        c = q.mean(0)
        d = np.array((c[0] - eixo[0], c[1] - eixo[1], 0))
        if nome.startswith(("Olho", "Cilios", "Palpebra", "Sobrancelha", "Boca", "Emblema", "Cinto")):
            d = np.array((0, -1, 0))
        saida.append(tuple(f) if n @ d >= 0 else tuple(f)[::-1])
    return saida


def objeto(nome, V, F, mats, col, indice=None, sub=0, solido=0, liso=True, uv=None, cor=None):
    V = np.asarray(V, float)
    if nome.startswith(("Olho", "Cilios", "Palpebra", "Sobrancelha", "Orelha", "Boca", "Emblema",
                        "Jaqueta_Detalhes", "Gola", "Cinto_Pontas", "Bota_Faixa", "Unhas")) and nome != "Gola_Filete":
        F = para_fora(nome, V, F)                        # pecas abertas: normal para fora
    me = bpy.data.meshes.new(nome)
    me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(map(int, f)) for f in F])
    for m in mats:
        me.materials.append(MAT[m])
    if indice is not None:
        me.polygons.foreach_set("material_index", np.asarray(indice, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), liso))
    laco = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", laco)
    if uv is not None:
        me.uv_layers.new(name="UV").data.foreach_set("uv", np.asarray(uv, np.float32)[laco].ravel())
    if cor is not None:
        a = me.color_attributes.new("Pintura", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[cor, np.ones(len(cor))].astype(np.float32).ravel())
    me.validate()
    o = bpy.data.objects.new(nome, me)
    COL[col].objects.link(o)
    o.parent = RAIZ
    if solido:
        s = o.modifiers.new("Espessura", "SOLIDIFY")
        s.thickness, s.offset = solido, 1
    if sub:
        s = o.modifiers.new("Suavizar", "SUBSURF")
        s.levels = s.render_levels = sub
    return o


# ================================================================== MATERIAIS
MAT = {}


def material(nome, cor, rug=.5, metal=0, **extra):
    m = bpy.data.materials.new(f"Ravio_{nome}")
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*cor, 1)
    p.inputs["Roughness"].default_value = rug
    p.inputs["Metallic"].default_value = metal
    for k, v in extra.items():
        p.inputs[k.replace("_", " ")].default_value = v
    m.diffuse_color = (*cor, 1)
    MAT[nome] = m
    return m.node_tree, p


def relevo(nt, p, tipo, escala, forca, vetor="Object", dist=.001):
    n, l = nt.nodes, nt.links
    co, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = escala
    t = n.new(tipo)
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = forca, dist
    l.new(co.outputs[vetor], mp.inputs[0])
    l.new(mp.outputs[0], t.inputs["Vector"])
    l.new(t.outputs[0], b.inputs["Height"])
    l.new(b.outputs[0], p.inputs["Normal"])
    return t


def materiais():
    sss = dict(Subsurface_Weight=.18, Subsurface_Scale=.012)
    nt, p = material("pele", COR["pele"], .52, **sss)
    p.inputs["Subsurface Radius"].default_value = (1, .35, .2)
    nt, p = material("rosto", COR["pele"], .55, **sss)
    p.inputs["Subsurface Radius"].default_value = (1, .35, .2)
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Pintura"
    nt.links.new(a.outputs[0], p.inputs["Base Color"])
    nt, p = material("cabelo", COR["cabelo"], .56, Specular_IOR_Level=.26)
    relevo(nt, p, "ShaderNodeTexNoise", (7, .7, 1), .16, "UV", .0012)
    nt, p = material("branco", COR["branco"], .78, Sheen_Weight=.15)
    relevo(nt, p, "ShaderNodeTexNoise", (900, 900, 900), .18, dist=.0004)
    nt, p = material("preto", COR["preto"], .62, Sheen_Weight=.12)
    relevo(nt, p, "ShaderNodeTexNoise", (900, 900, 900), .18, dist=.0004)
    nt, p = material("calca", COR["calca"], .8, Sheen_Weight=.2)
    relevo(nt, p, "ShaderNodeTexNoise", (800, 800, 800), .2, dist=.0004)
    nt, p = material("couro", COR["couro"], .38, Coat_Weight=.15)
    relevo(nt, p, "ShaderNodeTexVoronoi", (260, 260, 260), .12, dist=.0004)
    material("borracha", (.78, .78, .80), .6)
    material("cinto", (.012, .012, .015), .5, Sheen_Weight=.2)
    material("costura", (.42, .43, .47), .9)
    material("prata", (.72, .74, .78), .25, 1)
    material("ouro", (.95, .62, .18), .28, 1)
    material("cilio", (.012, .010, .012), .6)
    material("dobra", (.30, .13, .085), .7)
    material("boca", (.16, .035, .035), .6)
    material("unha", (.78, .50, .39), .3)
    material("esclera", (.86, .87, .90), .35, Emission_Color=(.8, .85, .95, 1),
             Emission_Strength=.05)
    material("brilho", (1, 1, 1), .2, Emission_Color=(1, 1, 1, 1), Emission_Strength=1.6)
    # iris: borda escura, fundo castanho que clareia embaixo e pupila
    nt, p = material("iris", (.1, .05, .03), .4, Specular_IOR_Level=.2)
    n, l = nt.nodes, nt.links
    uv, sep = n.new("ShaderNodeUVMap"), n.new("ShaderNodeSeparateXYZ")
    vm = n.new("ShaderNodeVectorMath")
    vm.operation = "LENGTH"
    r1, r2, mx = (n.new(t) for t in ("ShaderNodeValToRGB", "ShaderNodeValToRGB", "ShaderNodeMixRGB"))
    ce = n.new("ShaderNodeMapping")
    ce.inputs["Location"].default_value = (-1, -1, 0)
    ce.inputs["Scale"].default_value = (2, 2, 1)
    l.new(uv.outputs[0], ce.inputs[0])
    l.new(ce.outputs[0], vm.inputs[0])
    l.new(uv.outputs[0], sep.inputs[0])
    l.new(sep.outputs["Y"], r1.inputs[0])
    l.new(vm.outputs["Value"], r2.inputs[0])
    e = r1.color_ramp.elements
    e[0].position, e[0].color = .05, (.125, .052, .024, 1)
    e[1].position, e[1].color = .72, (.010, .006, .006, 1)
    r1.color_ramp.elements.new(.38).color = (.060, .024, .014, 1)
    e = r2.color_ramp.elements
    e[0].position, e[0].color = .36, (0, 0, 0, 1)
    e[1].position, e[1].color = .98, (.05, .05, .05, 1)
    r2.color_ramp.elements.new(.44).color = (1, 1, 1, 1)
    r2.color_ramp.elements.new(.80).color = (1, 1, 1, 1)
    mx.blend_type, mx.inputs[0].default_value = "MULTIPLY", 1
    l.new(r1.outputs[0], mx.inputs[1])
    l.new(r2.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], p.inputs["Base Color"])
    l.new(mx.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = .55


materiais()


# ================================================================== GEOMETRIA
def suave(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def gauss(x, c, s):
    return np.exp(-((x - c) / s) ** 2)


def pchip(xs, ys, x):
    """Interpolacao suave que nao ultrapassa os pontos dados."""
    xs, ys, x = np.asarray(xs, float), np.asarray(ys, float), np.asarray(x, float)
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.r_[d[0], np.where(d[:-1] * d[1:] > 0,
                             2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0), d[-1]]
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
    t = np.clip((x - xs[i]) / h[i], 0, 1)
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
            + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


def uniao(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def tubo(P, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip((P - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def superficie(f, lo, hi, v):
    """Transforma um volume matematico em malha de quads (surface nets)."""
    v *= QUALIDADE
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.ceil((hi - lo) / v).astype(int) + 1
    gy, gz = np.meshgrid(np.arange(n[1]), np.arange(n[2]), indexing="ij")
    D = np.empty(n, np.float32)
    for i in range(n[0]):
        P = lo + v * np.c_[np.full(gy.size, i), gy.ravel(), gz.ravel()]
        D[i] = f(P).reshape(n[1], n[2])
    c = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    m = n - 1
    sub = {q: D[q[0]:q[0] + m[0], q[1]:q[1] + m[1], q[2]:q[2] + m[2]] for q in c}
    soma, conta = np.zeros((*m, 3), np.float32), np.zeros(m, np.float32)
    for a in c:
        for e in range(3):
            if a[e]:
                continue
            b = tuple(1 if k == e else a[k] for k in range(3))
            x = (sub[a] < 0) != (sub[b] < 0)
            t = np.where(x, sub[a] / np.where(x, sub[a] - sub[b], 1), 0)
            for k in range(3):
                soma[..., k] += x * (t if k == e else a[k])
            conta += x
    ativa = conta > 0
    idx = np.full(m, -1)
    idx[ativa] = np.arange(ativa.sum())
    V = lo + v * (np.argwhere(ativa) + soma[ativa] / conta[ativa][:, None])
    F = []
    for e in range(3):
        u, w = (e + 1) % 3, (e + 2) % 3
        s0 = [slice(0, None)] * 3
        s1 = [slice(0, None)] * 3
        s0[e], s1[e] = slice(0, -1), slice(1, None)
        A, B = D[tuple(s0)] < 0, D[tuple(s1)] < 0
        q = np.argwhere(A != B)
        q = q[(q[:, u] > 0) & (q[:, w] > 0) & (q[:, u] < m[u]) & (q[:, w] < m[w])]
        dentro = A[tuple(q.T)]
        qs = []
        for du, dw in ((1, 1), (0, 1), (0, 0), (1, 0)):
            r = q.copy()
            r[:, u] -= du
            r[:, w] -= dw
            qs.append(idx[tuple(r.T)])
        qd = np.stack(qs, 1)
        qd[~dentro] = qd[~dentro][:, ::-1]
        F.append(qd)
    F = np.concatenate(F)
    for _ in range(3):                                   # encosta na superficie exata
        d0, h = f(V), v * .25
        G = np.stack([f(V + h * np.eye(3)[k]) - f(V - h * np.eye(3)[k]) for k in range(3)], 1) / (2 * h)
        g2 = np.maximum((G * G).sum(1), .2)
        V = V - np.clip(d0 / g2, -v, v)[:, None] * G
    return V, F


def recorte(V, F, g, v):
    """Alinha os vertices ao limite g=0 para a cor trocar em linha reta."""
    h = 1e-4
    d = g(V)
    G = np.stack([g(V + h * np.eye(3)[k]) - g(V - h * np.eye(3)[k]) for k in range(3)], 1) / (2 * h)
    p = np.abs(d) < v * QUALIDADE * .55
    V = V.copy()
    V[p] -= (d[p] / np.maximum((G[p] ** 2).sum(1), 1e-6))[:, None] * G[p]
    return V, g(V[F].mean(1)) > 0


def espelhar(V, F):
    return np.asarray(V) * (-1, 1, 1), np.asarray(F)[:, ::-1]


def juntar(pecas):
    V, F, n = [], [], 0
    for v, f in pecas:
        V.append(np.asarray(v, float))
        F += [[int(i) + n for i in q] for q in f]
        n += len(v)
    return np.concatenate(V), F


def bvh(V, F):
    return BVHTree.FromPolygons(np.asarray(V).tolist(), [tuple(map(int, f)) for f in F])


def grade(nu, nv, fecha=False):
    q = []
    for j in range(nv - 1):
        for i in range(nu if fecha else nu - 1):
            k = (i + 1) % nu
            q.append((j * nu + i, j * nu + k, (j + 1) * nu + k, (j + 1) * nu + i))
    return q


def raio(arv, o, d, extra=0.0):
    p, n, *_ = arv.ray_cast(Vector(o), Vector(d))
    if p is None:
        p, n, *_ = arv.find_nearest(Vector(o))
    if n.dot(Vector(d)) > 0:
        n = -n
    return np.array(p + n * extra)


def fio(pts, r, lados=8, plano=1.0, normal=None, fecha=False):
    """Tubo/fita ao longo de pontos; r pode variar; plano achata a secao."""
    pts = np.asarray(pts, float)
    n = len(pts)
    r = np.broadcast_to(r, n)
    T = (np.roll(pts, -1, 0) - np.roll(pts, 1, 0)) if fecha else np.gradient(pts, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    N = np.tile((0., 0., 1.), (n, 1)) if normal is None else np.broadcast_to(np.asarray(normal, float), (n, 3))
    B = np.cross(T, N)
    ruim = np.linalg.norm(B, axis=1) < 1e-3
    B[ruim] = np.cross(T[ruim], (0, 1, .1))
    B /= np.linalg.norm(B, axis=1)[:, None]
    N = np.cross(B, T)
    a = np.linspace(0, math.tau, lados, endpoint=False)
    V = (pts[:, None] + (B[:, None] * np.cos(a)[:, None] + N[:, None] * np.sin(a)[:, None] * plano)
         * r[:, None, None]).reshape(-1, 3)
    F = grade(lados, n, True)
    if fecha:
        F += [((n - 1) * lados + i, (n - 1) * lados + (i + 1) % lados, (i + 1) % lados, i) for i in range(lados)]
    else:
        F += [tuple(range(lados))[::-1], tuple((n - 1) * lados + i for i in range(lados))]
    return V, F


# ================================================================== CABECA
# medidas em cm, x = lado, f = para a frente, z a partir do queixo
ESC, QUEIXO, RECUO = .0112, 1.437, .004


def mundo(x, f, z):
    return np.stack([np.asarray(x) * ESC, RECUO - np.asarray(f) * ESC,
                     QUEIXO + np.asarray(z) * ESC], -1)


PERFIL = np.array([   # z, meia largura, frente, tras, ponto mais largo
    (.35, .02, 5.5, 5.46, 5.48), (.00, 1.15, 6.9, 4.2, 5.6), (.40, 1.95, 7.75, 2.7, 5.2),
    (1.2, 2.85, 8.15, 1.1, 4.3), (2.6, 4.15, 8.10, -1.0, 2.8), (4.2, 5.35, 8.25, -3.0, 1.3),
    (6.0, 6.25, 8.42, -5.5, .2), (8.0, 6.90, 8.50, -7.8, -.6), (10., 7.30, 8.65, -9.0, -.8),
    (12.5, 7.60, 8.95, -9.7, -1), (15., 7.65, 8.80, -9.9, -1), (17.5, 7.25, 8.0, -9.5, -1),
    (19.8, 6.20, 6.5, -8.3, -1), (21.8, 4.40, 4.2, -6.2, -1), (23.1, 2.30, 1.6, -3.5, -1),
    (23.5, .02, -.98, -1.02, -1)])
OLHO = dict(cx=3.38, cz=8.65, w=1.98, cima=1.42, baixo=.92, incl=.22)
BOCA = dict(cz=3.72, w=1.28, h=.055)


def olho_curva(u, cima=True):
    o = OLHO
    u = np.clip(u, -1, 1)
    if cima:
        z = o["cima"] * (1 - np.abs(u) ** 2.6) ** .72 * (1 + .10 * u)
    else:
        z = -o["baixo"] * (1 - np.abs(u) ** 2.8) ** .8 * (1 + .12 * u)
    return o["cx"] + o["w"] * u, o["cz"] + o["incl"] * u + z


def boca_curva(u, cima=True):
    b = BOCA
    s = 1 if cima else -1
    base = b["cz"] + .16 * u * u - .05 * np.exp(-(u / .25) ** 2) * cima
    return b["w"] * u, base + s * b["h"] * (1 - u * u) ** .5


def formas(x, z):
    """Relevo do rosto, somado para a frente (cm)."""
    ax = np.abs(x)
    d = -.55 * gauss(ax, 3.1, 1.9) * gauss(z, 9.1, 1.6)            # orbitas
    d += .16 * gauss(ax, 3.4, 2.4) * gauss(z, 11.9, .9)            # sobrancelha
    d += .30 * gauss(ax, 3.9, 1.8) * gauss(z, 6.0, 1.6)            # bochecha
    ponte = suave(z, 5.6, 7.0) * (1 - suave(z, 8.5, 11.5))
    d += .40 * np.exp(-(ax / 1.15) ** 2) * ponte                     # ponte do nariz
    zn = np.where(z > 5.75, (z - 5.75) / 1.55, (z - 5.75) / .58)
    d += .95 * np.exp(-(ax / .82) ** 2) * np.exp(-zn ** 2)         # ponta
    d += .28 * gauss(ax, .66, .32) * gauss(z, 5.55, .34)            # asas
    d += .20 * gauss(ax, 0, 1.25) * gauss(z, 4.12, .38)             # labio de cima
    d += .24 * gauss(ax, 0, 1.0) * gauss(z, 3.28, .36)              # labio de baixo
    d -= .20 * gauss(ax, 0, 1.1) * gauss(z, 2.55, .42)
    d -= .10 * gauss(ax, 1.45, .35) * gauss(z, 3.85, .4)            # cantos
    d += .16 * gauss(ax, 0, 1.3) * gauss(z, 1.35, .8)               # queixo
    return d


def cabeca_base():
    s = np.linspace(0, len(PERFIL) - 1, 6000)
    z = pchip(np.arange(len(PERFIL)), PERFIL[:, 0], s)
    dz = np.hypot(np.gradient(z), np.gradient(pchip(np.arange(len(PERFIL)), PERFIL[:, 1], s)))
    peso = 3.4 + 6.5 * suave(z, 1.5, 3) * (1 - suave(z, 11.5, 13)) + 16 * gauss(z, 3.72, .28)
    ac = np.cumsum(dz * peso)
    nl = int(ac[-1] / QUALIDADE)
    s = np.interp(np.linspace(0, ac[-1], nl), ac, s)
    z, w, fr, tr, me = (pchip(np.arange(len(PERFIL)), PERFIL[:, k], s) for k in range(5))
    a = np.linspace(-math.pi, math.pi, 8000)
    ac = np.cumsum(.32 + 1.0 * (1 - suave(np.abs(a), .95, 1.35)))
    nc = int(230 / QUALIDADE)
    a = np.interp(np.linspace(0, ac[-1], nc, endpoint=False), ac, a)
    ca, sa = np.cos(a)[None], np.sin(a)[None]
    n = 2.25
    x = w[:, None] * np.sign(sa) * np.abs(sa) ** np.where(ca > 0, 2 / n, 1)
    f = np.where(ca > 0, me[:, None] + (fr - me)[:, None] * np.abs(ca) ** (2 / n),
                 me[:, None] + (me - tr)[:, None] * ca)
    Z = np.repeat(z[:, None], nc, 1)
    f = f + formas(x, Z) * suave(ca, .05, .45)
    V = np.stack([x, f, Z], -1).reshape(-1, 3)
    return V, np.array(grade(nc, nl, True))


CV, CF = cabeca_base()
ARV_CAB = bvh(CV, CF)                                    # cabeca lisa, em cm


def pele(x, z, extra=0.0):
    """Ponto da pele do rosto visto de frente (cm)."""
    p, *_ = ARV_CAB.ray_cast(Vector((x, 40, z)), Vector((0, -1, 0)))
    return (p.y if p else 0) + extra


def abrir(V, F, cima, baixo, fundo):
    """Abre um furo de contorno liso no rosto e cria a borda interna."""
    u = np.linspace(-1, 1, 161)
    cu, cd = np.c_[cima(u)], np.c_[baixo(u)]
    cont = np.r_[cu, cd[::-1]]
    C = V[F].mean(1)
    zu = np.interp(C[:, 0], cu[:, 0], cu[:, 1], -99, -99)
    zd = np.interp(C[:, 0], cd[:, 0], cd[:, 1], 99, 99)
    fora = ~((C[:, 2] < zu) & (C[:, 2] > zd) & (C[:, 1] > 3))
    F = F[fora]
    e = np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1)
    ed, q = np.unique(e, axis=0, return_counts=True)
    b = ed[q == 1]
    m = V[b].mean(1)
    perto = (np.abs(m[:, 0] - cont[:, 0].mean()) < 3) & (np.abs(m[:, 2] - cont[:, 1].mean()) < 2.2)
    b = b[perto]
    borda = np.unique(b)
    V = V.copy()
    d = ((V[borda][:, None, [0, 2]] - cont[None]) ** 2).sum(-1)
    V[borda[:, None], [0, 2]] = cont[d.argmin(1)]
    raio2 = ((V[:, None, [0, 2]] - cont[None, ::6]) ** 2).sum(-1).min(1)
    solto = (raio2 < .3 ** 2) & (V[:, 1] > 3)
    solto[borda] = False
    for _ in range(12):                                  # relaxa a malha em volta
        S, N = np.zeros((len(V), 3)), np.zeros(len(V))
        for i, j in ((0, 1), (1, 0)):
            np.add.at(S, ed[:, i], V[ed[:, j]])
            np.add.at(N, ed[:, i], 1)
        V[solto] = .5 * V[solto] + .5 * S[solto] / np.maximum(N[solto], 1)[:, None]
    for i in np.r_[borda, np.nonzero(solto)[0]]:
        V[i, 1] = pele(V[i, 0], V[i, 2])
    mapa = {int(k): len(V) + i for i, k in enumerate(borda)}
    P = V[borda].copy()
    P[:, 1] -= fundo
    cc = cont.mean(0)
    P[:, 0] += (P[:, 0] - cc[0]) * .05
    P[:, 2] += (P[:, 2] - cc[1]) * .05
    # orientacao da borda conforme a face vizinha
    dirig = {tuple(map(int, f[[i, (i + 1) % 4]])) for f in F for i in range(4)
             if f[i] in mapa and f[(i + 1) % 4] in mapa}
    nova = [(j, i, mapa[i], mapa[j]) if (i, j) in dirig else (i, j, mapa[j], mapa[i])
            for i, j in b.tolist()]
    return np.r_[V, P], np.r_[F, np.array(nova)]


def cabeca():
    V, F = CV.copy(), CF.copy()
    for s in (1, -1):
        V, F = abrir(V, F, lambda u: (olho_curva(s * u)[0] * s, olho_curva(s * u)[1]),
                     lambda u: (olho_curva(s * u, False)[0] * s, olho_curva(s * u, False)[1]), .5)
    V, F = abrir(V, F, boca_curva, lambda u: boca_curva(u, False), .5)
    x, z, ax = V[:, 0], V[:, 2], np.abs(V[:, 0])
    frente = suave(V[:, 1], 3, 6)
    cor = np.tile(COR["pele"], (len(V), 1))
    rub = (.34 * gauss(ax, 4.3, 1.6) * gauss(z, 6.5, 1.1) + .28 * gauss(ax, 0, .9) * gauss(z, 5.9, .6)) * frente
    cor = cor * (1 - rub[:, None]) + rub[:, None] * np.array((.72, .24, .17))
    lab = np.exp(-(ax / 1.15) ** 4) * (gauss(z, 3.98, .22) * .55 + gauss(z, 3.42, .24) * .65) * frente
    cor = cor * (1 - lab[:, None]) + lab[:, None] * np.array((.56, .22, .165))
    pal = np.exp(-((ax - 3.35) / 2.1) ** 4) * gauss(z, 9.9, .7) * .22 * frente
    cor = cor * (1 - pal[:, None]) + pal[:, None] * np.array((.42, .19, .13))
    objeto("Cabeca", mundo(*V.T), F, ["rosto"], "Rosto", cor=cor)
    # interior da boca
    n = 24
    uu, vv = np.meshgrid(np.linspace(-1.1, 1.1, n), np.linspace(-.5, .5, 8))
    B = np.c_[uu.ravel() * BOCA["w"], np.zeros(uu.size), BOCA["cz"] + vv.ravel() + .16 * uu.ravel() ** 2]
    B[:, 1] = [pele(a, c, -.34) for a, _, c in B]
    objeto("Boca_Interior", mundo(*B.T), grade(n, 8), ["boca"], "Rosto")


def fita_rosto(x, z, larg, frente, mat, nome, avanco=0.0, esp=.0005):
    """Fita de largura variavel colada no rosto (cilios, sobrancelhas)."""
    x, z = np.asarray(x), np.asarray(z)
    t = np.gradient(np.c_[x, z], axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nx, nz = -t[:, 1], t[:, 0]
    if nz.mean() < 0:
        nx, nz = -nx, -nz
    V, k = [], 5
    for j in range(k):
        h = j / (k - 1)
        for i in range(len(x)):
            a, b = x[i] + nx[i] * larg[i] * h, z[i] + nz[i] * larg[i] * h
            V.append((a, pele(a, b, frente + avanco * (1 - h) ** 1.5 + .05 * math.sin(math.pi * h)), b))
    return mundo(*np.array(V).T), grade(len(x), k)


def olhos():
    o = OLHO
    for s, lado in ((1, "E"), (-1, "D")):
        n = 30
        # esclera
        X, Z = np.meshgrid(np.linspace(-1.12, 1.12, n), np.linspace(-1.15, 1.2, n))
        x, z = o["cx"] + X.ravel() * o["w"], o["cz"] + Z.ravel() * o["cima"]
        f = np.array([pele(a, b, -.36) for a, b in zip(x, z)])
        objeto(f"Olho_Esclera_{lado}", mundo(x * s, f, z), grade(n, n), ["esclera"], "Rosto")
        # iris com pupila, em cupula rasa
        nr, na = 14, 48
        r, a = np.meshgrid(np.linspace(0.02, 1, nr), np.linspace(0, math.tau, na, endpoint=False), indexing="ij")
        ux, uz = (r * np.cos(a)).ravel(), (r * np.sin(a)).ravel()
        ix, iz = o["cx"] - .10, o["cz"] + .16
        x, z = ix + ux * 1.20, iz + uz * 1.42
        f = np.array([pele(p, q, -.31) for p, q in zip(x, z)]) + .05 * (1 - (ux ** 2 + uz ** 2))
        objeto(f"Olho_Iris_{lado}", mundo(x * s, f, z), grade(na, nr, True) + [tuple(range(na))[::-1]],
               ["iris"], "Rosto", uv=np.c_[ux * .5 + .5, uz * .5 + .5])
        # brilhos: do mesmo lado nos dois olhos, como uma luz real
        pec = []
        for bx, bz, rx, rz in ((-.42, .56, .33, .38), (.46, -.50, .16, .18), (-.05, -.92, .34, .07)):
            q = np.linspace(0, math.tau, 28, endpoint=False)
            px, pz = ix * s + bx + rx * np.cos(q), iz + bz + rz * np.sin(q)
            pf = np.array([pele(p * s, w, -.20) for p, w in zip(px, pz)])
            pec.append((mundo(px, pf, pz), [tuple(range(28))]))
        objeto(f"Olho_Brilho_{lado}", *juntar(pec), ["brilho"], "Rosto", liso=False)
        # cilios de cima, com ponta externa
        u = np.linspace(-1, 1, 60)
        x, z = olho_curva(u)
        x, z = np.r_[x, x[-1] + np.array([.12, .24, .36])], np.r_[z, z[-1] + np.array([.03, .08, .15])]
        t = np.linspace(0, 1, len(x))
        larg = (.12 + .27 * suave(t, 0, .75)) * np.clip((1 - t) / .10, 0, 1) ** .7 * np.clip(t / .05 + .35, 0, 1)
        pec = [fita_rosto(x, z, larg + .004, .05, "cilio", "", .17)]
        u = np.linspace(.05, .97, 26)                    # cilios de baixo
        x, z = olho_curva(u, False)
        pec.append(fita_rosto(x, z - .05, .055 * np.sin(np.linspace(0, math.pi, 26)) + .01, .03, "", ""))
        # ponta dos cilios de baixo e sobrancelha
        for V, F in pec:
            V[:, 0] *= s
        objeto(f"Cilios_{lado}", *juntar(pec), ["cilio"], "Rosto", solido=.0004)
        u = np.linspace(-.86, .98, 40)
        x, z = olho_curva(u)
        V, F = fita_rosto(x, z + .50 - .12 * np.abs(u), .05 * np.sin(np.linspace(.1, math.pi, 40)) + .006, .015, "", "")
        V[:, 0] *= s
        objeto(f"Palpebra_{lado}", V, F, ["dobra"], "Rosto")
        t = np.linspace(0, 1, 40)
        x = 1.45 + 4.0 * t
        z = 11.45 + .72 * np.sin(np.clip(t * 1.2, 0, 1.2) * 1.45) - .50 * suave(t, .60, 1)
        larg = .56 * (1 - t ** 2.2) ** .8 * suave(t, -.12, .10) + .02
        V, F = fita_rosto(x, z, larg, .05, "", "")
        V[:, 0] *= s
        objeto(f"Sobrancelha_{lado}", V, F, ["cilio"], "Rosto", solido=.0006)


def orelhas():
    nr, na = 16, 44
    r, a = np.meshgrid(np.linspace(0.03, 1, nr), np.linspace(0, math.tau, na, endpoint=False), indexing="ij")
    larg = 1.55 * (1 + .18 * np.sin(a))
    X, Z = r * larg * np.cos(a), r * 2.75 * np.sin(a) * (1 - .06 * np.cos(a))
    alt = .55 * gauss(r, .84, .17) - .45 * gauss(r, .30, .30) + .34 * gauss(r, .56, .11) * (np.cos(a) < .35)
    alt = alt * (1 - .55 * gauss(a, 0, .7)) * (1 - .4 * gauss(a, 4.71, .6))
    ab = .42 * (X + 1.4)                                 # abre para tras
    for s, lado in ((1, "E"), (-1, "D")):
        x = 7.15 + alt + ab * .8
        V = mundo(x * s, -1.1 - X, 8.2 + Z)
        F = np.array(grade(na, nr, True) + [])
        V = V.reshape(-1, 3)
        objeto(f"Orelha_{lado}", V, F if s < 0 else F[:, ::-1], ["pele"], "Rosto", solido=.0025, sub=1)


# ================================================================== CABELO
CENTRO = np.array((0, -.8, 13.0))


def cranio(az, el, lift):
    """Ponto a 'lift' cm do cranio na direcao dada (az 0 = frente)."""
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    p, *_ = ARV_CAB.ray_cast(Vector(CENTRO) + d * 40, -d)
    return np.array(p) + np.array(d) * lift, np.array(d)


def mecha(caminho, larg, esp=.55, torce=0.0, n=16):
    """Mecha: segue o cranio pelos pontos (az, el, distancia) e afina na ponta."""
    c = np.array(caminho, float)
    k = np.linspace(0, 1, len(c))
    t = np.linspace(0, 1, n)
    q = [pchip(k, c[:, i], t) for i in range(3)]
    pts, nor = zip(*[cranio(*p) for p in zip(*q)])
    pts, nor = np.array(pts), np.array(nor)
    T = np.gradient(pts, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    B = np.cross(T, nor)
    B /= np.linalg.norm(B, axis=1)[:, None]
    N = np.cross(B, T)
    w = larg * (.62 + .38 * np.sin(np.clip(t * 1.7, 0, 1) * math.pi / 2)) * (1 - t ** 2.4) ** .85 + .012
    h = esp * (.75 + .25 * np.sin(t * math.pi)) * (1 - t ** 3) ** .7 + .01
    ang = np.linspace(0, math.tau, 12, endpoint=False)
    V = []
    for i in range(n):
        g = torce * t[i]
        for x in ang:
            cx, sy = math.cos(x), math.sin(x)
            # secao em gota: crista no meio por fora, plana por dentro
            alt = (abs(sy) ** 1.25 * h[i]) if sy > 0 else -.35 * abs(sy) * h[i]
            lx = cx * w[i] / 2
            lx, alt = lx * math.cos(g) - alt * math.sin(g), lx * math.sin(g) + alt * math.cos(g)
            V.append(pts[i] + B[i] * lx + N[i] * alt)
    F = grade(12, n, True) + [tuple(range(12))[::-1], tuple((n - 1) * 12 + i for i in range(12))]
    uv = np.array([(j / 12, i / n) for i in range(n) for j in range(12)]) + rng.random() * 9
    return mundo(*np.array(V).T), F, uv


def cabelo():
    j = lambda a: rng.uniform(-a, a)
    grupos = {"Franja": [], "Laterais": [], "Nuca": [], "Traseira": [], "Topo": []}
    # nuca, camada de baixo
    for i, az in enumerate(np.linspace(102, 258, 13)):
        grupos["Nuca"].append(mecha([(az, 14, .5), (az + j(3), -10, .9), (az + j(6), -32 + j(3), .7),
                                     (az + j(9), -43 + j(4), 1.3)], 3.0, .6))
    # camada do meio
    for i, az in enumerate(np.linspace(84, 276, 14)):
        grupos["Traseira"].append(mecha([(az, 58, .7), (az + j(4), 28, 1.7), (az + j(8), 0, 2.0),
                                         (az + j(12), -20 + j(6), 2.6 + j(.5))], 3.7, .85, j(.3)))
    # camada de cima, a partir do redemoinho
    for i, az in enumerate(np.linspace(72, 288, 13)):
        grupos["Traseira"].append(mecha([(az, 84, 1.0), (az + j(5), 56, 2.5), (az + j(9), 30, 3.0),
                                         (az + j(14), 8 + j(7), 3.9 + j(.6))], 4.0, 1.0, j(.4)))
    # laterais, na frente das orelhas
    for s in (1, -1):
        for az, fim, l, w in ((50, -20, 1.0, 2.5), (62, -31, .9, 2.6), (75, -24, 1.1, 2.8), (88, -14, 1.5, 3.0)):
            grupos["Laterais"].append(mecha([(s * (az - 6), 56, .9), (s * az, 26, 1.7),
                                             (s * (az + 3), 0, 1.4), (s * (az + 1 + j(3)), fim, l)], w, .7))
        for az in (52, 70, 86):
            grupos["Laterais"].append(mecha([(s * (az - 14), 78, 1.2), (s * az, 48, 2.6),
                                             (s * (az + 7), 20, 2.8), (s * (az + 13 + j(4)), 0 + j(5), 2.9)], 3.5, .9))
    # franja repartida, varrida para os lados
    for r, m, fim, el, w, l in (
            (-10, -22, -33, -13, 2.6, 1.3), (-16, -35, -48, -19, 2.7, 1.1), (-24, -46, -59, -25, 2.5, .9),
            (-4, -8, -14, -9, 2.2, 1.7), (2, 6, 4, -19, 2.5, 1.5), (8, 18, 20, -11, 2.6, 1.8),
            (14, 29, 36, -18, 2.7, 1.4), (20, 41, 49, -13, 2.7, 1.3), (28, 50, 60, -25, 2.5, .9)):
        grupos["Franja"].append(mecha([(r, 80, .9), (r + (m - r) * .55, 52, 2.5), (m, 22, 2.4),
                                       (fim, el, l)], w * 1.12, .8, j(.25)))
    for r, m, fim, el in ((-14, -30, -44, 6), (6, 16, 28, 4), (18, 36, 54, 7), (-5, -14, -24, 9)):
        grupos["Franja"].append(mecha([(r, 84, 1.3), (r + (m - r) * .5, 60, 3.4), (m, 34, 3.4),
                                       (fim, el, 2.4)], 3.2, .9, j(.3)))
    # topo: mechas que nascem atras e passam por cima (el > 90 cruza o alto)
    for az, w, l in ((-52, 3.3, 3.5), (-34, 3.6, 4.1), (-14, 3.7, 4.5), (8, 3.8, 4.6), (28, 3.6, 4.2), (48, 3.3, 3.6)):
        grupos["Topo"].append(mecha([(az * .5, 128, 1.6), (az * .6, 100, l - .4), (az * .85, 70, l),
                                     (az * 1.25 + 4, 42, l - .3), (az * 1.6 + 8, 20 + j(5), l - .9)], w, 1.1, j(.35)))
    # pontas soltas
    for az in range(0, 360, 36):
        a = az + j(8)
        grupos["Topo"].append(mecha([(a, 104, 1.6), (a + 2, 86, 3.4), (a + j(12), 64, 4.2),
                                     (a + j(18), 40 + j(8), 4.4 + j(.7))], 3.5, 1.0, j(.4)))
    for az in (165, 200, 20, 300, 100):
        grupos["Topo"].append(mecha([(az, 80, 1.5), (az + 6, 70, 3.6), (az + 14, 60, 4.8),
                                     (az + 26, 48, 6.3)], 2.4, .7, .3))
    for nome, ms in grupos.items():
        V, F = juntar([(v, f) for v, f, _ in ms])
        objeto(f"Cabelo_{nome}", V, F, ["cabelo"], "Cabelo", sub=1, uv=np.concatenate([u for *_, u in ms]))
    # couro cabeludo: evita pele aparecendo entre as mechas
    d = CV - CENTRO
    az = np.degrees(np.abs(np.arctan2(d[:, 0], d[:, 1])))
    el = np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))
    lim = np.interp(az, [0, 40, 58, 66, 82, 92, 112, 125, 180], [33, 30, 16, -8, -18, 6, 4, -34, -40])
    g = el - lim
    F = CF[(g[CF] > 0).all(1)]
    V = CV + d / np.linalg.norm(d, axis=1)[:, None] * (.05 + .40 * suave(g, 0, 10))[:, None]
    us, inv = np.unique(F, return_inverse=True)
    objeto("Cabelo_Base", mundo(*V[us].T), inv.reshape(-1, 4), ["cabelo"], "Cabelo",
           uv=np.c_[az[us] / 9, el[us] / 90])


# ================================================================== CORPO
OMBRO, COTOV = np.array((.133, .008, 1.340)), np.array((.297, .010, 1.137))
PULSO = COTOV + .232 * np.array((.585, -.115, -.803))
QUADRIL, JOELHO, TORNO = (np.array(p) for p in ((.080, .004, .87), (.096, -.004, .49), (.101, .012, .12)))


def pescoco():
    z = np.linspace(1.375, 1.512, 24)
    a = np.linspace(0, math.tau, 48, endpoint=False)
    rx = pchip([1.375, 1.41, 1.45, 1.512], [.072, .053, .0475, .049], z)
    ry = rx * 1.02
    cy = np.interp(z, [1.375, 1.512], [.024, .020])
    V = np.stack([np.outer(rx, np.sin(a)), cy[:, None] - np.outer(ry, np.cos(a)),
                  np.repeat(z[:, None], 48, 1)], -1).reshape(-1, 3)
    # musculos do pescoco e clavicula sugeridos
    V[:, 1] -= .003 * gauss(np.abs(V[:, 0]), .022, .010) * (V[:, 1] < .02)
    objeto("Pescoco", V, grade(48, 24, True), ["pele"], "Corpo")


def maos():
    D = (PULSO - COTOV) / np.linalg.norm(PULSO - COTOV)
    W = np.array((0, -1, 0)) + D * D[1]
    W /= np.linalg.norm(W)                               # lado do polegar
    N = np.cross(W, D)                                   # costas da mao, para fora
    N = N if N[0] > 0 else -N
    O = PULSO + D * .004
    loc = lambda d, w, n=0: O + D * d + W * w + N * n
    dedos, unhas = [], []
    for w, esc, r, ab in ((.0285, .94, .0083, .07), (.0095, 1.04, .0085, .015),
                          (-.0095, .97, .0081, -.04), (-.0272, .77, .0071, -.11)):
        p = loc(.089 - abs(w - .009) * .22, w)
        g, seg = .10, []
        for k, L in enumerate((.043, .027, .021)):
            dr = D * math.cos(g) - N * math.sin(g) + W * ab
            dr /= np.linalg.norm(dr)
            q = p + dr * L * esc
            seg.append((p, q, r * (1 - .10 * k), r * (.92 - .10 * k)))
            p, g = q, g + (.20 if k == 0 else .14)
        dedos.append(seg)
        unhas.append((p, dr, r * .72))
    p, seg = loc(.018, .024, -.006), []
    for L, r, (d, w, nn) in ((.040, .0128, (.70, .62, -.30)), (.030, .0098, (.84, .48, -.22)),
                             (.024, .0090, (.93, .32, -.16))):
        dr = D * d + W * w + N * nn
        dr /= np.linalg.norm(dr)
        q = p + dr * L
        seg.append((p, q, r, r * .88))
        p = q
    dedos.append(seg)
    unhas.append((p, dr, .0066))

    def f(P):
        Q = P - O
        d, w, n = Q @ D, Q @ W, Q @ N
        lar = .0335 + .0055 * suave(d, .02, .08)
        q = np.stack([np.abs(d - .047) - .036, np.abs(w) - lar + .010,
                      np.abs(n + .012 * (w / .04) ** 2) - .0035], 1)
        palma = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - .0105
        pul = np.hypot(w / 1.22, n / .92)
        pul = np.where(np.abs(d + .02) < .05, pul - .0225, np.hypot(np.maximum(pul - .0225, 0), np.abs(d + .02) - .05))
        x = uniao(palma, pul, .022)
        for i, s in enumerate(dedos):
            dd = np.full(len(P), 9.)
            for a, b, ra, rb in s:
                dd = uniao(dd, tubo(P, a, b, ra, rb), .003)
            for a, b, ra, rb in s[1:]:                   # nos dos dedos
                dd = uniao(dd, np.linalg.norm(P - a, axis=1) - ra * .99, .004)
            x = uniao(x, dd, .013 if i == 4 else .007) if i in (4,) else np.minimum(
                x, uniao(palma, dd, .008))
        # tendoes
        return x

    e = np.array([s[-1][1] for s in dedos] + [loc(-.05, 0)])
    V, F = superficie(f, e.min(0) - .035, e.max(0) + .035, .0021)
    arv = bvh(V, F)
    pec = []
    for p, dr, r in unhas:
        k = N if r != .0066 else (N * .75 + W * .65)
        k = k - dr * (k @ dr)
        k /= np.linalg.norm(k)
        l = np.cross(dr, k)
        vs, nn = [], 9
        for v in np.linspace(-1, 1, nn):
            for u in np.linspace(-1, 1, nn):
                a, b = u * math.sqrt(1 - v * v / 2), v * math.sqrt(1 - u * u / 2)
                o = p - dr * r * .05 + l * a * r * .82 + dr * b * r * 1.05
                vs.append(raio(arv, o + k * .03, -k, .0004 + .0004 * (1 - a * a)))
        pec.append((np.array(vs), grade(nn, nn)))
    uV, uF = juntar(pec)
    for s, lado in ((1, "E"), (-1, "D")):
        v, q = (V, F) if s > 0 else espelhar(V, F)
        objeto(f"Mao_{lado}", v, q, ["pele"], "Corpo")
        objeto(f"Unhas_{lado}", uV * (s, 1, 1), uF, ["unha"], "Corpo", solido=.0003)


# ================================================================== UNIFORME
TZ = [.85, .90, .955, 1.02, 1.10, 1.20, 1.29, 1.35, 1.392, 1.42, 1.45]
TA = [.186, .177, .161, .137, .140, .153, .163, .157, .122, .086, .062]
TB = [.137, .130, .119, .100, .103, .112, .114, .104, .086, .073, .064]


def f_jaqueta(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    a, b = pchip(TZ, TA, z), pchip(TZ, TB, z)
    cy = np.interp(z, [.85, 1.1, 1.3, 1.45], [.006, .004, .008, .022])
    n = 2.35
    r = ((x / a) ** n + (np.abs(y - cy) / b) ** n) ** (1 / n)
    ang = np.arctan2(P[:, 0], -(y - cy))
    d = (r - 1) * np.minimum(a, b)
    # dobras: franzido no cinto e saia da jaqueta
    d += .0030 * np.cos(ang * 13 + 2 * np.sin(ang * 3)) * gauss(z, 1.055, .040)
    d += .0052 * np.cos(ang * 8 + 1.4 * np.sin(ang * 2 + 1)) * suave(.985 - z, 0, .11)
    d += .0028 * np.sin(z * 95 + x * 60 + 1.5 * np.sin(ang * 2)) * gauss(z, 1.13, .06) * suave(x, .04, .12)
    Q = np.c_[x, y, z]
    # manga
    br = tubo(Q, OMBRO, COTOV, .0585, .0515)
    s1 = (Q - OMBRO) @ (COTOV - OMBRO) / np.linalg.norm(COTOV - OMBRO)
    u2 = (PULSO - COTOV) / np.linalg.norm(PULSO - COTOV)
    s2 = (Q - COTOV) @ u2
    an = tubo(Q, COTOV, PULSO + u2 * .06, .0515, .0440)
    m = uniao(br, an, .02)
    s = np.where(s2 > 0, .272 + s2, s1)
    lado = np.arctan2(Q[:, 1], Q[:, 2] - OMBRO[2] + (Q[:, 0] - OMBRO[0]) * 1.3)
    m += .0044 * np.sin(s * 170 + 26 * s * np.sin(lado) + 1.9 * np.sin(lado + .6)) * gauss(s, .275, .055) * (.5 + .5 * np.sin(lado - .9)) ** 1.5
    m += .0034 * np.sin(s * 150 + 2.6 * np.sin(lado + 2)) * gauss(s, .435, .030) * (.5 + .5 * np.sin(lado + 2.6))
    m += .0030 * np.sin(s * 75 + 3 * np.sin(lado + 1)) * gauss(s, .13, .07) * (.5 + .5 * np.sin(lado + 1.2))
    m -= .0032 * suave(s2, .1845, .1905)                   # punho mais grosso
    m = np.maximum(m, s2 - .240)
    m = np.maximum(m, -np.maximum(m + .0095, .205 - s2))  # manga oca na ponta
    d = np.maximum(d, z - 1.411)
    d = uniao(d, m, .034)
    d += .0030 * np.sin((x * .8 + z) * 105) * gauss(x, .125, .035) * gauss(z, 1.29, .05)  # axila
    # abertura da frente, abaixo do cinto, e barra oca
    fenda = np.abs(P[:, 0]) - (.003 + .17 * np.maximum(.985 - z, 0))
    d = np.maximum(d, -np.maximum(fenda, np.maximum(y, z - .985)))
    d = np.maximum(d, .868 - z)
    return np.maximum(d, -np.maximum(d + .0095, z - .935))


def ao_redor(arv, z, n=96, extra=0.0, cy=.006, raio_max=.23):
    """Contorno do uniforme na altura z (para cinto e costuras)."""
    a = np.linspace(0, math.tau, n, endpoint=False)
    return np.array([raio(arv, (math.sin(t) * raio_max, cy - math.cos(t) * raio_max, z),
                          (-math.sin(t), math.cos(t), 0), extra) for t in a])


def painel(arv, contorno, extra, aneis=8, dens=14):
    """Peca de tecido recortada que acompanha a frente da jaqueta."""
    c = np.array(contorno, float)
    b = np.concatenate([np.linspace(c[i], c[(i + 1) % len(c)], dens, endpoint=False) for i in range(len(c))])
    o = c.mean(0)
    V = [raio(arv, (*(o + (p - o) * k)[:1], -.5, (o + (p - o) * k)[1]), (0, 1, 0), extra)
         for k in np.linspace(.02, 1, aneis) for p in b]
    F = grade(len(b), aneis, True) + [tuple(range(len(b)))[::-1]]
    return np.array(V), F


def corte_plano(V, F, c, eixo, e1, e2, alcance, n=80):
    """Linha fechada onde um plano corta a malha (costura em volta da manga)."""
    e2 = e2 / np.linalg.norm(e2)
    e = np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)])
    d = (V - c) @ eixo
    e = e[d[e[:, 0]] * d[e[:, 1]] < 0]
    t = d[e[:, 0]] / (d[e[:, 0]] - d[e[:, 1]])
    P = V[e[:, 0]] + t[:, None] * (V[e[:, 1]] - V[e[:, 0]])
    P = P[np.linalg.norm(P - c, axis=1) < alcance] - c
    a = np.arctan2(P @ e2, P @ e1)
    r = np.linalg.norm(P, axis=1)
    o = np.argsort(a)
    g = np.linspace(-math.pi, math.pi, n, endpoint=False)
    q = np.interp(g, a[o], r[o], period=math.tau)
    for _ in range(3):
        q = (np.roll(q, 1) + 2 * q + np.roll(q, -1)) / 4
    return c + (np.cos(g)[:, None] * e1 + np.sin(g)[:, None] * e2) * (q[:, None] + .0003)


def jaqueta():
    v = .0044
    V, F = superficie(f_jaqueta, (-.56, -.17, .845), (.56, .19, 1.45), v)
    u2 = (PULSO - COTOV) / np.linalg.norm(PULSO - COTOV)
    punho = lambda P: (np.c_[np.abs(P[:, 0]), P[:, 1:]] - COTOV) @ u2 - .1830
    barra = lambda P: np.where(np.abs(P[:, 0]) < .28, .888 - P[:, 2], -1)
    V, a = recorte(V, F, punho, v)
    V, b = recorte(V, F, barra, v)
    a = punho(V[F].mean(1)) > 0
    objeto("Jaqueta", V, F, ["branco", "preto"], "Uniforme", (a | b).astype(int))
    arv = bvh(V, F)
    pretos, cost, prata = [], [], []

    # vista frontal preta, com borda
    z = np.linspace(1.408, 1.022, 60)
    vs = []
    for zz in z:
        for x in np.linspace(-.021, .021, 9):
            vs.append(raio(arv, (x, -.5, zz), (0, 1, 0), .0022 + .0014 * (1 - (abs(x) / .021) ** 6)))
    pretos.append((np.array(vs), grade(9, 60)))
    # recorte preto nos ombros (pala), dos dois lados
    for s in (1, -1):
        P = []
        for t in np.linspace(0, 1, 40):
            for w in np.linspace(0, 1, 6):
                x = .021 + .113 * t
                zz = 1.334 - .012 * t - .016 * t * t + w * .011
                P.append(raio(arv, (x * s, -.5, zz), (0, 1, 0), .0020))
        pretos.append((np.array(P), grade(6, 40)))
        # faixas da manga, pelo lado de fora
        A, B, C = (p * (s, 1, 1) for p in (OMBRO, COTOV, PULSO))
        fora = np.array((.79 * s, 0, .61))
        for desl, larg in ((0, .0085), (.0165, .0028), (-.0165, .0028)):
            P = []
            for t in np.linspace(.0, 1, 90):
                q = A + (B - A) * t / .54 if t < .54 else B + (C - B) * (t - .54) / .46 * .80
                for w in np.linspace(-1, 1, 5):
                    o = q + np.array((0, desl + w * larg, 0)) + fora * .15
                    P.append(raio(arv, o, -fora, .0017))
            pretos.append((np.array(P), grade(5, 90)))
        # costuras: cava da manga, lateral da vista
        c0 = OMBRO * (s, 1, 1) + np.array((-.004 * s, 0, 0))
        eixo = np.array((.93 * s, 0, -.36))
        e1, e2 = np.array((0, 1, 0)), np.cross(eixo, (0, 1, 0))
        P = corte_plano(V, F, c0, eixo / np.linalg.norm(eixo), e1, e2, .088)
        cost.append(fio(P, .0008, 6, fecha=True))
        for x in (.0175,):                               # pespontos da vista
            for zz in np.arange(1.030, 1.400, .0085):
                p, q = (raio(arv, (x * s, -.5, k), (0, 1, 0), .0036) for k in (zz, zz + .005))
                cost.append(fio([p, q], .0005, 5))
    for zz in np.linspace(1.062, 1.382, 5):              # botoes
        p = raio(arv, (0, -.5, zz), (0, 1, 0), .0036)
        a = np.linspace(0, math.tau, 24, endpoint=False)
        vs = [p + np.array((math.cos(t) * r, -h, math.sin(t) * r))
              for r, h in ((.0086, 0), (.0086, .0026), (.0072, .0036), (.0060, .0024), (.0015, .0030)) for t in a]
        prata.append((np.array(vs), grade(24, 5, True) + [tuple(96 + i for i in range(24))]))
    for s in (1, -1):                                    # filete nos punhos
        c0 = (COTOV + u2 * .1845) * (s, 1, 1)
        ex = u2 * (s, 1, 1)
        e1 = np.array((0, 1, 0)) - ex * ex[1]
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(ex, e1)
        a = np.linspace(0, math.tau, 60, endpoint=False)
        for d in (0, .040):
            P = [raio(arv, c0 + ex * d + (e1 * math.cos(t) + e2 * math.sin(t)) * .12,
                      -(e1 * math.cos(t) + e2 * math.sin(t)), .0004) for t in a]
            cost.append(fio(P, .0011 if d else .0006, 6, fecha=True))
    objeto("Jaqueta_Detalhes", *juntar(pretos), ["preto"], "Uniforme", solido=.0008)
    objeto("Jaqueta_Costuras", *juntar(cost), ["costura"], "Uniforme")
    objeto("Jaqueta_Botoes", *juntar(prata), ["prata"], "Uniforme")

    # emblema: escudo com uma chama ascendente
    ex, ez, k = .078, 1.268, .021
    esc = np.array([(-.86, .80), (0, 1.02), (.86, .80), (.84, -.05), (.52, -.72), (0, -1.18), (-.52, -.72), (-.84, -.05)])
    objeto("Emblema_Borda", *painel(arv, esc * k + (ex, ez), .0016), ["ouro"], "Uniforme", solido=.0012)
    objeto("Emblema_Fundo", *painel(arv, esc * k * .85 + (ex, ez), .0034), ["preto"], "Uniforme", solido=.0006)
    asa = [np.array([(.05, .66), (.60, .42), (.34, .12), (.50, -.18), (.05, -.62)]) * (m, 1) for m in (1, -1)]
    objeto("Emblema_Simbolo", *juntar([painel(arv, a * k + (ex, ez), .0046, 5, 8) for a in asa]),
           ["ouro"], "Uniforme", solido=.0006)
    return arv


def gola():
    na, nh = 90, 12
    V = []
    for h in np.linspace(0, 1, nh):
        for a in np.linspace(.13 + .10 * h, math.tau - .13 - .10 * h, na):
            abre = .0025 * h + .003 * h ** 3
            frente = .5 + .5 * math.cos(a)
            r = .0665 - .0075 * h + abre
            z = 1.402 + .012 * (1 - frente) + h * (.037 - .009 * frente)
            V.append((math.sin(a) * r * 1.03, .022 - math.cos(a) * r * 1.0, z))
    objeto("Gola", V, grade(na, nh), ["preto"], "Uniforme", solido=.0032, sub=1)
    P = np.array(V)[-na:] + (0, 0, .001)                 # filete claro na borda
    objeto("Gola_Filete", *fio(P * (1.0, 1, 1), .0012, 6), ["costura"], "Uniforme")


def cinto(arv):
    n = 120
    base = ao_redor(arv, 1.0, n, .0045)
    c = np.array((0, .006))
    r = np.linalg.norm(base[:, :2] - c, axis=1)
    for _ in range(5):                                  # tira o franzido do contorno
        r = np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2)
    a = np.linspace(0, math.tau, n, endpoint=False)
    sec = [(-.0225, 0), (-.0225, .0042), (-.012, .0056), (0, .0050), (.012, .0056), (.0225, .0042), (.0225, 0)]
    V = [(math.sin(t) * (q + e), .006 - math.cos(t) * (q + e), 1.0 + h) for h, e in sec for t, q in zip(a, r)]
    pec = [(np.array(V), grade(n, len(sec), True))]
    fy = raio(arv, (.0, -.5, 1.0), (0, 1, 0))[1] - .012

    def no(P):
        Q = np.abs(P - (.004, fy - .004, .999)) - (.013, .003, .0125)
        d = np.linalg.norm(np.maximum(Q, 0), axis=1) + np.minimum(Q.max(1), 0) - .0085
        return d + .0014 * np.sin(P[:, 0] * 330 + P[:, 2] * 260)

    pec.append(superficie(no, (-.04, fy - .035, .96), (.045, fy + .03, 1.04), .0028))
    for s, L, ang in ((1, .175, .24), (-1, .150, -.20)):  # pontas soltas
        V = []
        nl = 26
        for i in range(nl):
            t = i / (nl - 1)
            cx = .004 + s * .008 + math.sin(ang) * L * t + .004 * math.sin(t * 5)
            zz = .992 - math.cos(ang) * L * t
            yy = fy - .010 - .016 * math.sin(min(t * 2.2, 1) * math.pi / 2) - .008 * math.sin(t * 6 + s)
            if zz > .87:                                 # nunca atravessa a barra
                yy = min(yy, *(raio(arv, (cx + w, -.5, zz), (0, 1, 0))[1] - .0075 for w in (-.018, 0, .018)))
            for w in np.linspace(-1, 1, 7):
                V.append((cx + w * .0165 * math.cos(ang), yy - .0016 * w * w, zz + w * .0165 * math.sin(ang)))
        pec.append((np.array(V), grade(7, nl)))
    objeto("Cinto", *juntar(pec[:2]), ["cinto"], "Uniforme")
    objeto("Cinto_Pontas", *juntar(pec[2:]), ["cinto"], "Uniforme", solido=.0032, sub=1)


def f_calca(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    Q = np.c_[x, y, z]
    p = np.sqrt((x / .138) ** 2 + ((y - .006) / .100) ** 2 + ((z - .95) / .125) ** 2)
    p = (p - 1) * .105
    c, t = tubo(Q, QUADRIL, JOELHO, .0775, .0585), tubo(Q, JOELHO, (.100, .010, .250), .0585, .0560)
    d = uniao(uniao(c, t, .02), p, .035)
    an = np.arctan2(x - .096, -(y))
    d += .0046 * np.sin(z * 140 + 2.6 * np.sin(an + .5)) * gauss(z, .485, .050) * (.5 - .5 * np.cos(an + .5)) ** 1.3        # joelho
    d += .0052 * np.sin(z * 150 + 2.8 * np.sin(an + 2)) * gauss(z, .295, .042) * (.45 + .55 * np.sin(an * 2 + 1) ** 2)     # acumulo na bota
    d += .0036 * np.sin(z * 90 + x * 80 + 2) * gauss(z, .80, .06)
    d -= .0050 * gauss(z, .262, .030)                                                  # tecido sobre o cano
    d += .0028 * np.sin(z * 42 + 3 * np.sin(an)) * gauss(z, .64, .12) * (.5 + .5 * np.sin(an + 1))
    d -= .0016 * np.exp(-(np.abs(an) / .10) ** 2) * suave(z, .30, .42)                 # vinco
    return np.maximum(np.maximum(d, .236 - z), z - .985)


def calca():
    V, F = superficie(f_calca, (-.21, -.14, .21), (.21, .15, 1.01), .0046)
    objeto("Calca", V, F, ["calca"], "Uniforme")
    arv = bvh(V, F)
    pec = []
    for s in (1, -1):                                    # costura lateral
        P = [raio(arv, (s * .4, .004, z), (-s, 0, 0), .0003) for z in np.linspace(.26, .87, 90)]
        pec.append(fio(P, .0009, 5))
    objeto("Calca_Costuras", *juntar(pec), ["preto"], "Uniforme")


def botas():
    giro = math.radians(7)
    c, s = math.cos(giro), math.sin(giro)
    cx, cy = TORNO[0], .018

    def local(P):                                        # x lado, y para o calcanhar
        X, Y = P[:, 0] - cx, P[:, 1] - cy
        return np.c_[X * c + Y * s, -X * s + Y * c, P[:, 2]]

    def volta(L):
        L = np.asarray(L, float)
        return np.c_[L[:, 0] * c - L[:, 1] * s + cx, L[:, 0] * s + L[:, 1] * c + cy, L[:, 2]]

    def planta(L):
        q = np.c_[L[:, 0], L[:, 1], np.zeros(len(L))]
        d = uniao(tubo(q, (-.001, .030, 0), (.001, -.060, 0), .0345, .0350),
                  tubo(q, (.001, -.060, 0), (-.004, -.128, 0), .0350, .0430), .02)
        return uniao(d, tubo(q, (-.004, -.128, 0), (-.007, -.160, 0), .0430, .0350), .015)

    def f(P):
        L = local(P)
        x, y, z = L.T
        pe = planta(L) + .003
        teto = np.interp(y, [-.21, -.18, -.14, -.09, -.04, .0], [.042, .058, .070, .088, .118, .150])
        pe = -uniao(-np.maximum(pe, .012 - z), -(z - teto), .030)
        cano = tubo(L, (0, .012, .075), (0, .003, .235), .0430, .0535)
        cano = np.maximum(cano, z - .268)
        d = uniao(pe, cano, .030)
        d += .0024 * np.sin(z * 210 + 1.6 * np.sin(np.arctan2(x, -y))) * gauss(z, .118, .030)
        d += .0022 * gauss(y + .118, 0, .0035) * suave(z, .02, .04)          # costura da biqueira
        d += .0018 * gauss(z, .205, .0028)
        d = np.maximum(d, -np.maximum(tubo(L, (0, .012, .075), (0, .003, .235), .0380, .0485), .215 - z))
        return d

    def sola(P):
        L = local(P)
        z = L[:, 2]
        d = planta(L) - .0045 + .0016 * gauss(z, .0195, .0025)
        base = np.where(L[:, 1] < -.13, .0015 + .16 * np.maximum(-L[:, 1] - .13, 0), .0015)
        return -uniao(-d, -np.maximum(z - .0325, base - z), .003)

    lo, hi = (.02, -.24, -.005), (.20, .10, .27)
    V, F = superficie(f, lo, hi, .0036)
    topo = lambda P: .0065 - np.abs(P[:, 2] - .2185)
    V, m = recorte(V, F, topo, .0036)
    SV, SF = superficie(sola, lo, (.20, .10, .045), .0032)
    pis = lambda P: .0125 - P[:, 2]
    SV, sm = recorte(SV, SF, pis, .0032)
    arv = bvh(V, F)
    # cadarcos em X sobre a lingueta
    fios, ilh = [], []
    nivel = np.linspace(0, 1, 7)
    centro = np.c_[np.zeros(7), np.interp(nivel, [0, .45, 1], [-.105, -.060, -.052]),
                   np.interp(nivel, [0, .45, 1], [.082, .122, .222])]
    dirs = np.c_[np.zeros(7), np.interp(nivel, [0, .5, 1], [.45, .80, 1]), np.interp(nivel, [0, .5, 1], [-.9, -.6, 0])]
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]

    def ponto(i, x, e):
        o = volta([centro[i] + (x, 0, 0) - dirs[i] * .06])[0]
        g = volta([dirs[i]])[0] - volta([(0, 0, 0)])[0]
        return raio(arv, o, g, e)

    for i in range(7):
        for l in (1, -1):
            q = ponto(i, l * .0185, .0008)
            nn = ponto(i, l * .0185, .0050) - q
            nn /= np.linalg.norm(nn)
            t1 = np.cross(nn, (0, 0, 1.))
            t1 /= np.linalg.norm(t1)
            t2 = np.cross(nn, t1)
            a = np.linspace(0, math.tau, 16, endpoint=False)
            ilh.append(fio([q + (t1 * math.cos(k) + t2 * math.sin(k)) * .0034 for k in a], .0011, 6, fecha=True))
            if i < 6:
                P = []
                for t in np.linspace(0, 1, 9):
                    p0, p1 = ponto(i, l * .0185 * (1 - 2 * t), .0030), ponto(i + 1, l * .0185 * (1 - 2 * t), .0030)
                    p = p0 * (1 - t) + p1 * t
                    w = arv.find_nearest(Vector(p))
                    P.append(np.array(w[0] + w[1] * (.0032 + .0016 * (l > 0) * math.sin(math.pi * t))))
                fios.append(fio(P, .0021, 8, .7))
    for l in (1, -1):                                    # laco
        q = ponto(6, 0, .006)
        P = [q + np.array((l * .024 * math.sin(t) * (1 + .1 * l), -.006 * math.sin(t), .009 * math.sin(2 * t) - .006 * math.sin(t)))
             for t in np.linspace(0, math.pi, 16)]
        fios.append(fio(P, .0019, 8))
        P = [q + np.array((l * .013 * t, -.007 * math.sin(t * 2), -.030 * t)) for t in np.linspace(0, 1, 10)]
        fios.append(fio(P, .0019, 8))
    LV, LF = juntar(fios)
    IV, IF = juntar(ilh)
    # faixa branca lateral
    fx = []
    for l in (1, -1):
        P = []
        for t in np.linspace(0, 1, 26):
            for w in (-1, -.33, .33, 1):
                L = volta([(l * .10, -.085 + .10 * t, .050 + .045 * t + w * .0045 * (1 - .5 * t))])[0]
                g = volta([(-l, 0, 0)])[0] - volta([(0, 0, 0)])[0]
                P.append(raio(arv, L, g, .0010))
        fx.append((np.array(P), grade(4, 26)))
    XV, XF = juntar(fx)
    for s, lado in ((1, "E"), (-1, "D")):
        e = lambda v, q: (v, q) if s > 0 else (v * (-1, 1, 1), [tuple(k)[::-1] for k in q])
        objeto(f"Bota_{lado}", *e(V, F), ["couro", "borracha"], "Calcados", m.astype(int))
        objeto(f"Bota_Sola_{lado}", *e(SV, SF), ["borracha", "couro"], "Calcados", sm.astype(int))
        objeto(f"Bota_Cadarco_{lado}", *e(LV, LF), ["borracha"], "Calcados")
        objeto(f"Bota_Ilhoses_{lado}", *e(IV, IF), ["prata"], "Calcados")
        objeto(f"Bota_Faixa_{lado}", *e(XV, XF), ["borracha"], "Calcados", solido=.0008)


# ================================================================== ESTUDIO
def estudio():
    c = COL["Estudio"]
    # fundo infinito circular: funciona de qualquer angulo
    perfil = [(.0001, 0), (5.5, 0)] + [(5.5 + math.sin(t) * 2, 2 - math.cos(t) * 2)
                                     for t in np.linspace(.05, math.pi / 2, 20)] + [(7.5, 9)]
    V = [(math.sin(a) * q, math.cos(a) * q, z) for q, z in perfil
         for a in np.linspace(0, math.tau, 72, endpoint=False)]
    material("fundo", (.17, .19, .235), .9)
    me = bpy.data.meshes.new("Fundo_Infinito")
    me.from_pydata(V, [], grade(72, len(perfil), True))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(MAT["fundo"])
    c.objects.link(bpy.data.objects.new("Fundo_Infinito", me))

    def mira(o, alvo):
        o.rotation_euler = (Vector(alvo) - o.location).to_track_quat("-Z", "Y").to_euler()

    for nome, loc, alvo, en, tam, cor in (
            ("Luz_Principal", (-1.7, -2.5, 2.75), (0, 0, 1.25), 105, 1.5, (1, .93, .85)),
            ("Luz_Preenchimento", (2.4, -2.1, 1.5), (0, 0, 1.1), 38, 2.4, (.78, .87, 1)),
            ("Luz_Contorno_E", (1.7, 1.5, 2.3), (0, 0, 1.35), 120, .7, (.70, .83, 1)),
            ("Luz_Contorno_D", (-1.8, 1.4, 1.9), (0, 0, 1.2), 70, .7, (1, .80, .58))):
        d = bpy.data.lights.new(nome, "AREA")
        d.energy, d.size, d.color = en, tam, cor
        o = bpy.data.objects.new(nome, d)
        o.location = loc
        c.objects.link(o)
        mira(o, alvo)
    w = bpy.data.worlds.new("Ravio_Estudio")
    w.use_nodes = True
    b = next(k for k in w.node_tree.nodes if k.type == "BACKGROUND")
    b.inputs[0].default_value, b.inputs[1].default_value = (.35, .42, .55, 1), .32
    cena.world = w
    for q, (nome, loc, alvo, lente) in enumerate((
            ("CAM_1_Frente", (0, -5.4, 1.0), (0, 0, .875), 85),
            ("CAM_2_Lateral", (-5.4, 0, 1.0), (0, 0, .875), 85),
            ("CAM_3_TresQuartos", (-2.9, -4.5, 1.25), (0, 0, .88), 85),
            ("CAM_4_Costas", (0, 3.0, 1.0), (0, 0, .875), 47),
            ("CAM_5_Rosto", (-.42, -1.40, 1.60), (0, -.01, 1.575), 85)), 1):
        d = bpy.data.cameras.new(nome)
        d.lens = lente
        o = bpy.data.objects.new(nome, d)
        o.location = loc
        c.objects.link(o)
        mira(o, alvo)
        cena.timeline_markers.new(nome, frame=q).camera = o
        if q == 1:
            cena.camera = o
    cena.frame_start, cena.frame_end = 1, 5
    r = cena.render
    r.resolution_x, r.resolution_y, r.fps = 1080, 1920, 24
    for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            r.engine = e
            break
        except TypeError:
            pass
    cena.eevee.taa_render_samples = 64
    if hasattr(cena.eevee, "use_shadows"):
        cena.eevee.use_shadows = True
    if hasattr(cena.eevee, "use_raytracing"):
        cena.eevee.use_raytracing = True
    r.filepath = "//ravio_"
    cena.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            cena.view_settings.look = look
            break
        except TypeError:
            pass


# ================================================================== MONTAGEM
cabeca()
olhos()
orelhas()
cabelo()
pescoco()
maos()
_arv = jaqueta()
gola()
cinto(_arv)
calca()
botas()
estudio()
cena.frame_set(1)
_tri = sum(len(p.vertices) - 2 for o in raiz.all_objects if o.type == "MESH" for p in o.data.polygons)
print(f"[OK] RAVIO pronto: {len(raiz.all_objects)} objetos, {_tri} triangulos")
if SALVAR_BLEND:
    try:
        bpy.ops.wm.save_as_mainfile(filepath=ARQUIVO, copy=True, compress=True)
        print("[OK] Copia salva em", ARQUIVO)
    except Exception as erro:
        print("[AVISO] Nao consegui salvar o .blend:", erro)

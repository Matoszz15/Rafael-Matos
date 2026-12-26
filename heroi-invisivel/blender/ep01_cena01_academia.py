"""
O HEROI INVISIVEL - EP. 1, CENA 1: apresentacao da Academia Aurea.

Plano aereo -> orbita de 360 graus -> mergulho ate o painel, que se acende.
12 segundos, 1080x1920, 24 FPS.

COMO USAR: Blender > aba Scripting > Open > este arquivo > Run Script.
O script cria uma cena nova (EP01_CENA01) e nao apaga nada do seu arquivo.
Rodar de novo recria somente essa cena.
"""
import bpy
import bmesh
import math
import random
from mathutils import Matrix, Vector, noise

# ------------------------------------------------------------------ ajustes
NOME = "EP01_CENA01"
FPS = 24
FIM = 288              # 12 s
FIM_ORBITA = 228       # quadro em que os 360 graus terminam
PAINEL_ACENDE = 222    # quadro em que o painel comeca a acender
AMOSTRAS = 32          # EEVEE: 16 = mais rapido, 64 = mais limpo
SAIDA = "//render/ep01_cena01/quadro_"

PAINEL = Vector((0, 19, 9.5))
NOMES = ["GABRIEL", "CAIO", "HENRIQUE", "TOMÁS", "DANTE", "MIGUEL",
         "ARTUR", "ENZO", "NICOLAS", "RAVI"]
POSICOES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 100]
NEVOA = (0.80, 0.47, 0.34, 1)

random.seed(7)


# ------------------------------------------------------------------ cena
def limpar():
    velha = bpy.data.scenes.get(NOME)
    if velha is None:
        return
    if len(bpy.data.scenes) == 1:
        bpy.data.scenes.new("Scene")
    for o in list(velha.collection.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(velha.collection.children):
        bpy.data.collections.remove(c)
    bpy.data.scenes.remove(velha)


limpar()
cena = bpy.data.scenes.new(NOME)
if bpy.context.window:
    bpy.context.window.scene = cena

COL = {}
for n in ("CAMERA", "LUZ", "CENARIO", "PAINEL", "ALUNOS", "AMBIENTE"):
    COL[n] = bpy.data.collections.new(f"{NOME}_{n}")
    cena.collection.children.link(COL[n])


def add(nome, dados, col, loc=(0, 0, 0), rot=(0, 0, 0), pai=None):
    o = bpy.data.objects.new(nome, dados)
    COL[col].objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if pai:
        o.parent = pai
    return o


# ------------------------------------------------------------------ animacao
def curvas(bloco):
    """F-curves do bloco, no Blender 4.x e no 5.x (acoes em camadas)."""
    acao = bloco.animation_data.action
    if hasattr(acao, "fcurves"):
        return list(acao.fcurves)
    return [f for l in acao.layers for s in l.strips
            for b in s.channelbags for f in b.fcurves]


def chaves(bloco, prop, pares, interp="BEZIER", ciclo=False):
    for quadro, valor in pares:
        setattr(bloco, prop, valor)
        bloco.keyframe_insert(prop, frame=quadro)
    for f in curvas(bloco):
        if f.data_path != prop:
            continue
        for k in f.keyframe_points:
            k.interpolation = interp
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        if ciclo:
            f.modifiers.new("CYCLES")
        f.update()


# ------------------------------------------------------------------ materiais
def material(nome, cor, rug=0.7, metal=0.0, emissao=0.0, padrao=None, brilho=None):
    """Principled com nevoa por distancia (barata: sem volumetrico)."""
    m = bpy.data.materials.new(f"HI_{nome}")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    p = n.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*cor, 1)
    p.inputs["Roughness"].default_value = rug
    p.inputs["Metallic"].default_value = metal
    p.inputs["Emission Color"].default_value = (*(brilho or cor), 1)
    p.inputs["Emission Strength"].default_value = emissao
    if padrao:
        co = n.new("ShaderNodeTexCoord")
        if padrao == "pedra":
            t = n.new("ShaderNodeTexBrick")
            t.inputs["Scale"].default_value = 0.35
            t.inputs["Mortar Size"].default_value = 0.012
            t.inputs["Color1"].default_value = (*cor, 1)
            t.inputs["Color2"].default_value = (*[c * 0.78 for c in cor], 1)
            t.inputs["Mortar"].default_value = (*[c * 0.45 for c in cor], 1)
            saida = t.outputs["Color"]
        else:
            t = n.new("ShaderNodeTexNoise")
            t.inputs["Scale"].default_value = {"grama": .12, "rocha": .06}[padrao]
            r = n.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].position = .35
            r.color_ramp.elements[1].position = .7
            r.color_ramp.elements[0].color = (*[c * 0.6 for c in cor], 1)
            r.color_ramp.elements[1].color = (*[c * 1.35 for c in cor], 1)
            l.new(t.outputs[0], r.inputs[0])
            saida = r.outputs["Color"]
        l.new(co.outputs["Object"], t.inputs["Vector"])
        l.new(saida, p.inputs["Base Color"])
    cam = n.new("ShaderNodeCameraData")
    conta = n.new("ShaderNodeMapRange")
    conta.inputs["From Min"].default_value = 70
    conta.inputs["From Max"].default_value = 480
    conta.inputs["To Max"].default_value = 0.80
    nev = n.new("ShaderNodeEmission")
    nev.inputs["Color"].default_value = NEVOA
    nev.inputs["Strength"].default_value = 0.6
    mix = n.new("ShaderNodeMixShader")
    out = n.new("ShaderNodeOutputMaterial")
    l.new(cam.outputs["View Distance"], conta.inputs["Value"])
    l.new(conta.outputs["Result"], mix.inputs[0])
    l.new(p.outputs[0], mix.inputs[1])
    l.new(nev.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs["Surface"])
    return m


M = {
    "pedra": material("Pedra", (.50, .45, .40), .85, padrao="pedra"),
    "muro": material("Muro", (.74, .66, .55), .8),
    "madeira": material("Madeira", (.17, .055, .035), .55),
    "telha": material("Telha", (.045, .075, .105), .42),
    "ouro": material("Ouro", (.95, .60, .16), .28, 1),
    "janela": material("Janela", (.30, .13, .04), .5, emissao=1.1, brilho=(1, .42, .10)),
    "grama": material("Grama", (.11, .17, .055), .95, padrao="grama"),
    "rocha": material("Rocha", (.17, .19, .23), .95, padrao="rocha"),
    "tronco": material("Tronco", (.10, .055, .03), .9),
    "folha": material("Folha", (.90, .47, .06), .75),
    "pele": material("Pele", (.52, .28, .17), .55),
    "cabelo": material("Cabelo", (.03, .018, .012), .5),
    "Ouro_uni": material("UniformeOuro", (.025, .023, .028), .6),
    "Prata_uni": material("UniformePrata", (.55, .58, .63), .6),
    "Cinza_uni": material("UniformeCinza", (.15, .15, .155), .8),
    "arena": material("Arena", (.38, .10, .065), .75),
    "bandeira": material("Bandeira", (.42, .02, .025), .7),
    "painel": material("PainelFundo", (.012, .012, .016), .3),
}


# ------------------------------------------------------------------ malhas
class Malha:
    """Junta pecas simples em um objeto so (leve para a GTX 1650)."""

    def __init__(self):
        self.bm, self.mats = bmesh.new(), []

    def _mat(self, faces, mat, liso=False):
        if mat not in self.mats:
            self.mats.append(mat)
        for f in faces:
            f.material_index, f.smooth = self.mats.index(mat), liso

    def _novo(self, r, mat, liso=False):
        self._mat({f for v in r["verts"] for f in v.link_faces}, mat, liso)
        return self

    def caixa(self, c, t, mat):
        mtx = Matrix.Translation(c) @ Matrix.Diagonal((*t, 1))
        return self._novo(bmesh.ops.create_cube(self.bm, size=1, matrix=mtx), mat)

    def cone(self, c, r1, r2, h, mat, seg=16, liso=True, rot=None):
        mtx = Matrix.Translation(c) @ (rot or Matrix())
        return self._novo(bmesh.ops.create_cone(
            self.bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2,
            depth=h, matrix=mtx), mat, liso)

    def esfera(self, c, t, mat, sub=2):
        mtx = Matrix.Translation(c) @ Matrix.Diagonal((*t, 1))
        return self._novo(bmesh.ops.create_icosphere(
            self.bm, subdivisions=sub, radius=1, matrix=mtx), mat, True)

    def telhado(self, c, larg, prof, alt, mat, aba=1.4):
        """Telhado de quatro aguas, curvo, com os cantos erguidos."""
        w, d, seg, aneis = larg / 2 + aba, prof / 2 + aba, 8, 7
        cume = (max(w - d * .92, .15), .12) if w >= d else (.12, max(d - w * .92, .15))
        linhas = []
        for i in range(aneis):
            t = i / (aneis - 1)
            a, b = w + (cume[0] - w) * t, d + (cume[1] - d) * t
            z = alt * t ** 1.45
            cantos = [(-a, -b), (a, -b), (a, b), (-a, b)]
            linha = []
            for k in range(4):
                (x0, y0), (x1, y1) = cantos[k], cantos[(k + 1) % 4]
                for s in range(seg):
                    u = s / seg
                    sobe = abs(2 * u - 1) ** 6 * .85 * (1 - t) ** 3
                    linha.append(self.bm.verts.new(Vector(c) + Vector(
                        (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z + sobe))))
            linhas.append(linha)
        n, faces = seg * 4, []
        for a, b in zip(linhas, linhas[1:]):
            for i in range(n):
                j = (i + 1) % n
                faces.append(self.bm.faces.new((a[i], a[j], b[j], b[i])))
        faces += [self.bm.faces.new(linhas[-1]),
                  self.bm.faces.new(list(reversed(linhas[0])))]
        self._mat(faces, mat)
        return self

    def dados(self, nome):
        me = bpy.data.meshes.new(nome)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(M[m])
        return me


# ------------------------------------------------------------------ cenario
def predio(m, c, larg, prof, alt, andares=1, janelas=True):
    x, y, z = c
    m.caixa((x, y, z + .4), (larg + 1.6, prof + 1.6, .8), "pedra")
    z += .8
    for a in range(andares):
        k = 1 - .24 * a
        w, d = larg * k, prof * k
        m.caixa((x, y, z + alt / 2), (w, d, alt), "muro")
        nx, ny = max(2, round(w / 3)), max(2, round(d / 3))
        for i in range(nx + 1):
            for s in (-1, 1):
                px = x - w / 2 + w * i / nx
                m.caixa((px, y + s * d / 2, z + alt / 2), (.34, .34, alt), "madeira")
                if janelas and i < nx:
                    m.caixa((px + w / nx / 2, y + s * (d / 2 + .02), z + alt * .52),
                            (w / nx * .42, .08, alt * .42), "janela")
        for i in range(1, ny):
            for s in (-1, 1):
                m.caixa((x + s * w / 2, y - d / 2 + d * i / ny, z + alt / 2),
                        (.34, .34, alt), "madeira")
        m.caixa((x, y, z + alt - .2), (w + .5, d + .5, .4), "madeira")
        th = min(w, d) * (.36 if a == andares - 1 else .2)
        m.telhado((x, y, z + alt), w, d, th, "telha")
        z += alt + th * .55
    return z


chao = Malha()
chao.caixa((0, 0, -.25), (900, 900, .5), "grama")
add("Terreno", chao.dados("Terreno"), "CENARIO", (0, 0, -.06))

patio = Malha()
patio.caixa((0, 0, .05), (64, 64, .3), "pedra")
patio.caixa((0, -58, .02), (7, 54, .2), "pedra")
add("Patio", patio.dados("Patio"), "CENARIO")

arena = Malha()
arena.cone((0, -4, .45), 7.4, 7.2, .5, "ouro", 64, False)
arena.cone((0, -4, .5), 6.9, 6.9, .5, "arena", 64, False)
for i in range(4):                                       # escadaria do painel
    arena.caixa((0, 17.6 + i * .5, .35 + i * .3), (13 - i * .5, 5 - i, .35), "pedra")
add("Arena", arena.dados("Arena"), "CENARIO")

ed = Malha()
predio(ed, (0, 27, .2), 26, 9, 6.5, 3)                   # salao principal
for s in (-1, 1):
    predio(ed, (s * 28, 0, .2), 6, 42, 4)                # alas laterais
    predio(ed, (s * 17, -28, .2), 20, 5, 3.6)            # muro sul
    for t in (-1, 1):
        predio(ed, (s * 28, t * 28, .2), 8, 8, 5, 3)     # torres dos cantos
    ed.caixa((s * 5, -28, 3.6), (1, 1, 7), "madeira")    # portao
ed.telhado((0, -28, 7), 11, 3, 2, "telha")
ed.caixa((0, -28, 6.5), (12, .8, .8), "madeira")
add("Edificios", ed.dados("Edificios"), "CENARIO")

serra = Malha()
for i in range(46):
    a, r = i / 46 * math.tau + random.uniform(-.05, .05), random.uniform(210, 330)
    h = random.uniform(45, 115)
    serra.cone((math.cos(a) * r, math.sin(a) * r, h / 2 - 3), h * .95,
               h * .05, h, "rocha", 9, False, Matrix.Rotation(random.random() * 6, 4, "Z"))
bmesh.ops.subdivide_edges(serra.bm, edges=serra.bm.edges[:], cuts=5, use_grid_fill=True)
for v in serra.bm.verts:                                 # cristas e vales
    p = v.co * .035
    v.co += noise.noise_vector(p) * 15 + noise.noise_vector(p * 3.1) * 5
add("Montanhas", serra.dados("Montanhas"), "CENARIO")

# arvores: 3 malhas, muitas copias (instancias nao gastam memoria extra)
arvores = []
for v in range(3):
    a = Malha()
    a.cone((0, 0, 1.4), .32, .2, 2.8, "tronco", 8)
    for _ in range(8):
        a.esfera((random.uniform(-1.3, 1.3), random.uniform(-1.3, 1.3),
                  random.uniform(2.9, 4.9)), [random.uniform(.8, 1.35)] * 3, "folha")
    arvores.append(a.dados(f"Arvore{v}"))
n = 0
while n < 420:
    x, y = random.uniform(-150, 150), random.uniform(-150, 150)
    if max(abs(x), abs(y)) < 37 or (abs(x) < 7 and y < 0):
        continue
    o = add("Arvore", random.choice(arvores), "AMBIENTE", (x, y, 0),
            (0, 0, random.random() * 6))
    o.scale = [random.uniform(.8, 1.6)] * 3
    n += 1
for x, y in [(-21, 14), (21, 14), (-21, -20), (21, -20)]:
    add("Arvore", random.choice(arvores), "AMBIENTE", (x, y, .2))

# bandeiras ao vento
for i, (x, y) in enumerate([(sx * 9, yy) for sx in (-1, 1) for yy in (-19, 13)]):
    h = Malha()
    h.cone((0, 0, 3.6), .09, .07, 7.2, "ouro", 8)
    add("Mastro", h.dados("Mastro"), "CENARIO", (x, y, .2))
    me = bpy.data.meshes.new("Bandeira")
    gx, gz = 14, 8
    me.from_pydata([(a / gx * 2.6, 0, b / gz * 1.5) for b in range(gz + 1) for a in range(gx + 1)],
                   [], [(b * (gx + 1) + a, b * (gx + 1) + a + 1, (b + 1) * (gx + 1) + a + 1,
                         (b + 1) * (gx + 1) + a) for b in range(gz) for a in range(gx)])
    me.materials.append(M["bandeira"])
    me.shade_smooth()
    b = add("Bandeira", me, "CENARIO", (x + .08, y, 5.6))
    chaves(b, "rotation_euler", [(1 + i * 5, (0, 0, -.18)), (33 + i * 5, (0, 0, .2)),
                                 (65 + i * 5, (0, 0, -.18))], ciclo=True)
    for esc, alt in ((1.2, .16), (.6, .06)):
        w = b.modifiers.new("Vento", "WAVE")
        w.use_y = False
        w.height, w.width, w.narrowness = alt, esc, 2.2
        w.speed, w.time_offset = .06, -200
        # ondula para os lados (normal do tecido), nao para cima
        w.use_normal = True
        w.use_normal_x = w.use_normal_z = False


# ------------------------------------------------------------------ alunos
def corpo_dados(classe):
    u = f"{classe}_uni"
    c = Malha()
    faixa = "bandeira" if classe == "Cinza" else "ouro"
    for s in (-1, 1):                                    # base de luta
        c.cone((s * .17, s * .14, .42), .10, .15, .84, u, 10,
               rot=Matrix.Rotation(-s * .3, 4, "X"))
        c.esfera((s * .17, s * .27 + .06, .05), (.08, .15, .06), "cabelo", 1)
    c.cone((0, 0, 1.08), .19, .25, .56, u, 12)
    c.esfera((0, 0, 1.34), (.27, .17, .13), u)
    c.cone((0, 0, .85), .205, .205, .08, faixa, 12)
    c.cone((0, 0, 1.47), .06, .06, .14, "pele", 8)
    c.esfera((0, .01, 1.64), (.125, .14, .16), "pele")
    c.esfera((0, -.025, 1.70), (.145, .15, .145), "cabelo")
    return c.dados(f"Aluno{classe}")


def braco_dados(classe):
    b = Malha()
    b.cone((0, 0, -.25), .055, .085, .5, f"{classe}_uni", 8)
    b.esfera((0, 0, -.55), (.055, .055, .07), "pele", 1)
    return b.dados(f"Braco{classe}")


CORPO = {c: corpo_dados(c) for c in ("Ouro", "Prata", "Cinza")}
BRACO = {c: braco_dados(c) for c in ("Ouro", "Prata", "Cinza")}


def aluno(classe, x, y, z, giro=0.0, atraso=0, periodo=36):
    o = add(f"Aluno_{classe}", CORPO[classe], "ALUNOS", (x, y, z), (0, 0, giro))
    e = random.uniform(.94, 1.05)
    o.scale = (e, e, e)
    q, m = 1 - atraso, periodo // 2
    dx, dy = -math.sin(giro) * .12, math.cos(giro) * .12
    # o corpo avanca e gira o quadril a cada golpe
    chaves(o, "location", [(q, (x, y, z)), (q + 7, (x + dx, y + dy, z - .05)),
                           (q + m, (x, y, z)), (q + m + 7, (x + dx, y + dy, z - .05)),
                           (q + periodo, (x, y, z))], ciclo=True)
    chaves(o, "rotation_euler", [(q, (0, 0, giro)), (q + 7, (0, 0, giro + .22)),
                                 (q + m, (0, 0, giro)), (q + m + 7, (0, 0, giro - .22)),
                                 (q + periodo, (0, 0, giro))], ciclo=True)
    for s in (-1, 1):
        b = add("Braco", BRACO[classe], "ALUNOS", (s * .29, 0, 1.36), pai=o)
        guarda, soco = (.95, 0, s * .15), (1.62, 0, -s * .1)
        t = q if s == 1 else q + m
        chaves(b, "rotation_euler", [(t, guarda), (t + 7, soco), (t + 11, soco),
                                     (t + 19, guarda), (t + periodo, guarda)], ciclo=True)


for lado in (-1, 1):
    for fila in range(6):
        for c in range(4):
            classe = "Ouro" if fila == 5 else "Prata" if fila >= 3 else "Cinza"
            aluno(classe, lado * (11.5 + c * 2.5), -15 + fila * 4.6, .2,
                  atraso=fila * 2 + random.randint(0, 2))
aluno("Ouro", -.95, -4, .75, -math.pi / 2, 0, 30)                    # duelo na arena
aluno("Prata", .95, -4, .75, math.pi / 2, 12, 30)

# ------------------------------------------------------------------ painel
q = Malha()
q.caixa((0, 0, 0), (8.6, .5, 13), "painel")
for s in (-1, 1):
    q.caixa((s * 4.5, 0, -.6), (.5, .8, 15), "ouro")
q.caixa((0, 0, 6.7), (10.4, .9, .5), "ouro")
q.caixa((0, 0, -6.6), (9.4, .8, .35), "ouro")
q.telhado((0, 0, 6.95), 10, 1.2, 1.3, "telha", .8)
painel = add("Painel", q.dados("Painel"), "PAINEL", PAINEL)


def texto(txt, x, z, tam, quadro, forca, cor, alinha="LEFT"):
    t = bpy.data.curves.new(f"Txt_{txt}", "FONT")
    t.body, t.size, t.align_x, t.align_y = txt, tam, alinha, "CENTER"
    t.extrude = .02
    m = material(f"Luz_{txt}", (.02, .02, .022), .4, brilho=cor)
    M[f"txt_{txt}"] = m
    t.materials.append(m)
    e = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"
             ).inputs["Emission Strength"]
    # pisca uma vez e firma, como um letreiro que liga
    for f, v in ((1, .02), (quadro, .02), (quadro + 3, forca * .8),
                 (quadro + 5, forca * .25), (quadro + 10, forca)):
        e.default_value = v
        e.keyframe_insert("default_value", frame=f)
    return add(f"Txt_{txt}", t, "PAINEL", (x, -.29, z), (math.pi / 2, 0, 0), painel)


OURO, PRATA, CINZA = (1, .62, .15), (.65, .78, 1), (.42, .42, .45)
texto("ACADEMIA ÁUREA", 0, 5.6, .82, PAINEL_ACENDE, 4, OURO, "CENTER")
for i, (pos, nome) in enumerate(zip(POSICOES, NOMES)):
    z = 4.1 - i * 1.02 - (.45 if pos == 100 else 0)
    cor = OURO if i < 3 else PRATA if i < 7 else CINZA
    forca = 6 if i == 0 else 2.6 if i < 7 else 1.3
    f = PAINEL_ACENDE + 6 + i * 3
    texto(f"{pos}º", -3.75, z, .72, f, forca, cor)
    texto(nome, -1.7, z, .95 if i == 0 else .74, f, forca, cor)

# ------------------------------------------------------------------ folhas
folha = Malha()
folha.caixa((0, 0, 0), (.16, .09, .008), "folha")
fd = folha.dados("FolhaSolta")
for i in range(90):
    x, y, z = random.uniform(-13, 13), random.uniform(-22, 16), random.uniform(1, 17)
    dur, a = random.randint(150, 260), random.uniform(0, 260)
    o = add("Folha", fd, "AMBIENTE")
    chaves(o, "location", [(1 - a, (x, y, z + 5)), (1 - a + dur / 2, (x + 1.6, y + .8, z / 2 + 2.5)),
                           (1 - a + dur, (x + .4, y + 2, .4))], "LINEAR", True)
    chaves(o, "rotation_euler", [(1 - a, (0, 0, 0)), (1 - a + dur, (9, 14, 7))], "LINEAR", True)

# ------------------------------------------------------------------ luz
w = bpy.data.worlds.new("HI_Amanhecer")
cena.world = w
w.use_nodes = True
n, l = w.node_tree.nodes, w.node_tree.links
n.clear()
co, sep, rampa = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                                     "ShaderNodeValToRGB"))
bg, out = n.new("ShaderNodeBackground"), n.new("ShaderNodeOutputWorld")
cr = rampa.color_ramp
cr.elements[0].position, cr.elements[0].color = 0, NEVOA
cr.elements[1].position, cr.elements[1].color = .75, (.075, .16, .36, 1)
cr.elements.new(.12).color = (.92, .55, .40, 1)
cr.elements.new(.32).color = (.42, .40, .52, 1)
l.new(co.outputs["Generated"], sep.inputs[0])
l.new(sep.outputs["Z"], rampa.inputs[0])
l.new(rampa.outputs[0], bg.inputs[0])
l.new(bg.outputs[0], out.inputs[0])
bg.inputs[1].default_value = .55

sol = bpy.data.lights.new("Sol", "SUN")
sol.energy, sol.color, sol.angle = 3.6, (1, .70, .43), math.radians(1.5)
add("Sol", sol, "LUZ", (0, 0, 60), (math.radians(63), 0, math.radians(-52)))

brilho = bpy.data.lights.new("BrilhoPainel", "AREA")
brilho.shape, brilho.size, brilho.size_y = "RECTANGLE", 8, 11
brilho.color = (1, .66, .28)
add("BrilhoPainel", brilho, "LUZ", PAINEL + Vector((0, -.8, 0)), (math.radians(-90), 0, 0))
chaves(brilho, "energy", [(1, 0), (PAINEL_ACENDE, 0), (PAINEL_ACENDE + 40, 900)])

# ------------------------------------------------------------------ camera
giro = add("CTRL_Orbita", None, "CAMERA")                # gira os 360 graus
alvo = add("CTRL_Alvo", None, "CAMERA")                  # para onde ela olha
giro.empty_display_size, alvo.empty_display_type = 6, "SPHERE"
cd = bpy.data.cameras.new("Camera")
cam = add("CAM_Cena01", cd, "CAMERA", pai=giro)
cena.camera = cam
cd.clip_end = 1200


def angulo(f):
    """Velocidade constante no comeco, desacelerando ate parar em 360."""
    t, freio = min((f - 1) / (FIM_ORBITA - 1), 1), .55
    v = 1 / (freio + (1 - freio) / 2)
    if t <= freio:
        s = v * t
    else:
        u = t - freio
        s = v * (freio + u - u * u / (2 * (1 - freio)))
    return math.tau * s


chaves(giro, "rotation_euler",
       [(f, (0, 0, angulo(f))) for f in [*range(-11, FIM_ORBITA, 12), FIM_ORBITA]])  # ja comeca em movimento
chaves(cam, "location", [(1, (0, -92, 50)), (110, (0, -80, 38)), (190, (0, -62, 28)),
                         (250, (0, -18, 14)), (FIM, (0, -2.5, 8.2))])
chaves(alvo, "location", [(1, (0, 0, -5)), (170, (0, 4, 4)), (250, (0, 18, 8.8)),
                          (FIM, tuple(PAINEL + Vector((0, 0, .2))))])
chaves(cd, "lens", [(1, 24), (190, 26), (FIM, 33)])      # zoom in discreto

tr = cam.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = alvo, "TRACK_NEGATIVE_Z", "UP_Y"
cd.dof.use_dof = True
cd.dof.focus_object = alvo
for f, v in ((1, 8.0), (200, 4.0), (FIM, .8)):           # foco fecha no painel
    cd.dof.aperture_fstop = v
    cd.keyframe_insert("dof.aperture_fstop", frame=f)

# ------------------------------------------------------------------ render
r = cena.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps, cena.frame_start, cena.frame_end = FPS, 1, FIM
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        r.engine = e
        break
    except TypeError:
        continue
cena.eevee.taa_render_samples = AMOSTRAS
if hasattr(cena.eevee, "use_shadows"):
    cena.eevee.use_shadows = True
r.image_settings.file_format = "PNG"      # PNG: se travar, continua de onde parou
r.use_overwrite = False
r.filepath = SAIDA
cena.view_settings.view_transform = "AgX"
for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try:
        cena.view_settings.look = look
        break
    except TypeError:
        continue
cena.view_settings.exposure = .1

for nome, f in (("ORBITA_360", 1), ("MERGULHO", 190), ("PAINEL_ACENDE", PAINEL_ACENDE)):
    cena.timeline_markers.new(nome, frame=f)
cena.frame_set(1)
print(f"[OK] {NOME}: {len(cena.objects)} objetos, {FIM / FPS:.0f} s")

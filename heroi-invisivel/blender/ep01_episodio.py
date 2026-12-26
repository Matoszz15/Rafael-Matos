"""
O HEROI INVISIVEL - EPISODIO 1 completo (44 s, 1080x1920, 24 FPS), Blender 4.5 / 5.x

Monta o episodio a partir de gabriel/Herois_Ravi_e_Gabriel.blend:
  blender -b gabriel/Herois_Ravi_e_Gabriel.blend --python blender/ep01_episodio.py
Salva episodio01/EP01_heroi_invisivel.blend. O arquivo dos personagens nao muda.

Uma linha do tempo so: os marcadores trocam a camera em cada plano.
Falas e tempos vem do audio aprovado (arquivo de audio do ep 01 na pasta audio); nada foi inventado.
"""
import glob
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.dirname(AQUI)
FPS, FIM = 24, 1056
rng = random.Random(5)


def Q(t):
    """Segundos do audio -> quadro."""
    return 1 + t * FPS


# plano: (primeiro quadro, ultimo quadro)
P = dict(S01=(1, 245), S02=(246, 392), S03=(393, 414), S04=(415, 466), S05=(467, 503), S06=(504, 553),
         S07=(554, 645), S08=(646, 704), S09=(705, 732), S09B=(733, 753), S09C=(754, 777), S10=(778, 867), S11=(868, 893), S12=(894, 930),
         S13=(931, FIM))

# ================================================================== CENARIO DA ACADEMIA
src = open(os.path.join(AQUI, "ep01_cena01_academia.py"), encoding="utf-8").read()
for a, b in (('NOME = "EP01_CENA01"', 'NOME = "EP01"'), ("FIM = 288 ", "FIM = 1056 "),
             ("PAINEL_ACENDE = 222", "PAINEL_ACENDE = 98")):
    assert a in src, a
    src = src.replace(a, b)
E = {"__name__": "academia"}
exec(compile(src, "academia", "exec"), E)
cena, add, chaves, curvas, Malha, M, COL = (E[k] for k in ("cena", "add", "chaves", "curvas", "Malha", "M", "COL"))
for o in list(COL["CAMERA"].objects):
    bpy.data.objects.remove(o, do_unlink=True)
cena.timeline_markers.clear()
for n in ("Ouro_uni", "Prata_uni", "Cinza_uni"):         # uniforme branco para todos, como na plateia de perto
    p = next(x for x in M[n].node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    for k in list(p.links):
        M[n].node_tree.links.remove(k)
    p.default_value = (.72, .71, .69, 1)
for n in ("PLATEIA", "GARAGEM", "LUZ_ATOR"):
    COL[n] = bpy.data.collections.new(f"EP01_{n}")
    cena.collection.children.link(COL[n])
ELENCO = {}
for nome, col in (("RAVI", "RAVI_Personagem"), ("GABRIEL", "PERSONAGEM_GABRIEL")):
    ELENCO[nome] = bpy.data.collections[col]
    cena.collection.children.link(ELENCO[nome])

# ================================================================== ALUNOS DA PLATEIA (rosto de um, cabelo do outro)
fr = open(os.path.join(AQUI, "personagem_ravi.py"), encoding="utf-8").read()
fg = open(os.path.join(AQUI, "personagem_gabriel.py"), encoding="utf-8").read()


def trecho(s, ini, fim):
    i = s.index(ini)
    return s[i:s.index(fim, i)]


cr, cg = (trecho(s, "def cabelo():", "# ================================================================== CORPO") for s in (fr, fg))


def aluno_fonte(nome, s, meu, outro, marca):
    s = s.replace(meu, outro).replace(marca, nome).replace("PERSONAGEM_" + nome, nome + "_Personagem")
    s = s.replace("QUALIDADE = 1.0 ", "QUALIDADE = 1.4 ").replace("TESTE = True ", "TESTE = False ")
    s = s.replace("SALVAR_BLEND = True ", "SALVAR_BLEND = False ").replace("\nirmaos()\n", "\n")
    s = s.replace('limpar("IRMAOS")\n', "")
    g = {"__name__": nome}
    exec(compile(s, nome, "exec"), g)
    for m, prop in (("cabelo", "cabelo"), ("pele", "tom"), ("rosto", "tom")):
        nt = g["MAT"][m].node_tree
        p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_type, at.attribute_name = "INSTANCER", prop
        if m == "cabelo":
            nt.links.new(at.outputs["Color"], p.inputs["Base Color"])
        else:
            mx = nt.nodes.new("ShaderNodeVectorMath")
            mx.operation = "MULTIPLY"
            de = p.inputs["Base Color"].links
            if de:
                nt.links.new(de[0].from_socket, mx.inputs[0])
            else:
                mx.inputs[0].default_value = p.inputs["Base Color"].default_value[:3]
            nt.links.new(at.outputs["Color"], mx.inputs[1])
            nt.links.new(mx.outputs[0], p.inputs["Base Color"])
    for o in list(g["raiz"].all_objects):                # plateia leve: sem detalhes que nao aparecem de longe
        if any(k in o.name for k in ("Costuras", "Ilhoses", "Unhas", "Lingua", "Filete", "Emblema_Fundo")):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        for md in [k for k in o.modifiers if k.type == "SUBSURF"]:
            o.modifiers.remove(md)
    bpy.data.scenes.remove(g["cena"])
    return g["raiz"], g["rig"]


ALUNOS = {"ALUNOA": aluno_fonte("ALUNOA", fr, cr, cg, "RAVI"), "ALUNOB": aluno_fonte("ALUNOB", fg, cg, cr, "GABRIEL")}

for s in list(bpy.data.scenes):
    if s != cena:
        bpy.data.scenes.remove(s)
if bpy.context.window:
    bpy.context.window.scene = cena
bancada = bpy.data.scenes.new("_poses")                  # cena leve so para calcular poses


# ================================================================== ATOR
class Ator:
    """Biblioteca de poses + chaves de um personagem. Frente = -Y, esquerda dele = +X."""

    def __init__(self, nome, raiz, rig):
        self.nome, self.rig, self.pb = nome, rig, rig.pose.bones
        self.base_o = rig.parent
        self.r = self.pb["rosto"]
        rig.animation_data_clear()
        self.lib, self.ult = {}, {}
        self.ossos = [b.name for b in self.pb if b.name not in ("raiz", "rosto") and not b.name.startswith(
            ("mao_ik", "cotovelo", "cinto"))]
        bancada.collection.objects.link(rig)
        self.vl = bancada.view_layers[0]
        for k in self.r.keys():
            if isinstance(self.r[k], float):
                self.r[k] = 0.0

    # ---- montar poses
    def limpa(self):
        for b in self.pb:
            if b.name != "rosto":
                b.rotation_quaternion, b.location = (1, 0, 0, 0), (0, 0, 0)

    def aponta(self, nome, d, z=None):
        self.vl.update()
        o = self.pb[nome]
        y = Vector(d).normalized()
        zz = Vector(z) if z else o.matrix.to_3x3().col[2]
        x = y.cross(zz).normalized()
        m = Matrix((x, y, x.cross(y))).transposed().to_4x4()
        m.translation = o.matrix.translation
        o.matrix = m
        self.vl.update()

    def gira(self, nome, a, eixo="X"):
        b = self.pb[nome]
        q = Quaternion({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[eixo], a)
        b.rotation_quaternion = b.rotation_quaternion @ q

    def coluna(self, curva=0.0, giro=0.0):
        for n, k in (("coluna1", .36), ("coluna2", .36), ("peito", .28)):
            self.gira(n, curva * k)
            self.gira(n, giro * k, "Y")

    def cabeca(self, baixa=0.0, giro=0.0, tomba=0.0):
        self.gira("pescoco", baixa * .35)
        self.gira("pescoco", giro * .35, "Y")
        self.gira("cabeca", baixa * .65)
        self.gira("cabeca", giro * .65, "Y")
        self.gira("cabeca", tomba, "Z")

    def dedos(self, l, f=1.0):
        for d in ("indicador", "medio", "anelar", "minimo"):
            for k, a in ((1, 1.25), (2, 1.55), (3, .95)):
                self.gira(f"{d}{k}{l}", a * f)
        for k, a in ((1, .35), (2, .60), (3, .65)):
            self.gira(f"polegar{k}{l}", a * f)

    def quadril(self, giro=0.0, baixa=0.0, frente=0.0, lado=0.0):
        b = self.pb["quadril"]
        b.location = (lado, -baixa, frente)
        b.rotation_quaternion = Quaternion((0, 1, 0), giro)

    def pe(self, l, dx=0, dy=0, dz=0, rx=0.0, rz=0.0):
        self.vl.update()
        m = self.pb["pe_ik" + l].matrix.copy()
        t = m.translation + Vector((dx, dy, dz))
        m = (Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(rx, 4, "X") @ m.to_3x3().to_4x4())
        m.translation = t
        self.pb["pe_ik" + l].matrix = m
        self.vl.update()

    def braco(self, l, sup, ant, mao=None, dobra=None):
        """Direcoes para o lado esquerdo; no direito o X e espelhado."""
        s = 1 if l == ".L" else -1
        e = lambda v: (v[0] * s, v[1], v[2])
        self.aponta("braco" + l, e(sup), e(dobra or (0, -1, .1)))
        self.aponta("antebraco" + l, e(ant), e(dobra or (0, -1, .1)))
        if mao:
            self.aponta("mao" + l, e(mao[0]), e(mao[1]))

    def gira_mundo(self, nome, eixo, a):
        """Gira um osso em torno de um eixo do corpo do ator, sem tirar a junta do lugar."""
        self.vl.update()
        o = self.pb[nome]
        m = Matrix.Rotation(a, 4, Vector(eixo)) @ o.matrix.to_3x3().to_4x4()
        m.translation = o.matrix.translation
        o.matrix = m
        self.vl.update()

    def poe(self, nome, lugar, giro=None):
        """Leva um osso solto (pe, joelho) a um ponto; giro parte da orientacao de repouso."""
        o = self.pb[nome]
        m = ((giro or Matrix.Identity(3)) @ o.bone.matrix_local.to_3x3()).to_4x4()
        m.translation = lugar
        o.matrix = m
        self.vl.update()

    def pose(self, nome, f):
        self.limpa()
        f(self)
        self.vl.update()
        self.lib[nome] = {n: (self.pb[n].rotation_quaternion.copy(), self.pb[n].location.copy()) for n in self.ossos}

    # ---- chaves
    def em(self, quadro, nome, mistura=None, k=0.0):
        """Grava uma pose no quadro; pode misturar com outra pose."""
        for n, (q, l) in self.lib[nome].items():
            if mistura:
                q2, l2 = self.lib[mistura][n]
                q, l = q.slerp(q2, k), l.lerp(l2, k)
            q = q.copy()
            if n in self.ult and self.ult[n].dot(q) < 0:
                q.negate()
            self.ult[n] = q
            b = self.pb[n]
            b.rotation_quaternion, b.location = q, l
            b.keyframe_insert("rotation_quaternion", frame=quadro)
            if n in ("quadril", "pe_ik.L", "pe_ik.R", "joelho.L", "joelho.R"):
                b.keyframe_insert("location", frame=quadro)

    def plano(self, quadros, passos, lugar, olha):
        """passos = [(quadro, pose)]; o personagem fica em 'lugar' virado para 'olha' (ponto)."""
        a, b = quadros
        d = Vector(olha) - Vector(lugar)
        rz = math.atan2(d.x, -d.y)
        for q in (a, b):
            self.base_o.location, self.base_o.rotation_euler = lugar, (0, 0, rz)
            self.base_o.keyframe_insert("location", frame=q)
            self.base_o.keyframe_insert("rotation_euler", frame=q)
        passos = [(k[0], *k[1:]) for k in passos]
        if passos[0][0] > a:
            passos.insert(0, (a, *passos[0][1:]))
        if passos[-1][0] < b:
            passos.append((b, *passos[-1][1:]))
        for k in passos:
            self.em(*k)

    def rosto(self, nome, pares):
        for q, v in pares:
            self.r[nome] = float(v)
            self.r.keyframe_insert(f'["{nome}"]', frame=q)

    def emocao(self, quadros, **v):
        """Fixa emocoes durante um plano, com leve crescimento."""
        a, b = quadros
        for n, k in v.items():
            k = k if isinstance(k, tuple) else (k * .85, k)
            self.rosto(n, [(a - 1, 0), (a, k[0]), (b, k[1]), (b + 1, 0)])

    def pisca(self, quadros):
        for q in quadros:
            for l in "ED":
                self.rosto(f"piscar_{l}", [(q - 2, 0), (q, 1), (q + 3, 0)])

    def fala(self, palavras):
        """palavras = [(inicio s, fim s, [(visema, forca), ...])]: articula so quando ha voz."""
        marcas = {}
        for t0, t1, vs in palavras:
            f0, f1 = Q(t0), Q(t1)
            c = [f0 + (f1 - f0) * (i + .5) / len(vs) for i in range(len(vs))]
            passo = (f1 - f0) / len(vs)
            for (v, k), q in zip(vs, c):
                q = q - .6                               # a boca antecipa o som
                larg = max(passo * .95, 1.3)
                marcas.setdefault(v, []).append((q, larg, k))
        for v, ms in marcas.items():
            qs = sorted({round(q + d * w) for q, w, _ in ms for d in (-1, 0, 1)})
            for q in qs:
                x = max(max(0, 1 - abs(q - c) / (w * 1.05)) * k if abs(q - c) >= .6 else k for c, w, k in ms)
                self.rosto(v, [(q, x)])

    def vivo(self, forca=1.0):
        """Respiracao e micro movimentos continuos: ninguem fica parado."""
        ale = random.Random(self.nome)
        cur = {}
        for f in curvas(self.rig):
            for k in f.keyframe_points:
                k.interpolation = "BEZIER"
                k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
            f.update()
            cur[(f.data_path, f.array_index)] = f
        for n, eixo, am, esc in (("peito", 1, .016, 30), ("peito", 2, .008, 52), ("cabeca", 1, .020, 34),
                                 ("cabeca", 2, .024, 47), ("cabeca", 3, .012, 58), ("coluna1", 3, .008, 61),
                                 ("braco.L", 1, .014, 38), ("braco.R", 1, .014, 43), ("antebraco.L", 1, .018, 36),
                                 ("antebraco.R", 1, .018, 41)):
            f = cur.get((f'pose.bones["{n}"].rotation_quaternion', eixo))
            if f:
                m = f.modifiers.new("NOISE")
                m.strength, m.scale, m.phase, m.depth = am * 2 * forca, esc, ale.uniform(0, 900), 0
        for l in (".L", ".R"):                           # pontas da faixa balancam
            for b, am in (("cinto1", .10), ("cinto2", .16)):
                for eixo in (1, 3):
                    p = self.pb[b + l]
                    p.rotation_quaternion = (1, 0, 0, 0)
                    p.keyframe_insert("rotation_quaternion", frame=1)
                f = {(k.data_path, k.array_index): k for k in curvas(self.rig)}
                for eixo in (1, 3):
                    m = f[(f'pose.bones["{b + l}"].rotation_quaternion', eixo)].modifiers.new("NOISE")
                    m.strength, m.scale, m.phase = am, 26 + 6 * eixo, ale.uniform(0, 900)
        for f in (curvas(self.base_o) if self.base_o.animation_data else ()):
            for k in f.keyframe_points:
                k.interpolation = "CONSTANT"


rigs = {n: next(o for o in c.all_objects if o.type == "ARMATURE") for n, c in ELENCO.items()}
ravi, gab = Ator("RAVI", ELENCO["RAVI"], rigs["RAVI"]), Ator("GABRIEL", ELENCO["GABRIEL"], rigs["GABRIEL"])
alA, alB = Ator("ALUNOA", *ALUNOS["ALUNOA"]), Ator("ALUNOB", *ALUNOS["ALUNOB"])

# ------------------------------------------------------------------ biblioteca de poses
GUARDA_E = dict(sup=(.25, -.62, -.74), ant=(-.18, -.62, .76), mao=((-.16, -.60, .78), (-.95, .2, -.1)))
GUARDA_D = dict(sup=(.32, -.12, -.94), ant=(-.38, -.62, .68), mao=((-.36, -.62, .70), (-.9, .3, -.1)))


def pes(a, frente=.17, tras=.16, abre=.03):
    a.pe(".L", abre, -frente)
    a.pe(".R", -abre - .02, tras, rz=-.35)


def relax(a, curva=.03, abre=.18, cab=0.0):
    a.coluna(curva)
    a.cabeca(cab)
    for l in (".L", ".R"):
        a.braco(l, (abre, .02, -.98), (.08, -.24, -.96))
        a.dedos(l, .25)


def guarda(a, baixa=.055, curva=.17):
    a.quadril(-.30, baixa)
    pes(a)
    a.coluna(curva)
    a.cabeca(0, .28)
    a.braco(".L", dobra=(0, -.75, .65), **GUARDA_E)
    a.braco(".R", dobra=(0, -.6, .6), **GUARDA_D)
    a.dedos(".L"), a.dedos(".R")


def direto(a):
    a.quadril(.42, .075, .05)
    pes(a)
    a.coluna(.05, .44)
    a.cabeca(0, -.62)
    a.aponta("braco.R", (.10, -.98, -.06), (.3, 0, 1))
    a.aponta("antebraco.R", (.08, -.99, .02), (.3, 0, 1))
    a.aponta("mao.R", (.08, -.99, .02), (0, 0, -1))
    a.braco(".L", (.38, .12, -.92), (-.30, -.70, .64), ((-.30, -.70, .64), (-.95, .2, -.1)))
    a.dedos(".L"), a.dedos(".R")


def jab(a):
    a.quadril(-.50, .065, .05)
    pes(a)
    a.coluna(.05, -.36)
    a.cabeca(0, .60)
    a.aponta("braco.L", (-.10, -.98, -.02), (-.3, 0, 1))
    a.aponta("antebraco.L", (-.06, -.99, .04), (-.3, 0, 1))
    a.aponta("mao.L", (-.06, -.99, .04), (0, 0, -1))
    a.braco(".R", **GUARDA_D)
    a.dedos(".L"), a.dedos(".R")


def lateral(estica, tomba, giro, braco, abaixa=.07, alto=.10):
    """Chute lateral com a perna direita. estica 0 = joelho recolhido, 1 = perna estendida;
    tomba = quanto o corpo cai para o lado oposto; giro = rotacao do quadril (o pe de apoio gira junto)."""
    def f(a):
        d = Vector((-math.cos(giro), -math.sin(giro), 0))              # direcao do golpe
        fr = Vector((math.sin(giro), -math.cos(giro), 0))              # para onde o peito aponta
        z = Vector((0, 0, 1))
        # apoio: pe plantado no lugar da guarda, so gira sobre a sola; quadril por cima dele
        pl = a.pb["pe_ik.L"].bone.matrix_local.translation + Vector((.03, -.17, 0))
        a.poe("pe_ik.L", pl, Matrix.Rotation(giro * 1.55, 3, "Z"))
        q = a.pb["quadril"]
        a.poe("quadril", q.bone.matrix_local.translation, Matrix.Rotation(-tomba * .72, 3, fr) @ Matrix.Rotation(giro, 3, "Z"))
        hl = a.pb["coxa.L"].matrix.translation.copy()
        m = q.matrix.copy()
        m.translation += Vector((pl.x - hl.x, pl.y - hl.y, 0)) - d * .015 - z * (hl.z - a.pb["coxa.L"].bone.matrix_local.translation.z + abaixa)
        q.matrix = m
        a.vl.update()
        a.poe("joelho.L", pl + Matrix.Rotation(giro * 1.55, 3, "Z") @ Vector((0, -1.0, .5)))
        # perna do golpe
        h = a.pb["coxa.R"].matrix.translation.copy()
        cx, cn = a.pb["coxa.R"].bone.length, a.pb["canela.R"].bone.length
        reto = h + (d + z * alto).normalized() * (cx + cn) * .985
        dobr = h + d * .20 + fr * .20 + z * -.13
        pe = dobr.lerp(reto, estica)
        dp = (d + z * alto * estica).normalized()
        yy = -(fr - dp * fr.dot(dp)).normalized()
        zz = -dp
        sola = Matrix((yy.cross(zz), yy, zz)).transposed()
        a.poe("pe_ik.R", pe, sola)
        a.poe("joelho.R", h + d * .35 + fr * 1.1 + z * (.55 - .25 * estica))
        # tronco cai para o lado oposto e torce um pouco a favor do golpe
        for n, k in (("coluna1", .13), ("coluna2", .13), ("peito", .12)):   # positivo cairia para o lado do golpe
            a.gira_mundo(n, fr, -tomba * k)
            a.gira_mundo(n, z, -.04 * estica)
        # cabeca se mantem mais em pe e encara o alvo
        for n, k in (("pescoco", .35), ("cabeca", .55)):
            a.gira_mundo(n, fr, tomba * k * .8)
            a.gira_mundo(n, z, -.80 * k)
        # braco direito acompanha a perna; esquerdo protege o peito
        ac = (d * .55 + fr * .45 - z * .65).lerp(d + z * .02 + fr * .10, braco)
        an = (d * .35 + fr * .55 + z * .75).lerp(d + z * .12 + fr * .14, braco)
        a.gira("ombro.R", -.12 * braco, "Z")
        a.aponta("braco.R", ac, z)
        a.aponta("antebraco.R", an, z)
        a.aponta("mao.R", an, z)
        a.aponta("braco.L", -d * .38 + fr * .30 - z * .84, fr)
        a.aponta("antebraco.L", d * .66 + fr * .50 + z * .62, z)
        a.aponta("mao.L", d * .66 + fr * .48 + z * .64, z)
        a.dedos(".L"), a.dedos(".R")
    return f


def imponente(a):
    a.quadril(-.10, .012)
    pes(a, .06, .04, .06)
    a.coluna(-.07)
    a.cabeca(-.05)
    for l in (".L", ".R"):
        a.braco(l, (.62, .30, -.74), (-.62, -.52, -.60), ((-.70, -.60, -.35), (.3, -.5, .8)), (.2, -1, 0))
        a.dedos(l, .9)


def procura(giro):
    def f(a):
        a.quadril(giro * .15, .01)
        pes(a, .05, .04, .05)
        a.coluna(-.04, giro * .35)
        a.cabeca(-.03, giro * .8)
        a.braco(".L", (.24, .06, -.97), (.10, -.30, -.95))
        a.braco(".R", (.24, .06, -.97), (.10, -.30, -.95))
        a.dedos(".L", .7), a.dedos(".R", .7)
    return f


def chama(a):
    """Convoca o proximo adversario com a mao."""
    a.quadril(-.12, .02)
    pes(a, .10, .08, .04)
    a.coluna(-.03, -.10)
    a.cabeca(-.06, .05)
    a.braco(".L", (.30, .12, -.94), (.05, -.40, -.92))
    a.aponta("braco.R", (-.18, -.62, -.70), (0, -.7, .7))
    a.aponta("antebraco.R", (-.06, -.86, .50), (0, .4, .9))
    a.aponta("mao.R", (0, -.80, .60), (0, .6, .8))
    a.dedos(".L", .8), a.dedos(".R", .25)


def retraido(baixa=.34, sobe=.16):
    def f(a):
        a.quadril(0, .012)
        a.pe(".L", -.012, 0, rz=-.10)
        a.pe(".R", .012, 0, rz=.10)
        a.coluna(.20)
        a.cabeca(baixa)
        a.gira("ombro.L", sobe, "Z"), a.gira("ombro.R", -sobe, "Z")
        for l in (".L", ".R"):
            a.braco(l, (.07, .0, -1), (-.42, -.62, -.62), ((-.50, -.60, -.55), (0, -.7, .7)))
            a.dedos(l, .6)
    return f


def travado(a):
    a.quadril(.05, .03)
    pes(a, .05, .07, .0)
    a.coluna(.13)
    a.cabeca(.02, .06)
    a.gira("ombro.L", .20, "Z"), a.gira("ombro.R", -.20, "Z")
    a.braco(".L", (.10, -.25, -.96), (-.35, -.62, .60), ((-.30, -.60, .66), (-.95, .2, -.1)))
    a.braco(".R", (.10, -.18, -.97), (-.42, -.66, .52), ((-.36, -.62, .66), (-.9, .3, -.1)))
    a.dedos(".L", .75), a.dedos(".R", .75)


def ri_barriga(k):
    def f(a):
        a.quadril(0, .02 + .015 * k)
        pes(a, .03, .03, .04)
        a.coluna(.30 - .30 * k)
        a.cabeca(-.26 + .14 * k, .06, .05)
        for l in (".L", ".R"):
            a.braco(l, (.30, -.05, -.95), (-.78, -.55, -.02), ((-.90, -.38, 0), (0, -1, 0)))
            a.dedos(l, .35)
    return f


def ri_aponta(k):
    def f(a):
        a.quadril(.12, .02 + .012 * k)
        pes(a, .10, .06, .03)
        a.coluna(.10 - .22 * k, .12)
        a.cabeca(-.16 + .12 * k, -.05, -.05)
        a.aponta("braco.R", (-.10, -.93, -.18 + .06 * k), (0, 0, 1))
        a.aponta("antebraco.R", (.02, -.98, .10 + .08 * k), (0, 0, 1))
        a.aponta("mao.R", (.02, -.99, .05), (0, 0, -1))
        a.dedos(".R", .95)
        for i in (1, 2, 3):
            a.pb[f"indicador{i}.R"].rotation_quaternion = (1, 0, 0, 0)
        a.braco(".L", (.30, -.05, -.95), (-.78, -.55, -.02), ((-.90, -.38, 0), (0, -1, 0)))
        a.dedos(".L", .35)
    return f


def ajusta(k):
    """Ravi corrige o braco da guarda do irmao."""
    def f(a):
        a.quadril(.10 * k, .015)
        pes(a, .05, .06, .02)
        a.coluna(.04 + .05 * k, .16 * k)
        a.cabeca(-.05, -.08 * k)
        a.braco(".L", (.16, .02, -.98), (.02, -.35, -.93))
        a.aponta("braco.R", (-.16 + .06 * k, -.10 - .62 * k, -.98 + .32 * k), (0, -.8, .5))
        a.aponta("antebraco.R", (.02, -.35 - .55 * k, -.90 + 1.05 * k), (0, -.3, .9))
        a.aponta("mao.R", (.10, -.50 - .45 * k, -.85 + 1.0 * k), (-.9, 0, .3))
        a.dedos(".L", .3), a.dedos(".R", .32)
    return f


def cochicho(a):
    a.quadril(0, .02, .02)
    pes(a, .07, .05, .02)
    a.coluna(.20)
    a.cabeca(.04, .0)
    a.braco(".L", (.14, -.02, -.98), (.0, -.35, -.93))
    a.braco(".R", (.14, -.02, -.98), (.0, -.35, -.93))
    a.dedos(".L", .4), a.dedos(".R", .4)


for a in (gab, ravi, alA, alB):
    a.pose("relax", relax)
    a.pose("guarda", guarda)
    a.pose("direto", direto)
    a.pose("jab", jab)
for n, f in dict(recolhe=lateral(0, .30, .62, .15), chute=lateral(1, .56, .80, 1, .12, .20), chute2=lateral(.97, .52, .80, .93, .13, .17),
                 volta=lateral(.05, .28, .55, .25), imponente=imponente, chama=chama, cochicho=cochicho, olha_e=procura(.75),
                 olha_d=procura(-.85), olha_f=procura(0)).items():
    gab.pose(n, f)
gab.pose("guarda_fina", lambda a: guarda(a, .035, .10))
for n, f in dict(retraido=retraido(), retraido2=retraido(.12, .20), travado=travado, cochicho=cochicho,
                 ajusta0=ajusta(0), ajusta1=ajusta(1)).items():
    ravi.pose(n, f)
for k in (0, 1):
    alA.pose(f"ri{k}", ri_barriga(k))
    alB.pose(f"ri{k}", ri_aponta(k))

# ================================================================== GARAGEM
G = Vector((0, -2000, 0))
mat = E["material"]
M.update({
    "concreto": mat("Concreto2", (.20, .195, .19), .75), "parede": mat("ParedeGaragem", (.33, .30, .27), .9),
    "tijolo": mat("Tijolo", (.36, .15, .10), .9, padrao="pedra"), "metal": mat("Metal", (.35, .36, .38), .38, 1),
    "porta": mat("PortaGaragem", (.42, .44, .47), .5), "bancada": mat("Bancada", (.30, .17, .085), .6),
    "tatame": mat("Tatame", (.05, .12, .22), .75), "saco": mat("SacoPancada", (.28, .035, .03), .5),
    "caixa": mat("Papelao", (.42, .27, .15), .85), "borr": mat("Borracha", (.02, .02, .022), .7),
    "casa": mat("ParedeCasa", (.50, .47, .42), .85), "asfalto": mat("Asfalto", (.06, .06, .065), .9),
    "lampada": mat("Lampada", (1, .8, .5), .4, emissao=0, brilho=(1, .72, .38)),
    "vidro": mat("JanelaNoite", (.05, .06, .09), .25, emissao=0, brilho=(1, .68, .34))})
g = Malha()
W, D, H = 3.2, 6.2, 2.9                                  # meia largura, fundo, altura
g.caixa((0, D / 2, -.05), (2 * W, D, .1), "concreto")
g.caixa((0, 3.1, .015), (3.6, 3.6, .03), "tatame")
g.caixa((0, D + .1, H / 2), (2 * W + .4, .2, H), "tijolo")
for s in (-1, 1):
    g.caixa((s * (W + .1), D / 2, H / 2), (.2, D, H), "parede")
    g.caixa((s * (W + 1.7) / 2, .0, H / 2), (W - 1.7 + .2, .2, H), "casa")
g.caixa((0, 0, H - .22), (3.4, .2, .44), "casa")
g.caixa((0, D / 2, H + .05), (2 * W + .4, D + .4, .1), "madeira")
for y in (1.2, 3.1, 5.0):
    g.caixa((0, y, H - .10), (2 * W, .14, .20), "madeira")
for i in range(7):                                       # porta de enrolar, aberta pela metade
    g.caixa((0, .05 + .025 * (i % 2), 1.10 + .21 * i), (3.4, .05, .214), "porta")
g.caixa((-2.1, D - .38, .86), (1.9, .62, .07), "bancada")   # bancada, ferramentas
for x in (-2.95, -1.25):
    for y in (D - .62, D - .14):
        g.caixa((x, y, .42), (.08, .08, .84), "bancada")
g.caixa((-2.1, D - .03, 1.62), (1.9, .05, .95), "bancada")
for i in range(9):
    g.caixa((-2.9 + i * .2, D - .08, 1.62 + .08 * (i % 3)), (.035, .03, .34 - .03 * (i % 4)), "metal")
g.caixa((-2.5, D - .42, 1.0), (.42, .26, .20), "saco")
for x, y, z, t in ((2.6, D - .4, .25, .5), (2.62, D - .42, .72, .42), (2.05, D - .35, .2, .4), (2.7, 4.9, .22, .44)):
    g.caixa((x, y, z), (t, t, t), "caixa")
for i in range(3):                                       # pneus
    g.cone((2.75, 1.1, .11 + .22 * i), .33, .33, .2, "borr", 28)
for z in (1.5, 1.95):
    g.caixa((W - .18, 3.4, z), (.34, 1.9, .04), "bancada")
    for i in range(5):
        g.caixa((W - .18, 2.65 + i * .37, z + .13), (.2, .2, .22), ("caixa", "metal", "saco")[i % 3])
g.cone((-2.35, 2.3, 1.25), .19, .19, 1.05, "saco", 28)   # saco de pancada
g.cone((-2.35, 2.3, 2.25), .015, .015, 1.0, "metal", 8)
g.cone((0, 3.1, 2.72), .012, .012, .36, "borr", 8)       # luminaria
g.cone((0, 3.1, 2.50), .24, .05, .14, "metal", 28)
g.esfera((0, 3.1, 2.44), (.065, .065, .075), "lampada")
g.caixa((W + .0, 1.9, 1.7), (.26, 1.0, .7), "vidro")
add("Garagem", g.dados("Garagem"), "GARAGEM", G)
c = Malha()                                              # rua e casa
c.caixa((0, -20, -.16), (90, 90, .2), "grama")
c.caixa((0, -9.9, -.07), (4.2, 20, .12), "concreto")
c.caixa((0, -23, -.06), (90, 7, .14), "asfalto")
c.caixa((8.2, 3.2, 1.75), (9.6, 7.0, 3.5), "casa")
c.telhado((8.2, 3.2, 3.5), 9.6, 7.0, 2.2, "telha", .6)
c.telhado((0, 3.1, 2.98), 6.8, 6.4, 1.3, "telha", .5)
for x in (5.4, 9.0, 11.4):
    c.caixa((x, -.32, 1.75), (1.1, .06, 1.2), "borr")
for i in range(16):
    c.caixa((-4.4, -.4 - i * .9, .55), (.10, .80, 1.1), "madeira")
add("Casa", c.dados("Casa"), "GARAGEM", G)
for x, y in ((-7, 2), (-8.5, -5), (-10, 8), (15, -4), (4, 11), (-3, 12), (17, 6), (-14, -1)):
    o = add("ArvoreNoite", rng.choice(E["arvores"]), "GARAGEM", G + Vector((x, y, -.1)), (0, 0, rng.random() * 6))
    o.scale = [rng.uniform(1.0, 1.5)] * 3
ACENDE = 829                                             # "uma luz se acendeu"
APAGA = 1028


def brilho_material(m, pares):
    e = next(n for n in M[m].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    for q, v in pares:
        e.default_value = v
        e.keyframe_insert("default_value", frame=q)


PISCA = [(1, 0), (ACENDE, 0), (ACENDE + 2, .7), (ACENDE + 4, .1), (ACENDE + 7, .9), (ACENDE + 9, .45), (ACENDE + 14, 1),
         (APAGA, 1), (APAGA + 22, 0)]
brilho_material("lampada", [(q, v * 26) for q, v in PISCA])
brilho_material("vidro", [(q, v * 1.6) for q, v in PISCA])


def luz(nome, tipo, loc, alvo, cor, tam, col="GARAGEM", **k):
    d = bpy.data.lights.new(nome, tipo)
    d.color = cor
    if tipo == "AREA":
        d.size = tam
    else:
        d.shadow_soft_size = tam
    for a, b in k.items():
        setattr(d, a, b)
    o = add(nome, d, col, loc)
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


for nome, tipo, loc, alvo, cor, tam, en, k in (
        ("Luz_Luminaria", "SPOT", (0, 3.1, 2.30), (0, 3.1, 0), (1, .74, .44), .045, 170, dict(spot_size=2.45, spot_blend=.7)),
        ("Luz_Rebate", "AREA", (0, 3.1, .10), (0, 3.1, 3), (1, .70, .46), 2.4, 20, {}),
        ("Luz_Close", "AREA", (0, 1.7, 1.9), (0, 3.1, 1.5), (1, .78, .55), 1.3, 13, {}),
        ("Luz_Porta", "AREA", (0, .35, .75), (0, -4, .1), (1, .70, .40), 1.6, 80, {})):
    o = luz(nome, tipo, G + Vector(loc), G + Vector(alvo), cor, tam, **k)
    chaves(o.data, "energy", [(q, v * en) for q, v in PISCA], "LINEAR")
lua = luz("Luz_Lua_Porta", "AREA", G + Vector((1.2, .5, 1.6)), G + Vector((0, 3.1, 1.4)), (.45, .62, 1), 1.6)
lua.data.energy = 9

# ================================================================== DIA / NOITE
w = cena.world.node_tree
bg = next(n for n in w.nodes if n.type == "BACKGROUND")
sai = next(n for n in w.nodes if n.type == "OUTPUT_WORLD")
noite, mix = w.nodes.new("ShaderNodeBackground"), w.nodes.new("ShaderNodeMixShader")
noite.inputs[0].default_value, noite.inputs[1].default_value = (.022, .042, .11, 1), 1.0
for a, b in ((bg.outputs[0], mix.inputs[1]), (noite.outputs[0], mix.inputs[2]), (mix.outputs[0], sai.inputs[0])):
    w.links.new(a, b)
N0 = P["S10"][0]
for q, v in ((1, 0), (N0 - 1, 0), (N0, 1)):
    mix.inputs[0].default_value = v
    mix.inputs[0].keyframe_insert("default_value", frame=q)
sol = next(o for o in COL["LUZ"].objects if o.name.startswith("Sol"))
chaves(sol.data, "energy", [(1, 3.6), (N0 - 1, 3.6), (N0, 1.3)], "CONSTANT")
chaves(sol.data, "color", [(1, (1, .70, .43)), (N0, (.42, .58, 1))], "CONSTANT")


def visivel(objs, a, b):
    for o in objs:
        for q, v in ((1, a > 1), (a, False), (b + 1, True)):
            for prop in ("hide_render", "hide_viewport"):
                setattr(o, prop, v)
                o.keyframe_insert(prop, frame=q)


dia = [o for n in ("CENARIO", "PAINEL", "AMBIENTE") for o in COL[n].objects]
visivel(dia, 1, N0 - 1)
visivel(list(COL["ALUNOS"].objects), 1, P["S01"][1])
visivel(list(COL["GARAGEM"].objects), N0, FIM)

# ================================================================== PLATEIA
C = Vector((0, -4, .75))                                 # centro da arena
polar = lambda r, a, z=.2: Vector((C.x + r * math.sin(math.radians(a)), C.y - r * math.cos(math.radians(a)), z))
RAVI_LUGAR, GAB_LUGAR = polar(12.0, 50), polar(8.7, -62)
CABELOS = [(.012, .012, .016), (.05, .024, .012), (.13, .055, .02), (.20, .11, .04), (.028, .014, .009), (.09, .025, .012)]
TONS = [(1, 1, 1), (1.22, 1.32, 1.42), (.62, .56, .52), (.42, .36, .33), (1.12, 1.16, 1.18), (.82, .78, .74)]
pl = []
for r, passo, ini in ((9.1, 13.5, 3), (10.9, 11.5, 9)):
    a = ini
    while a < ini + 360 - passo * .6:
        x = (a + rng.uniform(-1.6, 1.6) + 180) % 360 - 180
        a += passo
        if abs(x - 50) < (9 if r < 10 else 12) or (r < 10 and abs(x + 62) < 7):
            continue
        n = rng.choice(("ALUNOA", "ALUNOB"))
        o = add(f"Plateia_{n}", None, "PLATEIA", polar(r + rng.uniform(-.2, .2), x))
        d = C - o.location
        o.rotation_euler = (0, 0, math.atan2(d.x, -d.y) + rng.uniform(-.12, .12))
        e = rng.uniform(.95, 1.05)
        o.scale = (e, e, e)
        o.empty_display_size = .2
        o.instance_type, o.instance_collection = "COLLECTION", ALUNOS[n][0]
        o["cabelo"], o["tom"] = rng.choice(CABELOS), rng.choice(TONS)
        pl.append(o)
for x, n in ((44.6, "ALUNOB"), (55.6, "ALUNOA")):         # os dois que escondem o Ravi
    o = add(f"Plateia_{n}", None, "PLATEIA", polar(9.2, x))
    o.rotation_euler = (0, 0, math.atan2((C - o.location).x, -(C - o.location).y))
    o.instance_type, o.instance_collection = "COLLECTION", ALUNOS[n][0]
    o["cabelo"], o["tom"] = CABELOS[2 if n == "ALUNOB" else 0], TONS[1 if n == "ALUNOB" else 2]
    pl.append(o)
visivel(pl, P["S02"][0], P["S09C"][1])

# ================================================================== ATUACAO
FRENTE = C + Vector((0, -5, 0))
gab.plano(P["S01"], [(1, "relax")], (0, 400, 0), (0, 390, 0))  # abertura: a arena e dos dois lutadores ao longe
# plano 2: o mais forte / o mais rapido / o que nunca errava
a, b = P["S02"]
q1, q2, q3 = Q(12.70), Q(13.98), Q(15.10)
gab.plano((a, b), [(a, "imponente"), (q1 - 14, "imponente"), (q1 - 4, "guarda"), (q1 + 3, "guarda"), (q1 + 9, "direto"),
                   (q1 + 14, "direto"), (q2 - 6, "guarda"), (q2 - 1, "jab"), (q2 + 3, "guarda"), (q2 + 7, "direto"),
                   (q2 + 11, "guarda"), (q2 + 15, "jab"), (q2 + 20, "guarda"), (q3 - 5, "guarda"), (q3 + 2, "recolhe"),
                   (q3 + 7, "chute"), (q3 + 15, "chute2"), (q3 + 20, "volta"), (q3 + 27, "guarda"), (b, "guarda_fina")], C, FRENTE)
gab.emocao((a, q1), arrogancia=.45)
gab.emocao((q1 + 2, b), determinacao=1)
gab.rosto("olhar_x", [(q3 + 1, 0), (q3 + 7, -.45), (q3 + 17, -.45), (q3 + 24, 0)])
# plano 3: "Proximo!"
a, b = P["S03"]
gab.plano((a, b), [(a, "guarda_fina", "chama", .5), (a + 7, "chama"), (b, "chama", "olha_f", .15)], C, FRENTE)
gab.emocao((a, b), determinacao=.55)
gab.fala([(16.58, 17.12, [("MBP", 1), ("O", 1), ("L", .55), ("I", .8), ("MBP", 1), ("U", .8)])])
# planos 4 a 6: procura alguem na multidao
a, b = P["S04"]
gab.plano((a, b), [(a, "olha_f"), (a + 14, "olha_d"), (a + 26, "olha_d"), (b - 6, "olha_e")], C, FRENTE)
gab.rosto("olhar_x", [(a - 1, 0), (a + 8, -.8), (a + 26, -.7), (a + 36, .8), (b, .8)])
gab.emocao((a, b), determinacao=.25)
a, b = P["S05"]
gab.plano((a, b), [(a, "olha_e"), (b, "olha_e")], C, FRENTE)
a, b = P["S06"]
gab.plano((a, b), [(a, "olha_e"), (a + 22, "olha_e", "olha_f", .6), (b, "olha_f", "imponente", .5)], C, FRENTE)
gab.rosto("olhar_x", [(a, .55), (a + 20, .45), (a + 28, 0), (b, 0)])
gab.rosto("tristeza", [(a - 1, 0), (a, .30), (a + 18, .32), (a + 30, 0)])
gab.rosto("arrogancia", [(a + 18, 0), (a + 32, .85), (b, .95), (b + 1, 0)])
# Ravi, atras de todos
a, b = P["S07"]
ravi.plano((1, a - 1), [(1, "retraido"), (a - 1, "retraido")], RAVI_LUGAR, C)
ravi.plano((a, b), [(a, "retraido"), (a + 40, "retraido"), (b - 14, "retraido2"), (b, "retraido2")], RAVI_LUGAR, C)
ravi.emocao((P["S05"][0], a - 1), tristeza=.8)
ravi.emocao((a, b), tristeza=.95)
ravi.rosto("olhar_y", [(a - 1, -.6), (a + 40, -.8), (b - 14, .1), (b, .15), (b + 1, 0)])
gab.plano((a, b), [(a, "olha_f"), (b, "olha_f")], C, FRENTE)
# plano 8: "Eu... eu nao consigo."
a, b = P["S08"]
ravi.plano((a, b), [(a, "travado"), (a + 20, "travado", "retraido2", .35), (b, "travado", "retraido", .45)], C, FRENTE)
ravi.emocao((a, b), medo=(.55, .9))
ravi.rosto("tristeza", [(a, 0), (Q(28.3), .1), (b, .55), (b + 1, 0)])
ravi.rosto("olhar_x", [(a, 0), (a + 9, .55), (a + 18, .5), (a + 25, -.5), (a + 34, -.4), (a + 42, 0), (b, 0)])
ravi.rosto("olhar_y", [(a + 34, 0), (b - 8, -.45), (b, -.6), (b + 1, 0)])
ravi.fala([(27.20, 27.52, [("E", .75), ("U", .8)]), (28.03, 28.24, [("E", .75), ("U", .8)]),
           (28.24, 28.42, [("L", .6), ("A", .75), ("U", .5)]),
           (28.42, 28.96, [("O", .7), ("L", .5), ("I", .8), ("CH", .25), ("U", .7)])])
gab.plano((a, b), [(a, "relax"), (b, "relax")], GAB_LUGAR, C)
# plano 9: travou, e a escola riu
a, b = P["S09"][0], P["S09C"][1]
ravi.plano((a, b), [(a, "travado", "retraido", .3), (a + 20, "travado"), (b, "retraido")], C, FRENTE)
ravi.emocao((a, b), medo=.7)
gab.plano((a, b), [(a, "relax"), (a + 30, "relax", "olha_f", .5), (b, "olha_f")], GAB_LUGAR, C)
gab.emocao((a, b), tristeza=.7)
# alunos: assistem e depois riem
RI = Q(30.6)
for al, fase in ((alA, 0), (alB, 3)):
    al.em(1, "relax")
    for i, q in enumerate(range(P["S02"][0], int(RI) - 6, 26)):
        al.em(q + fase, "relax", "guarda", .05 + .06 * (i % 2))
    al.em(RI - 4 + fase, "relax")
    for i, q in enumerate(range(int(RI) + 4 + fase, P["S09C"][1] + 8, 5)):
        al.em(q, f"ri{i % 2}")
        al.rosto("A", [(q, .75 if i % 2 else .3)])
    al.rosto("A", [(1, 0), (RI - 3, 0)])
    al.rosto("alegria", [(1, 0), (RI - 4, 0), (RI + 6 + fase, 1), (P["S09C"][1] + 8, 1)])
    al.pisca(range(260 + fase * 9, int(RI), 71))
# plano 10: noite, garagem
CENTRO_G = G + Vector((0, 3.1, .03))
GL, RL = CENTRO_G + Vector((-.46, 0, 0)), CENTRO_G + Vector((.46, 0, 0))
a, b = P["S10"]
gab.plano((a, b), [(a, "relax"), (ACENDE + 8, "cochicho"), (b, "cochicho")], GL, RL)
ravi.plano((a, b), [(a, "relax"), (b, "relax")], RL, GL)
# plano 11: "Alguem te viu?"
a, b = P["S11"]
gab.plano((a, b), [(a, "cochicho", "relax", .25), (b, "cochicho")], GL, RL)
ravi.plano((a, b), [(a, "relax"), (b, "relax")], RL, GL)
gab.emocao((a, b), medo=.32)
gab.rosto("olhar_x", [(a, .7), (a + 6, .6), (a + 10, 0), (b, 0)])
gab.rosto("olhar_y", [(a + 6, 0), (a + 10, -.3), (b, -.3), (b + 1, 0)])
gab.fala([(36.22, 36.56, [("A", .6), ("U", .45), ("E", .6), ("I", .4)]), (36.58, 36.74, [("L", .5), ("I", .45)]),
          (36.76, 37.08, [("FV", .9), ("I", .65), ("U", .7)])])
# plano 12: "Ninguem nunca me ve."
a, b = P["S12"]
gab.plano((a, b), [(a, "cochicho"), (b, "cochicho", "relax", .4)], GL, RL)
ravi.plano((a, b), [(a, "relax", "retraido2", .3), (a + 20, "relax", "retraido", .22), (b, "relax")], RL, GL)
ravi.emocao((a, b), tristeza=(.7, .45))
ravi.rosto("olhar_y", [(a, -.55), (a + 14, -.5), (a + 26, .25), (b, .25), (b + 1, 0)])
ravi.rosto("arrogancia", [(b - 12, 0), (b, .22), (b + 1, 0)])
ravi.fala([(37.42, 37.70, [("L", .45), ("I", .55), ("E", .6), ("I", .4)]), (37.70, 38.12, [("L", .4), ("U", .7), ("A", .7)]),
           (38.14, 38.30, [("MBP", 1), ("I", .4)]), (38.30, 38.64, [("FV", .9), ("E", .75), ("E", .55)])])
# plano 13: o segredo
a, b = P["S13"]
GL2, RL2 = CENTRO_G + Vector((-.50, 0, 0)), CENTRO_G + Vector((.48, .10, 0))
gab.plano((a, b), [(a, "relax", "guarda", .35), (a + 22, "guarda"), (a + 58, "guarda"), (a + 74, "guarda_fina"), (b, "guarda_fina")], GL2, RL2)
ravi.plano((a, b), [(a, "ajusta0"), (a + 28, "ajusta0"), (a + 50, "ajusta1"), (a + 76, "ajusta1"), (a + 100, "ajusta0"), (b, "ajusta0")], RL2, GL2)
gab.emocao((a, b), determinacao=.7)
ravi.emocao((a, b), determinacao=.45)
ravi.rosto("alegria", [(a + 78, 0), (a + 96, .4), (b, .4)])
gab.pisca([256, 300, 353, 409, 432, 461, 520, 547, 730, 860, 886, 915, 950, 992, 1030])
ravi.pisca([480, 566, 596, 622, 652, 676, 699, 716, 750, 846, 880, 899, 928, 944, 985, 1018])
for x, k in ((gab, 1), (ravi, 1), (alA, 1.6), (alB, 1.6)):
    x.vivo(k)
bpy.data.scenes.remove(bancada)
# botao de cima estava meio afundado no tecido
for col in ELENCO.values():
    for o in col.all_objects:
        if o.type == "MESH" and "Jaqueta_Botoes" in o.name:
            n = len(o.data.vertices) // 5
            for v in list(o.data.vertices)[-n:]:
                v.co.y -= .0028


# ================================================================== CAMERAS
def suaviza(xs, ys, x):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.r_[d[0], [0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(d, d[1:])], d[-1]]
    i = int(np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1))
    t = np.clip((x - xs[i]) / h[i], 0, 1)
    return float((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
                 + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


def camera(plano, pos, alvo, lente, fstop, foco=None):
    """pos/alvo/lente: listas (quadro, valor); caminho amostrado, sem trancos."""
    a, b = P[plano]
    d = bpy.data.cameras.new(f"CAM_{plano}")
    o = add(f"CAM_{plano}", d, "CAMERA")
    d.clip_end, d.clip_start, o.rotation_mode = 1200, .05, "QUATERNION"
    d.dof.use_dof, d.dof.aperture_fstop = True, fstop
    val = lambda ks, q: Vector([suaviza([k[0] for k in ks], [k[1][i] for k in ks], q) for i in range(3)])
    ult = None
    for q in sorted({*range(a, b + 1, 3), b}):
        p, t = val(pos, q), val(alvo, q)
        o.location = p
        r = (t - p).to_track_quat("-Z", "Y")
        if ult and ult.dot(r) < 0:
            r.negate()
        ult = r
        o.rotation_quaternion = r
        d.lens = suaviza([k[0] for k in lente], [k[1] for k in lente], q)
        d.dof.focus_distance = (val(foco, q) - p).length if foco else (t - p).length
        o.keyframe_insert("location", frame=q)
        o.keyframe_insert("rotation_quaternion", frame=q)
        d.keyframe_insert("lens", frame=q)
        d.keyframe_insert("dof.focus_distance", frame=q)
    cena.timeline_markers.new(plano, frame=a).camera = o
    return o


def orbita(plano, centro, ks):
    """ks = (quadro, raio, angulo em graus, altura); angulo 0 = na frente (-Y)."""
    a, b = P[plano]
    qs = np.linspace(a, b, max(5, (b - a) // 6))
    v = lambda i, q: suaviza([k[0] for k in ks], [k[i] for k in ks], q)
    return [(q, Vector(centro) + Vector((v(1, q) * math.sin(math.radians(v(2, q))),
                                         -v(1, q) * math.cos(math.radians(v(2, q))), v(3, q)))) for q in qs]


# 1: aerea, 360 graus, mergulho no painel, do 1o ao 100o lugar
a, b = P["S01"]
PN = E["PAINEL"]
ks = [(1, 88, -360, 47), (45, 80, -196, 38), (85, 62, -72, 29), (118, 31, -10, 19), (140, 6, 0, 14.6), (160, -4.5, 0, 13.6),
      (188, -7.4, 0, 13.0), (216, -8.6, 0, 6.6), (b, -10.4, 0, 4.6)]
pos = orbita("S01", (0, 0, 0), ks)
pos = [(q, p + Vector((-1.9 * suaviza([1, 160, 216, 245], [0, 0, 1, 1], q), 0, 0))) for q, p in pos]
camera("S01", pos, [(1, (0, 0, -3)), (70, (0, 4, 1)), (118, (0, 17, 9)), (145, (0, 19, 12.6)), (188, (0, 19, 12.9)),
                    (216, (-1.9, 19, 5.4)), (b, (-1.9, 19, 4.2))], [(1, 24), (118, 27), (160, 30), (b, 34)], 5.6)
CAB_G, CAB_R = 1.70, 1.585
# 2: orbita baixa em volta do Gabriel lutando
a, b = P["S02"]
camera("S02", orbita("S02", C, [(a, 5.2, -72, .75), (a + 60, 3.6, -30, .9), (a + 95, 3.4, 8, 1.10), (a + 126, 3.75, 42, 1.18), (b, 3.7, 58, 1.40)]),
       [(a, C + Vector((0, 0, 1.15))), (a + 95, C + Vector((-.05, -.10, 1.05))), (a + 126, C + Vector((-.27, -.34, .95))),
        (a + 134, C + Vector((-.27, -.34, .95))), (b, C + Vector((0, -.12, 1.08)))], [(a, 30), (b, 34)], 4,
       [(a, C + Vector((0, 0, 1.15))), (b, C + Vector((0, 0, 1.15)))])
# 3: close em "Proximo!"
a, b = P["S03"]
camera("S03", orbita("S03", C, [(a, 1.75, -24, 1.60), (b, 1.35, -15, 1.64)]),
       [(a, C + Vector((0, -.08, 1.60))), (b, C + Vector((0, -.08, 1.64)))], [(a, 48), (b, 52)], 3.2)
# 4: contra-orbita enquanto procura
a, b = P["S04"]
camera("S04", orbita("S04", C, [(a, 2.0, 34, 1.72), (b, 1.7, -14, 1.60)]),
       [(a, C + Vector((0, -.03, 1.56))), (b, C + Vector((0, -.03, 1.60)))], [(a, 42), (b, 46)], 3.2)
# 5: o olhar dele varre a plateia e para em Ravi
a, b = P["S05"]
olho = C + Vector((.35, -.45, 1.66))
camera("S05", [(a, olho), (b, olho + (RAVI_LUGAR - C).normalized() * 1.4)],
       [(a, polar(9.1, 6, 1.5)), (a + 20, polar(10.6, 40, 1.5)), (b, RAVI_LUGAR + Vector((0, 0, 1.42)))],
       [(a, 34), (a + 18, 42), (b, 84)], 4)
# 6: aproximacao, meio sorriso
a, b = P["S06"]
camera("S06", orbita("S06", C, [(a, 1.75, 38, 1.60), (b, 1.22, 8, 1.66)]),
       [(a, C + Vector((0, -.05, 1.62))), (b, C + Vector((0, -.05, 1.67)))], [(a, 46), (b, 52)], 2.8)
# 7: Ravi, atras de todos
a, b = P["S07"]
d = (C - RAVI_LUGAR).normalized()
lat = Vector((-d.y, d.x, 0))
camera("S07", [(a, RAVI_LUGAR + d * 5.4 - lat * .10 + Vector((0, 0, 1.62))), (a + 45, RAVI_LUGAR + d * 2.3 + lat * .05 + Vector((0, 0, 1.45))),
               (b, RAVI_LUGAR + d * 1.35 - lat * .45 + Vector((0, 0, 1.40)))],
       [(a, RAVI_LUGAR + Vector((0, 0, 1.15))), (a + 45, RAVI_LUGAR + Vector((0, 0, 1.32))), (b, RAVI_LUGAR + Vector((0, 0, 1.48)))],
       [(a, 40), (b, 46)], 3.2)
# 8: close no medo
a, b = P["S08"]
camera("S08", orbita("S08", C, [(a, 1.55, 20, 1.60), (b, 1.02, -8, 1.50)]),
       [(a, C + Vector((0, -.10, 1.45))), (b, C + Vector((0, -.12, 1.50)))], [(a, 46), (b, 50)], 2.8)
# 9: Ravi trava, a plateia ri, ele fica sozinho no meio
a, b = P["S09"]
camera("S09", orbita("S09", C, [(a, 2.5, -20, 1.40), (b, 3.5, 6, 1.75)]),
       [(a, C + Vector((0, 0, 1.22))), (b, C + Vector((0, 0, 1.10)))], [(a, 32), (b, 30)], 5.6)
a, b = P["S09B"]
camera("S09B", [(a, polar(5.6, 146, 1.75)), (b, polar(5.9, 168, 1.70))], [(a, polar(9.3, 152, 1.35)), (b, polar(9.3, 178, 1.38))],
       [(a, 32), (b, 35)], 5.6)
a, b = P["S09C"]
camera("S09C", orbita("S09C", C, [(a, 5.2, 22, 2.3), (b, 6.9, 52, 3.3)]),
       [(a, C + Vector((0, 0, 1.0))), (b, C + Vector((0, 0, .75)))], [(a, 30), (b, 26)], 5.6)
# 10: a garagem acende
a, b = P["S10"]
camera("S10", [(a, G + Vector((-6.2, -12.5, 3.0))), (a + 48, G + Vector((-3.4, -8.4, 1.9))), (b, G + Vector((-.9, -3.9, .95)))],
       [(a, G + Vector((.8, 0, 1.9))), (b, G + Vector((0, 1.6, 1.05)))], [(a, 30), (b, 32)], 5.6)
# 11: Gabriel sussurra
a, b = P["S11"]
camera("S11", [(a, RL + Vector((.42, -.78, 1.62))), (b, RL + Vector((.22, -.62, 1.62)))],
       [(a, GL + Vector((.08, 0, 1.50))), (b, GL + Vector((.10, 0, 1.51)))], [(a, 44), (b, 48)], 2.8)
# 12: Ravi responde
a, b = P["S12"]
camera("S12", [(a, GL + Vector((-.30, -.72, 1.62))), (b, GL + Vector((-.06, -.60, 1.58)))],
       [(a, RL + Vector((-.04, 0, 1.40))), (b, RL + Vector((-.04, 0, 1.41)))], [(a, 44), (b, 50)], 2.8)
# 13: orbita dos dois irmaos, a luz se apaga
a, b = P["S13"]
camera("S13", orbita("S13", CENTRO_G, [(a, 2.15, -42, 1.45), (a + 60, 2.5, 12, 1.35), (b, 2.75, 58, 1.75)]),
       [(a, CENTRO_G + Vector((0, 0, 1.30))), (b, CENTRO_G + Vector((0, 0, 1.12)))], [(a, 30), (b, 25)], 5.6)
cena.camera = bpy.data.objects["CAM_S01"]

# luz de cinema que acompanha o ator em cada plano (principal quente + contorno frio)
for nome, ang, alt, raio, cor, tam, en in (("Ator_Principal", -48, 2.5, 2.7, (1, .82, .64), 1.6, 70),
                                          ("Ator_Contorno", 150, 2.4, 2.4, (.72, .84, 1), .8, 80)):
    o = luz(nome, "AREA", (0, 0, 9), (0, 0, 0), cor, tam, "LUZ_ATOR")
    for s, centro in (("S02", C), ("S07", RAVI_LUGAR), ("S08", C), ("S10", None)):
        q = P[s][0]
        if centro is None:
            o.data.energy = 0
        else:
            f = math.radians(ang) + (math.atan2((C - centro).x, -(C - centro).y) if s == "S07" else 0)
            o.location = centro + Vector((math.sin(f) * raio, -math.cos(f) * raio, alt))
            o.rotation_euler = (centro + Vector((0, 0, 1.4)) - o.location).to_track_quat("-Z", "Y").to_euler()
            o.data.energy = en
        o.keyframe_insert("location", frame=q)
        o.keyframe_insert("rotation_euler", frame=q)
        o.data.keyframe_insert("energy", frame=q)
    for bl in (o, o.data):
        for f in curvas(bl):
            for k in f.keyframe_points:
                k.interpolation = "CONSTANT"

# ================================================================== SOM, RENDER E ARQUIVO
r = cena.render
r.filepath = "//quadros/ep01_"
r.use_overwrite, r.use_motion_blur = False, False
r.use_persistent_data = True
cena.frame_start, cena.frame_end = 1, FIM
cena.eevee.taa_render_samples = 32
som = sorted(glob.glob(os.path.join(PASTA, "audio", "ep*01*audio*")))
if som:
    ed = cena.sequence_editor_create()
    (ed.strips if hasattr(ed, "strips") else ed.sequences).new_sound("Audio_EP01", som[0], 1, 1)
    cena.sync_mode = "AUDIO_SYNC"
    r.use_sequencer = False
cena.frame_set(1)
destino = os.path.join(PASTA, "episodio01")
if "--destino" in sys.argv:
    destino = sys.argv[sys.argv.index("--destino") + 1]
os.makedirs(destino, exist_ok=True)
arq = os.path.join(destino, "EP01_heroi_invisivel.blend")
bpy.ops.wm.save_as_mainfile(filepath=arq, compress=True)
if som:
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
print("[OK] EP01 montado:", arq, "som:", bool(som), "plateia:", len(pl))

"""
O HEROI INVISIVEL - EPISODIO 2 "Eu vejo voce" (63,5 s, 1080x1920, 24 FPS), Blender 5.x

  blender -b gabriel/Elenco_Ravi_Gabriel_Caio.blend --python blender/ep02_episodio.py
Salva episodio02/EP02_eu_vejo_voce.blend. O arquivo dos personagens nao muda.

0 a 10 s: flashback com quadros do ep. 1; 10 a 13 s: transicao em preto. Os dois entram na
montagem (ep02_render.py --video); aqui ficam os planos novos, do quadro 313 em diante.
Cenario, plateia, poses e garagem vem de ep01_episodio.py. As falas usam o audio aprovado.
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
base = open(os.path.join(AQUI, "ep01_episodio.py"), encoding="utf-8").read()
BARRA = "# ================================================================== "


def secao(ini, fim, *trocas):
    i = base.index(ini)
    s = base[i:base.index(fim, i)]
    for a, b in trocas:
        assert a in s, a
        s = s.replace(a, b)
    exec(compile(s, "ep01:" + ini[-24:], "exec"), globals())


SEG = dict(   # plano: (inicio s, fim s)
    H1=(13.0, 15.9), H2=(15.9, 19.0), H3=(19.0, 21.7), H4=(21.7, 23.3), H5=(23.3, 24.3), S6=(24.3, 28.1),
    S7=(28.1, 29.4), S8=(29.4, 31.7), S9=(31.7, 33.6), S9B=(33.6, 34.7), S10=(34.7, 38.3), S11=(38.3, 39.5),
    S12=(39.5, 43.2), S12B=(43.2, 46.3), S12C=(46.3, 47.3), S13=(47.3, 49.5), S14=(49.5, 51.3), S15=(51.3, 53.2),
    S16=(53.2, 57.4), S17=(57.4, 58.7), S17B=(58.7, 60.5), S18=(60.5, 62.15), S18B=(62.15, 63.5))
FIM = 1524
secao("import glob", "FPS, FIM = 24, 1056")
FPS, rng = 24, random.Random(5)


def Q(t):
    return 1 + t * FPS


P = {k: (round(a * FPS) + 1, round(b * FPS)) for k, (a, b) in SEG.items()}
INICIO = P["H1"][0]
secao(BARRA + "CENARIO DA ACADEMIA", "# ================================================================== ALUNOS DA PLATEIA",
      ('\'NOME = "EP01"\'', '\'NOME = "EP02"\''), ('"FIM = 1056 "', '"FIM = 1524 "'), ('f"EP01_{n}"', 'f"EP02_{n}"'),
      ('("GABRIEL", "PERSONAGEM_GABRIEL"))', '("GABRIEL", "PERSONAGEM_GABRIEL"), ("CAIO", "PERSONAGEM_CAIO"))'))
secao(BARRA + "ALUNOS DA PLATEIA", BARRA + "GARAGEM",
      ('ravi, gab = Ator(', 'caio = Ator("CAIO", ELENCO["CAIO"], rigs["CAIO"])\nravi, gab = Ator('),
      ("for a in (gab, ravi, alA, alB):", "for a in (gab, ravi, caio, alA, alB):"))
APAGA2 = round(Q(62.0))
secao(BARRA + "GARAGEM", BARRA + "DIA / NOITE",
      ("for i in range(7):  ", "for i in range(11):  "), ("1.10 + .21 * i), (3.4, .05, .214)", ".155 + .2205 * i), (3.4, .05, .2225)"),
      ("PISCA = [(1, 0), (ACENDE, 0), (ACENDE + 2, .7), (ACENDE + 4, .1), (ACENDE + 7, .9), (ACENDE + 9, .45), (ACENDE + 14, 1),\n"
       "         (APAGA, 1), (APAGA + 22, 0)]", "PISCA = [(1, 1), (APAGA2, 1), (APAGA2 + 1, 0)]"))
secao(BARRA + "CAMERAS", "# 1: aerea, 360 graus")
V = Vector
CAIXA_ALTA = os.path.join(PASTA, "fontes", "PermanentMarker-Regular.ttf")


def constante(bl):
    for f in curvas(bl):
        for k in f.keyframe_points:
            k.interpolation = "CONSTANT"


def visivel(objs, *trechos):
    """Mostra os objetos so nos trechos (primeiro, ultimo quadro)."""
    for o in objs:
        ks = {1: True}
        for a, b in trechos:
            ks[a], ks[b + 1] = False, ks.get(b + 1, True)
        for a, b in trechos:
            ks[a] = False
        for q, v in sorted(ks.items()):
            for prop in ("hide_render", "hide_viewport"):
                setattr(o, prop, v)
                o.keyframe_insert(prop, frame=q)


# ================================================================== LUZ: manha, fim de tarde, noite
TARDE, NOITE = P["S12"][0], P["S13"][0]
w = cena.world.node_tree
bg = next(n for n in w.nodes if n.type == "BACKGROUND")
sai = next(n for n in w.nodes if n.type == "OUTPUT_WORLD")
noite, mix = w.nodes.new("ShaderNodeBackground"), w.nodes.new("ShaderNodeMixShader")
noite.inputs[0].default_value, noite.inputs[1].default_value = (.022, .042, .11, 1), 1.0
for a, b in ((bg.outputs[0], mix.inputs[1]), (noite.outputs[0], mix.inputs[2]), (mix.outputs[0], sai.inputs[0])):
    w.links.new(a, b)
for q, v in ((1, 0), (NOITE, 1)):
    mix.inputs[0].default_value = v
    mix.inputs[0].keyframe_insert("default_value", frame=q)
constante(w)
for q, v in ((1, .75), (TARDE, .42)):
    bg.inputs[1].default_value = v
    bg.inputs[1].keyframe_insert("default_value", frame=q)
constante(w)
sol = next(o for o in COL["LUZ"].objects if o.name.startswith("Sol"))
chaves(sol.data, "energy", [(1, 3.4), (TARDE, 4.2), (NOITE, 1.0)], "CONSTANT")
chaves(sol.data, "color", [(1, (1, .84, .66)), (TARDE, (1, .50, .38)), (NOITE, (.42, .58, 1))], "CONSTANT")
sol.animation_data_clear()
for q, r_ in ((1, (math.radians(52), 0, math.radians(38))), (TARDE, (math.radians(74), 0, math.radians(72)))):
    sol.rotation_euler = r_
    sol.keyframe_insert("rotation_euler", frame=q)
constante(sol)
dia = [o for n in ("CENARIO", "PAINEL", "AMBIENTE") for o in COL[n].objects]
visivel(dia, (1, NOITE - 1))
visivel([o for o in COL["AMBIENTE"].objects if o.name.startswith("Folha")], (P["H1"][0], P["H2"][1]))   # de perto parecem placas
visivel(list(COL["ALUNOS"].objects), (TARDE, TARDE))     # treino ao longe nao aparece neste episodio
visivel(list(COL["GARAGEM"].objects), (NOITE, FIM))

# ================================================================== PAINEL RISCADO
for n, m in M.items():
    if n.startswith("txt_"):
        s = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
        m.node_tree.animation_data_clear()
        s.default_value = {"txt_GABRIEL": 2.2, "txt_1º": 2.2, "txt_ACADEMIA ÁUREA": 2.0, "txt_4º": .04, "txt_5º": .04, "txt_6º": .04, "txt_TOMÁS": .04, "txt_DANTE": .04, "txt_MIGUEL": .04}.get(n, .30)
br = bpy.data.objects["BrilhoPainel"].data
br.animation_data_clear()
br.energy = 260
TINTA = mat("TintaVermelha", (.62, .006, .006), .45, emissao=.38, brilho=(1, .004, .004))
painel = E["painel"]


def tinta(pts, larg, nome):
    """Pincelada: fita irregular com pontas secas, um pouco a frente do painel."""
    pts = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    u = np.linspace(0, d[-1], 60)
    c = np.c_[np.interp(u, d, pts[:, 0]), np.interp(u, d, pts[:, 1])]
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nn = np.c_[-t[:, 1], t[:, 0]]
    k = u / d[-1]
    lar = larg * (.75 + .25 * np.sin(k * 9)) * np.clip(k / .05 + .4, 0, 1) * np.clip((1 - k) / .16 + .15, 0, 1)
    fase = [rng.uniform(0, 6) for _ in range(4)]          # borda irregular, mas macia como tinta
    j = np.stack([larg * (.09 * np.sin(u * 5.1 + fase[i]) + .06 * np.sin(u * 11.7 + fase[i + 2])) for i in (0, 1)], 1)
    Vv = [(*(c[i] + nn[i] * (s * lar[i] / 2 + j[i, (s + 1) // 2])), -.36) for i in range(60) for s in (-1, 1)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata([(x, y, z) for x, z, y in Vv], [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(59)])
    me.materials.append(TINTA)
    return add(nome, me, "PAINEL", pai=painel)


def escreve(txt, tam, col, m, loc, rot, pai=None, espaco=1.0):
    t = bpy.data.curves.new("Texto_" + txt[:12], "FONT")
    t.body, t.size, t.align_x, t.align_y, t.space_line = txt, tam, "CENTER", "CENTER", espaco
    t.font = bpy.data.fonts.load(CAIXA_ALTA, check_existing=True)
    t.extrude = tam * .004
    t.materials.append(m)
    return add("Texto_" + txt[:12], t, col, loc, rot, pai)


novos = [tinta([(-2.2, 3.75), (0, 4.25), (2.9, 4.45)], .30, "Risco_1"), tinta([(-2.0, 4.50), (.6, 4.05), (2.7, 3.72)], .26, "Risco_2"),
         escreve("QUEM TE\nENSINOU?", 2.15, "PAINEL", TINTA, (0, -.40, .15), (math.pi / 2, math.radians(-5), 0), painel, .82)]
for x, z, h in ((-1.9, -.95, .9), (.75, -1.35, 1.3), (2.35, -.85, .7), (-2.9, 1.05, .8)):   # tinta escorrida
    novos.append(tinta([(x, z), (x + .02, z - h)], .085, "Escorrido"))
visivel(novos, (1, NOITE - 1))

# ================================================================== CADERNO E BILHETE
def caderno(nome):
    """Cada plano usa a sua copia, com os proprios controles."""
    antes = set(bpy.data.objects)
    with bpy.data.libraries.load(os.path.join(PASTA, "caderno", "Caderno_do_Ravi.blend"), link=False) as (de, para):
        para.collections = ["CADERNO"]
    c = para.collections[0]
    c.name = nome
    cena.collection.children.link(c)
    r_ = next(o for o in c.objects if o.type == "EMPTY")
    r_.animation_data_clear()
    r_["abre"], r_["folha1"], r_["folha2"] = 0.0, 0.0, 0.0
    return r_, list(c.objects)


def controla(r_, nome, pares):
    for q, v in pares:
        r_[nome] = float(v)
        r_.keyframe_insert(f'["{nome}"]', frame=q)


PAPEL = mat("PapelBilhete", (.80, .76, .66), .9)
CANETA = mat("CanetaPreta", (.012, .010, .012), .6)


def bilhete(nome):
    """Papel 13 x 9 cm com uma dobra; x para a direita, y para cima, z sai da folha."""
    nx, ny = 17, 11
    Vv = [((i / 16 - .5) * .13, (j / 10 - .5) * .09, .0045 * abs(i / 16 - .5) * 2 + .0012 * math.sin(i * .9 + j * .5))
          for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(Vv, [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)])
    me.shade_smooth()
    me.materials.append(PAPEL)
    s = add(nome, me, "GARAGEM")
    s.modifiers.new("Papel", "SOLIDIFY").thickness = .0004
    t = escreve("EU VEJO\nVOCÊ", .034, "GARAGEM", CANETA, (0, 0, .0052), (0, 0, math.radians(3)), s, .85)
    t.data.extrude = 0
    return s, [s, t]


# ================================================================== PLATEIA
CHAO = .2
GP = V((0, 11.3, CHAO))                                  # onde Gabriel para, diante do painel
K = V((4.6, 7.4, CHAO))                                  # onde Caio encara Ravi
CX = V((-1.05, 10.1, CHAO))                              # Caio, na frente do corredor
RH = V((2.0, 8.4, CHAO))                                 # Ravi, no meio dos alunos, no gancho
CABELOS = [(.012, .012, .016), (.05, .024, .012), (.13, .055, .02), (.028, .014, .009), (.09, .025, .012), (.03, .02, .018)]
TONS = [(1, 1, 1), (1.22, 1.32, 1.42), (.62, .56, .52), (.42, .36, .33), (1.12, 1.16, 1.18), (.82, .78, .74)]
fila = []
for s in (-1, 1):
    for x0, ini, passo in ((1.95, 3.2, 1.02), (2.95, 3.7, 1.02), (3.95, 3.3, 1.06)):
        y = ini
        while y < 13.6:
            p = V((s * (x0 + rng.uniform(-.12, .12)), y + rng.uniform(-.12, .12), CHAO))
            y += passo
            if (p - CX).length > .75 and (p - RH).length > .62:
                fila.append(p)
roda = []
for r_, passo in ((2.35, 17), (3.25, 13.5), (4.2, 10.5)):
    a = rng.uniform(0, 9)
    while a < 360:
        p = K + V((math.sin(math.radians(a)) * r_, -math.cos(math.radians(a)) * r_, 0))
        a += passo
        d = (GP - K).normalized()                        # abre caminho para Gabriel ver
        q_ = p - K
        if q_.normalized().dot(d) > .87 or q_.normalized().y < -.78 or (p - GP).length < 1.1 or p.y < 4.1:
            continue
        roda.append(p + V((rng.uniform(-.1, .1), rng.uniform(-.1, .1), 0)))
pl = []
virado = lambda p, alvo: (0, 0, math.atan2(alvo.x - p.x, -(alvo.y - p.y)) + rng.uniform(-.10, .10))
for i in range(max(len(fila), len(roda))):
    n = rng.choice(("ALUNOA", "ALUNOB"))
    o = add(f"Plateia_{n}", None, "PLATEIA")
    e = rng.uniform(.95, 1.05)
    o.scale, o.empty_display_size = (e, e, e), .2
    o.instance_type, o.instance_collection = "COLLECTION", ALUNOS[n][0]
    o["cabelo"], o["tom"] = rng.choice(CABELOS), rng.choice(TONS)
    trechos = []
    for lista, plano_, alvo in ((fila, "H1", None), (roda, "S6", K)):
        if i < len(lista):
            p = lista[i]
            o.location = p
            o.rotation_euler = virado(p, alvo or V((0, 17.5 if p.y < 9 else 15, 0)))
            o.keyframe_insert("location", frame=P[plano_][0])
            o.keyframe_insert("rotation_euler", frame=P[plano_][0])
            trechos.append((P["H1"][0], P["H5"][1]) if alvo is None else (P["S6"][0], P["S11"][1]))
    constante(o)
    visivel([o], *trechos)
    pl.append(o)

# ================================================================== POSES NOVAS
def alcanca(a, l, pulso, polo, dedos=None, palma=None):
    """Leva o pulso a um ponto (no espaco do ator) dobrando o cotovelo para o lado do polo."""
    a.vl.update()
    o = a.pb["braco" + l].matrix.translation.copy()
    c1, c2 = a.pb["braco" + l].bone.length, a.pb["antebraco" + l].bone.length
    d = V(pulso) - o
    L = min(d.length, (c1 + c2) * .995)
    d.normalize()
    k = (c1 * c1 - c2 * c2 + L * L) / (2 * L)
    h = math.sqrt(max(0, c1 * c1 - k * k))
    pp = V(polo) - d * V(polo).dot(d)
    cot = o + d * k + pp.normalized() * h
    a.aponta("braco" + l, cot - o)
    a.aponta("antebraco" + l, o + d * L - cot)
    if dedos:
        a.aponta("mao" + l, dedos, palma)


def passo(fase):
    """Caminhada: 0 contato esquerdo, 1 passagem, 2 contato direito, 3 passagem."""
    def f(a):
        s = {0: 1, 1: 0, 2: -1, 3: 0}[fase]
        a.quadril(-.10 * s, .035 if s else .012)
        ab = .30
        if s:
            fr, tr = (".L", ".R") if s > 0 else (".R", ".L")
            a.pe(fr, 0, -ab, .015, -.22)
            a.pe(tr, 0, ab, .055, .42)
        else:
            ap, ar = (".L", ".R") if fase == 1 else (".R", ".L")
            a.pe(ap)
            a.pe(ar, 0, .06, .11, .35)
        a.coluna(.03, .10 * s)
        a.cabeca(-.10, -.06 * s)
        for l, k in ((".L", -s), (".R", s)):
            a.braco(l, (.25, -.30 * k - .02, -.94), (.13, -.30 * k - .25, -.92))
            a.dedos(l, .5)
    return f


def olha_cima(a):
    a.quadril(0, .01)
    pes(a, .05, .04, .03)
    a.coluna(-.06)
    a.cabeca(-.42)
    for l in (".L", ".R"):
        a.braco(l, (.20, .03, -.98), (.06, -.22, -.97))
        a.dedos(l, .45)


def cruzado(giro=0.0, baixa=0.0):
    """Bracos cruzados, peso de um lado: a pose do Caio."""
    def f(a):
        a.quadril(.12, .02, 0, .015)
        pes(a, .06, .05, .05)
        a.coluna(-.05, giro * .3)
        a.cabeca(baixa, giro * .7, .07)
        alcanca(a, ".L", (-.02, -.30, 1.23), (.7, .1, -.7), (-.96, -.10, .15), (0, .95, .1))
        alcanca(a, ".R", (.03, -.24, 1.17), (-.7, .1, -.7), (.96, -.10, .15), (0, .95, .1))
        a.dedos(".L", .25), a.dedos(".R", .35)
    return f


def abraca(sobe=.10, baixa=.18, giro=0.0):
    """Ravi segura o caderno contra o peito."""
    def f(a):
        a.quadril(0, .012)
        a.pe(".L", -.01), a.pe(".R", .01)
        a.coluna(.13)
        a.cabeca(baixa, giro)
        a.gira("ombro.L", sobe, "Z"), a.gira("ombro.R", -sobe, "Z")
        alcanca(a, ".L", (.075, -.267, 1.125), (.8, .2, -.6), (-.80, -.05, .55), (-.05, .98, .1))
        alcanca(a, ".R", (-.075, -.286, .945), (-.8, .2, -.6), (.98, -.05, .10), (.05, .98, .1))
        a.dedos(".L", .38), a.dedos(".R", .38)
    return f


def empurra(k):
    def f(a):
        a.quadril(0, .03 + .03 * k, .02 + .10 * k)
        a.pe(".L", .02, -.10 - .16 * k), a.pe(".R", -.03, .16, rz=-.3)
        a.coluna(.02 + .16 * k)
        a.cabeca(-.02 - .06 * k)
        for s, l in ((1, ".L"), (-1, ".R")):
            alcanca(a, l, (s * .13, -.30 - .26 * k, 1.20 + .04 * k), (s * .8, .2, -.6), (0, -.25, .97), (0, -.97, -.25))
            a.dedos(l, .12)
    return f


def desequilibra(a):
    a.quadril(.10, .06, -.06)
    a.pe(".L", .04, -.16, .10, -.35), a.pe(".R", -.04, .20, 0, .1)
    a.coluna(-.30, .10)
    a.cabeca(.22, .0, .05)
    a.braco(".L", (.75, -.45, -.30), (.35, -.75, .55))
    a.braco(".R", (.80, -.30, -.10), (.30, -.70, .62))
    a.dedos(".L", .15), a.dedos(".R", .15)


def trofeu(k=1.0, giro=0.0):
    """Caio ergue o caderno fora do alcance."""
    def f(a):
        a.quadril(-.12, .015)
        pes(a, .07, .07, .05)
        a.coluna(-.07, giro * .3)
        a.cabeca(.05, giro * .7, .09)
        alcanca(a, ".R", (-.30, -.22, 1.50 + .30 * k), (-.9, .1, -.4), (.05, -.05, 1), (.10, -.98, 0))
        for dd in ("indicador", "medio", "anelar", "minimo"):   # dedos retos, atras da capa
            a.gira(f"{dd}2.R", -.16), a.gira(f"{dd}3.R", -.22)
        a.braco(".L", (.62, .30, -.74), (-.62, -.52, -.60), ((-.70, -.60, -.35), (.3, -.5, .8)), (.2, -1, 0))
        a.dedos(".L", .8)
    return f


def pede(k):
    """Ravi estende a mao."""
    def f(a):
        a.quadril(-.05, .02, .03 * k)
        pes(a, .06, .05, 0)
        a.coluna(.09)
        a.cabeca(-.16, .05)
        a.gira("ombro.R", -.12, "Z")
        alcanca(a, ".R", (-.10, -.30 - .20 * k, 1.10 + .24 * k), (-.7, .2, -.7), (.05, -.80, .60), (.1, .55, .80))
        a.dedos(".R", .18)
        alcanca(a, ".L", (.03, -.24, 1.08), (.8, .2, -.6), (-.75, -.20, .62), (0, .97, .2))
        a.dedos(".L", .5)
    return f


def punho(k, baixa, giro=0.0):
    """Gabriel: a mao fecha e a cabeca desce."""
    def f(a):
        a.quadril(0, .01)
        pes(a, .05, .04, .03)
        a.coluna(.02 + .06 * k, giro * .25)
        a.cabeca(baixa, giro * .75)
        for l in (".L", ".R"):
            a.braco(l, (.22, .04, -.97), (.08, -.24, -.96))
            a.dedos(l, .25 + .78 * k)
    return f


LIVRO = dict(c=V((0, -.335, 1.165)), y=V((0, -.70, .715)).normalized())   # caderno aberto nas maos do Caio
LIVRO["z"] = V((0, .715, .70)).normalized()
LIVRO["x"] = V((-1, 0, 0))


def le(baixa=.36, giro=0.0):
    def f(a):
        a.quadril(0, .015, 0, .01)
        pes(a, .05, .05, .02)
        a.coluna(.06)
        a.cabeca(baixa, giro, .03)
        for s, l in ((-1, ".L"), (1, ".R")):
            x, y, z, c = LIVRO["x"], LIVRO["y"], LIVRO["z"], LIVRO["c"]
            d = (x * (-s * .62) + y * .78).normalized()
            p = c + x * s * .165 + y * -.050 - z * .034 - d * .075
            alcanca(a, l, p, V((-s * .7, .3, -.7)), (d - z * .13).normalized(), z)
            for dd in ("indicador", "medio", "anelar", "minimo"):   # dedos retos, por baixo da capa
                a.gira(f"{dd}2{l}", -.16), a.gira(f"{dd}3{l}", -.22)
    return f


def fechado(giro=0.0, baixa=.24):
    """Ravi abraca o proprio corpo, de costas para o irmao."""
    def f(a):
        a.quadril(0, .012)
        a.pe(".L", -.01), a.pe(".R", .01)
        a.coluna(.13, giro * .2)
        a.cabeca(baixa, giro * .8)
        a.gira("ombro.L", .10, "Z"), a.gira("ombro.R", -.10, "Z")
        alcanca(a, ".L", (-.02, -.235, 1.03), (.7, .1, -.7), (-.95, .10, .25), (0, .95, .1))
        alcanca(a, ".R", (.02, -.19, .97), (-.7, .1, -.7), (.95, .10, .25), (0, .95, .1))
        a.dedos(".L", .25), a.dedos(".R", .3)
    return f


BILHETE_POS = V((0, -.285, 1.235))


def le_bilhete(a):
    a.quadril(0, .012)
    a.pe(".L", -.01), a.pe(".R", .01)
    a.coluna(.09)
    a.cabeca(.27)
    yb_, zb_ = V((0, -.45, .893)).normalized(), V((0, .893, .45)).normalized()
    for s, l in ((1, ".L"), (-1, ".R")):                 # dedos atras do papel; o texto fica livre
        d = (V((-s * .50, 0, 0)) + yb_ * .86).normalized()
        alcanca(a, l, BILHETE_POS + V((s * .092, 0, 0)) - yb_ * .050 - zb_ * .026 - d * .075, V((s * .8, .2, -.6)), (d - zb_ * .13).normalized(), zb_)
        for dd in ("indicador", "medio", "anelar", "minimo"):
            a.gira(f"{dd}2{l}", -.16), a.gira(f"{dd}3{l}", -.22)


def alerta(giro, sobe=0.0):
    """Virado para a porta, corpo tenso."""
    def f(a):
        a.quadril(giro * .1, .035)
        pes(a, .08, .07, .03)
        a.coluna(.08, giro * .3)
        a.cabeca(-.02, giro * .7)
        a.braco(".L", (.26, -.10, -.95), (.0, -.62, -.78))
        a.dedos(".L", .55)
        if sobe:
            a.gira("ombro.R", -.12, "Z")                  # punho fechado no cordao, que passa na vertical
            alcanca(a, ".R", (-.19, -.37, 1.80 - .045 * (1 - sobe)), (-.75, .1, -.65), (0, -.99, .12), (.99, 0, .05))
            a.dedos(".R", .98)
        else:
            a.braco(".R", (.26, -.10, -.95), (.0, -.62, -.78))
            a.dedos(".R", .55)
    return f


for n, f in dict(passo0=passo(0), passo1=passo(1), passo2=passo(2), passo3=passo(3), cima=olha_cima, espia=procura(-.75),
                 solto=punho(0, .0, -.55), aperta=punho(1, .10, -.50), abaixa=punho(1, .34, -.10), alerta=alerta(0), alerta_g=alerta(.25),
                 fio=alerta(.1, 1), puxa=alerta(.1, .01), diz=cochicho).items():
    gab.pose(n, f)
for n, f in dict(abraca=abraca(), abraca_olha=abraca(.10, .02), abraca_some=abraca(.20, .36, .15), desequilibra=desequilibra, pede0=pede(0), pede1=pede(1),
                 fechado=fechado(), fechado_vira=fechado(.55, .10), alerta=alerta(0), fechado_susto=fechado(.10, -.04), le=le_bilhete).items():
    ravi.pose(n, f)
for n, f in dict(cruzado=cruzado(), cruzado_v=cruzado(-.55), cruzado_r=cruzado(.75, .02), prepara=empurra(0), empurra=empurra(1), trofeu0=trofeu(.45), trofeu=trofeu(1),
                 trofeu_v=trofeu(1, .5), le=le(), le2=le(.30, .10), le_ergue=le(-.02, -.12), passo0=passo(0), passo1=passo(1), passo2=passo(2), passo3=passo(3)).items():
    caio.pose(n, f)

# ================================================================== MAOS FORA DA ROUPA
# Quanto cada mao se afasta, por pose, para nao entrar no tecido nem na outra mao.
# Medido por "-- --folga", que refaz blender/ep02_folgas.json.
FOLGAS = os.path.join(AQUI, "ep02_folgas.json")


def afasta(a, l, delta):
    """Desloca o pulso mantendo a direcao da mao e o lado do cotovelo."""
    a.vl.update()
    o, e, m = (a.pb[n + l].matrix.copy() for n in ("braco", "antebraco", "mao"))
    alcanca(a, l, m.translation + V(delta), e.translation - (o.translation + m.translation) / 2,
            m.to_3x3().col[1], m.to_3x3().col[2])


def guarda_pose(a, nome):
    a.vl.update()
    a.lib[nome] = {n: (a.pb[n].rotation_quaternion.copy(), a.pb[n].location.copy()) for n in a.ossos}


def mostra(a, nome):
    a.limpa()
    for n, (q_, l_) in a.lib[nome].items():
        a.pb[n].rotation_quaternion, a.pb[n].location = q_, l_
    a.vl.update()


def mede(a):
    """Para cada mao: maior profundidade dentro da roupa ou da outra mao (m) e para onde sair."""
    from mathutils.bvhtree import BVHTree
    dg = a.vl.depsgraph
    dg.update()
    inv = np.array(a.rig.evaluated_get(dg).matrix_world.inverted())

    def malha(o):
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        v = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", v)
        w_ = inv @ np.array(e.matrix_world)
        f_ = [tuple(p.vertices) for p in m.polygons]
        e.to_mesh_clear()
        return v.reshape(-1, 3) @ w_[:3, :3].T + w_[:3, 3], f_

    d, sai_ = {k: malha(o) for k, o in a.malhas.items()}, {}
    for l, eu, outra in ((".L", "E", "D"), (".R", "D", "E")):
        m = np.array(a.pb["mao" + l].matrix.inverted())
        p = d[eu][0][::3]
        p = p[(p @ m[:3, :3].T + m[:3, 3])[:, 1] > .035]
        fundo, soma = 0.0, V((0, 0, 0))
        for k in ("jaqueta", "calca", outra):
            v, f_ = d[k]
            q_ = p[((p > v.min(0)) & (p < v.max(0))).all(1)]
            arv = BVHTree.FromPolygons(v.tolist(), f_)
            for x in q_:
                x = V(x.tolist())
                r_ = arv.find_nearest(x, .08)
                if r_[0]:
                    z = (r_[0] - x).dot(r_[1])
                    if z > .0005 and z > r_[3] * .8:
                        fundo = max(fundo, z)
                        soma += r_[1] * z
        sai_[l] = (fundo, soma)
    return sai_


import json
if "--folga" in sys.argv:
    tab = {}
    for a in (gab, ravi, caio):
        a.malhas = {}
        for o in ELENCO[a.nome].all_objects:
            for fim_, k in (("Mao_E", "E"), ("Mao_D", "D"), ("Jaqueta", "jaqueta"), ("Calca", "calca")):
                if o.type == "MESH" and o.name.endswith(fim_):
                    a.malhas[k] = o
                    bancada.collection.objects.link(o)
        if a.base_o.name not in bancada.objects:
            bancada.collection.objects.link(a.base_o)
        for nome in a.lib:
            if nome in ("direto", "jab", "recolhe", "chute", "chute2", "volta", "guarda_fina", "chama", "travado", "ajusta0", "ajusta1") or nome.startswith(("abraca", "le")):
                continue
            mostra(a, nome)
            tot, melhor = {".L": V((0, 0, 0)), ".R": V((0, 0, 0))}, None
            for it in range(9):
                r_ = mede(a)
                nota = max(x[0] for x in r_.values())
                if it == 0:
                    antes = nota
                if melhor is None or nota < melhor[0]:
                    melhor = (nota, {l: list(tot[l]) for l in tot})
                if nota < .001:
                    break
                for l, (z, dd) in r_.items():
                    if z > .001 and dd.length > 0:
                        p_ = dd.normalized() * (z * .8 + .005)
                        tot[l] += p_
                        afasta(a, l, p_)
            if antes > .001:
                tab[f"{a.nome}/{nome}"] = {l: [round(x, 4) for x in v] for l, v in melhor[1].items()}
                print(f"[FOLGA] {a.nome:8}{nome:14} {antes * 1000:5.1f} -> {melhor[0] * 1000:4.1f} mm", melhor[1], flush=True)
    json.dump(tab, open(FOLGAS, "w"), indent=1)
    os._exit(0)
if os.path.exists(FOLGAS):
    for k, v in json.load(open(FOLGAS)).items():
        n_, nome = k.split("/")
        a = {"GABRIEL": gab, "RAVI": ravi, "CAIO": caio}[n_]
        mostra(a, nome)
        for l, dd in v.items():
            if any(dd):
                afasta(a, l, dd)
        guarda_pose(a, nome)

# ================================================================== ATUACAO
RAIZES = {}                                              # deslocamentos quadro a quadro, aplicados depois do vivo()


def move(a, q0, q1, p0, p1, curva=lambda t: t):
    RAIZES.setdefault(a, []).append((q0, q1, V(p0), V(p1), curva))


def anda(a, q0, q1, meio=6.5, ini=0):
    """Poses de caminhada entre dois quadros; devolve a lista de passos."""
    out, q, i = [], q0, ini
    while q < q1:
        out.append((round(q), f"passo{i % 4}"))
        q, i = q + meio, i + 1
    return out


def falas(a, desloca, palavras):
    a.fala([(t0 + desloca, t1 + desloca, vs) for t0, t1, vs in palavras])


FORA = V((0, 400, 0))
OLHA_PAINEL = V((0, 30, 0))
# ---- Gabriel
a, b = P["H1"]
G0 = GP - V((0, 5.4, 0))
vel = .60 / 13                                           # metros por quadro: passo de 60 cm em 13 quadros
for x in (gab, ravi, caio):
    x.plano((1, a - 1), [(1, "relax")], FORA, FORA + V((0, -5, 0)))
gab.plano((a, b), anda(gab, a, b), G0, OLHA_PAINEL)
G1 = G0 + V((0, vel * (b - a), 0))
move(gab, a, b, G0, G1)
gab.emocao((a, b), determinacao=.3)
a, b = P["H2"]
gab.plano((a, b), [(a, "cima"), (b, "cima")], GP, OLHA_PAINEL)
gab.emocao((a, b), surpresa=.4)
a, b = P["H3"]
gab.plano((a, b), [(a, "cima"), (a + 22, "cima", "relax", .6), (b, "relax")], GP, OLHA_PAINEL)
gab.emocao((a, b), surpresa=.45)
a, b = P["H4"]
OLHA_CORREDOR = GP + V((0, -5, 0))
gab.plano((a, b), [(a, "solto", "relax", .8), (a + 12, "relax"), (a + 18, "espia", "relax", .45), (a + 28, "espia", "relax", .45), (b, "relax")], GP, OLHA_CORREDOR)
gab.emocao((a, b), medo=(.35, .5))
gab.rosto("olhar_x", [(a, 0), (a + 11, 0), (a + 15, -.95), (a + 27, -.95), (a + 31, 0), (b, 0)])
a, b = P["H5"]
caio.plano((a, b), [(a, "cruzado_r")], GP + V((-.62, .95, 0)), GP + V((.2, -4, 0)))
gab.plano((a, b), [(a, "relax")], GP, OLHA_CORREDOR)
a, b = P["S6"][0], P["S9B"][1]
gab.plano((a, b), [(a, "solto"), (b, "solto")], GP, OLHA_CORREDOR)
a, b = P["S10"]
rumo_k = GP + (K - GP).normalized() * 5 + V((-2.2, 0, 0))
t2 = round(Q(35.0 + (17.42 - 15.56)))                    # "e abaixou os olhos"
gab.plano((a, b), [(a, "solto"), (a + 18, "solto"), (a + 34, "aperta"), (t2, "aperta"), (t2 + 16, "abaixa"), (b, "abaixa")], GP, rumo_k)
gab.emocao((a, t2), determinacao=.85)
gab.emocao((t2 + 2, b), tristeza=(.7, 1))
gab.rosto("olhar_y", [(t2, 0), (t2 + 14, -.7), (b, -.8), (b + 1, 0)])
gab.plano((P["S11"][0], NOITE - 1), [(P["S11"][0], "abaixa")], GP, rumo_k)
# ---- Ravi
a, b = P["H1"][0], P["H4"][1]
ravi.plano((a, b), [(a, "abraca"), (b, "abraca")], RH, GP)
ravi.emocao((a, b), medo=.3)
a, b = P["H5"]
ravi.plano((a, b), [(a, "abraca_olha"), (a + 9, "abraca_olha"), (b - 3, "abraca_some")], RH, GP)
ravi.emocao((a, b), medo=(.7, .5))
ravi.rosto("olhar_y", [(a, .1), (a + 9, .1), (b - 5, -.8), (b, -.8), (b + 1, 0)])
KC, KR = K + V((-.36, 0, 0)), K + V((.36, 0, 0))
a, b = P["S6"]
EMP = round(Q(27.45))
ravi.plano((a, b), [(a, "abraca"), (a + 34, "abraca_olha"), (EMP - 1, "abraca_olha"), (EMP + 5, "desequilibra"), (b, "desequilibra", "pede0", .4)], KR, KC)
KR2 = KR + V((.46, 0, 0))
move(ravi, EMP, EMP + 9, KR, KR2, lambda t: 1 - (1 - t) ** 2)
ravi.emocao((a, EMP), medo=.55)
ravi.emocao((EMP + 2, b), surpresa=.9)
a, b = P["S7"]
ravi.plano((a, b), [(a, "pede0"), (b, "pede0")], KR2, KC)
a, b = P["S8"]
ravi.plano((a, b), [(a, "pede0"), (a + 12, "pede1"), (b - 14, "pede1"), (b, "pede0", "pede1", .5)], KR2, KC)
ravi.emocao((a, b), medo=(.55, .4))
ravi.rosto("tristeza", [(a, .3), (b, .8), (b + 1, 0)])
ravi.rosto("olhar_y", [(a, .35), (b - 10, .35), (b, -.3), (b + 1, 0)])
falas(ravi, 29.7 - 11.30, [(11.30, 11.44, [("MBP", 1), ("I", .5)]), (11.44, 12.14, [("L", .5), ("E", .7), ("L", .5), ("O", .8), ("FV", .9), ("I", .5)]),
                           (12.52, 12.70, [("MBP", 1), ("U", .6)]), (12.70, 13.06, [("FV", .9), ("A", .8), ("FV", .8), ("O", .6)])])
a, b = P["S9"][0], P["S9B"][1]
ravi.plano((a, b), [(a, "pede0"), (a + 30, "pede0", "pede1", .35), (b, "pede0")], KR2, KC)
ravi.emocao((a, b), tristeza=.9)
ravi.plano((P["S10"][0], NOITE - 1), [(P["S10"][0], "retraido")], KR2, KC)
# ---- Caio
a, b = P["H1"][0], P["H2"][1]
caio.plano((a, b), [(a, "cruzado"), (b, "cruzado")], CX, GP + V((0, 3, 0)))
a, b = P["H3"]
CX2 = GP + V((-.95, -.75, 0))
caio.plano((a, b), [(a, "cruzado_v"), (a + 20, "cruzado"), (a + 40, "cruzado_v"), (b, "cruzado")], CX2, GP + V((1.3, -1.6, 0)))
caio.emocao((a, b), deboche=.9)
falas(caio, 19.15 - 5.50, [(5.58, 6.02, [("L", .6), ("E", .7), ("MBP", 1), ("O", .8), ("I", .5), ("E", .5)]), (6.04, 6.60, [("L", .5), ("A", .8), ("MBP", 1), ("I", .6), ("E", .8), ("U", .5)]),
                           (7.00, 7.22, [("CH", .4), ("E", .8), ("MBP", .8)]), (7.24, 7.40, [("L", .6), ("I", .5)]), (7.40, 7.88, [("I", .7), ("L", .5), ("I", .7), ("L", .5), ("O", .9)])])
a, b = P["H4"]
caio.plano((a, b), [(a, "cruzado"), (a + 20, "cruzado"), (a + 28, "cruzado_r"), (b, "cruzado_r")], GP + V((-.62, .95, 0)), GP + V((.2, -4, 0)))
caio.emocao((a, b), deboche=(.45, 1))
caio.rosto("olhar_x", [(a, 0), (a + 19, 0), (a + 24, .8), (b, .8), (b + 1, 0)])
a, b = P["S6"]
C0 = KC + V((-1.62, 0, 0))
ch = a + 34                                              # chega em Ravi
caio.plano((a, b), anda(caio, a, ch - 5, 6.5, 1) + [(ch, "cruzado"), (EMP - 15, "cruzado"), (EMP - 10, "relax", "prepara", .45), (EMP - 5, "prepara"), (EMP, "empurra"), (EMP + 6, "empurra"), (b, "relax")], C0, KR)
move(caio, a, ch, C0, KC)
caio.emocao((a, b), deboche=.85)
falas(caio, 24.6 - 8.30, [(8.34, 8.46, [("I", .6)]), (8.46, 8.80, [("FV", .8), ("O", .7), ("L", .5), ("E", .8)]), (8.96, 9.18, [("U", .8), ("L", .5), ("I", .6), ("MBP", .9)]),
                          (9.18, 9.56, [("L", .6), ("U", .7), ("CH", .4), ("A", .8)]), (9.90, 10.14, [("L", .5), ("A", .8), ("MBP", 1), ("I", .5)]), (10.14, 10.42, [("L", .5), ("A", .7), ("MBP", .8), ("A", .6)]),
                          (10.42, 10.86, [("O", .85), ("I", .5), ("L", .5), ("A", .7)])])
a, b = P["S7"]
caio.plano((a, b), [(a, "relax"), (b, "relax")], KC, KR)
a, b = P["S8"][0], P["S9B"][1]
caio.plano((a, b), [(a, "trofeu0"), (a + 12, "trofeu"), (P["S9"][0] + 8, "trofeu"), (P["S9"][1], "trofeu", "trofeu_v", .5), (b, "trofeu_v")], KC, KR)
caio.emocao((a, b), deboche=1)
caio.rosto("alegria", [(P["S9"][0], 0), (P["S9"][0] + 10, .35), (P["S9"][1], .55), (b, .9), (b + 1, 0)])
falas(caio, 31.85 - 13.60, [(13.72, 14.30, [("MBP", 1), ("E", .85), ("L", .5), ("I", .7)]), (14.32, 14.56, [("MBP", 1), ("U", .7)]), (14.58, 14.74, [("L", .5), ("E", .6), ("U", .6)]),
                            (14.74, 15.16, [("I", .8), ("L", .5), ("MBP", .9), ("A", .9), ("U", .5)])])
caio.plano((P["S10"][0], P["S11"][1]), [(P["S10"][0], "trofeu_v")], KC, KR)
CS = V((-22.6, -5.0, CHAO))                              # sozinho, junto da ala oeste, fim de tarde
CO = CS + V((4, -3.2, 0))
a, b = P["S12"][0], P["S12C"][1]
c0 = P["S12C"][0]
caio.plano((a, b), [(a, "le2"), (a + 14, "le"), (a + 30, "le2"), (a + 60, "le"), (c0 - 1, "le"), (c0 + 12, "le_ergue"), (b, "le_ergue")], CS, CO)
caio.emocao((a, a + 34), deboche=(.7, .5))
caio.emocao((a + 36, c0 - 1), surpresa=(.10, .30))
caio.emocao((c0, b), medo=(.25, .55))
caio.rosto("deboche", [(c0 - 1, 0), (c0, .30), (c0 + 12, 0)])
for l in "ED":
    caio.rosto(f"piscar_{l}", [(a - 1, 0), (a, .30), (c0, .30), (c0 + 7, 0)])
caio.rosto("olhar_y", [(a, -.95), (a + 70, -1), (c0, -1), (c0 + 10, .1), (b, .15), (b + 1, 0)])
caio.rosto("olhar_x", [(a, .15), (a + 30, -.15), (c0, 0), (c0 + 12, .5), (b, .5), (b + 1, 0)])
falas(caio, 40.9 - 19.08, [(19.10, 19.30, [("E", .8), ("L", .5), ("I", .5)]), (19.32, 19.80, [("CH", .8), ("U", .9), ("CH", .4), ("I", .5)]), (20.40, 20.50, [("E", .8)]), (20.50, 20.60, [("L", .5), ("U", .6)]),
                           (20.60, 21.05, [("L", .5), ("A", .75), ("MBP", 1), ("I", .6), ("E", .8), ("U", .5)])])
caio.plano((NOITE, FIM), [(NOITE, "relax")], FORA, FORA + V((0, -5, 0)))
# alunos: olham o painel, cochicham e depois riem
RI = P["S9"][0] + 22
for al, fase in ((alA, 0), (alB, 3)):
    al.em(1, "relax")
    for i, q in enumerate(range(INICIO - 10, RI - 6, 26)):
        al.em(q + fase, "relax", "guarda", .05 + .06 * (i % 2))
    al.em(RI - 2 + fase, "relax")
    for i, q in enumerate(range(RI + 5 + fase, P["S9B"][1] + 6, 5)):
        al.em(q, f"ri{i % 2}")
        al.rosto("A", [(q, .75 if i % 2 else .3)])
    al.em(P["S10"][0], "relax"), al.em(P["S11"][1], "relax")
    al.rosto("A", [(1, 0), (RI - 1, 0), (P["S10"][0], 0)])
    al.rosto("alegria", [(1, 0), (RI - 2, 0), (RI + 6 + fase, 1), (P["S9B"][1], 1), (P["S10"][0], .35), (P["S11"][1], .2)])
    al.pisca(range(INICIO + fase * 9, RI, 71))
# ---- garagem
CG = G + V((0, 3.1, .03))
RN, GN = CG + V((.30, -.85, 0)), CG + V((-.36, .25, 0))  # Ravi de costas para o irmao, virado para a porta
PORTA = G + V((0, -4, 0))
KN = [round(Q(t)) for t in (51.55, 51.98, 52.41)]        # tres batidas
a, b = P["S13"]
ravi.plano((a, b), [(a, "fechado"), (a + 16, "fechado"), (a + 28, "fechado_vira"), (b, "fechado_vira")], RN, RN + V((-.05, -3, 0)))
ravi.emocao((a, b), tristeza=(.85, .7))
ravi.rosto("olhar_x", [(a, 0), (a + 14, 0), (a + 24, .8), (b, .8), (b + 1, 0)])
ravi.rosto("olhar_y", [(a, -.6), (a + 14, -.5), (a + 22, 0), (b, 0)])
falas(ravi, 47.9 - 24.30, [(24.30, 24.50, [("MBP", 1), ("U", .7)]), (24.50, 24.66, [("CH", .4), ("E", .7)]), (24.68, 24.86, [("FV", .8), ("O", .6), ("E", .8)]), (24.86, 25.02, [("L", .5), ("A", .8), ("U", .5)]),
                           (25.02, 25.18, [("FV", .9), ("E", .8), ("I", .4)]), (25.18, 25.60, [("L", .5), ("A", .85), ("L", .5), ("A", .7)])])
gab.plano((a, b), [(a, "relax"), (b, "relax", "diz", .5)], GN, RN + V((0, -.4, 0)))
gab.emocao((a, b), tristeza=.75)
a, b = P["S14"]
gab.plano((a, b), [(a, "relax", "diz", .6), (a + 10, "diz"), (b, "diz")], GN, RN + V((0, -.4, 0)))
gab.emocao((a, b), medo=(.35, .6))
gab.rosto("olhar_x", [(a, 0), (a + 5, 0), (b - 12, 0), (b - 7, .6), (b, .6), (b + 1, 0)])
falas(gab, 49.75 - 25.92, [(25.95, 26.14, [("MBP", 1), ("U", .7), ("CH", .4), ("E", .6)]), (26.14, 26.36, [("L", .5), ("E", .7), ("I", .5)]), (26.36, 26.62, [("A", .7), ("U", .4), ("E", .7), ("I", .5)]),
                           (26.62, 27.10, [("O", .8), ("L", .6), ("A", .85), ("L", .5), ("U", .6)])])
ravi.plano((a, b), [(a, "fechado_vira"), (b, "fechado_vira")], RN, RN + V((-.05, -3, 0)))
ravi.emocao((a, b), tristeza=.7)
a, b = P["S15"]
ravi.plano((a, b), [(a, "fechado_vira"), (KN[0], "fechado_vira"), (KN[0] + 5, "fechado_susto"), (b, "fechado_susto")], RN, RN + V((-.05, -3, 0)))
ravi.emocao((a, KN[0]), tristeza=.6)
ravi.emocao((KN[0] + 2, b), medo=(.8, 1))
gab.plano((a, b), [(a, "diz"), (KN[0] + 1, "diz"), (KN[0] + 7, "alerta"), (b, "alerta_g")], GN, RN + V((-.35, -3, 0)))
gab.emocao((KN[0] + 2, b), medo=(.6, .85))
a, b = P["S16"]
ravi.plano((a, b), [(a, "alerta")], RN, RN + V((-.05, -3, 0)))
gab.plano((a, b), [(a, "alerta_g")], GN, RN + V((-.35, -3, 0)))
RB = CG + V((.10, -.75, 0))
a, b = P["S17"][0], P["S17B"][1]
ravi.plano((a, b), [(a, "le"), (b, "le")], RB, RB + V((0, -3, 0)))
ravi.emocao((a, b), medo=(.55, 1))
ravi.rosto("olhar_y", [(a, -.5), (b, -.45), (b + 1, 0)])
falas(ravi, 57.9 - 31.70, [(31.72, 31.94, [("E", .8), ("U", .8)]), (32.24, 32.80, [("FV", .9), ("E", .85), ("CH", .6), ("U", .7)]), (33.14, 33.62, [("FV", .9), ("O", .7), ("L", .4), ("E", .9)])])
GB = CG + V((-.40, -.55, 0))
gab.plano((a, b), [(a, "diz"), (b, "diz")], GB, RB)
gab.emocao((a, b), medo=.5)
a, b = P["S18"]
GF = CG + V((.142, .456, 0))
gab.plano((a, b), [(a, "alerta"), (a + 8, "alerta"), (a + 20, "fio"), (APAGA2 - 3, "fio"), (APAGA2, "puxa"), (b, "puxa")], GF, GF + V((.12, -3, 0)))
gab.emocao((a, b), determinacao=.55, medo=.45)
falas(gab, 60.9 - 34.18, [(34.20, 34.60, [("A", .8), ("MBP", 1), ("A", .8), ("U", .4), ("A", .6)]), (34.60, 34.72, [("A", .5)]), (34.72, 34.92, [("L", .6), ("U", .8), ("L", .4)])])
ravi.plano((a, FIM), [(a, "alerta"), (FIM, "alerta")], GF + V((.62, .10, 0)), RB + V((0, -3, 0)))
ravi.emocao((a, FIM), medo=.9)
gab.plano((P["S18B"][0], FIM), [(P["S18B"][0], "alerta")], GF, GF + V((.12, -3, 0)))
gab.pisca([330, 470, 492, 519, 556, 862, 1160, 1206, 1246, 1420])
ravi.pisca([575, 610, 640, 712, 738, 770, 1150, 1178, 1200, 1259, 1400])
caio.pisca([470, 500, 604, 640, 725, 790, 1121])
for x, k in ((gab, 1), (ravi, 1), (caio, 1), (alA, 1.6), (alB, 1.6)):
    x.vivo(k)
for a_, ms in RAIZES.items():
    for q0, q1, p0, p1, cv in ms:
        for q in range(q0, q1 + 1):
            a_.base_o.location = p0.lerp(p1, cv((q - q0) / (q1 - q0)))
            a_.base_o.keyframe_insert("location", frame=q)
    fim_plano = {}
    constante(a_.base_o)
# depois de um deslocamento, o ator fica onde parou ate o fim do plano
for a_, q, p, b in ((caio, P["S6"][0] + 34, KC, P["S6"][1]), (ravi, EMP + 9, KR2, P["S6"][1])):
    a_.base_o.location = p
    a_.base_o.keyframe_insert("location", frame=b)
    constante(a_.base_o)
bpy.data.scenes.remove(bancada)
for col in ELENCO.values():                              # botao de cima estava meio afundado no tecido
    for o in col.all_objects:
        if o.type == "MESH" and "Jaqueta_Botoes" in o.name:
            n = len(o.data.vertices) // 5
            for v in list(o.data.vertices)[-n:]:
                v.co.y -= .0028

# ================================================================== CADERNO E BILHETE NAS MAOS
def base_mundo(o_, x, y, z, c):
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = c
    return o_ @ m


def prende(obj, ator, osso, quadro, m):
    """Prende o objeto ao osso, na posicao de mundo m vista no quadro."""
    cena.frame_set(quadro)
    obj.parent, obj.parent_type, obj.parent_bone = ator.rig, "BONE", osso
    cena.view_layers[0].update()
    obj.matrix_world = m
    cena.view_layers[0].update()


raiz_de = lambda ator, q: (cena.frame_set(q), ator.base_o.matrix_world.copy())[1]
# 1: contra o peito do Ravi (capa para fora)
n1, o1 = caderno("CADERNO_1")
q = P["H5"][0] + 2
prende(n1, ravi, "peito", q, base_mundo(raiz_de(ravi, q), V((1, 0, 0)), V((0, .10, .995)), V((0, -.995, .10)), V((-.074, -.185, 1.105))))
visivel(o1, (P["H1"][0], P["H5"][1]), (P["S6"][0], EMP + 1))
# 2: cai no chao e se abre
n2, o2 = caderno("CADERNO_2")
a, b = P["S7"]
F0 = K + V((.35, -.55, 0))
n2.rotation_mode = "XYZ"
q0 = EMP + 2
for q, loc, rot in ((q0, K + V((.42, -.12, 1.10)), (1.3, .3, .2)), (q0 + 8, K + V((.38, -.40, .66)), (.75, -.9, .5)), (a, K + V((.36, -.50, .62)), (.55, -.7, .55)),
                    (a + 6, F0 + V((0, 0, .012)), (0, 0, .75)), (a + 9, F0 + V((.0, -.01, .035)), (.03, .05, .80)), (a + 12, F0 + V((0, -.01, .010)), (0, 0, .82)), (b, F0 + V((0, -.01, .010)), (0, 0, .82))):
    n2.location, n2.rotation_euler = loc, rot
    n2.keyframe_insert("location", frame=q)
    n2.keyframe_insert("rotation_euler", frame=q)
controla(n2, "abre", [(q0, 0), (a, .45), (a + 7, 1), (b, 1)])
controla(n2, "folha1", [(a + 5, 0), (a + 18, 1)])
visivel(o2, (EMP + 2, b))
# 3: erguido pelo Caio
n3, o3 = caderno("CADERNO_3")
q = P["S8"][0] + 14
prende(n3, caio, "mao.R", q, base_mundo(raiz_de(caio, q), V((-1, 0, 0)), V((0, 0, 1)), V((0, 1, 0)), V((-.225, -.275, 1.985))))
visivel(o3, (P["S8"][0], P["S11"][1]))
# 4: lido pelo Caio
n4, o4 = caderno("CADERNO_4")
q = P["S12"][0] + 14
prende(n4, caio, "peito", q, base_mundo(raiz_de(caio, q), LIVRO["x"], LIVRO["y"], LIVRO["z"], LIVRO["c"] - LIVRO["z"] * .004))
a = P["S12"][0]
controla(n4, "abre", [(1, 1)])
controla(n4, "folha1", [(a + 2, 0), (a + 14, 1)])
controla(n4, "folha2", [(a + 17, 0), (a + 30, 1)])
visivel(o4, (a, P["S12C"][1]))
# bilhete que desliza e bilhete na mao
b1, ob1 = bilhete("Bilhete_Chao")
bpy.data.objects.remove(ob1.pop(), do_unlink=True)     # cai com o texto para baixo: so se le na mao
a, b = P["S16"]
t0 = round(Q(54.35))                                     # "alguem passou um bilhete"
for q, y, g_ in ((a, -.40, .10), (t0, -.12, .10), (t0 + 12, .02, .13), (t0 + 17, .04, .12), (t0 + 30, .46, .34), (t0 + 42, .60, .42), (b, .605, .425)):
    b1.location, b1.rotation_euler = G + V((.06, y, .0035)), (0, 0, g_ + math.pi)
    b1.keyframe_insert("location", frame=q)
    b1.keyframe_insert("rotation_euler", frame=q)
visivel(ob1, (a, b))
b2, ob2 = bilhete("Bilhete_Mao")
q = P["S17"][0] + 5
yb, zb = V((0, -.45, .893)).normalized(), V((0, .893, .45)).normalized()
prende(b2, ravi, "peito", q, base_mundo(raiz_de(ravi, q), V((-1, 0, 0)), yb, zb, BILHETE_POS))
visivel(ob2, (P["S17"][0], P["S17B"][1]))

# vulto na janela da torre: silhueta contra a luz, sem mostrar quem e
VJ = V((-26.48, 24.90, 9.48))                            # janela do segundo andar da torre noroeste
M["janela_vulto"] = mat("JanelaVulto", (.6, .35, .12), .4, emissao=2.2, brilho=(1, .58, .22))
M["silhueta"] = mat("Silhueta", (.004, .004, .006), 1)
s = Malha()
s.caixa((0, 0, 0), (1.277, .02, 2.1), "janela_vulto")
for x in (-.64, .64):
    s.caixa((x, -.05, 0), (.07, .10, 2.17), "madeira")
for z in (-1.05, 1.05):
    s.caixa((0, -.05, z), (1.35, .10, .07), "madeira")
jan = add("JanelaVulto", s.dados("JanelaVulto"), "CENARIO", VJ + V((0, -.03, 0)))
meio = [(.0, .535), (.055, .525), (.092, .49), (.108, .43), (.106, .36), (.088, .30), (.062, .262), (.060, .215), (.10, .19), (.19, .155), (.245, .11),
        (.268, .03), (.280, -.15), (.292, -.40), (.300, -.70), (.300, -1.0)]
pts = [(x, 0, z) for x, z in meio] + [(-x * .97, 0, z) for x, z in reversed(meio[1:])]
me = bpy.data.meshes.new("Vulto")
me.from_pydata(pts, [], [list(range(len(pts)))])
me.materials.append(M["silhueta"])
vulto = add("Vulto", me, "CENARIO", VJ + V((0, -.05, 0)))
visivel([vulto, jan], (P["S10"][0], P["S11"][1]))
a, b = P["S11"]
chaves(vulto, "location", [(a, tuple(VJ + V((-.10, -.05, 0)))), (b, tuple(VJ + V((.02, -.05, 0))))])
# alguem do lado de fora da porta: so os pes, contra a luz da rua
s = Malha()
for x in (-.13, .13):
    s.caixa((x, 0, .05), (.105, .30, .10), "borr")
    s.cone((x, .06, .5), .07, .08, .9, "borr", 12)
pes_fora = add("Pes_Fora", s.dados("Pes_Fora"), "GARAGEM", G + V((.30, -.30, 0)))
rua = luz("Luz_Rua", "AREA", G + V((.2, -2.2, .40)), G + V((.2, 1.0, .0)), (.55, .72, 1), .5)
rua.data.energy = 95
for o in (pes_fora, rua):
    visivel([o], (P["S15"][0], FIM))
a = P["S16"][0]
chaves(pes_fora, "location", [(a, tuple(G + V((.18, -.26, 0)))), (P["S16"][1], tuple(G + V((.18, -.26, 0)))), (P["S18B"][0], tuple(G + V((.18, -.26, 0))))])
lz = bpy.data.objects["Luz_Lua_Porta"]
chaves(lz.data, "energy", [(1, 9), (APAGA2, 9), (APAGA2 + 2, 16)], "LINEAR")

# ================================================================== CAMERAS
def cam(plano, *ks, fstop=3.2):
    """ks = (quadro, posicao, alvo, lente)"""
    return camera(plano, [(k[0], k[1]) for k in ks], [(k[0], k[2]) for k in ks], [(k[0], k[3]) for k in ks], fstop)


a, b = P["H1"]
cam("H1", (a, G0 + V((.55, -2.7, 1.05)), G0 + V((0, 6, 3.2)), 24), (b, G1 + V((.35, -2.3, 1.25)), G1 + V((0, 6, 3.9)), 25), fstop=5.6)
a, b = P["H2"]
cam("H2", (a, V((.9, 9.4, 2.0)), V((.2, 19, 8.0)), 24), (a + 26, V((.4, 7.6, 5.4)), V((0, 19, 12.2)), 27), (a + 42, V((0, 6.6, 7.2)), V((0, 19, 11.0)), 26), (b, V((0, 7.7, 8.4)), V((0, 19, 10.4)), 26), fstop=8)
a, b = P["H3"]
cam("H3", (a, CX2 + V((1.05, -1.30, 1.50)), CX2 + V((.10, 0, 1.50)), 38), (b, CX2 + V((.80, -1.02, 1.56)), CX2 + V((.06, 0, 1.55)), 42), fstop=2.8)
a, b = P["H4"]
cam("H4", (a, GP + V((.28, -1.35, 1.60)), GP + V((-.10, 0, 1.58)), 42), (b, GP + V((.12, -1.05, 1.62)), GP + V((-.16, 0, 1.60)), 44), fstop=5.6)
a, b = P["H5"]
d = (GP - RH).normalized()
cam("H5", (a, RH + d * 1.45 + V((0, 0, 1.42)), RH + V((0, 0, 1.33)), 42), (b, RH + d * 1.05 + V((0, 0, 1.40)), RH + V((0, 0, 1.34)), 46), fstop=2.8)
a, b = P["S6"]
cam("S6", (a, K + V((-.55, -3.5, 1.40)), K + V((-.40, 0, 1.10)), 32), (a + 40, K + V((.10, -3.0, 1.42)), K + V((0, 0, 1.20)), 34), (EMP - 4, K + V((.30, -2.75, 1.42)), K + V((.02, 0, 1.24)), 35),
    (EMP + 8, K + V((.34, -3.0, 1.28)), K + V((.24, 0, 1.08)), 32), (b, K + V((.34, -2.9, 1.18)), K + V((.27, 0, 1.0)), 32), fstop=5.6)
a, b = P["S7"]
cam("S7", (a, F0 + V((-.25, -.85, .50)), F0 + V((0, 0, .20)), 34), (a + 12, F0 + V((-.18, -.60, .52)), F0 + V((0, 0, .02)), 36), (b, F0 + V((-.05, -.42, .56)), F0 + V((0, 0, .0)), 38), fstop=5.6)
a, b = P["S8"]
cam("S8", (a, KC + V((.10, -1.45, 1.50)), KR2 + V((-.30, 0, 1.28)), 32), (b, KC + V((.20, -1.22, 1.50)), KR2 + V((-.24, 0, 1.32)), 34), fstop=3.6)
a, b = P["S9"]
cam("S9", (a, KR2 + V((.10, -.85, 1.25)), KC + V((.02, -.05, 1.66)), 30), (b, KR2 + V((-.10, -.80, 1.28)), KC + V((.0, -.05, 1.68)), 33), fstop=3.6)
a, b = P["S9B"]
cam("S9B", (a, K + V((.2, -1.9, 1.7)), K + V((.15, 1.2, 1.15)), 25), (b, K + V((1.2, -2.0, 2.3)), K + V((.12, .8, 1.0)), 25), fstop=8)
a, b = P["S10"]
u = (rumo_k - GP).normalized()
lat = V((-u.y, u.x, 0))
MG = GP + lat * .31 + u * .06 + V((0, 0, .86))           # mao esquerda: o punho que fecha
cam("S10", (a, MG + u * 1.05 + lat * .12 + V((0, 0, .16)), MG + V((0, 0, .06)), 44), (a + 34, MG + u * .80 + lat * .06 + V((0, 0, .12)), MG, 46),
    (t2 - 3, GP + u * 1.45 + lat * .10 + V((0, 0, 1.50)), GP + V((0, 0, 1.52)), 40), (b, GP + u * .92 - lat * .16 + V((0, 0, 1.42)), GP + u * .04 + V((0, 0, 1.52)), 46), fstop=4)
a, b = P["S11"]
cam("S11", (a, V((-20, 6, 4.6)), VJ + V((0, 0, .3)), 62), (b, V((-21.8, 10, 5.8)), VJ + V((0, 0, .12)), 96), fstop=8)
a, b = P["S12"]
f = (CO - CS).normalized()
lt = V((-f.y, f.x, 0))
cam("S12", (a, CS + f * 2.1 - lt * .9 + V((0, 0, 1.35)), CS + V((0, 0, 1.28)), 34), (b, CS + f * 1.15 + lt * .25 + V((0, 0, 1.42)), CS + f * .05 + V((0, 0, 1.48)), 42), fstop=3.6)
cena.frame_set(P["S12B"][0] + 10)
ML = n4.matrix_world.copy()
lv = lambda x, y, z: ML @ V((x, y, z))
a, b = P["S12B"]
cam("S12B", (a, lv(.075, -.10, .34), lv(.072, .012, .006), 40), (a + 34, lv(.082, -.03, .27), lv(.082, .045, .006), 44), (b, lv(.072, -.115, .25), lv(.072, -.055, .006), 46), fstop=11)
a, b = P["S12C"]
cam("S12C", (a, CS + f * .95 + lt * .10 + V((0, 0, 1.56)), CS + V((0, 0, 1.60)), 44), (b, CS + f * .78 + lt * .02 + V((0, 0, 1.60)), CS + V((0, 0, 1.62)), 48), fstop=2.8)
a, b = P["S13"]
cam("S13", (a, RN + V((.40, -1.30, 1.40)), RN + V((-.20, .3, 1.36)), 38), (b, RN + V((.16, -1.12, 1.42)), RN + V((-.18, .3, 1.40)), 40), fstop=5.6)
a, b = P["S14"]
g_ = (RN - GN).normalized()
cam("S14", (a, GN + V((.28, -.86, 1.62)), GN + V((.03, 0, 1.56)), 44), (b, GN + V((.14, -.70, 1.62)), GN + V((.03, 0, 1.58)), 48), fstop=2.8)
a, b = P["S15"]
cam("S15", (a, RN + V((-.10, -1.72, 1.20)), RN + V((-.22, .4, 1.24)), 33), (KN[0] + 2, RN + V((-.10, -1.68, 1.18)), RN + V((-.22, .4, 1.25)), 33), (b, RN + V((-.16, -1.32, 1.28)), RN + V((-.22, .4, 1.36)), 33), fstop=8)
a, b = P["S16"]
cam("S16", (a, G + V((.75, 1.75, .30)), G + V((.10, 0, .10)), 34), (t0 + 18, G + V((.45, 1.35, .26)), G + V((.10, .1, .05)), 36), (b, G + V((.16, 1.18, .46)), G + V((.06, .58, .0)), 40), fstop=5.6)
a, b = P["S17"]
cam("S17", (a, RB + V((-.20, -.98, 1.34)), RB + V((0, -.08, 1.38)), 44), (b, RB + V((-.06, -.84, 1.36)), RB + V((0, -.08, 1.41)), 46), fstop=3.6)
cena.frame_set(P["S17B"][0] + 10)
MB = b2.matrix_world.copy()
bv = lambda x, y, z: MB @ V((x, y, z))
a, b = P["S17B"]
cam("S17B", (a, bv(.02, -.015, .34), bv(0, 0, 0), 40), (b, bv(.0, -.005, .285), bv(0, 0, 0), 40), fstop=11)
bpy.data.cameras["CAM_S17B"].clip_start = .19            # olhos do Ravi: a camera fica dentro da cabeca
a, b = P["S18"]
cam("S18", (a, GF + V((.10, -1.75, 1.50)), GF + V((-.10, 0, 1.64)), 34), (b, GF + V((.0, -1.50, 1.50)), GF + V((-.12, 0, 1.68)), 34), fstop=5.6)
a, b = P["S18B"]
cam("S18B", (a, G + V((.55, 1.9, .34)), G + V((.14, 0, .12)), 34), (b, G + V((.34, 1.25, .20)), G + V((.16, 0, .08)), 38), fstop=5.6)
cena.camera = bpy.data.objects["CAM_H1"]

soltas = [o for o in COL["AMBIENTE"].objects if o.name.startswith("Folha")]
perto = set()
for q in range(P["H1"][0], P["H2"][1] + 1, 2):           # nenhuma folha passa colada na lente
    cena.frame_set(q)
    pc = bpy.data.objects["CAM_H1" if q <= P["H1"][1] else "CAM_H2"].matrix_world.translation
    perto |= {o for o in soltas if (o.matrix_world.translation - pc).length < 3}
for o in perto:
    bpy.data.objects.remove(o, do_unlink=True)

# luz de cinema por plano: principal quente + contorno frio
LUZES = dict(H1=(GP, 0, .5), H3=(CX2, -48, .7), H4=(GP, 40, .65), H5=(RH, None, .6), S6=(K, -20, .6), S8=(KR2, -60, .6), S9=(KC, 40, .65), S10=(GP, None, .7), S12=(CS, None, .8),
             S13=(RN, 10, .38), S14=(GN, 0, .38), S15=(RN, 10, .38), S16=(None, 0, 0), S17=(RB, 0, .38), S17B=(None, 0, 0), S18=(GF, 0, .38), S18B=(None, 0, 0))
ALVO = dict(H5=GP, S10=rumo_k, S12=CO)
for nome, ang, alt, raio, cor, tam, en in (("Ator_Principal", -38, 2.5, 2.7, (1, .86, .72), 1.6, 62), ("Ator_Contorno", 150, 2.4, 2.4, (.72, .84, 1), .8, 70)):
    o = luz(nome, "AREA", (0, 0, 9), (0, 0, 0), cor, tam, "LUZ_ATOR")
    for s, (centro, giro_, k) in LUZES.items():
        q = P[s][0]
        if centro is None:
            o.data.energy = 0
        else:
            if giro_ is None:
                g_ = math.atan2((ALVO[s] - centro).x, -(ALVO[s] - centro).y)
            else:
                g_ = math.radians(giro_)
            f_ = math.radians(ang) + g_
            o.location = centro + V((math.sin(f_) * raio, -math.cos(f_) * raio, alt))
            o.rotation_euler = (centro + V((0, 0, 1.4)) - o.location).to_track_quat("-Z", "Y").to_euler()
            o.data.energy = en * k
        o.keyframe_insert("location", frame=q)
        o.keyframe_insert("rotation_euler", frame=q)
        o.data.keyframe_insert("energy", frame=q)
    o.data.energy = 0                                    # a luz se apaga
    o.data.keyframe_insert("energy", frame=APAGA2 + 1)
    constante(o), constante(o.data)

bpy.data.objects["Luz_Porta"].data.animation_data_clear()
bpy.data.objects["Luz_Porta"].data.energy = 0            # porta fechada: nao ha luz saindo para a rua
for nome, m_, plano_, en in (("Luz_Insercao_Caderno", ML @ Matrix.Translation((.05, .12, .55)), "S12B", 3.0), ("Luz_Insercao_Bilhete", MB @ Matrix.Translation((-.10, .10, .35)), "S17B", .9)):
    d = bpy.data.lights.new(nome, "AREA")                # so ilumina o papel no plano de detalhe
    d.size, d.color, d.energy, d.use_shadow = .5, (1, .90, .76), en, False
    o = add(nome, d, "LUZ_ATOR")
    o.matrix_world = m_
    visivel([o], P[plano_])
corda = Malha()
corda.cone((0, 0, -.35), .0035, .0035, .70, "borr", 8)
corda.esfera((0, 0, -.71), (.011, .011, .016), "borr")
add("Cordao_Luz", corda.dados("Cordao_Luz"), "GARAGEM", CG + V((0, 0, 2.42)))
visivel([bpy.data.objects["Cordao_Luz"]], (NOITE, FIM))
z0 = CG + V((0, 0, 2.42))
chaves(bpy.data.objects["Cordao_Luz"], "location", [(APAGA2 - 3, tuple(z0)), (APAGA2, tuple(z0 - V((0, 0, .045))))])
# braco acima da cabeca: o modo que preserva volume estufa a manga; nesses planos usa o modo linear
for nome_, trs in (("GABRIEL", [("S18", "S18B")]), ("CAIO", [("S8", "S11")])):
    for o in ELENCO[nome_].all_objects:
        for m_ in o.modifiers:
            if m_.type == "ARMATURE":
                for p0, p1 in trs:
                    for q, v in ((1, True), (P[p0][0], False), (P[p1][1] + 1, True)):
                        m_.use_deform_preserve_volume = v
                        m_.keyframe_insert("use_deform_preserve_volume", frame=q)
                constante(o)

# ================================================================== RENDER E ARQUIVO
r = cena.render
r.filepath = "//quadros/ep02_"
r.use_overwrite, r.use_motion_blur, r.use_persistent_data = False, False, True
cena.frame_start, cena.frame_end = INICIO, FIM
cena.eevee.taa_render_samples = 32
cena.frame_set(INICIO)
destino = os.path.join(PASTA, "episodio02")
if "--destino" in sys.argv:
    destino = sys.argv[sys.argv.index("--destino") + 1]
os.makedirs(destino, exist_ok=True)
arq = os.path.join(destino, "EP02_eu_vejo_voce.blend")
bpy.ops.wm.save_as_mainfile(filepath=arq, compress=True)
print("[OK] EP02 montado:", arq, "| plateia:", len(pl), "| quadros", INICIO, "a", FIM)

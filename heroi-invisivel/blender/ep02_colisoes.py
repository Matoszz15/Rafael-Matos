"""
Procura malhas que se atravessam: maos contra caderno, bilhete, corpo e o outro ator.
  blender -b episodio02/EP02_eu_vejo_voce.blend --python blender/ep02_colisoes.py -- 313-1524 6
Mede vertices da mao que passaram para dentro do objeto e a profundidade, em milimetros.
"""
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
a, b = map(int, arg[0].split("-"))
c = bpy.data.scenes["EP02"]
dg = None
ELENCO = {"RAVI": "RAVI_Personagem", "GABRIEL": "PERSONAGEM_GABRIEL", "CAIO": "PERSONAGEM_CAIO"}
marcas = sorted(c.timeline_markers, key=lambda m: m.frame)


def malha(o):
    e = o.evaluated_get(dg)
    m = e.to_mesh()
    v = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", v)
    w = np.array(e.matrix_world)
    v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
    f = [tuple(p.vertices) for p in m.polygons]
    e.to_mesh_clear()
    return v, f


for n in ("EP02_PLATEIA", "ALUNOS", "AMBIENTE", "CENARIO"):    # nao entram na medida
    if n in bpy.data.collections:
        bpy.data.collections[n].hide_viewport = True
pior = {}
for q in range(a, b + 1, int(arg[1])):
    c.frame_set(q)
    dg = bpy.context.evaluated_depsgraph_get()
    plano = [m for m in marcas if m.frame <= q][-1].name
    maos, alvos, cascas = {}, {}, []
    for ator, col in ELENCO.items():
        rig = next(o for o in bpy.data.collections[col].all_objects if o.type == "ARMATURE")
        if abs(rig.matrix_world.translation.y - 400) < 50:
            continue
        for o in bpy.data.collections[col].all_objects:
            if o.type != "MESH" or o.hide_render:
                continue
            n = o.name.lower()
            if "mao" in n or "mão" in n:
                v = malha(o)[0]                          # sem o pulso, que fica mesmo dentro da manga
                m = np.array((rig.matrix_world @ rig.evaluated_get(dg).pose.bones["mao.L" if n.endswith("_e") else "mao.R"].matrix).inverted())
                maos.setdefault(ator, []).append(v[(v @ m[:3, :3].T + m[:3, 3])[:, 1] > .035])
                cascas.append((ator, malha(o)))
            elif any(k in n for k in ("jaqueta", "calca", "calça", "cabeca", "rosto")) and not any(k in n for k in ("bot", "costura", "detalhe", "friso")):
                alvos[f"{ator}:{o.name}"] = malha(o)
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render and (o.name.startswith("Bilhete") or any(k.name.startswith("CADERNO") for k in o.users_collection)):
            alvos[f"OBJ:{o.name}"] = malha(o)
    for al, (v, f) in alvos.items():
        t = BVHTree.FromPolygons(v.tolist(), f)
        lo, hi = v.min(0) - .02, v.max(0) + .02
        if al.startswith("OBJ:"):                        # objeto fino: conta as faces da mao que cortam o objeto
            for ator, (vm, fm) in cascas:
                if (vm.max(0) < lo).any() or (vm.min(0) > hi).any():
                    continue
                n = len({i for i, _ in BVHTree.FromPolygons(vm.tolist(), fm).overlap(t)})
                if n and n > pior.get((plano, ator, al + " (corte)"), (0, 0))[1]:
                    pior[(plano, ator, al + " (corte)")] = (n / 1e6, n, q)
            continue
        for ator, ms in maos.items():
            p = np.concatenate(ms)
            p = p[((p > lo) & (p < hi)).all(1)]
            n, fundo = 0, 0.0
            for x in p:
                r = t.find_nearest(x.tolist(), .06)
                if r[0] is None:
                    continue
                d = (r[0] - type(r[0])(x.tolist())).dot(r[1])
                if d > .0015 and abs(d) > r[3] * .8:      # do lado de dentro, com a face quase de frente
                    n, fundo = n + 1, max(fundo, d)
            if n > 3:
                k = (plano, ator, al)
                if fundo > pior.get(k, (0,))[0]:
                    pior[k] = (fundo, n, q)
for (pl, at, al), (fu, n, q) in sorted(pior.items(), key=lambda x: -x[1][0]):
    print(f"[ATRAVESSA] {pl:5} mao de {at:8} em {al:34} {fu * 1000:5.1f} mm, {n:4} pontos, quadro {q}")
print("[OK] verificados", len(range(a, b + 1, int(arg[1]))), "quadros;", len(pior), "contatos")

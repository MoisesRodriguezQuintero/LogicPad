"""
Teoría de grafos (2): Euler, Hamilton, árboles (Prüfer, Kruskal, Prim, nº de
árboles recubridores), coloración, planaridad, emparejamientos e isomorfismo.

Reglas de honestidad (igual que en relaciones): una respuesta de sí/no lleva un
CERTIFICADO que se puede comprobar (un ciclo, un conjunto de vértices, una
biyección, un subgrafo de Kuratowski...). Si una búsqueda exhaustiva alcanza su
límite de trabajo, el resultado es *inconcluso*, nunca un «no» inventado.
"""

from __future__ import annotations

import itertools
from fractions import Fraction

from .graph_basic import (
    _fmt_list, _matrix_text, _need_vertex, bridges_and_cut_vertices, degrees,
)
from .graphs import (
    BLUE, GREEN, ORANGE, PALETTE, RED, Edge, Graph, GraphInputError, GraphResult, Highlight, check_size, fmt_weight,
)
from .proof import INFO, INCONCLUSIVE, PROVED, REFUTED, Proof, Report

SEARCH_LIMIT = 400_000  # nodos como máximo en las búsquedas exhaustivas


class _LimitReached(Exception):
    pass


def _result(title: str, proof: Proof, hl: Highlight | None = None) -> GraphResult:
    return GraphResult(Report(title, [proof], proof.conclusion, proof.status), hl or Highlight())


def _simple_adjacency(g: Graph) -> dict[str, set[str]]:
    """Adyacencia ignorando bucles, aristas paralelas y la dirección (para coloración, planaridad...)."""

    adj = {v: set() for v in g.vertices}
    for e in g.edges:
        if not e.is_loop:
            adj[e.u].add(e.v)
            adj[e.v].add(e.u)
    return adj


def _need_undirected(g: Graph, what: str) -> None:
    if g.directed:
        raise GraphInputError(f"{what} se estudia en grafos no dirigidos (desmarca «Dirigido» o trabaja con el grafo subyacente).")


# --------------------------------------------------------------------------------------
# Euler
# --------------------------------------------------------------------------------------


def _hierholzer(g: Graph, start: str):
    adj = {v: [] for v in g.vertices}
    for e in g.edges:
        adj[e.u].append((e.v, e))
        if not g.directed and not e.is_loop:
            adj[e.v].append((e.u, e))
    used, stack, path = set(), [(start, None)], []
    while stack:
        v, via = stack[-1]
        while adj[v] and adj[v][-1][1].id in used:
            adj[v].pop()
        if adj[v]:
            w, e = adj[v].pop()
            used.add(e.id)
            stack.append((w, e))
        else:
            path.append(stack.pop())
    path.reverse()
    return [p[0] for p in path], [p[1] for p in path[1:]]


def analyze_euler(g: Graph) -> GraphResult:
    check_size(g)
    proof = Proof("Camino y circuito de Euler")
    proof.add("Un circuito de Euler recorre TODAS las aristas exactamente una vez y vuelve al inicio; un camino de Euler hace lo mismo sin volver.", "definiciones")
    active = [v for v in g.vertices if g.incident(v)]
    if not g.edges:
        proof.status = PROVED
        proof.conclusion = "El grafo no tiene aristas: el recorrido vacío es trivialmente un circuito de Euler."
        return _result("Euler", proof)
    comps = [c for c in g.components() if any(v in active for v in c)]
    if len(comps) > 1:
        proof.add(f"Las aristas están repartidas en {len(comps)} componentes ({', '.join(_fmt_list(c) for c in comps)}): ningún recorrido puede pasar de una a otra.", "condición de conexión")
        proof.status = REFUTED
        proof.conclusion = "NO existe camino ni circuito de Euler: el grafo (sin contar vértices aislados) no es conexo."
        return _result("Euler", proof)
    proof.add("Condición de conexión: todas las aristas están en una única componente ✓", "conexión")
    deg = degrees(g)
    hl = Highlight()
    if not g.directed:
        proof.add("Teorema de Euler (no dirigidos): conexo con todos los grados pares ⇔ circuito de Euler; conexo con exactamente 2 vértices de grado impar ⇔ camino de Euler (empieza en uno de ellos y termina en el otro).",
                  "teorema de Euler")
        proof.add("Grados: " + ", ".join(f"d({v}) = {deg[v]}" for v in g.vertices))
        odd = [v for v in g.vertices if deg[v] % 2]
        proof.add(f"Vértices de grado impar: {_fmt_list(odd)}")
        if len(odd) not in (0, 2):
            for v in odd:
                hl.vertex_colors[v] = RED
            proof.status = REFUTED
            proof.conclusion = f"NO existe camino ni circuito de Euler: hay {len(odd)} vértices de grado impar ({', '.join(odd)}); se necesitan 0 o 2."
            return _result("Euler", proof, hl)
        start = odd[0] if odd else active[0]
        kind = "camino" if odd else "circuito"
    else:
        proof.add("Teorema de Euler (dirigidos): conexo (débilmente) con d⁺(v) = d⁻(v) para todo v ⇔ circuito de Euler; con un vértice con d⁺ − d⁻ = 1 (inicio), otro con d⁻ − d⁺ = 1 (final) y el resto equilibrados ⇔ camino de Euler.",
                  "teorema de Euler para grafos dirigidos")
        proof.add("Grados (salida/entrada): " + ", ".join(f"{v}: {deg[v][0]}/{deg[v][1]}" for v in g.vertices))
        diff = {v: deg[v][0] - deg[v][1] for v in g.vertices}
        starts = [v for v in g.vertices if diff[v] == 1]
        ends = [v for v in g.vertices if diff[v] == -1]
        bad = [v for v in g.vertices if abs(diff[v]) > 1]
        if bad or len(starts) > 1 or len(ends) > 1 or len(starts) != len(ends):
            wrong = [v for v in g.vertices if diff[v] != 0]
            for v in wrong:
                hl.vertex_colors[v] = RED
            proof.status = REFUTED
            proof.conclusion = ("NO existe camino ni circuito de Euler dirigido: los grados de salida y entrada no cumplen las condiciones "
                                f"(desequilibrio en {_fmt_list(wrong)}).")
            return _result("Euler", proof, hl)
        start = starts[0] if starts else active[0]
        kind = "camino" if starts else "circuito"
    verts, edges = _hierholzer(g, start)
    if len(edges) != g.m:  # salvaguarda: el teorema garantiza que no ocurre
        proof.status = INCONCLUSIVE
        proof.conclusion = "Error interno al construir el recorrido."
        return _result("Euler", proof)
    proof.add(f"Se cumplen las condiciones: existe un {kind} de Euler. Lo construimos con el algoritmo de Hierholzer (recorrer aristas sin repetir, empalmando los ciclos que queden).",
              "algoritmo de Hierholzer")
    seq = verts[0] + "".join(f" —e{e.id + 1}→ {v}" if g.directed else f" —e{e.id + 1}— {v}" for v, e in zip(verts[1:], edges))
    proof.add(f"Recorrido: {seq}")
    proof.add(f"Comprobación: usa {len(edges)} aristas distintas de las {g.m} del grafo" + (" y termina donde empezó." if kind == "circuito" and verts[0] == verts[-1] else "."), "verificación")
    for k, e in enumerate(edges, start=1):
        hl.edge_colors[e.id] = GREEN
        hl.edge_labels[e.id] = str(k)
    hl.vertex_colors[verts[0]] = BLUE
    proof.status = PROVED
    proof.conclusion = f"SÍ existe un {kind} de Euler: {' → '.join(verts)}."
    return _result("Euler", proof, hl)


# --------------------------------------------------------------------------------------
# Hamilton
# --------------------------------------------------------------------------------------


def _hamilton_search(adj: dict, vertices: list[str], want_cycle: bool, directed: bool):
    n = len(vertices)
    nodes = [0]
    path: list[str] = []
    in_path: set[str] = set()

    def extend(v) -> bool:
        nodes[0] += 1
        if nodes[0] > SEARCH_LIMIT:
            raise _LimitReached
        path.append(v)
        in_path.add(v)
        if len(path) == n:
            if not want_cycle or path[0] in adj[v]:
                return True
        else:
            for w in sorted(adj[v], key=vertices.index):
                if w not in in_path and extend(w):
                    return True
        path.pop()
        in_path.discard(v)
        return False

    starts = vertices[:1] if want_cycle else vertices
    for s in starts:
        path.clear()
        in_path.clear()
        if extend(s):
            return list(path)
    return None


def analyze_hamilton(g: Graph) -> GraphResult:
    check_size(g)
    proof = Proof("Camino y ciclo de Hamilton")
    proof.add("Un camino de Hamilton pasa por TODOS los vértices exactamente una vez; un ciclo de Hamilton además vuelve al inicio. "
              "(Aquí no importan las aristas paralelas ni los bucles.)", "definiciones")
    adj: dict[str, set[str]] = {v: set() for v in g.vertices}
    for e in g.edges:
        if not e.is_loop:
            adj[e.u].add(e.v)
            if not g.directed:
                adj[e.v].add(e.u)
    n = g.n
    hl = Highlight()
    report = Report("Hamilton", [proof])
    undirected_simple = not g.directed
    # --- condiciones suficientes (teoremas) ---
    if undirected_simple and n >= 3:
        deg = {v: len(adj[v]) for v in g.vertices}
        if all(deg[v] >= n / 2 for v in g.vertices):
            proof.add(f"Teorema de Dirac: n = {n} ≥ 3 y todos los grados son ≥ n/2 = {n / 2}: existe un ciclo de Hamilton.", "condición suficiente (Dirac)")
        elif all(deg[u] + deg[v] >= n for u, v in itertools.combinations(g.vertices, 2) if v not in adj[u]):
            proof.add(f"Teorema de Ore: para cada par de vértices no adyacentes, d(u) + d(v) ≥ n = {n}: existe un ciclo de Hamilton.", "condición suficiente (Ore)")
        else:
            proof.add("No se cumplen las condiciones suficientes de Dirac ni de Ore (eso no descarta que exista el ciclo: son solo condiciones suficientes).", "teoremas de Dirac y Ore")
    # --- condiciones necesarias para el CICLO (certificados de no existencia) ---
    cycle_block = None
    min_cycle = 3 if not g.directed else 2
    if n < min_cycle:
        cycle_block = f"un ciclo necesita al menos {min_cycle} vértices"
    elif undirected_simple:
        low = [v for v in g.vertices if len(adj[v]) < 2]
        if low:
            cycle_block = f"el vértice {low[0]} tiene grado {len(adj[low[0]])} < 2 (en un ciclo cada vértice tiene dos vecinos en él)"
        elif len(g.components()) > 1:
            cycle_block = "el grafo no es conexo"
        else:
            _, cuts = bridges_and_cut_vertices(g)
            if cuts:
                cycle_block = f"{cuts[0]} es un punto de corte (un grafo con punto de corte no tiene ciclo de Hamilton)"
            else:
                part = _two_coloring(adj, g.vertices)
                if part is not None and len(part[0]) != len(part[1]):
                    cycle_block = (f"es bipartito con partes de tamaños distintos ({len(part[0])} y {len(part[1])}): "
                                   "un ciclo alterna entre las dos partes y necesita el mismo número de cada una")
    results = {}
    for name, want_cycle in (("ciclo", True), ("camino", False)):
        if want_cycle and cycle_block:
            results[name] = ("none", cycle_block)
            continue
        try:
            found = _hamilton_search(adj, g.vertices, want_cycle, g.directed)
            results[name] = ("found", found) if found else ("none", "la búsqueda exhaustiva no encontró ninguno")
        except _LimitReached:
            results[name] = ("limit", None)
    for name in ("ciclo", "camino"):
        state, data = results[name]
        if state == "found":
            seq = " → ".join(data + ([data[0]] if name == "ciclo" else []))
            proof.add(f"Existe un {name} de Hamilton: {seq}.", "búsqueda con retroceso (backtracking)")
        elif state == "none":
            proof.add(f"NO existe ningún {name} de Hamilton: {data}.", "certificado de no existencia" if name == "ciclo" and cycle_block else "búsqueda exhaustiva")
        else:
            proof.add(f"No se pudo decidir si existe un {name} de Hamilton: la búsqueda alcanzó su límite de trabajo ({SEARCH_LIMIT:,} nodos).", "límite de búsqueda")
    best = results["ciclo"] if results["ciclo"][0] == "found" else results["camino"]
    if best[0] == "found":
        seq = best[1]
        closed = results["ciclo"][0] == "found"
        pairs = list(zip(seq, seq[1:] + ([seq[0]] if closed else [])))
        k = 0
        for u, v in pairs:
            for e in g.edges:
                if (e.u, e.v) == (u, v) or (not g.directed and (e.v, e.u) == (u, v)):
                    k += 1
                    hl.edge_colors[e.id] = GREEN
                    hl.edge_labels[e.id] = str(k)
                    break
        hl.vertex_colors[seq[0]] = BLUE
    statuses = [results[k][0] for k in ("ciclo", "camino")]
    if "limit" in statuses and not (results["ciclo"][0] == "found"):
        proof.status = INCONCLUSIVE
    elif results["ciclo"][0] == "found":
        proof.status = PROVED
    elif results["camino"][0] == "found":
        proof.status = PROVED
    else:
        proof.status = REFUTED
    ciclo = {"found": "SÍ", "none": "NO", "limit": "indeterminado"}[results["ciclo"][0]]
    camino = {"found": "SÍ", "none": "NO", "limit": "indeterminado"}[results["camino"][0]]
    proof.conclusion = f"Ciclo de Hamilton: {ciclo}.  Camino de Hamilton: {camino}."
    report.conclusion, report.conclusion_status = proof.conclusion, proof.status
    return GraphResult(report, hl)


def _two_coloring(adj: dict, vertices: list[str]):
    color: dict[str, int] = {}
    for s in vertices:
        if s in color:
            continue
        color[s] = 0
        stack = [s]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in color:
                    color[v] = 1 - color[u]
                    stack.append(v)
                elif color[v] == color[u]:
                    return None
    return [v for v in vertices if color[v] == 0], [v for v in vertices if color[v] == 1]


# --------------------------------------------------------------------------------------
# Árboles
# --------------------------------------------------------------------------------------


def _find_cycle(g: Graph):
    """Un ciclo (vértices, ids de aristas) del grafo subyacente no dirigido, o ``None``."""

    parent: dict[str, tuple[str, int] | None] = {}
    for root in g.vertices:
        if root in parent:
            continue
        parent[root] = None
        stack = [(root, None)]
        while stack:
            u, via = stack.pop()
            for v, e in g.undirected_neighbors(u):
                if e.id == via:
                    continue
                if e.is_loop:
                    return [u], [e.id]
                if v not in parent:
                    parent[v] = (u, e.id)
                    stack.append((v, e.id))
                else:
                    def chain(x):
                        out = [x]
                        while parent[out[-1]] is not None:
                            out.append(parent[out[-1]][0])
                        return out

                    cu, cv = chain(u), chain(v)
                    if cu[-1] != cv[-1]:
                        continue
                    common = next(x for x in cu if x in cv)
                    left, right = cu[: cu.index(common) + 1], cv[: cv.index(common)]
                    ids = [parent[x][1] for x in cu[: cu.index(common)]] + [parent[x][1] for x in cv[: cv.index(common)]] + [e.id]
                    return left + list(reversed(right)), ids
    return None


def _tree_distances(g: Graph, start: str):
    dist, order = {start: 0}, [start]
    for u in order:
        for v, _ in g.undirected_neighbors(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                order.append(v)
    return dist


def analyze_tree(g: Graph) -> GraphResult:
    check_size(g)
    proof = Proof("¿Es un árbol? ¿Es un bosque?")
    proof.add("Un árbol es un grafo conexo y sin ciclos. Equivalencias (para n vértices): conexo y sin ciclos ⇔ conexo con n − 1 aristas ⇔ sin ciclos con n − 1 aristas ⇔ entre cada par de vértices hay exactamente un camino. "
              "Un bosque es un grafo sin ciclos (cada componente es un árbol).", "definición y caracterizaciones")
    comps = g.components()
    c = len(comps)
    proof.add(f"|V| = {g.n}, |E| = {g.m}, componentes: {c}." + (" (La dirección de las aristas se ignora.)" if g.directed else ""))
    cycle = _find_cycle(g)
    hl = Highlight()
    if cycle is None and c == 1:
        proof.add(f"Sin ciclos y conexo; comprobación: |E| = |V| − 1 → {g.m} = {g.n - 1} ✓", "caracterización por nº de aristas")
        degs = {v: len(g.undirected_neighbors(v)) for v in g.vertices}
        leaves = [v for v in g.vertices if degs[v] == 1]
        far = max(_tree_distances(g, g.vertices[0]).items(), key=lambda kv: kv[1])[0]
        dist = _tree_distances(g, far)
        far2 = max(dist.items(), key=lambda kv: kv[1])[0]
        proof.add(f"Hojas (grado 1): {_fmt_list(leaves)}. Diámetro: {dist[far2]} (entre {far} y {far2}).")
        for v in leaves:
            hl.vertex_colors[v] = ORANGE
        for e in g.edges:
            hl.edge_colors[e.id] = GREEN
        proof.status = PROVED
        proof.conclusion = f"El grafo ES un árbol ({g.n} vértices, {g.m} aristas)."
        return _result("Árbol", proof, hl)
    if cycle is not None:
        verts, ids = cycle
        for eid in ids:
            hl.edge_colors[eid] = RED
        for v in verts:
            hl.vertex_colors[v] = RED
        shown = " — ".join(verts + [verts[0]]) if len(verts) > 1 else f"{verts[0]} (bucle)"
        proof.add(f"Contiene el ciclo {shown} (longitud {len(ids)}): un árbol no puede tenerlo.", "certificado: un ciclo")
        proof.status = REFUTED
        proof.conclusion = f"NO es un árbol ni un bosque: tiene un ciclo ({shown})."
        return _result("Árbol", proof, hl)
    # sin ciclos pero no conexo: bosque
    proof.add(f"Es acíclico pero tiene {c} componentes: {', '.join(_fmt_list(x) for x in comps)}. Comprobación: |E| = |V| − c → {g.m} = {g.n} − {c} ✓", "caracterización de los bosques")
    proof.add(f"Dos vértices de componentes distintas (p. ej. {comps[0][0]} y {comps[1][0]}) no están unidos por ningún camino: no es conexo.", "certificado")
    for k, comp in enumerate(comps):
        for v in comp:
            hl.vertex_colors[v] = PALETTE[k % len(PALETTE)]
    proof.status = REFUTED
    proof.conclusion = f"NO es un árbol (no es conexo), pero SÍ es un bosque con {c} árboles."
    return _result("Árbol", proof, hl)


def prufer_code(g: Graph) -> tuple[list[str], list[str]]:
    """Código de Prüfer de un árbol con los vértices en el orden dado (se elimina siempre la hoja menor)."""

    n = g.n
    adj = {v: {w for w, _ in g.undirected_neighbors(v)} for v in g.vertices}
    code, steps = [], []
    rank = g.vertices.index
    for _ in range(n - 2):
        leaf = min((v for v in adj if len(adj[v]) == 1), key=rank)
        (nbr,) = adj[leaf]
        code.append(nbr)
        steps.append(leaf)
        adj[nbr].discard(leaf)
        del adj[leaf]
    return code, steps


def tree_from_prufer(code: list[str], vertices: list[str]) -> Graph:
    n = len(vertices)
    if len(code) != n - 2:
        raise GraphInputError(f"Un código de Prüfer de {n} vértices tiene {n - 2} elementos.")
    for c in code:
        if c not in vertices:
            raise GraphInputError(f"«{c}» no es un vértice.")
    g = Graph(list(vertices))
    degree = {v: 1 + code.count(v) for v in vertices}
    for c in code:
        leaf = min((v for v in vertices if degree[v] == 1), key=vertices.index)
        g.add_edge(leaf, c)
        degree[leaf] -= 1
        degree[c] -= 1
    last = [v for v in vertices if degree[v] == 1]
    g.add_edge(last[0], last[1])
    return g


def analyze_prufer(g: Graph) -> GraphResult:
    check_size(g)
    if analyze_tree(g).report.conclusion_status != PROVED:
        raise GraphInputError("El código de Prüfer se define para árboles: este grafo no lo es.")
    if g.n < 2:
        raise GraphInputError("Hace falta un árbol con al menos 2 vértices.")
    proof = Proof("Código de Prüfer")
    proof.add("Con los vértices ordenados (como en la lista V), se elimina repetidamente la hoja de menor orden y se anota su vecino. "
              "Tras n − 2 pasos queda una arista. El código determina el árbol: hay nⁿ⁻² árboles etiquetados (fórmula de Cayley).", "algoritmo de Prüfer")
    code, steps = prufer_code(g)
    remaining = g.copy()
    for leaf, nbr in zip(steps, code):
        proof.add(f"Quitamos la hoja {leaf} (vecino {nbr}): anotamos {nbr}.")
        remaining.remove_vertex(leaf)
    proof.add(f"Código de Prüfer: ({', '.join(code) or '∅'}).", "resultado")
    rebuilt = tree_from_prufer(code, g.vertices)
    same = {frozenset((e.u, e.v)) for e in rebuilt.edges} == {frozenset((e.u, e.v)) for e in g.edges}
    proof.add("Comprobación: reconstruyendo el árbol a partir del código se obtiene el mismo árbol " + ("✓" if same else "✗"), "decodificación")
    proof.status = PROVED if same else INCONCLUSIVE
    proof.conclusion = f"Código de Prüfer: ({', '.join(code)})."
    return _result("Prüfer", proof)


# --------------------------------------------------------------------------------------
# Árbol recubridor mínimo y número de árboles recubridores
# --------------------------------------------------------------------------------------


def _weights_note(g: Graph, proof: Proof) -> None:
    if not g.weighted:
        proof.add("El grafo no tiene pesos: todas las aristas pesan 1 (todos los árboles recubridores pesan lo mismo).", "aristas sin peso")
    elif any(e.weight is None for e in g.edges):
        proof.add("Las aristas sin peso se toman con peso 1.", "aristas sin peso")


def minimum_spanning_tree(g: Graph, algo: str = "kruskal", start: str = "") -> GraphResult:
    check_size(g)
    _need_undirected(g, "El árbol recubridor mínimo")
    edges = [e for e in g.edges if not e.is_loop]
    hl = Highlight()
    comps = g.components()
    title = "Algoritmo de Kruskal" if algo == "kruskal" else "Algoritmo de Prim"
    proof = Proof(f"Árbol recubridor mínimo — {title}")
    _weights_note(g, proof)
    if g.has_loops:
        proof.add("Los bucles nunca están en un árbol recubridor: se ignoran.", "propiedad de los árboles")
    chosen: list[Edge] = []
    if algo == "kruskal":
        proof.add("Kruskal: se recorren las aristas de menor a mayor peso (desempate por orden de aparición) y se añade cada una si NO forma un ciclo con las ya elegidas.", "algoritmo de Kruskal")
        parent = {v: v for v in g.vertices}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for e in sorted(edges, key=lambda e: (g.weight_of(e), e.id)):
            ru, rv = find(e.u), find(e.v)
            if ru != rv:
                parent[ru] = rv
                chosen.append(e)
                proof.add(f"{g.label(e)} (peso {fmt_weight(g.weight_of(e))}): une componentes distintas → SE AÑADE.")
            else:
                proof.add(f"{g.label(e)} (peso {fmt_weight(g.weight_of(e))}): {e.u} y {e.v} ya están conectados → formaría un ciclo → se descarta.")
            if len(chosen) == g.n - len(comps):
                proof.add("Ya hay n − c aristas: el árbol (o bosque) está completo.", "criterio de parada")
                break
    else:
        s = _need_vertex(g, start, "vértice inicial") if start.strip() else g.vertices[0]
        proof.add(f"Prim desde {s}: se parte de un vértice y en cada paso se añade la arista de MENOR peso que une el árbol con un vértice nuevo.", "algoritmo de Prim")
        inside = {s}
        while True:
            cand = [e for e in edges if (e.u in inside) != (e.v in inside)]
            if not cand:
                break
            e = min(cand, key=lambda e: (g.weight_of(e), e.id))
            new = e.v if e.u in inside else e.u
            proof.add(f"Árbol = {_fmt_list(sorted(inside, key=g.vertices.index))}. Candidatas: {', '.join(f'{g.label(x)}' for x in sorted(cand, key=lambda x: (g.weight_of(x), x.id)))}. "
                      f"Mínima: {g.label(e)} → entra {new}.")
            chosen.append(e)
            inside.add(new)
        if len(inside) < g.n:
            rest = [v for v in g.vertices if v not in inside]
            proof.add(f"No se pueden alcanzar {_fmt_list(rest)} desde {s}: el grafo no es conexo y Prim solo recubre la componente de {s}.", "grafo no conexo")
    total = sum((g.weight_of(e) for e in chosen), Fraction(0))
    for e in chosen:
        hl.edge_colors[e.id] = GREEN
    covered = {v for e in chosen for v in (e.u, e.v)} | ({start.strip() or g.vertices[0]} if algo == "prim" else set())
    spanning = (len(chosen) == g.n - 1)
    proof.add("Aristas elegidas: " + ", ".join(g.label(e) for e in chosen) + f".  Peso total = {' + '.join(fmt_weight(g.weight_of(e)) for e in chosen) or '0'} = {fmt_weight(total)}.", "resultado")
    proof.notes.append("Por la propiedad del corte y del ciclo, el peso mínimo de un árbol recubridor es único aunque haya varios árboles de ese peso; Kruskal y Prim dan siempre el mismo peso total.")
    if spanning:
        proof.status = PROVED
        proof.conclusion = f"Árbol recubridor mínimo de peso {fmt_weight(total)} con {len(chosen)} aristas."
    elif algo == "kruskal":
        proof.status = INFO
        proof.conclusion = f"El grafo no es conexo: se obtiene un bosque recubridor mínimo con {len(chosen)} aristas y peso {fmt_weight(total)}."
    else:
        proof.status = INFO
        proof.conclusion = f"El grafo no es conexo: Prim recubre solo {len(covered)} vértices (peso {fmt_weight(total)})."
    return _result("Árbol recubridor mínimo", proof, hl)


def _determinant(m: list[list[Fraction]]) -> Fraction:
    n = len(m)
    a = [row[:] for row in m]
    det = Fraction(1)
    for i in range(n):
        pivot = next((r for r in range(i, n) if a[r][i] != 0), None)
        if pivot is None:
            return Fraction(0)
        if pivot != i:
            a[i], a[pivot] = a[pivot], a[i]
            det = -det
        det *= a[i][i]
        for r in range(i + 1, n):
            factor = a[r][i] / a[i][i]
            for c in range(i, n):
                a[r][c] -= factor * a[i][c]
    return det


def count_spanning_trees(g: Graph) -> GraphResult:
    check_size(g)
    _need_undirected(g, "El recuento de árboles recubridores")
    if g.n > 40:
        raise GraphInputError("El recuento por determinantes se limita a 40 vértices.")
    idx = {v: i for i, v in enumerate(g.vertices)}
    lap = [[0] * g.n for _ in range(g.n)]
    for e in g.edges:
        if e.is_loop:
            continue
        i, j = idx[e.u], idx[e.v]
        lap[i][i] += 1
        lap[j][j] += 1
        lap[i][j] -= 1
        lap[j][i] -= 1
    proof = Proof("Número de árboles recubridores (teorema de Kirchhoff)")
    proof.add("Teorema matriz-árbol: el nº de árboles recubridores de un grafo es cualquier cofactor de la matriz laplaciana L = D − A "
              "(D = grados, A = adyacencia; las aristas paralelas cuentan por separado y los bucles no cuentan).", "teorema de Kirchhoff")
    proof.add("Matriz laplaciana L:\n" + _matrix_text(g.vertices, g.vertices, lap), "construcción de L = D − A")
    minor = [[Fraction(lap[i][j]) for j in range(g.n - 1)] for i in range(g.n - 1)]
    det = _determinant(minor) if g.n > 1 else Fraction(1)
    proof.add(f"Quitamos la última fila y columna (vértice {g.vertices[-1]}) y calculamos el determinante del menor de orden {g.n - 1}: det = {det.numerator}.", "cálculo del cofactor")
    proof.status = PROVED
    proof.conclusion = f"El grafo tiene {det.numerator} árbol(es) recubridor(es)."
    if det == 0:
        proof.notes.append("Cero árboles recubridores equivale a que el grafo no sea conexo.")
    if g.is_simple and g.m == g.n * (g.n - 1) // 2 and g.n >= 2:
        proof.notes.append(f"Es K{g.n}: por la fórmula de Cayley tiene {g.n}^{g.n - 2} = {g.n ** (g.n - 2)} árboles recubridores ✓.")
    return _result("Árboles recubridores", proof)


# --------------------------------------------------------------------------------------
# Coloración
# --------------------------------------------------------------------------------------


def _max_clique(adj: dict, vertices: list[str]) -> list[str]:
    best: list[str] = []
    nodes = [0]

    def expand(r, p, x):
        nonlocal best
        nodes[0] += 1
        if nodes[0] > 200_000:
            return
        if not p and not x:
            if len(r) > len(best):
                best = list(r)
            return
        if len(r) + len(p) <= len(best):
            return
        pivot = max(p | x, key=lambda u: len(adj[u] & p))
        for v in sorted(p - adj[pivot], key=vertices.index):
            expand(r + [v], p & adj[v], x & adj[v])
            p = p - {v}
            x = x | {v}

    expand([], set(vertices), set())
    return best


def _k_colorable(adj: dict, order: list[str], k: int):
    nodes = [0]
    color: dict[str, int] = {}

    def assign(i: int, used: int) -> bool:
        nodes[0] += 1
        if nodes[0] > SEARCH_LIMIT:
            raise _LimitReached
        if i == len(order):
            return True
        v = order[i]
        forbidden = {color[w] for w in adj[v] if w in color}
        for c in range(min(used + 1, k)):
            if c not in forbidden:
                color[v] = c
                if assign(i + 1, max(used, c + 1)):
                    return True
                del color[v]
        return False

    return dict(color) if assign(0, 0) else None


def analyze_coloring(g: Graph) -> GraphResult:
    check_size(g)
    proof = Proof("Coloración de vértices y número cromático")
    proof.add("Una coloración propia asigna un color a cada vértice de modo que vértices adyacentes tengan colores distintos. El número cromático χ(G) es el mínimo de colores necesarios. "
              "(Se ignoran la dirección y las aristas paralelas.)", "definiciones")
    loops = [e for e in g.edges if e.is_loop]
    hl = Highlight()
    if loops:
        e = loops[0]
        hl.vertex_colors[e.u] = RED
        hl.edge_colors[e.id] = RED
        proof.status = REFUTED
        proof.add(f"El vértice {e.u} tiene un bucle: es adyacente a sí mismo y no puede tener un color distinto del suyo.", "certificado: un bucle")
        proof.conclusion = "El grafo NO admite ninguna coloración propia (tiene un bucle)."
        return _result("Coloración", proof, hl)
    adj = _simple_adjacency(g)
    if g.m == 0:
        for v in g.vertices:
            hl.vertex_colors[v] = PALETTE[0]
        proof.status = PROVED
        proof.conclusion = "Sin aristas basta 1 color: χ = 1."
        return _result("Coloración", proof, hl)
    # Welsh–Powell
    order = sorted(g.vertices, key=lambda v: (-len(adj[v]), g.vertices.index(v)))
    greedy: dict[str, int] = {}
    proof.add("Welsh–Powell (voraz): se ordenan los vértices por grado decreciente (" + ", ".join(f"{v}:{len(adj[v])}" for v in order) + ") y cada uno recibe el menor color libre.", "algoritmo voraz de Welsh–Powell")
    for v in order:
        c = next(c for c in itertools.count() if c not in {greedy[w] for w in adj[v] if w in greedy})
        greedy[v] = c
        proof.add(f"{v} → color {c + 1}.")
    upper = max(greedy.values()) + 1
    clique = _max_clique(adj, g.vertices)
    lower = max(len(clique), 2)
    proof.add(f"Cota superior: la coloración voraz usa {upper} colores. Cota inferior: el clique {_fmt_list(clique)} tiene {len(clique)} vértices mutuamente adyacentes, que necesitan colores distintos.", "cotas de χ(G)")
    coloring, chi, exhaustive = greedy, upper, True
    if lower < upper:
        try:
            found = None
            for k in range(lower, upper):
                found = _k_colorable(adj, order, k)
                if found:
                    coloring, chi = found, k
                    proof.add(f"Búsqueda exhaustiva: existe una coloración con {k} colores; con {k - 1} (o menos) no.", "búsqueda exhaustiva con retroceso")
                    break
                proof.add(f"Búsqueda exhaustiva: no existe ninguna coloración con {k} colores.", "búsqueda exhaustiva con retroceso")
        except _LimitReached:
            exhaustive = False
    for v, c in coloring.items():
        hl.vertex_colors[v] = PALETTE[c % len(PALETTE)]
    if not exhaustive:
        proof.status = INCONCLUSIVE
        proof.add(f"La búsqueda alcanzó su límite: se conoce una coloración con {upper} colores y la cota inferior {lower}.", "límite de búsqueda")
        proof.conclusion = f"χ(G) está entre {lower} y {upper}: no se pudo determinar exactamente (límite de búsqueda)."
        return _result("Coloración", proof, hl)
    classes = {}
    for v, c in coloring.items():
        classes.setdefault(c + 1, []).append(v)
    valid = all(coloring[u] != coloring[v] for u in adj for v in adj[u])
    proof.add("Coloración final: " + "; ".join(f"color {c}: {_fmt_list(sorted(vs, key=g.vertices.index))}" for c, vs in sorted(classes.items())) + (". Comprobada: ninguna arista une dos vértices del mismo color ✓" if valid else ""), "resultado")
    if chi == len(clique) or chi == 2:
        proof.add(f"Optimalidad: χ = {chi} porque hay una coloración con {chi} colores y el clique {_fmt_list(clique)} exige al menos {len(clique)}." if chi == len(clique)
                  else "Optimalidad: hay aristas, luego hacen falta al menos 2 colores.", "cota inferior por cliques")
    if _two_coloring(adj, g.vertices) is not None:
        proof.notes.append("Es bipartito: χ = 2 (los grafos con aristas y sin ciclos impares se colorean con 2 colores).")
    proof.notes.append(f"Cota general: χ ≤ Δ + 1 = {max(len(a) for a in adj.values()) + 1} (Brooks: χ ≤ Δ salvo para completos y ciclos impares).")
    proof.status = PROVED if valid else INCONCLUSIVE
    proof.conclusion = f"χ(G) = {chi}."
    return _result("Coloración", proof, hl)


# --------------------------------------------------------------------------------------
# Planaridad
# --------------------------------------------------------------------------------------


def analyze_planarity(g: Graph) -> GraphResult:
    check_size(g)
    try:
        import networkx as nx
    except ImportError as exc:  # pragma: no cover
        raise GraphInputError("La planaridad usa NetworkX: instálalo con «pip install networkx».") from exc
    proof = Proof("¿Es planar?")
    proof.add("Un grafo es planar si se puede dibujar en el plano sin que se crucen sus aristas. Teorema de Kuratowski: es planar si y solo si no contiene ninguna subdivisión de K₅ ni de K₃,₃. "
              "(Se ignoran bucles, aristas paralelas y direcciones.)", "definición y teorema de Kuratowski")
    adj = _simple_adjacency(g)
    G = nx.Graph()
    G.add_nodes_from(g.vertices)
    G.add_edges_from((u, v) for u in adj for v in adj[u])
    n, m, c = G.number_of_nodes(), G.number_of_edges(), nx.number_connected_components(G)
    hl = Highlight()
    if n >= 3 and c == 1:
        proof.add(f"Cota necesaria (Euler): un grafo simple, conexo y planar con n ≥ 3 cumple m ≤ 3n − 6. Aquí m = {m} y 3n − 6 = {3 * n - 6}: " + ("se cumple (no basta para concluir)." if m <= 3 * n - 6 else "NO se cumple."), "consecuencia de la fórmula de Euler")
        if _two_coloring(adj, g.vertices) is not None and m > 2 * n - 4:
            proof.add(f"Además es bipartito, y entonces debería cumplir m ≤ 2n − 4 = {2 * n - 4}: no se cumple.", "cota para grafos bipartitos")
    planar, certificate = nx.check_planarity(G, counterexample=True)
    if planar:
        faces = _count_faces(certificate)
        proof.add(f"Existe un dibujo plano. Comprobación con la fórmula de Euler: n − m + f = 1 + c → {n} − {m} + {faces} = {n - m + faces} y 1 + c = {1 + c} ✓" if n - m + faces == 1 + c
                  else f"Existe un dibujo plano ({faces} caras).", "fórmula de Euler para grafos planos")
        # Coordenadas enteras del dibujo plano con aristas rectas (Python puro: planar_layout exigiría NumPy).
        pos = nx.combinatorial_embedding_to_pos(certificate)
        xs, ys = [p[0] for p in pos.values()], [p[1] for p in pos.values()]
        spanx, spany = (max(xs) - min(xs)) or 1.0, (max(ys) - min(ys)) or 1.0
        hl.positions = {v: ((p[0] - min(xs)) / spanx, (p[1] - min(ys)) / spany) for v, p in pos.items()}
        proof.status = PROVED
        proof.conclusion = f"El grafo ES planar ({faces} caras). Usa «Aplicar dibujo sugerido» para verlo sin cruces."
        return _result("Planaridad", proof, hl)
    sub = certificate
    branch = [v for v in sub.nodes if sub.degree(v) >= 3]
    kind = "K₅" if len(branch) == 5 else "K₃,₃" if len(branch) == 6 else "K₅ o K₃,₃"
    edge_set = {frozenset(e) for e in sub.edges}
    for e in g.edges:
        if frozenset((e.u, e.v)) in edge_set and not e.is_loop:
            hl.edge_colors[e.id] = RED
    for v in branch:
        hl.vertex_colors[v] = RED
    proof.add(f"Se ha encontrado un subgrafo de Kuratowski con {sub.number_of_nodes()} vértices y {sub.number_of_edges()} aristas: es una subdivisión de {kind}. "
              f"Sus {len(branch)} vértices de grado ≥ 3 son {_fmt_list(sorted(branch, key=g.vertices.index))}. Se marca en rojo.", "certificado: subgrafo de Kuratowski")
    proof.status = REFUTED
    proof.conclusion = f"El grafo NO es planar: contiene una subdivisión de {kind}."
    return _result("Planaridad", proof, hl)


def _count_faces(embedding) -> int:
    seen, faces = set(), 0
    for u, v in embedding.edges():
        if (u, v) not in seen:
            face = embedding.traverse_face(u, v, mark_half_edges=seen)
            if face:
                faces += 1
    return max(faces, 1)


# --------------------------------------------------------------------------------------
# Emparejamientos
# --------------------------------------------------------------------------------------


def analyze_matching(g: Graph) -> GraphResult:
    check_size(g)
    proof = Proof("Emparejamiento máximo")
    proof.add("Un emparejamiento es un conjunto de aristas sin vértices en común; es máximo si no existe otro con más aristas, y perfecto si cubre todos los vértices. "
              "(Se ignoran bucles, aristas paralelas y direcciones.)", "definiciones")
    adj = _simple_adjacency(g)
    hl = Highlight()
    part = _two_coloring(adj, g.vertices)
    matching: list[tuple[str, str]]
    if part is not None and g.m > 0:
        left, right = part
        proof.add(f"El grafo es bipartito con partes X = {_fmt_list(left)} e Y = {_fmt_list(right)}: se usa el algoritmo de caminos de aumento (Kuhn).", "algoritmo de caminos de aumento")
        match_r: dict[str, str] = {}

        def augment(u, seen):
            for v in sorted(adj[u], key=g.vertices.index):
                if v not in seen:
                    seen.add(v)
                    if v not in match_r or augment(match_r[v], seen):
                        match_r[v] = u
                        return True
            return False

        for u in left:
            before = dict(match_r)
            if augment(u, set()):
                changed = [f"{x}—{y}" for y, x in match_r.items() if before.get(y) != x]
                proof.add(f"Desde {u} se encuentra un camino de aumento; el emparejamiento crece a {len(match_r)} aristas ({', '.join(changed)}).")
            else:
                proof.add(f"Desde {u} no hay camino de aumento.")
        matching = [(u, v) for v, u in match_r.items()]
        size = len(matching)
        matched = {x for e in matching for x in e}
        # certificado de maximalidad: cubrimiento mínimo (König)
        z: set[str] = set()
        frontier = [u for u in left if u not in matched]
        z.update(frontier)
        while frontier:
            u = frontier.pop()
            for v in adj[u]:
                if v not in z and (u, v) not in set(matching) and (v, u) not in set(matching):
                    z.add(v)
                    if v in match_r and match_r[v] not in z:
                        z.add(match_r[v])
                        frontier.append(match_r[v])
        cover = [u for u in left if u not in z] + [v for v in right if v in z]
        covers = all(u in cover or v in cover for u in adj for v in adj[u])
        proof.add(f"Certificado de maximalidad (teorema de König): el conjunto {_fmt_list(sorted(cover, key=g.vertices.index))} cubre todas las aristas y tiene {len(cover)} vértices. "
                  f"Como cada vértice del cubrimiento puede estar en a lo sumo una arista del emparejamiento, ningún emparejamiento supera {len(cover)}.", "teorema de König: máx. emparejamiento = mín. cubrimiento")
        exact = covers and len(cover) == size
        if any(u not in matched for u in left):
            hall = [u for u in left if u in z]
            nb = sorted({v for u in hall for v in adj[u]}, key=g.vertices.index)
            if len(nb) < len(hall):
                proof.add(f"No se puede emparejar todo X: el conjunto S = {_fmt_list(hall)} (vértices alcanzables por caminos alternados) tiene solo {len(nb)} vecinos "
                          f"({_fmt_list(nb)}) < |S| = {len(hall)}; viola la condición de Hall.", "teorema de Hall (certificado)")
        if not exact:
            proof.status = INCONCLUSIVE
            proof.conclusion = "Error interno al certificar el emparejamiento."
            return _result("Emparejamiento", proof, hl)
    else:
        n = g.n
        if n > 20:
            raise GraphInputError("El emparejamiento exacto en grafos no bipartitos se limita a 20 vértices.")
        idx = {v: i for i, v in enumerate(g.vertices)}
        nbr = [[idx[w] for w in adj[v]] for v in g.vertices]
        memo: dict[int, int] = {}

        def best(mask: int) -> int:
            if mask in memo:
                return memo[mask]
            if mask == 0:
                return 0
            i = (mask & -mask).bit_length() - 1
            rest = mask & ~(1 << i)
            result = best(rest)
            for j in nbr[i]:
                if rest >> j & 1:
                    result = max(result, 1 + best(rest & ~(1 << j)))
            memo[mask] = result
            return result

        full = (1 << n) - 1
        size = best(full)
        matching, mask = [], full
        while mask:
            i = (mask & -mask).bit_length() - 1
            rest = mask & ~(1 << i)
            if best(rest) == best(mask):
                mask = rest
                continue
            for j in nbr[i]:
                if rest >> j & 1 and 1 + best(rest & ~(1 << j)) == best(mask):
                    matching.append((g.vertices[i], g.vertices[j]))
                    mask = rest & ~(1 << j)
                    break
        proof.add(f"El grafo no es bipartito: se calcula el óptimo de forma exacta con programación dinámica sobre subconjuntos de vértices ({n} vértices, {len(memo)} estados).", "cálculo exacto")
    size = len(matching)
    for u, v in matching:
        for e in g.edges:
            if {e.u, e.v} == {u, v} and not e.is_loop:
                hl.edge_colors[e.id] = GREEN
                break
    matched = {x for e in matching for x in e}
    for v in g.vertices:
        hl.vertex_colors[v] = GREEN if v in matched else ORANGE
    proof.add("Emparejamiento máximo: " + (", ".join(f"{u}—{v}" for u, v in matching) or "∅") + f"  ({size} aristas).", "resultado")
    unmatched = [v for v in g.vertices if v not in matched]
    perfect = not unmatched
    proof.status = PROVED
    proof.conclusion = (f"Tamaño máximo de un emparejamiento: {size}. " + ("Es PERFECTO (cubre todos los vértices)." if perfect else f"No es perfecto: quedan sin emparejar {_fmt_list(unmatched)}."))
    return _result("Emparejamiento", proof, hl)


# --------------------------------------------------------------------------------------
# Isomorfismo
# --------------------------------------------------------------------------------------


def _count_matrix(g: Graph) -> list[list[int]]:
    idx = {v: i for i, v in enumerate(g.vertices)}
    a = [[0] * g.n for _ in range(g.n)]
    for e in g.edges:
        a[idx[e.u]][idx[e.v]] += 1
        if not g.directed and e.u != e.v:
            a[idx[e.v]][idx[e.u]] += 1
    return a


def analyze_isomorphism(g1: Graph, g2: Graph) -> GraphResult:
    check_size(g1)
    check_size(g2)
    proof = Proof("¿Son isomorfos?")
    proof.add("Dos grafos son isomorfos si existe una biyección entre sus vértices que conserva las adyacencias (y la multiplicidad de las aristas). "
              "Se comparan primero INVARIANTES (si alguno difiere, no son isomorfos) y después se busca la biyección.", "definición de isomorfismo")
    if g1.directed != g2.directed:
        proof.status = REFUTED
        proof.conclusion = "NO son isomorfos: uno es dirigido y el otro no."
        return _result("Isomorfismo", proof)
    if g1.weighted or g2.weighted:
        proof.add("Se compara solo la estructura (los pesos se ignoran).", "aviso")

    def loops(g):
        return sum(1 for e in g.edges if e.is_loop)

    def sig(g, v, a, idx):
        i = idx[v]
        out = sum(a[i])
        inn = sum(a[j][i] for j in range(g.n))
        around = tuple(sorted((sum(a[j]), sum(a[k][j] for k in range(g.n))) for j in range(g.n) if j != i and (a[i][j] or a[j][i])))
        return (out, inn, a[i][i], around)

    checks = [
        ("número de vértices", g1.n, g2.n),
        ("número de aristas", g1.m, g2.m),
        ("número de bucles", loops(g1), loops(g2)),
        ("número de componentes", len(g1.components()), len(g2.components())),
    ]
    if g1.directed:
        d1, d2 = degrees(g1), degrees(g2)
        checks.append(("sucesión de grados (salida, entrada)", sorted(d1.values()), sorted(d2.values())))
    else:
        d1, d2 = degrees(g1), degrees(g2)
        checks.append(("sucesión de grados", sorted(d1.values(), reverse=True), sorted(d2.values(), reverse=True)))
    for name, x, y in checks:
        same = x == y
        proof.add(f"{name}: {x} y {y} → {'coinciden ✓' if same else 'DIFIEREN ✗'}", "invariante")
        if not same:
            proof.status = REFUTED
            proof.conclusion = f"NO son isomorfos: el invariante «{name}» es distinto ({x} frente a {y}), y un isomorfismo lo conserva."
            return _result("Isomorfismo", proof)
    a1, a2 = _count_matrix(g1), _count_matrix(g2)
    i1 = {v: i for i, v in enumerate(g1.vertices)}
    i2 = {v: i for i, v in enumerate(g2.vertices)}
    s1 = {v: sig(g1, v, a1, i1) for v in g1.vertices}
    s2 = {v: sig(g2, v, a2, i2) for v in g2.vertices}
    if sorted(s1.values()) != sorted(s2.values()):
        proof.add("Perfil local de cada vértice (grado y grados de sus vecinos): los multiconjuntos de perfiles de ambos grafos son distintos ✗", "invariante local")
        proof.status = REFUTED
        proof.conclusion = "NO son isomorfos: los perfiles locales (grado de cada vértice y de sus vecinos) no se pueden emparejar."
        return _result("Isomorfismo", proof)
    proof.add("Perfil local (grado de cada vértice y grados de sus vecinos): se pueden emparejar ✓", "invariante local")
    order = sorted(g1.vertices, key=lambda v: (-sum(a1[i1[v]]), g1.vertices.index(v)))
    mapping: dict[str, str] = {}
    used: set[str] = set()
    nodes = [0]

    def search(k: int) -> bool:
        nodes[0] += 1
        if nodes[0] > SEARCH_LIMIT:
            raise _LimitReached
        if k == len(order):
            return True
        v = order[k]
        for w in g2.vertices:
            if w in used or s1[v] != s2[w]:
                continue
            if a1[i1[v]][i1[v]] != a2[i2[w]][i2[w]]:
                continue
            if all(a1[i1[v]][i1[u]] == a2[i2[w]][i2[mapping[u]]] and a1[i1[u]][i1[v]] == a2[i2[mapping[u]]][i2[w]] for u in mapping):
                mapping[v] = w
                used.add(w)
                if search(k + 1):
                    return True
                del mapping[v]
                used.discard(w)
        return False

    try:
        found = search(0)
    except _LimitReached:
        proof.status = INCONCLUSIVE
        proof.conclusion = f"No se pudo decidir: la búsqueda de la biyección alcanzó su límite ({SEARCH_LIMIT:,} nodos). Los invariantes coinciden."
        return _result("Isomorfismo", proof)
    if not found:
        proof.add(f"Se probaron todas las biyecciones compatibles con los perfiles ({nodes[0]} nodos de búsqueda) y ninguna conserva las adyacencias.", "búsqueda exhaustiva")
        proof.status = REFUTED
        proof.conclusion = "NO son isomorfos: ninguna biyección entre los vértices conserva las adyacencias (búsqueda exhaustiva)."
        return _result("Isomorfismo", proof)
    pairs = ", ".join(f"{v}↦{mapping[v]}" for v in g1.vertices)
    proof.add(f"Biyección encontrada: f = {{{pairs}}}.", "búsqueda con retroceso")
    images = []
    for e in g1.edges:
        arrow = "→" if g1.directed else "—"
        images.append(f"{e.u}{arrow}{e.v} ↦ {mapping[e.u]}{arrow}{mapping[e.v]}")
    proof.add("Comprobación arista a arista (cada una se transforma en una arista de G₂, con la misma multiplicidad): " + "; ".join(images) + ".", "verificación del isomorfismo")
    ok = all(a1[i][j] == a2[i2[mapping[g1.vertices[i]]]][i2[mapping[g1.vertices[j]]]] for i in range(g1.n) for j in range(g1.n))
    proof.status = PROVED if ok else INCONCLUSIVE
    proof.conclusion = "SON isomorfos, con f = {" + pairs + "}." if ok else "Error interno al verificar el isomorfismo."
    hl = Highlight(vertex_labels=dict(mapping))
    return _result("Isomorfismo", proof, hl)

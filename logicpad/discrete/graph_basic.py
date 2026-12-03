"""
Teoría de grafos (1): grados, matrices, conexión, bipartito, recorridos,
caminos mínimos y orden topológico. Cada análisis devuelve un
:class:`~discrete.graphs.GraphResult` (informe paso a paso + resaltado).

Las preguntas de sí/no (¿conexo?, ¿bipartito?...) se contestan siempre con un
CERTIFICADO comprobable: un ciclo impar, dos vértices sin camino, etc.
"""

from __future__ import annotations

import heapq
from fractions import Fraction

from .graphs import (
    BLUE, GREEN, ORANGE, PALETTE, RED, Edge, Graph, GraphInputError, GraphResult, Highlight, check_size, fmt_weight,
)
from .proof import INFO, INCONCLUSIVE, PROVED, REFUTED, Proof, Report, esc

INF = None  # distancia «infinita»


def _fmt_list(items) -> str:
    return "{" + ", ".join(items) + "}" if items else "∅"


def _matrix_html(rows_labels, cols_labels, matrix, highlight_nonzero=True) -> str:
    head = "<th></th>" + "".join(f"<th style='padding:2px 8px'>{esc(str(c))}</th>" for c in cols_labels)
    body = []
    for label, row in zip(rows_labels, matrix):
        cells = "".join(
            f"<td align='center' style='padding:2px 8px;{'background:#d7e8ff;font-weight:600' if highlight_nonzero and str(v) not in ('0', '∞') else ''}'>{esc(str(v))}</td>"
            for v in row
        )
        body.append(f"<tr><th style='padding:2px 8px'>{esc(str(label))}</th>{cells}</tr>")
    return f"<table border='1' cellspacing='0' style='border-collapse:collapse;margin:4px 0'><tr>{head}</tr>{''.join(body)}</table>"


def _matrix_text(rows_labels, cols_labels, matrix) -> str:
    width = max([len(str(x)) for x in [*cols_labels, *rows_labels]] + [len(str(v)) for row in matrix for v in row] + [1])
    header = " " * (width + 2) + " ".join(str(c).rjust(width) for c in cols_labels)
    lines = [f"{str(label).rjust(width)} |" + " ".join(str(v).rjust(width) for v in row) for label, row in zip(rows_labels, matrix)]
    return "\n".join([header, *lines])


def _kind(g: Graph) -> str:
    parts = ["dirigido" if g.directed else "no dirigido"]
    if g.has_loops:
        parts.append("con bucles")
    if g.has_parallel_edges:
        parts.append("con aristas paralelas (multigrafo)")
    if g.weighted:
        parts.append("ponderado")
    if g.is_simple and not g.directed:
        parts.append("simple")
    return ", ".join(parts)


# --------------------------------------------------------------------------------------
# Grados
# --------------------------------------------------------------------------------------


def degrees(g: Graph) -> dict:
    """No dirigido: grado (bucle = 2). Dirigido: (grado de salida, grado de entrada)."""

    if g.directed:
        out = {v: 0 for v in g.vertices}
        inn = {v: 0 for v in g.vertices}
        for e in g.edges:
            out[e.u] += 1
            inn[e.v] += 1
        return {v: (out[v], inn[v]) for v in g.vertices}
    deg = {v: 0 for v in g.vertices}
    for e in g.edges:
        deg[e.u] += 1
        deg[e.v] += 1  # un bucle suma 2
    return deg


def analyze_degrees(g: Graph) -> GraphResult:
    check_size(g)
    deg = degrees(g)
    proof = Proof("Grados de los vértices")
    proof.add(f"El grafo es {_kind(g)}: |V| = {g.n}, |E| = {g.m}.")
    if g.directed:
        proof.add("Grado de salida d⁺(v) = nº de aristas que salen de v; grado de entrada d⁻(v) = nº de aristas que llegan a v (un bucle cuenta 1 en cada uno).",
                  "definición de grados en un grafo dirigido")
        for v in g.vertices:
            o, i = deg[v]
            proof.add(f"d⁺({v}) = {o},  d⁻({v}) = {i}")
        so, si = sum(d[0] for d in deg.values()), sum(d[1] for d in deg.values())
        report = Report("Grados", [proof])
        lemma = Proof("Suma de grados")
        lemma.add(f"Σ d⁺(v) = {so}  y  Σ d⁻(v) = {si}", "cálculo")
        lemma.add(f"Cada arista sale de un vértice y llega a otro: Σ d⁺ = Σ d⁻ = |E| = {g.m}.", "lema de los grados en grafos dirigidos")
        ok = so == si == g.m
        lemma.status = PROVED if ok else INCONCLUSIVE
        lemma.conclusion = f"Se cumple: {so} = {si} = {g.m}." if ok else "Error interno en el recuento."
        report.proofs.append(lemma)
        sources = [v for v in g.vertices if deg[v][1] == 0 and deg[v][0] > 0]
        sinks = [v for v in g.vertices if deg[v][0] == 0 and deg[v][1] > 0]
        report.conclusion = f"Fuentes (solo salen aristas): {_fmt_list(sources)}.  Sumideros (solo entran): {_fmt_list(sinks)}."
        return GraphResult(report, Highlight(vertex_labels={v: f"{deg[v][0]}/{deg[v][1]}" for v in g.vertices}))
    proof.add("El grado d(v) es el nº de aristas incidentes en v; cada bucle cuenta 2.", "definición de grado")
    for v in g.vertices:
        inc = g.incident(v)
        detail = ", ".join(g.label(e) + (" (bucle, cuenta 2)" if e.is_loop else "") for e in inc) or "ninguna arista"
        proof.add(f"d({v}) = {deg[v]}   ({detail})")
    total = sum(deg.values())
    report = Report("Grados", [proof])
    lemma = Proof("Lema del apretón de manos")
    lemma.add(f"Σ d(v) = {' + '.join(str(deg[v]) for v in g.vertices)} = {total}", "suma de los grados")
    lemma.add(f"Cada arista aporta 2 a la suma (una por extremo): 2·|E| = 2·{g.m} = {2 * g.m}.", "lema del apretón de manos: Σ d(v) = 2|E|")
    ok = total == 2 * g.m
    lemma.status = PROVED if ok else INCONCLUSIVE
    lemma.conclusion = f"Se cumple: {total} = {2 * g.m}." if ok else "Error interno en el recuento."
    odd = [v for v in g.vertices if deg[v] % 2]
    lemma.notes.append(f"Vértices de grado impar: {_fmt_list(odd)} ({len(odd)}, un número par, como asegura el corolario del lema).")
    report.proofs.append(lemma)
    seq = sorted(deg.values(), reverse=True)
    notes = [f"Sucesión de grados: {seq}.", f"Grado máximo Δ = {max(seq, default=0)}, mínimo δ = {min(seq, default=0)}."]
    if len(set(seq)) == 1 and seq:
        notes.append(f"El grafo es {seq[0]}-regular.")
    if g.is_simple and g.n > 0 and g.m == g.n * (g.n - 1) // 2:
        notes.append(f"Es el grafo completo K{g.n}.")
    iso = [v for v in g.vertices if deg[v] == 0]
    if iso:
        notes.append(f"Vértices aislados: {_fmt_list(iso)}.")
    report.conclusion = " ".join(notes)
    return GraphResult(report, Highlight(vertex_labels={v: str(deg[v]) for v in g.vertices}))


# --------------------------------------------------------------------------------------
# Matrices
# --------------------------------------------------------------------------------------


def adjacency_matrix(g: Graph) -> list[list[int]]:
    idx = {v: i for i, v in enumerate(g.vertices)}
    a = [[0] * g.n for _ in range(g.n)]
    for e in g.edges:
        i, j = idx[e.u], idx[e.v]
        a[i][j] += 1
        if not g.directed and i != j:
            a[j][i] += 1
    return a


def incidence_matrix(g: Graph) -> list[list[int]]:
    idx = {v: i for i, v in enumerate(g.vertices)}
    b = [[0] * g.m for _ in range(g.n)]
    for k, e in enumerate(g.edges):
        if g.directed:
            if not e.is_loop:
                b[idx[e.u]][k] = -1
                b[idx[e.v]][k] = 1
        else:
            b[idx[e.u]][k] += 1
            b[idx[e.v]][k] += 1
    return b


def _mat_mul(a, b):
    n = len(a)
    return [[sum(a[i][k] * b[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def analyze_matrices(g: Graph) -> GraphResult:
    check_size(g)
    proof = Proof("Representaciones del grafo")
    proof.add(f"El grafo es {_kind(g)}.")
    adj = {v: [f"{w}" + (f"×{sum(1 for e in g.edges if (e.u, e.v) == (v, w) or (not g.directed and (e.v, e.u) == (v, w)))}" if g.has_parallel_edges else "") for w in dict.fromkeys(w for w, _ in g.out_edges(v))] for v in g.vertices}
    proof.add("Lista de adyacencia:\n" + "\n".join(f"  {v}: {', '.join(adj[v]) or '—'}" for v in g.vertices), "lista de vecinos de cada vértice",
              html="Lista de adyacencia:<br>" + "<br>".join(f"&nbsp;&nbsp;<b>{esc(v)}</b>: {esc(', '.join(adj[v]) or '—')}" for v in g.vertices))
    a = adjacency_matrix(g)
    conv = "A[i][j] = nº de aristas de i a j" if g.directed else "A[i][j] = nº de aristas entre i y j; cada bucle cuenta 1 en la diagonal"
    proof.add("Matriz de adyacencia A (" + conv + "):\n" + _matrix_text(g.vertices, g.vertices, a), "definición de matriz de adyacencia",
              html="Matriz de adyacencia A (" + esc(conv) + "):" + _matrix_html(g.vertices, g.vertices, a))
    if g.m:
        b = incidence_matrix(g)
        names = [f"e{e.id + 1}" for e in g.edges]
        conv_b = ("B[v][e] = −1 si e sale de v, +1 si llega a v (un bucle se deja en 0)" if g.directed
                  else "B[v][e] = 1 si v es extremo de e (un bucle da 2)")
        legend = ";  ".join(f"{n} = {g.label(e)}" for n, e in zip(names, g.edges))
        proof.add(f"Matriz de incidencia B ({conv_b}):\n" + _matrix_text(g.vertices, names, b) + f"\n  {legend}", "definición de matriz de incidencia",
                  html=f"Matriz de incidencia B ({esc(conv_b)}):" + _matrix_html(g.vertices, names, b) + esc(legend))
    report = Report("Matrices", [proof])
    walks = Proof("Caminos de longitud k")
    a2 = _mat_mul(a, a)
    walks.add("El elemento (i, j) de Aᵏ es el número de caminos (recorridos) de longitud k de i a j.", "propiedad de las potencias de la matriz de adyacencia")
    walks.add("A² =\n" + _matrix_text(g.vertices, g.vertices, a2), "producto de matrices",
              html="A² =" + _matrix_html(g.vertices, g.vertices, a2))
    if not g.directed:
        diag = sum(a2[i][i] for i in range(g.n))
        walks.notes.append(f"Si el grafo es simple, la traza de A² es 2|E| = {2 * g.m}; aquí vale {diag}.")
    report.proofs.append(walks)
    if g.weighted and not g.has_parallel_edges:
        idx = {v: i for i, v in enumerate(g.vertices)}
        w = [[0 if i == j else "∞" for j in range(g.n)] for i in range(g.n)]
        for e in g.edges:
            w[idx[e.u]][idx[e.v]] = fmt_weight(g.weight_of(e))
            if not g.directed:
                w[idx[e.v]][idx[e.u]] = fmt_weight(g.weight_of(e))
        wp = Proof("Matriz de pesos")
        wp.add("W[i][j] = peso de la arista (∞ si no hay arista, 0 en la diagonal):\n" + _matrix_text(g.vertices, g.vertices, w), "definición de matriz de pesos",
               html="W[i][j] = peso de la arista (∞ si no hay arista, 0 en la diagonal):" + _matrix_html(g.vertices, g.vertices, w))
        report.proofs.append(wp)
    report.conclusion = "Las matrices cuentan aristas; con bucles y aristas paralelas, A y B reflejan su multiplicidad."
    return GraphResult(report)


# --------------------------------------------------------------------------------------
# Conexión
# --------------------------------------------------------------------------------------


def _reach(g: Graph, start: str) -> set[str]:
    seen, stack = {start}, [start]
    while stack:
        x = stack.pop()
        for y, _ in g.out_edges(x):
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return seen


def bridges_and_cut_vertices(g: Graph) -> tuple[list[Edge], list[str]]:
    """Puentes y puntos de corte (grafo no dirigido; las aristas paralelas no son puentes)."""

    disc, low, timer = {}, {}, [0]
    bridges, cuts = [], set()

    def dfs(u, parent_edge):
        disc[u] = low[u] = timer[0]
        timer[0] += 1
        children = 0
        for v, e in g.undirected_neighbors(u):
            if e.id == parent_edge or e.is_loop:
                continue
            if v not in disc:
                children += 1
                dfs(v, e.id)
                low[u] = min(low[u], low[v])
                if low[v] > disc[u]:
                    bridges.append(e)
                if parent_edge is not None and low[v] >= disc[u]:
                    cuts.add(u)
            else:
                low[u] = min(low[u], disc[v])
        if parent_edge is None and children > 1:
            cuts.add(u)

    for v in g.vertices:
        if v not in disc:
            dfs(v, None)
    return bridges, sorted(cuts, key=g.vertices.index)


def strongly_connected_components(g: Graph) -> list[list[str]]:
    index, low, on, stack, comps, counter = {}, {}, set(), [], [], [0]

    def strong(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w, _ in g.out_edges(v):
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            comps.append(sorted(comp, key=g.vertices.index))

    for v in g.vertices:
        if v not in index:
            strong(v)
    return sorted(comps, key=lambda c: g.vertices.index(c[0]))


def analyze_connectivity(g: Graph) -> GraphResult:
    check_size(g)
    comps = g.components()
    hl = Highlight()
    for k, comp in enumerate(comps):
        for v in comp:
            hl.vertex_colors[v] = PALETTE[k % len(PALETTE)]
    p1 = Proof("Componentes conexas" + (" (ignorando la dirección de las aristas)" if g.directed else ""))
    p1.add("Recorremos el grafo desde un vértice sin visitar y marcamos todo lo alcanzable: eso es una componente.", "búsqueda de componentes")
    for k, comp in enumerate(comps, start=1):
        p1.add(f"Componente {k}: {_fmt_list(comp)}")
    if len(comps) == 1:
        p1.status = PROVED
        p1.conclusion = "El grafo es conexo: hay un camino entre cualesquiera dos vértices." if not g.directed else "El grafo es débilmente conexo."
    else:
        p1.status = REFUTED
        a, b = comps[0][0], comps[1][0]
        p1.conclusion = (f"El grafo NO es conexo: hay {len(comps)} componentes; por ejemplo, no existe ningún camino entre {a} y {b} "
                         f"(están en componentes distintas).")
    report = Report("Conexión", [p1])
    if not g.directed:
        bridges, cuts = bridges_and_cut_vertices(g)
        p2 = Proof("Puentes y puntos de corte")
        p2.add("Un puente es una arista cuya eliminación aumenta el nº de componentes; un punto de corte es un vértice con esa propiedad.", "definiciones")
        p2.add("Se calculan con una búsqueda en profundidad y los valores «low» de Tarjan: una arista (u, v) del árbol es un puente si low(v) > desc(u).",
               "algoritmo de Tarjan")
        p2.add("Puentes: " + (", ".join(g.label(e) for e in bridges) or "ninguno"))
        p2.add("Puntos de corte: " + (_fmt_list(cuts) if cuts else "ninguno"))
        for e in bridges:
            hl.edge_colors[e.id] = RED
        for v in cuts:
            hl.vertex_colors[v] = RED
        p2.conclusion = ("Los puentes (aristas) y los puntos de corte (vértices) se marcan en rojo en el dibujo."
                         if bridges or cuts else "No hay puentes ni puntos de corte.")
        p2.status = INFO
        report.proofs.append(p2)
        report.conclusion, report.conclusion_status = p1.conclusion, p1.status
    else:
        scc = strongly_connected_components(g)
        p2 = Proof("Componentes fuertemente conexas")
        p2.add("Dos vértices están en la misma componente fuerte si se puede ir de uno al otro Y volver (algoritmo de Tarjan).", "definición")
        for k, comp in enumerate(scc, start=1):
            p2.add(f"Componente fuerte {k}: {_fmt_list(comp)}")
            for v in comp:
                hl.vertex_colors[v] = PALETTE[(k - 1) % len(PALETTE)]
        if len(scc) == 1:
            p2.status = PROVED
            p2.conclusion = "El grafo es fuertemente conexo: desde cada vértice se llega a todos los demás."
        else:
            p2.status = REFUTED
            u = scc[0][0]
            reached = _reach(g, u)
            missing = next((v for v in g.vertices if v not in reached), None)
            if missing is not None:
                p2.conclusion = f"El grafo NO es fuertemente conexo: desde {u} no se puede llegar a {missing}."
            else:
                v = next(w for w in g.vertices if u not in _reach(g, w))
                p2.conclusion = f"El grafo NO es fuertemente conexo: desde {v} no se puede llegar a {u}."
        report.proofs.append(p2)
        report.conclusion, report.conclusion_status = p2.conclusion, p2.status
    return GraphResult(report, hl)


# --------------------------------------------------------------------------------------
# Bipartito
# --------------------------------------------------------------------------------------


def analyze_bipartite(g: Graph) -> GraphResult:
    check_size(g)
    proof = Proof("¿Es bipartito?")
    proof.add("Un grafo es bipartito si sus vértices se pueden repartir en dos conjuntos X, Y de modo que toda arista une un vértice de X con uno de Y. "
              "Equivale a poder colorear con 2 colores, y a no tener ciclos de longitud impar.", "definición y caracterización (teorema de König)")
    color: dict[str, int] = {}
    parent: dict[str, tuple[str, int] | None] = {}
    hl = Highlight()
    conflict = None
    for start in g.vertices:
        if start in color or conflict:
            continue
        color[start], parent[start] = 0, None
        queue = [start]
        proof.add(f"Empezamos en {start}: color 1.", "BFS con 2 colores")
        while queue and not conflict:
            u = queue.pop(0)
            for v, e in g.undirected_neighbors(u):
                if e.is_loop:
                    conflict = (u, u, e)
                    break
                if v not in color:
                    color[v] = 1 - color[u]
                    parent[v] = (u, e.id)
                    queue.append(v)
                    proof.add(f"{v} es vecino de {u} (color {color[u] + 1}): le damos el color {color[v] + 1}.")
                elif color[v] == color[u]:
                    conflict = (u, v, e)
                    break
    if conflict is None:
        xs = [v for v in g.vertices if color[v] == 0]
        ys = [v for v in g.vertices if color[v] == 1]
        for v in g.vertices:
            hl.vertex_colors[v] = BLUE if color[v] == 0 else ORANGE
        proof.add(f"X = {_fmt_list(xs)},  Y = {_fmt_list(ys)}. Toda arista une un vértice de X con uno de Y (comprobado al colorear).", "comprobación de todas las aristas")
        proof.status = PROVED
        proof.conclusion = "El grafo ES bipartito, con X = " + _fmt_list(xs) + " e Y = " + _fmt_list(ys) + "."
        if g.is_simple and xs and ys and g.m == len(xs) * len(ys):
            proof.notes.append(f"Es el grafo bipartito completo K{len(xs)},{len(ys)}.")
        return GraphResult(Report("Bipartito", [proof], proof.conclusion, PROVED), hl)
    u, v, e = conflict
    proof.add(f"La arista {g.label(e)} une dos vértices del mismo color: {u} y {v}.", "conflicto de colores")
    if u == v:
        cycle_vertices, cycle_edges = [u], [e.id]
    else:
        def chain(x):
            out = [x]
            while parent[out[-1]] is not None:
                out.append(parent[out[-1]][0])
            return out

        cu, cv = chain(u), chain(v)
        common = next(x for x in cu if x in cv)
        left = cu[: cu.index(common) + 1]
        right = cv[: cv.index(common)]
        cycle_vertices = left + list(reversed(right))
        edge_ids = [parent[x][1] for x in cu[: cu.index(common)]] + [parent[x][1] for x in cv[: cv.index(common)]] + [e.id]
        cycle_edges = edge_ids
    for eid in cycle_edges:
        hl.edge_colors[eid] = RED
    for x in cycle_vertices:
        hl.vertex_colors[x] = RED
    length = len(cycle_edges)
    shown = " → ".join(cycle_vertices + [cycle_vertices[0]])
    proof.add(f"Siguiendo los caminos del árbol de la búsqueda hasta su ancestro común se obtiene el ciclo {shown}, de longitud {length} (impar).", "construcción de un ciclo impar")
    proof.status = REFUTED
    proof.conclusion = f"El grafo NO es bipartito: contiene el ciclo impar {shown} (longitud {length})."
    return GraphResult(Report("Bipartito", [proof], proof.conclusion, REFUTED), hl)


# --------------------------------------------------------------------------------------
# Recorridos: BFS y DFS
# --------------------------------------------------------------------------------------


def _need_vertex(g: Graph, name: str, what: str = "vértice") -> str:
    name = name.strip()
    if not name:
        raise GraphInputError(f"Indica el {what} (uno de: {', '.join(g.vertices)}).")
    if name not in g.vertices:
        raise GraphInputError(f"«{name}» no es un vértice del grafo ({', '.join(g.vertices)}).")
    return name


def _ordered(g: Graph, u: str):
    items = g.out_edges(u)
    return sorted(items, key=lambda it: (g.vertices.index(it[0]), it[1].id))


def traverse(g: Graph, start: str, kind: str = "bfs") -> GraphResult:
    check_size(g)
    start = _need_vertex(g, start, "vértice inicial")
    hl = Highlight()
    proof = Proof("Búsqueda en anchura (BFS)" if kind == "bfs" else "Búsqueda en profundidad (DFS)")
    order: list[str] = []
    tree_edges: dict[str, tuple[str, Edge]] = {}
    if kind == "bfs":
        proof.add("BFS visita primero todos los vecinos del vértice actual, usando una cola (FIFO): se descubren los vértices por niveles, "
                  "y la distancia en aristas desde el origen es mínima. Los vecinos se toman en el orden en que se listaron los vértices.",
                  "algoritmo BFS")
        dist = {start: 0}
        queue = [start]
        proof.add(f"Inicio: cola = [{start}], visitados = {{{start}}}, dist({start}) = 0.")
        while queue:
            u = queue.pop(0)
            order.append(u)
            new = []
            for v, e in _ordered(g, u):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    tree_edges[v] = (u, e)
                    queue.append(v)
                    new.append(v)
            proof.add(f"Sacamos {u} de la cola. Vecinos nuevos: {_fmt_list(new)}. Cola = [{', '.join(queue)}].",
                      "", ("dist = " + ", ".join(f"{v}:{dist[v]}" for v in new)) if new else "")
        for v in order:
            hl.vertex_labels[v] = f"d={dist[v]}"
        unreached = [v for v in g.vertices if v not in dist]
        proof.conclusion = f"Orden de visita: {' → '.join(order)}." + (f" No alcanzados desde {start}: {_fmt_list(unreached)}." if unreached else "")
    else:
        proof.add("DFS avanza todo lo posible por una rama antes de retroceder (recursión / pila). Se anotan el instante de descubrimiento d y de finalización f. "
                  "Clasificación de aristas: de árbol (llevan a un vértice nuevo), de retroceso (a un antecesor)"
                  + (", de avance y cruzadas (en dirigidos)." if g.directed else "."), "algoritmo DFS")
        d, f, clock = {}, {}, [0]

        def visit(u, via):
            clock[0] += 1
            d[u] = clock[0]
            order.append(u)
            proof.add(f"Descubrimos {u} (d = {d[u]})" + (f" por la arista {g.label(via)}" if via else " (origen)") + ".")
            for v, e in _ordered(g, u):
                if via is not None and e.id == via.id:
                    continue
                if v not in d:
                    tree_edges[v] = (u, e)
                    proof.add(f"  {g.label(e)}: arista de árbol.")
                    visit(v, e)
                elif v not in f:
                    proof.add(f"  {g.label(e)}: arista de retroceso (a {v}, un antecesor aún abierto).")
                elif g.directed:
                    kind_e = "de avance" if d[u] < d[v] else "cruzada"
                    proof.add(f"  {g.label(e)}: arista {kind_e}.")
            clock[0] += 1
            f[u] = clock[0]
            proof.add(f"Terminamos {u} (f = {f[u]}).")

        visit(start, None)
        for v in order:
            hl.vertex_labels[v] = f"{d[v]}/{f[v]}"
        unreached = [v for v in g.vertices if v not in d]
        proof.conclusion = f"Orden de descubrimiento: {' → '.join(order)}." + (f" No alcanzados desde {start}: {_fmt_list(unreached)}." if unreached else "")
    for v, (u, e) in tree_edges.items():
        hl.edge_colors[e.id] = GREEN
    hl.vertex_colors[start] = BLUE
    for v in order[1:]:
        hl.vertex_colors[v] = GREEN
    proof.status = INFO
    proof.notes.append("Las aristas del árbol de búsqueda se marcan en verde.")
    return GraphResult(Report("Recorrido", [proof], proof.conclusion), hl)


# --------------------------------------------------------------------------------------
# Caminos mínimos: Dijkstra y Bellman–Ford
# --------------------------------------------------------------------------------------


def _path_to(g: Graph, prev: dict, target: str):
    verts, edges = [target], []
    while prev.get(verts[-1]) is not None:
        p, e = prev[verts[-1]]
        verts.append(p)
        edges.append(e)
    return list(reversed(verts)), list(reversed(edges))


def shortest_paths(g: Graph, source: str, target: str = "") -> GraphResult:
    check_size(g)
    source = _need_vertex(g, source, "vértice origen")
    target = target.strip()
    if target:
        target = _need_vertex(g, target, "vértice destino")
    negative = any(g.weight_of(e) < 0 for e in g.edges)
    proof = Proof("Camino de peso mínimo" + (" (Bellman–Ford)" if negative else " (Dijkstra)"))
    if not g.weighted:
        proof.add("El grafo no tiene pesos: cada arista cuenta 1 (se busca el camino con menos aristas).", "aristas sin peso")
    dist: dict[str, Fraction] = {source: Fraction(0)}
    prev: dict = {source: None}
    hl = Highlight()
    if negative:
        proof.add("Hay pesos negativos: Dijkstra no es válido. Se usa Bellman–Ford: |V| − 1 rondas relajando todas las aristas; "
                  "si una ronda más aún mejora alguna distancia, existe un ciclo de peso negativo alcanzable.", "algoritmo de Bellman–Ford")
        arcs = [(e.u, e.v, e) for e in g.edges] + ([] if g.directed else [(e.v, e.u, e) for e in g.edges if not e.is_loop])
        for rnd in range(1, g.n):
            changed = False
            for u, v, e in arcs:
                if u in dist and (v not in dist or dist[u] + g.weight_of(e) < dist[v]):
                    dist[v] = dist[u] + g.weight_of(e)
                    prev[v] = (u, e)
                    changed = True
            proof.add(f"Ronda {rnd}: " + ", ".join(f"{v}={fmt_weight(dist[v])}" for v in g.vertices if v in dist))
            if not changed:
                break
        for u, v, e in arcs:
            if u in dist and dist[u] + g.weight_of(e) < dist.get(v, dist[u] + g.weight_of(e) + 1):
                # ciclo negativo: recuperar un vértice dentro del ciclo
                x = v
                for _ in range(g.n):
                    x = prev[x][0] if prev.get(x) else x
                cycle, cur = [x], prev[x][0] if prev.get(x) else x
                while cur != x and len(cycle) <= g.n:
                    cycle.append(cur)
                    cur = prev[cur][0]
                proof.status = REFUTED
                proof.add(f"En la ronda {g.n} la arista {g.label(e)} todavía mejora la distancia: hay un ciclo de peso negativo.", "detección de ciclo negativo")
                proof.conclusion = ("No hay camino de peso mínimo: existe un ciclo de peso negativo alcanzable"
                                    + (" (en un grafo no dirigido, cualquier arista negativa recorrida de ida y vuelta lo es)." if not g.directed else "."))
                return GraphResult(Report("Caminos mínimos", [proof], proof.conclusion, REFUTED), hl)
    else:
        proof.add("Dijkstra: se fija siempre el vértice no definitivo con menor distancia y se relajan sus aristas (d(v) = min(d(v), d(u) + w)). "
                  "Es correcto porque todos los pesos son ≥ 0.", "algoritmo de Dijkstra")
        done: set[str] = set()
        heap = [(Fraction(0), g.vertices.index(source), source)]
        while heap:
            du, _, u = heapq.heappop(heap)
            if u in done or du > dist.get(u, du):
                continue
            done.add(u)
            updates = []
            for v, e in _ordered(g, u):
                if v in done:
                    continue
                nd = du + g.weight_of(e)
                if v not in dist or nd < dist[v]:
                    dist[v] = nd
                    prev[v] = (u, e)
                    heapq.heappush(heap, (nd, g.vertices.index(v), v))
                    updates.append(f"{v}: {fmt_weight(nd)}")
            proof.add(f"Fijamos {u} con d = {fmt_weight(du)}." + (f" Mejoras: {', '.join(updates)}." if updates else " Sin mejoras."))
    table = ", ".join(f"d({v}) = {fmt_weight(dist[v]) if v in dist else '∞'}" for v in g.vertices)
    proof.add("Distancias finales: " + table, "resultado")
    for v in g.vertices:
        hl.vertex_labels[v] = fmt_weight(dist[v]) if v in dist else "∞"
    if target:
        if target not in dist:
            proof.status = REFUTED
            proof.conclusion = f"No existe ningún camino de {source} a {target}."
            return GraphResult(Report("Caminos mínimos", [proof], proof.conclusion, REFUTED), hl)
        verts, edges = _path_to(g, prev, target)
        for e in edges:
            hl.edge_colors[e.id] = GREEN
        for v in verts:
            hl.vertex_colors[v] = GREEN
        proof.status = PROVED
        proof.conclusion = (f"Camino mínimo de {source} a {target}: {' → '.join(verts)}, de peso {fmt_weight(dist[target])}"
                            f" (suma: {' + '.join(fmt_weight(g.weight_of(e)) for e in edges) or '0'}).")
    else:
        for v, p in prev.items():
            if p:
                hl.edge_colors[p[1].id] = GREEN
        proof.status = INFO
        unreached = [v for v in g.vertices if v not in dist]
        proof.conclusion = "Árbol de caminos mínimos desde " + source + " (aristas en verde)." + (f" Inalcanzables: {_fmt_list(unreached)}." if unreached else "")
    return GraphResult(Report("Caminos mínimos", [proof], proof.conclusion, proof.status), hl)


# --------------------------------------------------------------------------------------
# Orden topológico (dirigidos)
# --------------------------------------------------------------------------------------


def analyze_topological(g: Graph) -> GraphResult:
    check_size(g)
    if not g.directed:
        raise GraphInputError("El orden topológico solo tiene sentido en grafos dirigidos (marca «Dirigido»).")
    proof = Proof("Orden topológico y ciclos")
    proof.add("Un orden topológico coloca los vértices de modo que toda arista u→v tenga u antes que v. Existe si y solo si el grafo no tiene ciclos dirigidos (es un DAG). "
              "Algoritmo de Kahn: se retira repetidamente un vértice sin aristas de entrada.", "teorema y algoritmo de Kahn")
    indeg = {v: 0 for v in g.vertices}
    for e in g.edges:
        indeg[e.v] += 1
    removed, order = set(), []
    ready = [v for v in g.vertices if indeg[v] == 0]
    while ready:
        u = ready.pop(0)
        order.append(u)
        removed.add(u)
        freed = []
        for v, e in _ordered(g, u):
            indeg[v] -= 1
            if indeg[v] == 0:
                freed.append(v)
                ready.append(v)
        proof.add(f"Retiramos {u}. Pasan a tener grado de entrada 0: {_fmt_list(freed)}.")
    hl = Highlight()
    if len(order) == g.n:
        proof.status = PROVED
        proof.conclusion = f"Es un DAG. Un orden topológico: {' , '.join(order)}."
        for k, v in enumerate(order, start=1):
            hl.vertex_labels[v] = str(k)
        return GraphResult(Report("Orden topológico", [proof], proof.conclusion, PROVED), hl)
    rest = [v for v in g.vertices if v not in removed]
    # ciclo dentro de los vértices restantes: seguir aristas hacia atrás hasta repetir
    pred = {v: next(u for u in rest if any(e.u == u and e.v == v for e in g.edges)) for v in rest}
    x = rest[0]
    for _ in range(len(rest)):
        x = pred[x]
    cycle, cur = [x], pred[x]
    while cur != x:
        cycle.append(cur)
        cur = pred[cur]
    cycle.reverse()
    for a, b in zip(cycle, cycle[1:] + cycle[:1]):
        for e in g.edges:
            if e.u == a and e.v == b:
                hl.edge_colors[e.id] = RED
                break
    for v in cycle:
        hl.vertex_colors[v] = RED
    proof.add(f"No quedan vértices sin aristas de entrada, pero faltan {_fmt_list(rest)}: contienen un ciclo dirigido.", "criterio de parada")
    shown = " → ".join(cycle + [cycle[0]])
    proof.status = REFUTED
    proof.conclusion = f"NO existe orden topológico: el grafo contiene el ciclo dirigido {shown}."
    return GraphResult(Report("Orden topológico", [proof], proof.conclusion, REFUTED), hl)

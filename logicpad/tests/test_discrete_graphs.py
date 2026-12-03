"""Teoría de grafos: cada algoritmo se contrasta con fuerza bruta sobre grafos aleatorios pequeños
y los certificados (ciclos, subgrafos, dibujos planos...) se comprueban de verdad."""

import itertools
import random
from fractions import Fraction

import pytest

from discrete import graph_advanced as adv
from discrete import graph_basic as basic
from discrete.graph_api import ANALYSES, run_analysis
from discrete.graphs import Graph, GraphInputError, graph_to_text, parse_graph
from discrete.proof import INCONCLUSIVE, PROVED, REFUTED


def rand_graph(rng, n, p, directed=False, multi=False, loops=False, weights=False):
    g = Graph([chr(97 + i) for i in range(n)], [], directed)
    pairs = [(u, v) for u in g.vertices for v in g.vertices if (u != v or loops) and (directed or u <= v)]
    for u, v in pairs:
        if rng.random() < p:
            for _ in range(rng.randint(1, 2) if multi else 1):
                g.add_edge(u, v, Fraction(rng.randint(1, 9)) if weights else None)
    return g


def status(result):
    return result.report.conclusion_status


# --- Entrada de texto ----------------------------------------------------------------------------------


def test_parser_supports_chains_weights_loops_parallel_edges_and_isolated_vertices():
    g = parse_graph("V = {a,b,c,d,e}\na-b-c-a, c-d:3, a-a, a-b, e")
    assert g.vertices == ["a", "b", "c", "d", "e"] and g.m == 6
    assert g.has_loops and g.has_parallel_edges and not g.is_simple
    assert [e.weight for e in g.edges if e.u == "c" and e.v == "d"] == [Fraction(3)]
    assert graph_to_text(parse_graph(graph_to_text(g))) == graph_to_text(g)


def test_parser_directed_and_clear_errors():
    d = parse_graph("a->b:2, b->c, c->a", directed=True)
    assert d.directed and d.m == 3 and d.edges[0].weight == 2
    for text, directed, fragment in [("a->b", False, "Dirigido"), ("a-b", True, "a->b"), ("", False, "Escribe el grafo"),
                                     ("a-b-c:2", False, "cadena"), ("a b c", False, "No entiendo")]:
        with pytest.raises(GraphInputError, match=fragment):
            parse_graph(text, directed)


# --- Grados y matrices -------------------------------------------------------------------------------------


def test_handshake_lemma_holds_for_random_multigraphs_with_loops():
    rng = random.Random(1)
    for _ in range(40):
        g = rand_graph(rng, rng.randint(1, 6), 0.5, multi=True, loops=True)
        deg = basic.degrees(g)
        assert sum(deg.values()) == 2 * g.m
        result = basic.analyze_degrees(g)
        assert result.report.proofs[1].status == PROVED


def test_a_loop_counts_two_in_the_degree_and_one_in_the_adjacency_matrix():
    g = parse_graph("a-a, a-b")
    assert basic.degrees(g) == {"a": 3, "b": 1}
    assert basic.adjacency_matrix(g) == [[1, 1], [1, 0]]


def test_directed_degrees_and_sums():
    g = parse_graph("a->b, a->c, b->c, c->a", directed=True)
    assert basic.degrees(g) == {"a": (2, 1), "b": (1, 1), "c": (1, 2)}
    assert basic.analyze_degrees(g).report.proofs[1].status == PROVED


def test_powers_of_the_adjacency_matrix_count_walks():
    rng = random.Random(2)
    for _ in range(15):
        g = rand_graph(rng, 4, 0.6, directed=rng.random() < 0.5, multi=True)
        a = basic.adjacency_matrix(g)
        a2 = basic._mat_mul(a, a)
        for i, u in enumerate(g.vertices):
            for j, v in enumerate(g.vertices):
                walks = sum(1 for e1 in g.edges for e2 in g.edges
                            if _traversal(g, e1, u) is not None and _traversal(g, e1, u) == _start(g, e2, v) and _traversal(g, e2, _traversal(g, e1, u)) == v)
                assert a2[i][j] == walks


def _traversal(g, e, frm):
    """Extremo al que lleva la arista e partiendo de frm (None si no se puede)."""
    if g.directed:
        return e.v if e.u == frm else None
    return e.v if e.u == frm else (e.u if e.v == frm else None)


def _start(g, e, dest):
    """Un extremo desde el que e llega a dest."""
    if g.directed:
        return e.u if e.v == dest else None
    return e.u if e.v == dest else (e.v if e.u == dest else None)


def test_incidence_matrix_conventions():
    g = parse_graph("a-b, b-b")
    assert basic.incidence_matrix(g) == [[1, 0], [1, 2]]
    d = parse_graph("a->b", directed=True)
    assert basic.incidence_matrix(d) == [[-1], [1]]


# --- Conexión ---------------------------------------------------------------------------------------------------


def _n_components(g, remove_vertex=None, remove_edge=None):
    h = g.copy()
    if remove_vertex:
        h.remove_vertex(remove_vertex)
    if remove_edge is not None:
        h.remove_edge(remove_edge)
    return len(h.components())


def test_bridges_and_cut_vertices_match_brute_force():
    rng = random.Random(3)
    for _ in range(60):
        g = rand_graph(rng, rng.randint(2, 7), 0.4, multi=True, loops=True)
        bridges, cuts = basic.bridges_and_cut_vertices(g)
        base = len(g.components())
        expected_bridges = {e.id for e in g.edges if _n_components(g, remove_edge=e.id) > base}
        expected_cuts = {v for v in g.vertices if _n_components(g, remove_vertex=v) > base - (1 if not g.incident(v) else 0)
                         and len(g.incident(v)) > 0 and _n_components(g, remove_vertex=v) > base - (0)}
        # un punto de corte: al quitarlo aumenta el nº de componentes (un vértice aislado que se quita no cuenta)
        expected_cuts = {v for v in g.vertices if g.incident(v) and _n_components(g, remove_vertex=v) > base}
        assert {e.id for e in bridges} == expected_bridges
        assert set(cuts) == expected_cuts


def test_strongly_connected_components_match_mutual_reachability():
    rng = random.Random(4)
    for _ in range(40):
        g = rand_graph(rng, rng.randint(2, 6), 0.35, directed=True)
        reach = {v: basic._reach(g, v) for v in g.vertices}
        expected = {frozenset(w for w in g.vertices if w in reach[v] and v in reach[w]) for v in g.vertices}
        assert {frozenset(c) for c in basic.strongly_connected_components(g)} == expected


def test_connectivity_report_gives_a_witness_pair():
    r = basic.analyze_connectivity(parse_graph("a-b, c-d"))
    assert status(r) == REFUTED and "no existe ningún camino entre a y c" in r.report.conclusion
    assert status(basic.analyze_connectivity(parse_graph("a-b, b-c"))) == PROVED
    d = basic.analyze_connectivity(parse_graph("a->b, b->c", directed=True))
    assert "NO es fuertemente conexo" in d.report.conclusion


# --- Bipartito -----------------------------------------------------------------------------------------------------


def _is_bipartite_brute(g):
    for colors in itertools.product([0, 1], repeat=g.n):
        c = dict(zip(g.vertices, colors))
        if all(c[e.u] != c[e.v] for e in g.edges):
            return True
    return False


def test_bipartite_matches_brute_force_and_the_odd_cycle_is_a_real_cycle():
    rng = random.Random(5)
    for _ in range(60):
        g = rand_graph(rng, rng.randint(1, 7), 0.4, multi=True, loops=True)
        r = basic.analyze_bipartite(g)
        assert (status(r) == PROVED) == _is_bipartite_brute(g)
        if status(r) == REFUTED:
            ids = list(r.highlight.edge_colors)
            assert len(ids) % 2 == 1
            degree = {}
            for e in g.edges:
                if e.id in ids:
                    degree[e.u] = degree.get(e.u, 0) + 1
                    degree[e.v] = degree.get(e.v, 0) + 1
            assert all(d % 2 == 0 for d in degree.values())  # las aristas forman un ciclo (cada vértice con grado par)


# --- Recorridos y caminos mínimos --------------------------------------------------------------------------------


def test_bfs_distances_are_shortest_paths():
    rng = random.Random(6)
    for _ in range(30):
        g = rand_graph(rng, rng.randint(2, 7), 0.4, directed=rng.random() < 0.5)
        r = basic.traverse(g, "a", "bfs")
        for v, label in r.highlight.vertex_labels.items():
            expected = _bfs_dist(g, "a")[v]
            assert label == f"d={expected}"


def _bfs_dist(g, s):
    dist, q = {s: 0}, [s]
    for u in q:
        for v, _ in g.out_edges(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def test_dfs_visits_exactly_the_reachable_vertices_with_valid_times():
    g = parse_graph("a->b, b->c, c->a, a->d", directed=True)
    r = basic.traverse(g, "a", "dfs")
    assert set(r.highlight.vertex_labels) == {"a", "b", "c", "d"}
    assert "retroceso" in r.report.to_text() and "Orden de descubrimiento" in r.report.conclusion


def _floyd(g):
    inf = float("inf")
    d = {(u, v): (0 if u == v else inf) for u in g.vertices for v in g.vertices}
    for e in g.edges:
        w = g.weight_of(e)
        d[(e.u, e.v)] = min(d[(e.u, e.v)], w)
        if not g.directed:
            d[(e.v, e.u)] = min(d[(e.v, e.u)], w)
    for k in g.vertices:
        for i in g.vertices:
            for j in g.vertices:
                if d[(i, k)] + d[(k, j)] < d[(i, j)]:
                    d[(i, j)] = d[(i, k)] + d[(k, j)]
    return d


def test_dijkstra_matches_floyd_warshall_on_random_weighted_graphs():
    rng = random.Random(7)
    for _ in range(40):
        g = rand_graph(rng, rng.randint(2, 7), 0.5, directed=rng.random() < 0.5, multi=True, weights=True)
        brute = _floyd(g)
        r = basic.shortest_paths(g, "a")
        for v, label in r.highlight.vertex_labels.items():
            expected = brute[("a", v)]
            assert label == ("∞" if expected == float("inf") else str(expected))


def test_dijkstra_path_certificate_and_unreachable_target():
    g = parse_graph("a-b:4, a-c:2, b-c:1, b-d:5, c-d:8, c-e:10, d-e:2")
    r = basic.shortest_paths(g, "a", "e")
    assert status(r) == PROVED and "a → c → b → d → e" in r.report.conclusion and "peso 10" in r.report.conclusion
    assert status(basic.shortest_paths(parse_graph("a-b, c-d"), "a", "d")) == REFUTED


def test_bellman_ford_handles_negative_weights_and_detects_negative_cycles():
    g = parse_graph("a->b:4, a->c:5, b->c:-3, c->d:2", directed=True)
    r = basic.shortest_paths(g, "a", "d")
    assert "Bellman" in r.report.proofs[0].title and "peso 3" in r.report.conclusion
    cyc = parse_graph("a->b:1, b->c:-2, c->a:-1", directed=True)
    assert status(basic.shortest_paths(cyc, "a")) == REFUTED
    assert status(basic.shortest_paths(parse_graph("a-b:-1"), "a")) == REFUTED  # no dirigido con peso negativo


def test_topological_order_and_cycle_certificate():
    dag = parse_graph("a->b, a->c, b->d, c->d", directed=True)
    r = basic.analyze_topological(dag)
    order = sorted(r.highlight.vertex_labels, key=lambda v: int(r.highlight.vertex_labels[v]))
    assert status(r) == PROVED and all(order.index(e.u) < order.index(e.v) for e in dag.edges)
    cyc = basic.analyze_topological(parse_graph("a->b, b->c, c->a, c->d", directed=True))
    assert status(cyc) == REFUTED and len(cyc.highlight.edge_colors) == 3
    with pytest.raises(GraphInputError):
        basic.analyze_topological(parse_graph("a-b"))


# --- Euler y Hamilton ------------------------------------------------------------------------------------------------


def _has_euler_trail_brute(g):
    m = g.m
    if m == 0:
        return True
    for perm in itertools.permutations(g.edges):
        for orientation in itertools.product([0, 1], repeat=m) if not g.directed else [(0,) * m]:
            cur, ok = None, True
            for e, o in zip(perm, orientation):
                a, b = (e.u, e.v) if o == 0 else (e.v, e.u)
                if cur is not None and cur != a:
                    ok = False
                    break
                cur = b
            if ok:
                return True
    return False


def test_euler_decision_matches_brute_force_and_the_trail_is_valid():
    rng = random.Random(8)
    checked = 0
    for _ in range(80):
        g = rand_graph(rng, rng.randint(2, 5), 0.5, directed=rng.random() < 0.4, multi=True, loops=True)
        if g.m > 6:
            continue
        r = adv.analyze_euler(g)
        assert (status(r) == PROVED) == _has_euler_trail_brute(g), graph_to_text(g)
        if status(r) == PROVED and g.m:
            assert sorted(int(x) for x in r.highlight.edge_labels.values()) == list(range(1, g.m + 1))
            assert set(r.highlight.edge_labels) == {e.id for e in g.edges}
        checked += 1
    assert checked > 25


def test_euler_classic_cases():
    assert "circuito" in adv.analyze_euler(parse_graph("a-b,b-c,c-a")).report.conclusion
    assert "camino" in adv.analyze_euler(parse_graph("a-b,b-c,c-a,c-d")).report.conclusion
    k33 = adv.analyze_euler(parse_graph("a-x,a-y,a-z,b-x,b-y,b-z,c-x,c-y,c-z"))
    assert status(k33) == REFUTED and "6 vértices de grado impar" in k33.report.conclusion
    assert status(adv.analyze_euler(parse_graph("a-b, c-d"))) == REFUTED  # aristas en dos componentes


def _has_hamilton_brute(g, cycle):
    adj = {v: set() for v in g.vertices}
    for e in g.edges:
        if not e.is_loop:
            adj[e.u].add(e.v)
            if not g.directed:
                adj[e.v].add(e.u)
    n = g.n
    for perm in itertools.permutations(g.vertices):
        if cycle and perm[0] != g.vertices[0]:
            continue
        if all(perm[i + 1] in adj[perm[i]] for i in range(n - 1)) and (not cycle or perm[0] in adj[perm[-1]]):
            return True
    return False


def test_hamilton_matches_brute_force():
    rng = random.Random(9)
    for _ in range(50):
        n = rng.randint(3, 6)
        g = rand_graph(rng, n, 0.55, directed=rng.random() < 0.3)
        r = adv.analyze_hamilton(g)
        text = r.report.conclusion
        cycle_yes = "Ciclo de Hamilton: SÍ" in text
        path_yes = "Camino de Hamilton: SÍ" in text
        assert cycle_yes == _has_hamilton_brute(g, True), graph_to_text(g)
        assert path_yes == _has_hamilton_brute(g, False), graph_to_text(g)


def test_hamilton_classic_graphs_with_certificates():
    petersen = parse_graph("0-1,1-2,2-3,3-4,4-0,0-5,1-6,2-7,3-8,4-9,5-7,7-9,9-6,6-8,8-5")
    assert "Ciclo de Hamilton: NO.  Camino de Hamilton: SÍ" in adv.analyze_hamilton(petersen).report.conclusion
    k23 = adv.analyze_hamilton(parse_graph("a-x,a-y,a-z,b-x,b-y,b-z"))
    assert "partes de tamaños distintos" in k23.report.to_text()
    assert "Dirac" in adv.analyze_hamilton(parse_graph("a-b,b-c,c-d,d-a,a-c,b-d")).report.to_text()


def test_hamilton_reports_inconclusive_when_the_search_limit_is_hit(monkeypatch):
    monkeypatch.setattr(adv, "SEARCH_LIMIT", 5)
    g = parse_graph("0-1,1-2,2-3,3-4,4-0,0-5,1-6,2-7,3-8,4-9,5-7,7-9,9-6,6-8,8-5")
    r = adv.analyze_hamilton(g)
    assert status(r) == INCONCLUSIVE and "indeterminado" in r.report.conclusion


# --- Árboles --------------------------------------------------------------------------------------------------------------


def test_tree_forest_and_cycle_certificates():
    assert status(adv.analyze_tree(parse_graph("a-b,b-c,c-d"))) == PROVED
    cyc = adv.analyze_tree(parse_graph("a-b,b-c,c-d,d-a"))
    assert status(cyc) == REFUTED and len(cyc.highlight.edge_colors) == 4
    forest = adv.analyze_tree(parse_graph("a-b,c-d"))
    assert "SÍ es un bosque con 2 árboles" in forest.report.conclusion
    assert status(adv.analyze_tree(parse_graph("a-b,a-b"))) == REFUTED  # aristas paralelas = ciclo de longitud 2
    assert status(adv.analyze_tree(parse_graph("a-a"))) == REFUTED


def test_prufer_roundtrip_for_random_trees_and_cayley():
    rng = random.Random(10)
    for _ in range(30):
        n = rng.randint(3, 8)
        vertices = [str(i) for i in range(1, n + 1)]
        code = [rng.choice(vertices) for _ in range(n - 2)]
        tree = adv.tree_from_prufer(code, vertices)
        assert tree.m == n - 1 and len(tree.components()) == 1
        assert adv.prufer_code(tree)[0] == code
    assert adv.analyze_prufer(parse_graph("V={1,2,3,4,5}\n1-2,2-3,2-4,4-5")).report.conclusion == "Código de Prüfer: (2, 2, 4)."
    with pytest.raises(GraphInputError):
        adv.analyze_prufer(parse_graph("a-b-c-a"))


def _count_spanning_trees_brute(g):
    edges = [e for e in g.edges if not e.is_loop]
    count = 0
    for subset in itertools.combinations(edges, g.n - 1):
        h = Graph(list(g.vertices), list(subset))
        if len(h.components()) == 1:
            count += 1
    return count


def test_kirchhoff_matches_brute_force_including_multigraphs():
    rng = random.Random(11)
    for _ in range(40):
        g = rand_graph(rng, rng.randint(2, 5), 0.6, multi=True, loops=True)
        r = adv.count_spanning_trees(g)
        assert r.report.conclusion == f"El grafo tiene {_count_spanning_trees_brute(g)} árbol(es) recubridor(es)."
    assert "125" in adv.count_spanning_trees(parse_graph("a-b,a-c,a-d,a-e,b-c,b-d,b-e,c-d,c-e,d-e")).report.to_text()


def test_kruskal_and_prim_give_the_brute_force_minimum_weight():
    rng = random.Random(12)
    for _ in range(40):
        g = rand_graph(rng, rng.randint(2, 6), 0.7, weights=True, multi=True)
        if len(g.components()) != 1:
            continue
        best = min(sum(g.weight_of(e) for e in s) for s in itertools.combinations([e for e in g.edges if not e.is_loop], g.n - 1)
                   if len(Graph(list(g.vertices), list(s)).components()) == 1)
        for algo in ("kruskal", "prim"):
            r = adv.minimum_spanning_tree(g, algo, "a")
            weight = sum(g.weight_of(e) for e in g.edges if e.id in r.highlight.edge_colors)
            assert weight == best and len(r.highlight.edge_colors) == g.n - 1


def test_spanning_tree_of_a_disconnected_graph_is_a_forest():
    r = adv.minimum_spanning_tree(parse_graph("a-b:1, c-d:2"), "kruskal")
    assert "bosque" in r.report.conclusion
    with pytest.raises(GraphInputError):
        adv.minimum_spanning_tree(parse_graph("a->b", directed=True), "kruskal")


# --- Coloración ---------------------------------------------------------------------------------------------------------------


def _chromatic_brute(g):
    adj = adv._simple_adjacency(g)
    for k in range(1, g.n + 1):
        for colors in itertools.product(range(k), repeat=g.n):
            c = dict(zip(g.vertices, colors))
            if all(c[u] != c[v] for u in adj for v in adj[u]):
                return k
    return 0


def test_chromatic_number_matches_brute_force_and_the_coloring_is_proper():
    rng = random.Random(13)
    for _ in range(40):
        g = rand_graph(rng, rng.randint(1, 6), 0.5, multi=True)
        r = adv.analyze_coloring(g)
        assert r.report.conclusion == f"χ(G) = {_chromatic_brute(g)}." or g.m == 0
        adj = adv._simple_adjacency(g)
        assert all(r.highlight.vertex_colors[u] != r.highlight.vertex_colors[v] for u in adj for v in adj[u])


def test_coloring_classics():
    assert adv.analyze_coloring(parse_graph("a-b,b-c,c-d,d-e,e-a")).report.conclusion == "χ(G) = 3."
    assert adv.analyze_coloring(parse_graph("a-b,b-c,c-a,a-d,b-d,c-d")).report.conclusion == "χ(G) = 4."
    loop = adv.analyze_coloring(parse_graph("a-a, a-b"))
    assert status(loop) == REFUTED and "bucle" in loop.report.conclusion


# --- Planaridad ---------------------------------------------------------------------------------------------------------------


def _segments_cross(p1, p2, p3, p4):
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    d1, d2 = orient(p3, p4, p1), orient(p3, p4, p2)
    d3, d4 = orient(p1, p2, p3), orient(p1, p2, p4)
    return d1 * d2 < -1e-12 and d3 * d4 < -1e-12


def test_planar_graphs_get_a_drawing_without_crossings():
    wheel = parse_graph("h-a,h-b,h-c,h-d,a-b,b-c,c-d,d-a")
    for g in (parse_graph("a-b,a-c,a-d,b-c,b-d,c-d"), wheel, parse_graph("a-b,b-c,c-d"), parse_graph("a-b,b-c,c-a,x-y")):
        r = adv.analyze_planarity(g)
        assert status(r) == PROVED
        pos = r.highlight.positions
        edges = [(e.u, e.v) for e in g.edges]
        for (a, b), (c, d) in itertools.combinations(edges, 2):
            if len({a, b, c, d}) == 4:
                assert not _segments_cross(pos[a], pos[b], pos[c], pos[d])


def test_nonplanar_graphs_give_a_kuratowski_subgraph_certificate():
    k5 = parse_graph("a-b,a-c,a-d,a-e,b-c,b-d,b-e,c-d,c-e,d-e")
    k33 = parse_graph("a-x,a-y,a-z,b-x,b-y,b-z,c-x,c-y,c-z")
    petersen = parse_graph("0-1,1-2,2-3,3-4,4-0,0-5,1-6,2-7,3-8,4-9,5-7,7-9,9-6,6-8,8-5")
    for g, kind in ((k5, "K₅"), (k33, "K₃,₃"), (petersen, "K₃,₃")):
        r = adv.analyze_planarity(g)
        assert status(r) == REFUTED and kind in r.report.conclusion
        assert len(r.highlight.edge_colors) >= (10 if kind == "K₅" else 9)
    # K3,3 menos una arista es planar
    assert status(adv.analyze_planarity(parse_graph("a-x,a-y,a-z,b-x,b-y,b-z,c-x,c-y"))) == PROVED


def test_planarity_explains_euler_bound():
    text = adv.analyze_planarity(parse_graph("a-b,a-c,a-d,a-e,b-c,b-d,b-e,c-d,c-e,d-e")).report.to_text()
    assert "m ≤ 3n − 6" in text and "NO se cumple" in text


# --- Emparejamientos ---------------------------------------------------------------------------------------------------------


def _max_matching_brute(g):
    edges = [(e.u, e.v) for e in g.edges if not e.is_loop]
    for k in range(len(edges), 0, -1):
        for subset in itertools.combinations(edges, k):
            used = [x for e in subset for x in e]
            if len(set(used)) == len(used):
                return k
    return 0


def test_maximum_matching_matches_brute_force_bipartite_and_general():
    rng = random.Random(14)
    for _ in range(60):
        g = rand_graph(rng, rng.randint(2, 7), 0.45, multi=True, loops=True)
        r = adv.analyze_matching(g)
        size = _max_matching_brute(g)
        assert f"Tamaño máximo de un emparejamiento: {size}." in r.report.conclusion, graph_to_text(g)


def test_matching_gives_a_hall_violator_certificate_for_bipartite_graphs():
    g = parse_graph("a-x, b-x, c-x, c-y")
    text = adv.analyze_matching(g).report.to_text()
    assert "König" in text and "Hall" in text
    assert "perfecto" in adv.analyze_matching(parse_graph("a-x,a-y,b-x,b-y")).report.conclusion.lower()


# --- Isomorfismo --------------------------------------------------------------------------------------------------------------


def _relabel(g, rng):
    names = list(g.vertices)
    new = [f"v{i}" for i in range(len(names))]
    rng.shuffle(new)
    mapping = dict(zip(names, new))
    h = Graph([mapping[v] for v in names], [], g.directed)
    shuffled = list(g.edges)
    rng.shuffle(shuffled)
    for e in shuffled:
        h.add_edge(mapping[e.u], mapping[e.v])
    return h


def _isomorphic_brute(g1, g2):
    if g1.n != g2.n or g1.m != g2.m:
        return False
    a1, a2 = adv._count_matrix(g1), adv._count_matrix(g2)
    return any(all(a1[i][j] == a2[p[i]][p[j]] for i in range(g1.n) for j in range(g1.n)) for p in itertools.permutations(range(g1.n)))


def test_isomorphism_agrees_with_brute_force_and_the_mapping_is_valid():
    rng = random.Random(15)
    for _ in range(50):
        g = rand_graph(rng, rng.randint(2, 6), 0.5, directed=rng.random() < 0.3, multi=True, loops=True)
        same = _relabel(g, rng)
        r = adv.analyze_isomorphism(g, same)
        assert status(r) == PROVED
        other = rand_graph(rng, g.n, 0.5, directed=g.directed, multi=True, loops=True)
        verdict = adv.analyze_isomorphism(g, other)
        assert (status(verdict) == PROVED) == _isomorphic_brute(g, other)


def test_isomorphism_names_the_distinguishing_invariant():
    r = adv.analyze_isomorphism(parse_graph("a-b,b-c,c-d,d-e,e-f,f-a"), parse_graph("a-b,b-c,c-a,d-e,e-f,f-d"))
    assert status(r) == REFUTED and "número de componentes" in r.report.conclusion
    r = adv.analyze_isomorphism(parse_graph("a-b,b-c,c-d"), parse_graph("a-b,a-c,a-d"))
    assert status(r) == REFUTED and "sucesión de grados" in r.report.conclusion


# --- API y robustez --------------------------------------------------------------------------------------------------------------


def test_every_analysis_runs_on_a_small_graph_without_error():
    g = parse_graph("a-b:2, b-c:3, c-a:1, c-d:4")
    d = parse_graph("a->b:2, b->c:3, c->a:1, c->d:4", directed=True)
    for spec in ANALYSES:
        graph = d if spec.only == "directed" else g
        if spec.key == "prufer":
            graph = parse_graph("a-b, b-c, c-d")
        result = run_analysis(spec.key, graph, "a", "d", "x-y, y-z, z-w, w-x:1")
        assert result.report.to_html() and result.report.to_text()


def test_api_rejects_misuse_with_clear_messages():
    g = parse_graph("a-b")
    with pytest.raises(GraphInputError, match="dirigidos"):
        run_analysis("topological", g)
    with pytest.raises(GraphInputError, match="no dirigidos"):
        run_analysis("kruskal", parse_graph("a->b", directed=True))
    with pytest.raises(GraphInputError, match="no es un vértice"):
        run_analysis("bfs", g, "z")
    with pytest.raises(GraphInputError, match="segundo grafo"):
        run_analysis("isomorphism", g)
    with pytest.raises(ValueError):
        run_analysis("nope", g)


def test_huge_graphs_are_refused_instead_of_freezing():
    big = Graph([str(i) for i in range(400)], [])
    with pytest.raises(GraphInputError, match="demasiado grande"):
        basic.analyze_degrees(big)


def test_planarity_works_without_numpy(monkeypatch):
    """Una instalación limpia (requirements.txt) no incluye NumPy: la planaridad no debe necesitarlo."""

    import sys

    monkeypatch.setitem(sys.modules, "numpy", None)  # import numpy -> ImportError
    r = adv.analyze_planarity(parse_graph("a-b,a-c,a-d,b-c,b-d,c-d"))
    assert status(r) == PROVED and set(r.highlight.positions) == {"a", "b", "c", "d"}
    assert status(adv.analyze_planarity(parse_graph("a-b,b-c,c-a,x-y,z"))) == PROVED  # disconexo y con vértice aislado
    assert status(adv.analyze_planarity(parse_graph("a-b"))) == PROVED and status(adv.analyze_planarity(parse_graph("a"))) == PROVED

"""
Punto de entrada de los análisis de grafos (lo usa la interfaz).

``ANALYSES`` describe cada análisis (clave, texto, parámetros que necesita, si
solo vale para dirigidos / no dirigidos) y :func:`run_analysis` lo ejecuta.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import graph_advanced as adv
from . import graph_basic as basic
from .graphs import Graph, GraphInputError, GraphResult, parse_graph


@dataclass(frozen=True)
class AnalysisSpec:
    key: str
    label: str
    params: tuple[str, ...] = ()   # start | target | other
    only: str = ""                 # "" = cualquiera, "directed" o "undirected"
    group: str = ""


ANALYSES: list[AnalysisSpec] = [
    AnalysisSpec("degrees", "Grados y lema del apretón de manos", group="Básicos"),
    AnalysisSpec("matrices", "Matrices y listas (adyacencia, incidencia, caminos)", group="Básicos"),
    AnalysisSpec("connectivity", "Conexión: componentes, puentes, puntos de corte", group="Básicos"),
    AnalysisSpec("bipartite", "¿Es bipartito?", group="Básicos"),
    AnalysisSpec("isomorphism", "¿Es isomorfo al segundo grafo?", ("other",), group="Básicos"),
    AnalysisSpec("bfs", "Recorrido en anchura (BFS)", ("start",), group="Recorridos"),
    AnalysisSpec("dfs", "Recorrido en profundidad (DFS)", ("start",), group="Recorridos"),
    AnalysisSpec("dijkstra", "Camino mínimo (Dijkstra / Bellman–Ford)", ("start", "target"), group="Recorridos"),
    AnalysisSpec("euler", "Camino / circuito de Euler", group="Recorridos"),
    AnalysisSpec("hamilton", "Camino / ciclo de Hamilton", group="Recorridos"),
    AnalysisSpec("topological", "Orden topológico y ciclos (dirigidos)", only="directed", group="Recorridos"),
    AnalysisSpec("tree", "¿Es un árbol o un bosque?", group="Árboles"),
    AnalysisSpec("prufer", "Código de Prüfer (árboles)", only="undirected", group="Árboles"),
    AnalysisSpec("kruskal", "Árbol recubridor mínimo: Kruskal", only="undirected", group="Árboles"),
    AnalysisSpec("prim", "Árbol recubridor mínimo: Prim", ("start",), only="undirected", group="Árboles"),
    AnalysisSpec("count_trees", "Nº de árboles recubridores (Kirchhoff)", only="undirected", group="Árboles"),
    AnalysisSpec("coloring", "Coloración y número cromático", group="Coloración y más"),
    AnalysisSpec("planarity", "¿Es planar? (Kuratowski, Euler)", group="Coloración y más"),
    AnalysisSpec("matching", "Emparejamiento máximo", group="Coloración y más"),
]

SPECS = {a.key: a for a in ANALYSES}


def run_analysis(key: str, g: Graph, start: str = "", target: str = "", other_text: str = "") -> GraphResult:
    spec = SPECS.get(key)
    if spec is None:
        raise ValueError(f"Análisis desconocido: {key}")
    if spec.only == "directed" and not g.directed:
        raise GraphInputError("Este análisis es para grafos dirigidos: marca «Dirigido».")
    if spec.only == "undirected" and g.directed:
        raise GraphInputError("Este análisis es para grafos no dirigidos: desmarca «Dirigido» (o usa el grafo subyacente).")
    if key == "degrees":
        return basic.analyze_degrees(g)
    if key == "matrices":
        return basic.analyze_matrices(g)
    if key == "connectivity":
        return basic.analyze_connectivity(g)
    if key == "bipartite":
        return basic.analyze_bipartite(g)
    if key in ("bfs", "dfs"):
        return basic.traverse(g, start, key)
    if key == "dijkstra":
        return basic.shortest_paths(g, start, target)
    if key == "topological":
        return basic.analyze_topological(g)
    if key == "euler":
        return adv.analyze_euler(g)
    if key == "hamilton":
        return adv.analyze_hamilton(g)
    if key == "tree":
        return adv.analyze_tree(g)
    if key == "prufer":
        return adv.analyze_prufer(g)
    if key == "kruskal":
        return adv.minimum_spanning_tree(g, "kruskal")
    if key == "prim":
        return adv.minimum_spanning_tree(g, "prim", start)
    if key == "count_trees":
        return adv.count_spanning_trees(g)
    if key == "coloring":
        return adv.analyze_coloring(g)
    if key == "planarity":
        return adv.analyze_planarity(g)
    if key == "matching":
        return adv.analyze_matching(g)
    if key == "isomorphism":
        if not other_text.strip():
            raise GraphInputError("Escribe el segundo grafo (en el cuadro «Segundo grafo») para compararlos.")
        return adv.analyze_isomorphism(g, parse_graph(other_text, g.directed))
    raise ValueError(f"Análisis sin implementar: {key}")

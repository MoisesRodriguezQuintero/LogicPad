"""
Modelo de grafo y entrada por texto.

Un :class:`Graph` admite **multigrafos** (aristas paralelas), **bucles**,
grafos **dirigidos** y **ponderados**. Cada arista tiene un identificador
propio (``Edge.id``): así dos aristas paralelas son aristas distintas.

Sintaxis de texto (aristas separadas por comas, punto y coma o líneas)::

    V = {a, b, c, d}          vértices (opcional; los aristas ya los crean)
    a-b, b-c, c-a             aristas no dirigidas
    a->b, b->c                aristas dirigidas (en un grafo dirigido)
    a-b-c-d                   cadena: a-b, b-c, c-d
    a-b:3   a->b:2.5          peso tras «:»  (también  a-b (3))
    a-a                       bucle        a-b, a-b  →  dos aristas paralelas
    e                         un vértice suelto (aislado)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction

_NAME = r"[^\W]+"  # letras, dígitos y _ (Unicode)
_WEIGHT = r"[+-]?\d+(?:[.,]\d+)?(?:/\d+)?"
_ARROW = r"(?:<->|<-|->|→|--|—|-)"


class GraphInputError(ValueError):
    """Entrada no válida (mensaje listo para el usuario)."""


@dataclass(frozen=True)
class Edge:
    id: int
    u: str
    v: str
    weight: Fraction | None = None

    @property
    def is_loop(self) -> bool:
        return self.u == self.v

    def other(self, vertex: str) -> str:
        return self.v if vertex == self.u else self.u


@dataclass
class Graph:
    vertices: list[str] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    directed: bool = False

    # -- Construcción -------------------------------------------------------------------------
    def add_vertex(self, name: str) -> None:
        if name not in self.vertices:
            self.vertices.append(name)

    def add_edge(self, u: str, v: str, weight: Fraction | None = None) -> Edge:
        self.add_vertex(u)
        self.add_vertex(v)
        edge = Edge(max((e.id for e in self.edges), default=-1) + 1, u, v, weight)
        self.edges.append(edge)
        return edge

    def remove_edge(self, edge_id: int) -> None:
        self.edges = [e for e in self.edges if e.id != edge_id]

    def remove_vertex(self, name: str) -> None:
        self.vertices = [v for v in self.vertices if v != name]
        self.edges = [e for e in self.edges if name not in (e.u, e.v)]

    def copy(self) -> Graph:
        return Graph(list(self.vertices), list(self.edges), self.directed)

    # -- Consultas ------------------------------------------------------------------------------
    @property
    def n(self) -> int:
        return len(self.vertices)

    @property
    def m(self) -> int:
        return len(self.edges)

    @property
    def weighted(self) -> bool:
        return any(e.weight is not None for e in self.edges)

    @property
    def has_loops(self) -> bool:
        return any(e.is_loop for e in self.edges)

    @property
    def has_parallel_edges(self) -> bool:
        seen = set()
        for e in self.edges:
            key = (e.u, e.v) if self.directed else frozenset((e.u, e.v))
            if key in seen:
                return True
            seen.add(key)
        return False

    @property
    def is_simple(self) -> bool:
        return not self.has_loops and not self.has_parallel_edges

    def weight_of(self, edge: Edge) -> Fraction:
        """Peso de la arista (1 si el grafo no tiene pesos en esa arista)."""

        return edge.weight if edge.weight is not None else Fraction(1)

    def incident(self, vertex: str) -> list[Edge]:
        return [e for e in self.edges if vertex in (e.u, e.v)]

    def out_edges(self, vertex: str) -> list[tuple[str, Edge]]:
        """Aristas que se pueden recorrer saliendo de ``vertex`` como (destino, arista)."""

        result = []
        for e in self.edges:
            if e.u == vertex:
                result.append((e.v, e))
            elif e.v == vertex and not self.directed:
                result.append((e.u, e))
        return result

    def undirected_neighbors(self, vertex: str) -> list[tuple[str, Edge]]:
        """Vecinos ignorando la dirección de las aristas."""

        return [(e.other(vertex), e) for e in self.edges if vertex in (e.u, e.v)]

    def components(self) -> list[list[str]]:
        """Componentes conexas (ignorando la dirección), en orden de aparición."""

        seen, comps = set(), []
        for start in self.vertices:
            if start in seen:
                continue
            stack, comp = [start], []
            seen.add(start)
            while stack:
                x = stack.pop()
                comp.append(x)
                for y, _ in self.undirected_neighbors(x):
                    if y not in seen:
                        seen.add(y)
                        stack.append(y)
            comps.append(sorted(comp, key=self.vertices.index))
        return comps

    def label(self, edge: Edge) -> str:
        arrow = "→" if self.directed else "—"
        text = f"{edge.u}{arrow}{edge.v}"
        return text + (f" ({fmt_weight(edge.weight)})" if edge.weight is not None else "")


def fmt_weight(w: Fraction | None) -> str:
    if w is None:
        return ""
    return str(w.numerator) if w.denominator == 1 else f"{w.numerator}/{w.denominator}"


def _parse_weight(text: str) -> Fraction:
    t = text.strip().replace(",", ".")
    try:
        return Fraction(t)
    except (ValueError, ZeroDivisionError) as exc:
        raise GraphInputError(f"Peso no válido «{text.strip()}».") from exc


_HEAD = re.compile(r"^\s*(?:V|vértices|vertices|vertex)\s*(?:=|:)\s*(.*)$", re.IGNORECASE)
_EDGE = re.compile(rf"^\s*({_NAME})((?:\s*{_ARROW}\s*{_NAME})+)\s*(?:[:(\[]\s*({_WEIGHT})\s*[)\]]?)?\s*$")
_STEP = re.compile(rf"\s*({_ARROW})\s*({_NAME})")


def _split_items(text: str) -> list[str]:
    """Separa por comas, punto y coma o saltos de línea, respetando llaves y paréntesis."""

    items, buf, depth = [], [], 0
    for ch in text:
        if ch in "{([":
            depth += 1
        elif ch in "})]":
            depth -= 1
        if ch in ",;\n" and depth == 0:
            items.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    items.append("".join(buf))
    return [i.strip() for i in items if i.strip()]


def parse_graph(text: str, directed: bool = False) -> Graph:
    g = Graph(directed=directed)
    if not text.strip():
        raise GraphInputError("Escribe el grafo: por ejemplo «a-b, b-c, c-a» o «V = {a, b, c}» y sus aristas.")
    for item in _split_items(text):
        if item.startswith("#"):
            continue
        head = _HEAD.match(item)
        if head:
            body = head.group(1).strip().strip("{}")
            for name in re.split(r"[\s,;]+", body):
                if name:
                    if not re.fullmatch(_NAME, name):
                        raise GraphInputError(f"Nombre de vértice no válido «{name}».")
                    g.add_vertex(name)
            continue
        if re.fullmatch(_NAME, item):
            g.add_vertex(item)  # vértice suelto
            continue
        match = _EDGE.match(item)
        if not match:
            raise GraphInputError(
                f"No entiendo «{item}». Usa «a-b», «a->b», «a-b:3», cadenas «a-b-c» o «V = {{a, b, c}}»."
            )
        first, chain, weight = match.group(1), match.group(2), match.group(3)
        steps = _STEP.findall(chain)
        if weight is not None and len(steps) > 1:
            raise GraphInputError(f"En «{item}» el peso solo puede ir en una arista simple (a-b:3), no en una cadena.")
        previous = first
        for arrow, nxt in steps:
            is_arrow = ">" in arrow or arrow == "→"
            if "<" in arrow:
                raise GraphInputError("Las aristas «<-» o «<->» no están soportadas: escribe a->b y b->a por separado.")
            if is_arrow and not directed:
                raise GraphInputError(
                    f"«{previous}->{nxt}» es una arista dirigida: marca el grafo como «Dirigido» o escribe «{previous}-{nxt}»."
                )
            if not is_arrow and directed:
                raise GraphInputError(f"En un grafo dirigido las aristas se escriben «{previous}->{nxt}», no «{previous}-{nxt}».")
            g.add_edge(previous, nxt, _parse_weight(weight) if weight is not None else None)
            previous = nxt
    if not g.vertices:
        raise GraphInputError("El grafo no tiene ningún vértice.")
    return g


def graph_to_text(g: Graph) -> str:
    """Texto canónico (vuelve a analizarse al mismo grafo): vértices y aristas."""

    arrow = "->" if g.directed else "-"
    lines = ["V = {" + ", ".join(g.vertices) + "}"]
    parts = []
    for e in g.edges:
        w = f":{fmt_weight(e.weight)}" if e.weight is not None else ""
        parts.append(f"{e.u}{arrow}{e.v}{w}")
    if parts:
        lines.append(", ".join(parts))
    return "\n".join(lines)


# --------------------------------------------------------------------------------------
# Resultado de un análisis: informe + qué resaltar en el dibujo
# --------------------------------------------------------------------------------------

GREEN, RED, BLUE, ORANGE, GREY = "#2e7d32", "#c62828", "#1565c0", "#ef6c00", "#78909c"
PALETTE = ["#1565c0", "#2e7d32", "#ef6c00", "#6a1b9a", "#00838f", "#ad1457", "#4e342e", "#546e7a", "#9e9d24", "#d84315"]


@dataclass
class Highlight:
    vertex_colors: dict = field(default_factory=dict)   # vértice -> color
    edge_colors: dict = field(default_factory=dict)     # id de arista -> color
    vertex_labels: dict = field(default_factory=dict)   # vértice -> texto extra (distancia, orden...)
    edge_labels: dict = field(default_factory=dict)     # id de arista -> texto extra
    positions: dict | None = None                       # vértice -> (x, y) en [0, 1]²: dibujo sugerido


@dataclass
class GraphResult:
    report: object  # discrete.proof.Report
    highlight: Highlight = field(default_factory=Highlight)


MAX_VERTICES = 300


def check_size(g: Graph) -> None:
    if g.n > MAX_VERTICES:
        raise GraphInputError(f"El grafo tiene {g.n} vértices: demasiado grande para analizarlo paso a paso (máximo {MAX_VERTICES}).")

"""
Lienzo de grafos: se dibujan y editan vértices y aristas con el ratón, con
aristas paralelas curvadas, bucles, flechas (dirigidos), pesos y el resaltado
de los resultados de los análisis.

Modos (según el botón activo): *mover* vértices, *vértice* (clic en vacío crea uno),
*arista* (clic en un vértice y luego en otro; en el mismo = bucle) y *borrar*.
Doble clic sobre un vértice lo renombra; sobre una arista, edita su peso.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPainterPathStroker, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView, QInputDialog

from discrete.graphs import Edge, Graph, Highlight, fmt_weight

SCENE = 600.0
RADIUS = 17.0
MODES = ("move", "vertex", "edge", "delete")
_NAME_RE = re.compile(r"^\w+$", re.UNICODE)
_WEIGHT_RE = re.compile(r"^[+-]?\d+(?:[.,]\d+)?(?:/\d+)?$")


class GraphCanvas(QGraphicsView):
    graph_changed = Signal()       # el usuario cambió el grafo dibujando
    message = Signal(str)          # texto para la barra de estado de la pestaña

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self._scene.setSceneRect(0, 0, SCENE, SCENE)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setMinimumSize(300, 260)
        self.graph = Graph()
        self.positions: dict[str, QPointF] = {}
        self.highlight = Highlight()
        self.mode = "move"
        self.default_weight: Fraction | None = None   # peso de las aristas nuevas (None = sin peso)
        self.show_edge_ids = False
        self._pending: str | None = None              # vértice origen de una arista en construcción
        self._dragging: str | None = None
        self._edge_paths: dict[int, QPainterPath] = {}
        self._redraw()

    # -- API pública ------------------------------------------------------------------------------
    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError(mode)
        self.mode = mode
        self._pending = None
        self._redraw()

    def set_graph(self, graph: Graph, keep_highlight: bool = False) -> None:
        self.graph = graph
        self.positions = {v: p for v, p in self.positions.items() if v in graph.vertices}
        self._place_new_vertices()
        if not keep_highlight:
            self.highlight = Highlight()
        self._pending = None
        self._redraw()

    def set_highlight(self, highlight: Highlight | None) -> None:
        self.highlight = highlight or Highlight()
        self._redraw()

    def clear_highlight(self) -> None:
        self.set_highlight(None)

    def apply_positions(self, positions01: dict) -> None:
        margin = 60.0
        for v, (x, y) in positions01.items():
            if v in self.graph.vertices:
                self.positions[v] = QPointF(margin + x * (SCENE - 2 * margin), margin + (1 - y) * (SCENE - 2 * margin))
        self._redraw()

    def layout_circle(self) -> None:
        n = max(len(self.graph.vertices), 1)
        for i, v in enumerate(self.graph.vertices):
            angle = 2 * math.pi * i / n - math.pi / 2
            self.positions[v] = QPointF(SCENE / 2 + 230 * math.cos(angle), SCENE / 2 + 230 * math.sin(angle))
        self._redraw()

    def layout_spring(self, iterations: int = 120) -> None:
        """Distribución por resortes (Fruchterman–Reingold) determinista, partiendo del círculo."""

        vs = self.graph.vertices
        n = len(vs)
        if n < 2:
            return
        self.layout_circle()
        pos = {v: [self.positions[v].x(), self.positions[v].y()] for v in vs}
        k = math.sqrt(SCENE * SCENE / n) * 0.7
        edges = {(e.u, e.v) for e in self.graph.edges if e.u != e.v}
        temperature = SCENE / 8
        for _ in range(iterations):
            disp = {v: [0.0, 0.0] for v in vs}
            for i, u in enumerate(vs):
                for v in vs[i + 1 :]:
                    dx, dy = pos[u][0] - pos[v][0], pos[u][1] - pos[v][1]
                    dist = math.hypot(dx, dy) or 0.01
                    force = k * k / dist
                    disp[u][0] += dx / dist * force
                    disp[u][1] += dy / dist * force
                    disp[v][0] -= dx / dist * force
                    disp[v][1] -= dy / dist * force
            for u, v in edges:
                dx, dy = pos[u][0] - pos[v][0], pos[u][1] - pos[v][1]
                dist = math.hypot(dx, dy) or 0.01
                force = dist * dist / k
                disp[u][0] -= dx / dist * force
                disp[u][1] -= dy / dist * force
                disp[v][0] += dx / dist * force
                disp[v][1] += dy / dist * force
            for v in vs:
                dx, dy = disp[v]
                length = math.hypot(dx, dy) or 0.01
                step = min(length, temperature)
                pos[v][0] = min(SCENE - 40, max(40, pos[v][0] + dx / length * step))
                pos[v][1] = min(SCENE - 40, max(40, pos[v][1] + dy / length * step))
            temperature *= 0.95
        for v in vs:
            self.positions[v] = QPointF(*pos[v])
        self._redraw()

    # -- Edición (también la usan los tests) ----------------------------------------------------------
    def next_vertex_name(self) -> str:
        for ch in "abcdefghijklmnopqrstuvwxyz":
            if ch not in self.graph.vertices:
                return ch
        i = 1
        while f"v{i}" in self.graph.vertices:
            i += 1
        return f"v{i}"

    def add_vertex_at(self, point: QPointF, name: str | None = None) -> str:
        name = name or self.next_vertex_name()
        self.graph.add_vertex(name)
        self.positions[name] = QPointF(min(max(point.x(), 25), SCENE - 25), min(max(point.y(), 25), SCENE - 25))
        self._changed()
        return name

    def add_edge_between(self, u: str, v: str) -> Edge:
        edge = self.graph.add_edge(u, v, self.default_weight)
        self._changed()
        return edge

    def delete_vertex(self, name: str) -> None:
        self.graph.remove_vertex(name)
        self.positions.pop(name, None)
        self._changed()

    def delete_edge(self, edge_id: int) -> None:
        self.graph.remove_edge(edge_id)
        self._changed()

    def rename_vertex(self, old: str, new: str) -> bool:
        new = new.strip()
        if old not in self.graph.vertices or new == old:
            return False
        if not _NAME_RE.match(new):
            self.message.emit("El nombre solo puede tener letras, dígitos y _.")
            return False
        if new in self.graph.vertices:
            self.message.emit(f"Ya existe un vértice «{new}».")
            return False
        self.graph.vertices = [new if v == old else v for v in self.graph.vertices]
        self.graph.edges = [Edge(e.id, new if e.u == old else e.u, new if e.v == old else e.v, e.weight) for e in self.graph.edges]
        self.positions[new] = self.positions.pop(old)
        self._changed()
        return True

    def set_edge_weight(self, edge_id: int, text: str) -> bool:
        text = text.strip().replace(",", ".")
        if text and not _WEIGHT_RE.match(text):
            self.message.emit(f"«{text}» no es un peso válido (usa 3, -2, 2.5 o 1/2).")
            return False
        weight = Fraction(text) if text else None
        self.graph.edges = [Edge(e.id, e.u, e.v, weight) if e.id == edge_id else e for e in self.graph.edges]
        self._changed()
        return True

    def _changed(self) -> None:
        self.highlight = Highlight()
        self._redraw()
        self.graph_changed.emit()

    # -- Colocación ------------------------------------------------------------------------------------
    def _place_new_vertices(self) -> None:
        vs = self.graph.vertices
        n = max(len(vs), 1)
        for i, v in enumerate(vs):
            if v not in self.positions:
                angle = 2 * math.pi * i / n - math.pi / 2
                self.positions[v] = QPointF(SCENE / 2 + 230 * math.cos(angle), SCENE / 2 + 230 * math.sin(angle))

    # -- Geometría de aristas --------------------------------------------------------------------------
    def _edge_geometry(self, edge: Edge, index: int, count: int):
        """(camino, punto medio, tangente final) de una arista."""

        pu, pv = self.positions[edge.u], self.positions[edge.v]
        if edge.u == edge.v:
            cx, cy = SCENE / 2, SCENE / 2
            dx, dy = pu.x() - cx, pu.y() - cy
            norm = math.hypot(dx, dy)
            ux, uy = (dx / norm, dy / norm) if norm > 1 else (0.0, -1.0)
            angle = math.atan2(uy, ux) + index * 0.9
            ux, uy = math.cos(angle), math.sin(angle)
            r = 17.0 + 6.0 * index
            center = QPointF(pu.x() + ux * (RADIUS + r - 3), pu.y() + uy * (RADIUS + r - 3))
            path = QPainterPath()
            path.addEllipse(center, r, r)
            tip = QPointF(pu.x() + ux * RADIUS, pu.y() + uy * RADIUS)
            return path, QPointF(center.x() + ux * r, center.y() + uy * r), (tip, QPointF(-ux, -uy))
        dx, dy = pv.x() - pu.x(), pv.y() - pu.y()
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux
        flip = 1.0 if self.graph.vertices.index(edge.u) <= self.graph.vertices.index(edge.v) else -1.0
        offset = (index - (count - 1) / 2) * 34.0 * flip
        mid = QPointF((pu.x() + pv.x()) / 2 + nx * offset * 2, (pu.y() + pv.y()) / 2 + ny * offset * 2)
        def toward(p, c):
            vx, vy = c.x() - p.x(), c.y() - p.y()
            n = math.hypot(vx, vy) or 1.0
            return vx / n, vy / n
        sx, sy = toward(pu, mid)
        ex, ey = toward(pv, mid)
        start = QPointF(pu.x() + sx * RADIUS, pu.y() + sy * RADIUS)
        end = QPointF(pv.x() + ex * RADIUS, pv.y() + ey * RADIUS)
        path = QPainterPath(start)
        path.quadTo(mid, end)
        mid_point = QPointF(0.25 * start.x() + 0.5 * mid.x() + 0.25 * end.x(), 0.25 * start.y() + 0.5 * mid.y() + 0.25 * end.y())
        return path, mid_point, (end, QPointF(-ex, -ey))

    # -- Dibujo --------------------------------------------------------------------------------------------
    def _redraw(self) -> None:
        scene = self._scene
        scene.clear()
        self._edge_paths = {}
        palette = self.palette()
        ink, base = palette.text().color(), palette.base().color()
        scene.addRect(0, 0, SCENE, SCENE, QPen(QColor("#b0b0b0")), QBrush(base))
        self._place_new_vertices()
        groups: dict = {}
        for e in self.graph.edges:
            key = ("loop", e.u) if e.u == e.v else tuple(sorted((e.u, e.v)))
            groups.setdefault(key, []).append(e)
        small = QFont()
        small.setPointSize(9)
        bold = QFont()
        bold.setPointSize(11)
        bold.setBold(True)
        for edges in groups.values():
            for index, e in enumerate(edges):
                path, mid, (tip, back) = self._edge_geometry(e, index, len(edges))
                self._edge_paths[e.id] = path
                color = QColor(self.highlight.edge_colors.get(e.id, "#607d8b"))
                width = 3.2 if e.id in self.highlight.edge_colors else 1.8
                scene.addPath(path, QPen(color, width))
                if self.graph.directed:
                    px, py = -back.y(), back.x()
                    head = QPolygonF([tip, QPointF(tip.x() + back.x() * 12 + px * 5.5, tip.y() + back.y() * 12 + py * 5.5),
                                      QPointF(tip.x() + back.x() * 12 - px * 5.5, tip.y() + back.y() * 12 - py * 5.5)])
                    scene.addPolygon(head, QPen(color), QBrush(color))
                label = []
                if self.show_edge_ids:
                    label.append(f"e{e.id + 1}")
                if e.weight is not None:
                    label.append(fmt_weight(e.weight))
                if e.id in self.highlight.edge_labels:
                    label.append(f"#{self.highlight.edge_labels[e.id]}")
                if label:
                    item = scene.addText("  ".join(label), small)
                    item.setDefaultTextColor(QColor("#c62828") if e.id in self.highlight.edge_labels else ink)
                    rect = item.boundingRect()
                    item.setPos(mid.x() - rect.width() / 2, mid.y() - rect.height() / 2 - 8)
        for v in self.graph.vertices:
            p = self.positions[v]
            fill = self.highlight.vertex_colors.get(v)
            pen = QPen(QColor("#ff6f00") if v == self._pending else ink, 3 if v == self._pending else 1.6)
            scene.addEllipse(p.x() - RADIUS, p.y() - RADIUS, 2 * RADIUS, 2 * RADIUS, pen, QBrush(QColor(fill) if fill else base))
            text = scene.addText(v, bold)
            text.setDefaultTextColor(QColor("white") if fill else ink)
            rect = text.boundingRect()
            text.setPos(p.x() - rect.width() / 2, p.y() - rect.height() / 2)
            extra = self.highlight.vertex_labels.get(v)
            if extra:
                tag = scene.addText(str(extra), small)
                tag.setDefaultTextColor(QColor("#c62828"))
                tag.setPos(p.x() + RADIUS - 4, p.y() - RADIUS - 14)
        if not self.graph.vertices:
            hint = scene.addText("Cambia a «Vértice» y haz clic para crear vértices,\no escribe el grafo en el cuadro de texto.", small)
            hint.setDefaultTextColor(QColor("#78909c"))
            hint.setPos(150, 270)
        self.fitInView(scene.sceneRect(), Qt.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self._scene.sceneRect(), Qt.KeepAspectRatio)

    # -- Ratón -----------------------------------------------------------------------------------------------
    def vertex_at(self, point: QPointF) -> str | None:
        for v in reversed(self.graph.vertices):
            p = self.positions[v]
            if math.hypot(p.x() - point.x(), p.y() - point.y()) <= RADIUS + 3:
                return v
        return None

    def edge_at(self, point: QPointF) -> int | None:
        stroker = QPainterPathStroker()
        stroker.setWidth(10)
        for eid, path in self._edge_paths.items():
            if stroker.createStroke(path).contains(point):
                return eid
        return None

    def mousePressEvent(self, event):
        point = self.mapToScene(event.position().toPoint())
        v = self.vertex_at(point)
        if event.button() != Qt.LeftButton:
            return super().mousePressEvent(event)
        if self.mode == "move":
            self._dragging = v
        elif self.mode == "vertex":
            if v is None:
                self.add_vertex_at(point)
        elif self.mode == "edge":
            if v is None:
                self._pending = None
                self.message.emit("Arista cancelada.")
            elif self._pending is None:
                self._pending = v
                self.message.emit(f"Origen {v}: haz clic en el vértice destino (el mismo vértice crea un bucle).")
            else:
                self.add_edge_between(self._pending, v)
                self._pending = None
                self.message.emit("")
        elif self.mode == "delete":
            if v is not None:
                self.delete_vertex(v)
            else:
                eid = self.edge_at(point)
                if eid is not None:
                    self.delete_edge(eid)
        self._redraw()

    def mouseMoveEvent(self, event):
        if self._dragging is not None:
            point = self.mapToScene(event.position().toPoint())
            self.positions[self._dragging] = QPointF(min(max(point.x(), 20), SCENE - 20), min(max(point.y(), 20), SCENE - 20))
            self._redraw()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._dragging = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        point = self.mapToScene(event.position().toPoint())
        v = self.vertex_at(point)
        if v is not None:
            text, ok = QInputDialog.getText(self, "Renombrar vértice", f"Nuevo nombre para {v}:", text=v)
            if ok:
                self.rename_vertex(v, text)
            return
        eid = self.edge_at(point)
        if eid is not None:
            current = next(e.weight for e in self.graph.edges if e.id == eid)
            text, ok = QInputDialog.getText(self, "Peso de la arista", "Peso (vacío = sin peso):", text=fmt_weight(current))
            if ok:
                self.set_edge_weight(eid, text)
            return
        super().mouseDoubleClickEvent(event)

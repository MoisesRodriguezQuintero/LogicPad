"""Grafo dirigido de una relación finita (nodos en círculo, flechas, bucles para (a, a))."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

from discrete.relations_finite import FiniteRelation
from discrete.values import format_value

MAX_NODES = 12
_NODE_R = 18.0


class RelationGraphView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setMinimumHeight(220)

    def clear_graph(self, message: str = "") -> None:
        self._scene.clear()
        if message:
            text = self._scene.addText(message)
            text.setDefaultTextColor(QColor("#5f6368"))

    def set_relation(self, rel: FiniteRelation | None) -> None:
        self._scene.clear()
        if rel is None:
            return
        elements = rel.elements
        n = len(elements)
        if n == 0:
            self.clear_graph("El conjunto A está vacío.")
            return
        if n > MAX_NODES:
            self.clear_graph(f"El grafo se dibuja hasta {MAX_NODES} elementos (A tiene {n}); usa la matriz.")
            return
        ink = self.palette().text().color()
        base = self.palette().base().color()
        radius = max(70.0, 28.0 * n) if n > 1 else 0.0
        centers = {}
        for i, element in enumerate(elements):
            angle = 2 * math.pi * i / n - math.pi / 2
            centers[element] = QPointF(radius * math.cos(angle), radius * math.sin(angle))
        edge_pen = QPen(QColor("#1a5fb4"), 1.6)
        # aristas primero (quedan debajo de los nodos)
        for a, b in rel.sorted_pairs:
            if a == b:
                self._loop(centers[a], radius, edge_pen)
            else:
                mutual = rel.related(b, a)
                self._arrow(centers[a], centers[b], edge_pen, shift=7.0 if mutual else 0.0, forward=(elements.index(a) < elements.index(b)))
        font = QFont()
        font.setPointSize(10)
        font.setBold(True)
        for element, c in centers.items():
            self._scene.addEllipse(c.x() - _NODE_R, c.y() - _NODE_R, 2 * _NODE_R, 2 * _NODE_R, QPen(ink, 1.5), QBrush(base))
            label = self._scene.addText(format_value(element), font)
            label.setDefaultTextColor(ink)
            rect = label.boundingRect()
            label.setPos(c.x() - rect.width() / 2, c.y() - rect.height() / 2)
        self.setSceneRect(self._scene.itemsBoundingRect().adjusted(-30, -30, 30, 30))
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    def _arrow(self, p1: QPointF, p2: QPointF, pen: QPen, shift: float, forward: bool) -> None:
        dx, dy = p2.x() - p1.x(), p2.y() - p1.y()
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux
        sign = 1.0 if forward else -1.0
        off = QPointF(nx * shift * sign, ny * shift * sign)
        a = QPointF(p1.x() + ux * _NODE_R, p1.y() + uy * _NODE_R) + off
        b = QPointF(p2.x() - ux * _NODE_R, p2.y() - uy * _NODE_R) + off
        self._scene.addLine(a.x(), a.y(), b.x(), b.y(), pen)
        head = QPolygonF([
            b,
            QPointF(b.x() - ux * 10 + nx * 4.5, b.y() - uy * 10 + ny * 4.5),
            QPointF(b.x() - ux * 10 - nx * 4.5, b.y() - uy * 10 - ny * 4.5),
        ])
        self._scene.addPolygon(head, pen, QBrush(pen.color()))

    def _loop(self, c: QPointF, ring_radius: float, pen: QPen) -> None:
        norm = math.hypot(c.x(), c.y())
        ux, uy = (c.x() / norm, c.y() / norm) if norm > 1e-6 else (0.0, -1.0)
        r = 11.0
        center = QPointF(c.x() + ux * (_NODE_R + r - 2), c.y() + uy * (_NODE_R + r - 2))
        path = QPainterPath()
        path.addEllipse(center, r, r)
        self._scene.addPath(path, pen)
        tip = QPointF(c.x() + ux * _NODE_R, c.y() + uy * _NODE_R)
        px, py = -uy, ux
        head = QPolygonF([
            tip,
            QPointF(tip.x() + ux * 8 + px * 4.5, tip.y() + uy * 8 + py * 4.5),
            QPointF(tip.x() + ux * 8 - px * 4.5, tip.y() + uy * 8 - py * 4.5),
        ])
        self._scene.addPolygon(head, pen, QBrush(pen.color()))

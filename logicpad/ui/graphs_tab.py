"""
Modo «Grafos»: se introduce el grafo escribiéndolo o dibujándolo (ambas cosas
quedan sincronizadas), se elige un análisis y el resultado se explica paso a
paso y se resalta sobre el dibujo.
"""

from __future__ import annotations

from fractions import Fraction

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
    QPushButton, QSplitter, QToolButton, QVBoxLayout, QWidget,
)

from discrete.graph_api import ANALYSES, SPECS, run_analysis
from discrete.graphs import Graph, GraphInputError, graph_to_text, parse_graph
from ui.discrete_common import BackgroundRunner, ResultView
from ui.graph_canvas import GraphCanvas

EXAMPLES = [
    ("Ciclo C₅", "a-b, b-c, c-d, d-e, e-a", False),
    ("Grafo completo K₅ (no planar)", "a-b,a-c,a-d,a-e,b-c,b-d,b-e,c-d,c-e,d-e", False),
    ("K₃,₃ (no planar)", "a-x,a-y,a-z,b-x,b-y,b-z,c-x,c-y,c-z", False),
    ("Grafo de Petersen", "0-1,1-2,2-3,3-4,4-0,0-5,1-6,2-7,3-8,4-9,5-7,7-9,9-6,6-8,8-5", False),
    ("Árbol de 7 vértices", "r-a, r-b, a-c, a-d, b-e, b-f", False),
    ("Red ponderada (Dijkstra, Kruskal, Prim)", "a-b:4, a-c:2, b-c:1, b-d:5, c-d:8, c-e:10, d-e:2", False),
    ("Puentes de Königsberg (multigrafo)", "A-B, A-B, A-C, A-C, A-D, B-D, C-D", False),
    ("Multigrafo con bucle", "a-a, a-b, a-b, b-c", False),
    ("Dirigido: sin ciclos (DAG)", "a->b, a->c, b->d, c->d, d->e", True),
    ("Dirigido: con ciclo", "a->b:2, b->c:3, c->a:1, c->d:4", True),
    ("Dirigido con pesos negativos", "a->b:4, a->c:5, b->c:-3, c->d:2", True),
]

DEFAULT_TEXT = "a-b, b-c, c-d, d-e, e-a"
_PARAM_HELP = {"start": "Vértice inicial / origen:", "target": "Vértice destino (opcional):"}


class GraphsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.runner = BackgroundRunner(self)
        self.runner.busy_changed.connect(self._on_busy)
        self._suggested = None
        self._syncing = False

        root = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)

        # --- Izquierda: grafo y análisis -----------------------------------------------------------
        left = QWidget()
        form = QVBoxLayout(left)

        graph_box = QGroupBox("Grafo")
        gl = QVBoxLayout(graph_box)
        flags = QHBoxLayout()
        self.directed_check = QCheckBox("Dirigido")
        self.weighted_check = QCheckBox("Aristas nuevas con peso")
        self.weight_edit = QLineEdit("1")
        self.weight_edit.setMaximumWidth(60)
        self.weight_edit.setEnabled(False)
        flags.addWidget(self.directed_check)
        flags.addWidget(self.weighted_check)
        flags.addWidget(self.weight_edit)
        flags.addStretch(1)
        gl.addLayout(flags)
        self.text_edit = QPlainTextEdit(DEFAULT_TEXT)
        self.text_edit.setMaximumHeight(110)
        self.text_edit.setPlaceholderText("a-b, b-c, c-a      V = {a, b, c, d}      a->b:3      a-a (bucle)")
        gl.addWidget(self.text_edit)
        self.text_status = QLabel("")
        self.text_status.setWordWrap(True)
        gl.addWidget(self.text_status)
        hint = QLabel("Aristas «a-b», dirigidas «a->b», con peso «a-b:3», cadenas «a-b-c», bucles «a-a». Repetir una arista crea aristas paralelas.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        gl.addWidget(hint)
        self.example_combo = QComboBox()
        self.example_combo.addItem("Ejemplos…", None)
        for label, text, directed in EXAMPLES:
            self.example_combo.addItem(label, (text, directed))
        gl.addWidget(self.example_combo)
        form.addWidget(graph_box)

        draw_box = QGroupBox("Dibujo con el ratón")
        dl = QVBoxLayout(draw_box)
        tools = QHBoxLayout()
        self.mode_group = QButtonGroup(self)
        self.mode_buttons = {}
        for key, label, tip in (
            ("move", "Mover", "Arrastra los vértices para colocarlos."),
            ("vertex", "Vértice", "Clic en un espacio vacío para crear un vértice."),
            ("edge", "Arista", "Clic en un vértice y luego en otro. En el mismo vértice crea un bucle."),
            ("delete", "Borrar", "Clic en un vértice o en una arista para borrarlo."),
        ):
            button = QToolButton()
            button.setText(label)
            button.setToolTip(tip)
            button.setCheckable(True)
            button.setMinimumWidth(62)
            self.mode_group.addButton(button)
            self.mode_buttons[key] = button
            tools.addWidget(button)
        self.mode_buttons["move"].setChecked(True)
        dl.addLayout(tools)
        row = QHBoxLayout()
        self.circle_btn = QPushButton("En círculo")
        self.spring_btn = QPushButton("Distribuir")
        self.suggested_btn = QPushButton("Aplicar dibujo sugerido")
        self.suggested_btn.setEnabled(False)
        self.suggested_btn.setToolTip("Disponible tras «¿Es planar?» en un grafo planar: dibujo sin cruces.")
        row.addWidget(self.circle_btn)
        row.addWidget(self.spring_btn)
        dl.addLayout(row)
        dl.addWidget(self.suggested_btn)
        self.ids_check = QCheckBox("Numerar las aristas (e₁, e₂, …)")
        dl.addWidget(self.ids_check)
        tip = QLabel("Doble clic en un vértice: renombrar. Doble clic en una arista: editar su peso.")
        tip.setWordWrap(True)
        tip.setStyleSheet("color: gray;")
        dl.addWidget(tip)
        form.addWidget(draw_box)

        analysis_box = QGroupBox("Análisis")
        al = QGridLayout(analysis_box)
        self.analysis_combo = QComboBox()
        last_group = None
        for spec in ANALYSES:
            self.analysis_combo.addItem(f"{spec.group} · {spec.label}" if spec.group != last_group else f"      {spec.label}", spec.key)
            last_group = spec.group
        al.addWidget(self.analysis_combo, 0, 0, 1, 2)
        self.start_label, self.start_edit = QLabel(_PARAM_HELP["start"]), QLineEdit()
        self.target_label, self.target_edit = QLabel(_PARAM_HELP["target"]), QLineEdit()
        al.addWidget(self.start_label, 1, 0)
        al.addWidget(self.start_edit, 1, 1)
        al.addWidget(self.target_label, 2, 0)
        al.addWidget(self.target_edit, 2, 1)
        self.other_label = QLabel("Segundo grafo (mismo formato):")
        self.other_edit = QPlainTextEdit()
        self.other_edit.setMaximumHeight(70)
        self.other_edit.setPlaceholderText("x-y, y-z, z-w, w-x")
        al.addWidget(self.other_label, 3, 0, 1, 2)
        al.addWidget(self.other_edit, 4, 0, 1, 2)
        buttons = QHBoxLayout()
        self.run_btn = QPushButton("Analizar")
        self.run_btn.setDefault(True)
        self.clear_btn = QPushButton("Quitar resaltado")
        buttons.addWidget(self.run_btn)
        buttons.addWidget(self.clear_btn)
        al.addLayout(buttons, 5, 0, 1, 2)
        form.addWidget(analysis_box)
        form.addStretch(1)
        splitter.addWidget(left)

        # --- Centro: lienzo; derecha: resultados ---------------------------------------------------
        self.canvas = GraphCanvas()
        splitter.addWidget(self.canvas)
        self.result = ResultView()
        splitter.addWidget(self.result)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 1)
        splitter.setSizes([340, 460, 480])

        # --- Conexiones ----------------------------------------------------------------------------
        self._parse_timer = QTimer(self)
        self._parse_timer.setSingleShot(True)
        self._parse_timer.setInterval(350)
        self._parse_timer.timeout.connect(self._text_to_canvas)
        self.text_edit.textChanged.connect(self._parse_timer.start)
        self.directed_check.toggled.connect(self._direction_changed)
        self.weighted_check.toggled.connect(self._weight_mode_changed)
        self.weight_edit.textChanged.connect(self._weight_mode_changed)
        self.example_combo.currentIndexChanged.connect(self._load_example)
        for key, button in self.mode_buttons.items():
            button.toggled.connect(lambda on, k=key: on and self.canvas.set_mode(k))
        self.circle_btn.clicked.connect(self.canvas.layout_circle)
        self.spring_btn.clicked.connect(self.canvas.layout_spring)
        self.suggested_btn.clicked.connect(self._apply_suggested)
        self.ids_check.toggled.connect(self._toggle_ids)
        self.canvas.graph_changed.connect(self._canvas_to_text)
        self.canvas.message.connect(self.text_status.setText)
        self.analysis_combo.currentIndexChanged.connect(self._analysis_changed)
        self.run_btn.clicked.connect(self.analyze)
        self.clear_btn.clicked.connect(self.canvas.clear_highlight)
        self._text_to_canvas()
        self._analysis_changed()

    # -- Sincronización texto ⇄ dibujo -----------------------------------------------------------------
    def current_graph(self) -> Graph:
        return parse_graph(self.text_edit.toPlainText(), self.directed_check.isChecked())

    def _text_to_canvas(self) -> None:
        if self._syncing:
            return
        try:
            graph = self.current_graph()
        except GraphInputError as exc:
            self.text_status.setStyleSheet("color: #b3261e;")
            self.text_status.setText(str(exc))
            return
        self.text_status.setStyleSheet("color: gray;")
        self.text_status.setText(f"Grafo válido: {graph.n} vértices, {graph.m} aristas.")
        self._suggested = None
        self.suggested_btn.setEnabled(False)
        self.canvas.set_graph(graph)

    def _canvas_to_text(self) -> None:
        self._syncing = True
        try:
            self.text_edit.setPlainText(graph_to_text(self.canvas.graph))
        finally:
            self._syncing = False
        graph = self.canvas.graph
        self.text_status.setStyleSheet("color: gray;")
        self.text_status.setText(f"Grafo válido: {graph.n} vértices, {graph.m} aristas.")
        self._suggested = None
        self.suggested_btn.setEnabled(False)

    def _direction_changed(self, directed: bool) -> None:
        graph = self.canvas.graph.copy()
        graph.directed = directed
        self.canvas.set_graph(graph)
        self._syncing = True
        try:
            self.text_edit.setPlainText(graph_to_text(graph))
        finally:
            self._syncing = False
        self._analysis_changed()

    def _weight_mode_changed(self, *_args) -> None:
        self.weight_edit.setEnabled(self.weighted_check.isChecked())
        weight = None
        if self.weighted_check.isChecked():
            try:
                weight = Fraction(self.weight_edit.text().strip().replace(",", "."))
            except (ValueError, ZeroDivisionError):
                weight = Fraction(1)
        self.canvas.default_weight = weight

    def _load_example(self) -> None:
        data = self.example_combo.currentData()
        if not data:
            return
        text, directed = data
        self.directed_check.blockSignals(True)
        self.directed_check.setChecked(directed)
        self.directed_check.blockSignals(False)
        self.text_edit.setPlainText(text)
        self._text_to_canvas()
        self.canvas.layout_circle() if len(text) < 200 else None
        self.example_combo.setCurrentIndex(0)
        self.result.clear()
        self._analysis_changed()

    def _toggle_ids(self, on: bool) -> None:
        self.canvas.show_edge_ids = on
        self.canvas._redraw()

    def _apply_suggested(self) -> None:
        if self._suggested:
            self.canvas.apply_positions(self._suggested)

    # -- Análisis ------------------------------------------------------------------------------------------
    def _analysis_changed(self) -> None:
        spec = SPECS[self.analysis_combo.currentData()]
        for widget, name in ((self.start_label, "start"), (self.start_edit, "start"), (self.target_label, "target"), (self.target_edit, "target")):
            widget.setVisible(name in spec.params)
        self.start_label.setText("Vértice inicial:" if spec.key in ("bfs", "dfs", "prim") else _PARAM_HELP["start"])
        for widget in (self.other_label, self.other_edit):
            widget.setVisible("other" in spec.params)
        graph_dir = self.directed_check.isChecked()
        usable = not ((spec.only == "directed" and not graph_dir) or (spec.only == "undirected" and graph_dir))
        self.run_btn.setToolTip("" if usable else ("Solo para grafos dirigidos (marca «Dirigido»)." if spec.only == "directed" else "Solo para grafos no dirigidos."))

    def _on_busy(self, busy: bool) -> None:
        self.run_btn.setEnabled(not busy)
        if busy:
            self.result.show_busy()

    def analyze(self) -> None:
        try:
            graph = self.current_graph()
        except GraphInputError as exc:
            self.result.show_error(str(exc))
            return
        key = self.analysis_combo.currentData()
        start, target, other = self.start_edit.text(), self.target_edit.text(), self.other_edit.toPlainText()
        if key in ("bfs", "dfs", "dijkstra", "prim") and not start.strip() and graph.vertices:
            start = graph.vertices[0]  # por defecto, el primer vértice (se indica en el resultado)
            self.start_edit.setText(start)
        self.runner.run(lambda: run_analysis(key, graph, start, target, other), self._show_result, self.result.show_error)

    def _show_result(self, result) -> None:
        self.result.show_result(result.report)
        self.canvas.set_highlight(result.highlight)
        self._suggested = result.highlight.positions
        self.suggested_btn.setEnabled(bool(self._suggested))

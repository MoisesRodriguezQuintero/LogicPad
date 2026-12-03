"""
Modo «Relaciones»: relaciones binarias finitas (conjunto de pares) y definidas por
una fórmula (con universo), con propiedades, equivalencia, clases y órdenes.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
    QRadioButton, QSplitter, QStackedWidget, QVBoxLayout, QWidget,
)

from discrete import relations_finite as fin
from discrete import relations_formula as frm
from discrete.proof import esc
from ui.discrete_common import BackgroundRunner, ResultView
from ui.relation_graph import RelationGraphView
from ui.widgets import LogicLineEdit
from utils.quick_entry import MATH_CONVERTER

FINITE_EXAMPLES = [
    ("{a, b, c}", "{(a,a), (b,b), (c,c), (b,a)}", "Reflexiva y antisimétrica, no simétrica"),
    ("{1, 2, 3, 4}", "{(1,1),(2,2),(3,3),(4,4),(1,3),(3,1),(2,4),(4,2)}", "Equivalencia con dos clases"),
    ("{1, 2, 3, 6}", "{(1,1),(1,2),(1,3),(1,6),(2,2),(2,6),(3,3),(3,6),(6,6)}", "Divisibilidad: orden parcial"),
    ("{1, 2, 3}", "{(1,2),(2,3)}", "No transitiva"),
]
FORMULA_EXAMPLES = [
    ("ℝ", "x R y ⇔ |x| = |y|", "", "|x| = |y| en ℝ"),
    ("ℝ", "a R b ⇔ a² - b² = a - b", "5", "a² − b² = a − b (clase de 5)"),
    ("ℤ⁺", "a R b ⇔ a ∣ b", "", "Divisibilidad en ℤ⁺ (orden parcial)"),
    ("ℤ", "a R b ⇔ a ≡ b (mod 3)", "1", "Congruencia módulo 3"),
    ("ℝ", "x R y ⇔ x <= y", "", "≤ en ℝ (orden total)"),
    ("ℝ × ℝ", "(a,b) R (c,d) ⇔ a + d = b + c", "(5, 2)", "Relación en ℝ × ℝ"),
    ("funciones", "f R g ⇔ f(0) = g(0)", "", "Relación entre funciones"),
    ("ℤ", "a R b ⇔ a - b = 3", "", "a − b = 3 (no es de equivalencia)"),
]
UNIVERSES = ["ℝ", "ℚ", "ℤ", "ℕ", "ℤ⁺", "ℝ × ℝ", "ℤ × ℤ", "funciones"]


class RelationsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.runner = BackgroundRunner(self)
        self.runner.busy_changed.connect(self._on_busy)

        root = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)

        left = QWidget()
        form = QVBoxLayout(left)

        mode_box = QGroupBox("Tipo de relación")
        mode_layout = QHBoxLayout(mode_box)
        self.finite_radio = QRadioButton("Finita (A y pares de R)")
        self.formula_radio = QRadioButton("Definida por una fórmula")
        self.finite_radio.setChecked(True)
        mode_layout.addWidget(self.finite_radio)
        mode_layout.addWidget(self.formula_radio)
        form.addWidget(mode_box)

        self.stack = QStackedWidget()
        # --- modo finito --------------------------------------------------------------------
        finite = QWidget()
        fl = QVBoxLayout(finite)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.addWidget(QLabel("Conjunto A:"))
        self.a_edit = QLineEdit("{a, b, c}")
        self.a_edit.setPlaceholderText("{a, b, c}   ·   {1, 2, 3}   ·   {(1, 2), (2, 1)}")
        fl.addWidget(self.a_edit)
        fl.addWidget(QLabel("Relación R (pares ordenados):"))
        self.r_edit = QPlainTextEdit("{(a,a), (b,b), (c,c), (b,a)}")
        self.r_edit.setPlaceholderText("{(a,a), (b,b), (c,c), (b,a)}")
        self.r_edit.setMaximumHeight(90)
        fl.addWidget(self.r_edit)
        options = QHBoxLayout()
        self.matrix_check = QCheckBox("Mostrar matriz")
        self.matrix_check.setChecked(True)
        self.graph_check = QCheckBox("Mostrar grafo")
        self.graph_check.setChecked(True)
        options.addWidget(self.matrix_check)
        options.addWidget(self.graph_check)
        options.addStretch(1)
        fl.addLayout(options)
        self.finite_example = QComboBox()
        self.finite_example.addItem("Ejemplos…", None)
        for a, r, label in FINITE_EXAMPLES:
            self.finite_example.addItem(label, (a, r))
        self.finite_example.currentIndexChanged.connect(self._load_finite_example)
        fl.addWidget(self.finite_example)
        self.stack.addWidget(finite)
        # --- modo fórmula ----------------------------------------------------------------------
        formula = QWidget()
        gl = QGridLayout(formula)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.addWidget(QLabel("Universo:"), 0, 0)
        self.universe_combo = QComboBox()
        self.universe_combo.setEditable(True)
        self.universe_combo.addItems(UNIVERSES)
        gl.addWidget(self.universe_combo, 0, 1)
        gl.addWidget(QLabel("Relación:"), 1, 0)
        self.formula_edit = LogicLineEdit(converter=MATH_CONVERTER)
        self.formula_edit.setText("x R y ⇔ |x| = |y|")
        self.formula_edit.setPlaceholderText("x R y ⇔ |x| = |y|   ·   (a,b) R (c,d) ⇔ a + d = b + c   ·   a R b ⇔ a ≡ b (mod 3)")
        gl.addWidget(self.formula_edit, 1, 1)
        gl.addWidget(QLabel("Clase de:"), 2, 0)
        self.class_edit = QLineEdit()
        self.class_edit.setPlaceholderText("5   ·   (5, 2)   ·   vacío = elemento genérico a")
        gl.addWidget(self.class_edit, 2, 1)
        self.formula_example = QComboBox()
        self.formula_example.addItem("Ejemplos…", None)
        for universe, relation, element, label in FORMULA_EXAMPLES:
            self.formula_example.addItem(label, (universe, relation, element))
        self.formula_example.currentIndexChanged.connect(self._load_formula_example)
        gl.addWidget(self.formula_example, 3, 0, 1, 2)
        hint = QLabel(
            "Escribe |x| con barras, ∣ (divide), ≡ … (mod m), x², <=, >=, ≠ y ∧ ∨ ¬ ⇒ ⇔. "
            "La cabecera «x R y ⇔» fija las variables; en productos usa «(a,b) R (c,d) ⇔». "
            "Si no hay contraejemplo ni demostración, el resultado es «inconcluso»."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        gl.addWidget(hint, 4, 0, 1, 2)
        self.stack.addWidget(formula)
        form.addWidget(self.stack)

        buttons = QGroupBox("Analizar")
        bl = QGridLayout(buttons)
        self.props_btn = QPushButton("Propiedades")
        self.equiv_btn = QPushButton("¿Equivalencia?")
        self.order_btn = QPushButton("¿Orden?")
        self.class_btn = QPushButton("Clase de equivalencia")
        bl.addWidget(self.props_btn, 0, 0)
        bl.addWidget(self.equiv_btn, 0, 1)
        bl.addWidget(self.order_btn, 1, 0)
        bl.addWidget(self.class_btn, 1, 1)
        form.addWidget(buttons)
        form.addStretch(1)
        splitter.addWidget(left)

        right = QSplitter(Qt.Vertical)
        self.result = ResultView()
        self.graph = RelationGraphView()
        right.addWidget(self.result)
        right.addWidget(self.graph)
        right.setStretchFactor(0, 3)
        right.setStretchFactor(1, 2)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([420, 680])

        self.finite_radio.toggled.connect(self._mode_changed)
        self.graph_check.toggled.connect(self._update_graph_visibility)
        self.props_btn.clicked.connect(lambda: self.analyze("properties"))
        self.equiv_btn.clicked.connect(lambda: self.analyze("equivalence"))
        self.order_btn.clicked.connect(lambda: self.analyze("order"))
        self.class_btn.clicked.connect(lambda: self.analyze("class"))
        self.formula_edit.returnPressed.connect(lambda: self.analyze("properties"))
        self._mode_changed()

    # -- Interfaz --------------------------------------------------------------------------------------
    @property
    def finite_mode(self) -> bool:
        return self.finite_radio.isChecked()

    def _mode_changed(self) -> None:
        self.stack.setCurrentIndex(0 if self.finite_mode else 1)
        self._update_graph_visibility()

    def _update_graph_visibility(self) -> None:
        self.graph.setVisible(self.finite_mode and self.graph_check.isChecked())

    def _load_finite_example(self) -> None:
        data = self.finite_example.currentData()
        if data:
            self.a_edit.setText(data[0])
            self.r_edit.setPlainText(data[1])
            self.finite_example.setCurrentIndex(0)

    def _load_formula_example(self) -> None:
        data = self.formula_example.currentData()
        if data:
            self.universe_combo.setCurrentText(data[0])
            self.formula_edit.setText(data[1])
            self.class_edit.setText(data[2])
            self.formula_example.setCurrentIndex(0)

    def _on_busy(self, busy: bool) -> None:
        for button in (self.props_btn, self.equiv_btn, self.order_btn, self.class_btn):
            button.setEnabled(not busy)
        if busy:
            self.result.show_busy()

    # -- Análisis ---------------------------------------------------------------------------------------
    def analyze(self, mode: str) -> None:
        if self.finite_mode:
            a_text, r_text = self.a_edit.text(), self.r_edit.toPlainText()
            show_matrix = self.matrix_check.isChecked()

            def work():
                rel = fin.parse_relation(a_text, r_text)
                if mode == "properties":
                    report = fin.analyze_properties(rel)
                elif mode == "equivalence":
                    report = fin.analyze_equivalence(rel)
                elif mode == "order":
                    report = fin.analyze_order(rel)
                else:  # clase: solo tiene sentido si R es de equivalencia
                    report = fin.analyze_equivalence(rel)
                return rel, report, show_matrix

            self.runner.run(work, self._show_finite, self._show_error)
        else:
            universe, relation, element = self.universe_combo.currentText(), self.formula_edit.text(), self.class_edit.text()
            self.runner.run(
                lambda: frm.analyze_relation(universe, relation, mode, element),
                lambda report: (self.graph.clear_graph("El grafo está disponible para relaciones finitas."), self.result.show_result(report)),
                self._show_error,
            )

    def _show_finite(self, payload) -> None:
        rel, report, show_matrix = payload
        html = report.to_html()
        if show_matrix:
            html += self._matrix_html(rel)
        self.result.setHtml(html)
        self.graph.set_relation(rel if self.graph_check.isChecked() else None)

    def _show_error(self, message: str) -> None:
        self.graph.clear_graph()
        self.result.show_error(message)

    @staticmethod
    def _matrix_html(rel: fin.FiniteRelation) -> str:
        labels, rows = fin.relation_matrix(rel)
        head = "<th></th>" + "".join(f"<th style='padding:2px 8px'>{esc(label)}</th>" for label in labels)
        body = "".join(
            f"<tr><th style='padding:2px 8px'>{esc(label)}</th>"
            + "".join(f"<td align='center' style='padding:2px 8px;{'background:#d7e8ff;font-weight:600' if v else ''}'>{v}</td>" for v in row)
            + "</tr>"
            for label, row in zip(labels, rows)
        )
        return (
            "<h4 style='margin-bottom:2px'>Matriz de la relación (fila a, columna b: 1 si (a, b) ∈ R)</h4>"
            f"<table border='1' cellspacing='0' style='border-collapse:collapse'><tr>{head}</tr>{body}</table>"
        )

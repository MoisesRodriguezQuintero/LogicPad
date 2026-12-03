"""
Modo «Funciones»: definición (también a trozos), evaluación paso a paso,
composición y estudio de inyectividad, sobreyectividad y biyectividad.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from discrete.functions import FunctionInputError, analyze_function, compose, evaluate_at, parse_function
from discrete.proof import esc
from ui.discrete_common import BackgroundRunner, ResultView
from ui.widgets import LogicLineEdit
from utils.quick_entry import MATH_CONVERTER

DEFAULT_FUNCTIONS = "f(x) = x^2 - 1\ng(x) = 2*x + 5\nh(x) = x + 1 si x < 0; x^2 si x >= 0"

EXAMPLES = [
    ("f(x) = 2*x + 5\n", "ℝ", "ℝ", "Lineal en ℝ: biyectiva"),
    ("f(x) = x^2 - 1\n", "ℝ", "ℝ", "x² − 1 en ℝ"),
    ("f(x) = x^2 - 1\n", "[0, ∞)", "[-1, ∞)", "x² − 1 restringida: biyectiva"),
    ("f(x) = x + 1\n", "ℕ", "ℕ", "Sucesor en ℕ: no sobreyectiva"),
    ("f(x) = x + 1 si x < 0; x^2 + 1 si x >= 0\n", "ℝ", "ℝ", "Función a trozos"),
    ("f(x) = sin(x)\n", "[-π/2, π/2]", "[-1, 1]", "Seno restringido"),
]


class FunctionsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.runner = BackgroundRunner(self)
        self.runner.busy_changed.connect(self._on_busy)

        root = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)

        left = QWidget()
        form = QVBoxLayout(left)

        defs_box = QGroupBox("Funciones (una por línea)")
        defs_layout = QVBoxLayout(defs_box)
        self.defs_edit = QPlainTextEdit(DEFAULT_FUNCTIONS)
        self.defs_edit.setPlaceholderText("f(x) = x^2 - 1\nh(x) = x + 1 si x < 0; x^2 si x >= 0")
        self.defs_edit.setMinimumHeight(110)
        self.defs_edit.textChanged.connect(self._refresh_names)
        defs_layout.addWidget(self.defs_edit)
        hint = QLabel(
            "Usa +, -, *, /, ^ (potencia), |x| (valor absoluto), sqrt, sin, cos, tan, exp, ln, floor, ceil y la constante pi. "
            "A trozos: «expr si condición; expr si condición» o «… en otro caso»."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        defs_layout.addWidget(hint)
        form.addWidget(defs_box)

        eval_box = QGroupBox("Evaluar f(a)")
        grid = QGridLayout(eval_box)
        self.eval_func = QComboBox()
        self.eval_value = LogicLineEdit(converter=MATH_CONVERTER)
        self.eval_value.setPlaceholderText("3   ·   -2   ·   1/2")
        self.eval_value.returnPressed.connect(self.evaluate)
        self.eval_btn = QPushButton("Evaluar")
        self.eval_btn.clicked.connect(self.evaluate)
        grid.addWidget(QLabel("Función:"), 0, 0)
        grid.addWidget(self.eval_func, 0, 1)
        grid.addWidget(QLabel("Valor a:"), 0, 2)
        grid.addWidget(self.eval_value, 0, 3)
        grid.addWidget(self.eval_btn, 0, 4)
        form.addWidget(eval_box)

        comp_box = QGroupBox("Composición (exterior ∘ interior)")
        grid = QGridLayout(comp_box)
        self.outer_func, self.inner_func = QComboBox(), QComboBox()
        self.comp_btn = QPushButton("Componer")
        self.comp_btn.clicked.connect(self.compose)
        grid.addWidget(self.outer_func, 0, 0)
        grid.addWidget(QLabel("∘"), 0, 1)
        grid.addWidget(self.inner_func, 0, 2)
        grid.addWidget(self.comp_btn, 0, 3)
        form.addWidget(comp_box)

        study_box = QGroupBox("Estudiar inyectividad, sobreyectividad y biyectividad")
        grid = QGridLayout(study_box)
        self.study_func = QComboBox()
        self.domain_edit = LogicLineEdit(converter=MATH_CONVERTER)
        self.domain_edit.setText("ℝ")
        self.codomain_edit = LogicLineEdit(converter=MATH_CONVERTER)
        self.codomain_edit.setText("ℝ")
        for edit in (self.domain_edit, self.codomain_edit):
            edit.setPlaceholderText("ℝ · ℤ · ℕ · ℤ⁺ · [0, ∞) · (−1, 3] · ℝ ∖ {0} · {1, 2, 3}")
            edit.returnPressed.connect(self.study)
        self.study_btn = QPushButton("Estudiar")
        self.study_btn.clicked.connect(self.study)
        grid.addWidget(QLabel("Función:"), 0, 0)
        grid.addWidget(self.study_func, 0, 1, 1, 3)
        grid.addWidget(QLabel("Dominio:"), 1, 0)
        grid.addWidget(self.domain_edit, 1, 1, 1, 3)
        grid.addWidget(QLabel("Codominio:"), 2, 0)
        grid.addWidget(self.codomain_edit, 2, 1, 1, 3)
        self.example_combo = QComboBox()
        self.example_combo.addItem("Ejemplos…", None)
        for definition, domain, codomain, label in EXAMPLES:
            self.example_combo.addItem(label, (definition, domain, codomain))
        self.example_combo.currentIndexChanged.connect(self._load_example)
        grid.addWidget(self.example_combo, 3, 0, 1, 3)
        grid.addWidget(self.study_btn, 3, 3)
        note = QLabel("El dominio y el codominio son SIEMPRE los que escribas aquí: no se suponen. Cambiarlos cambia el resultado.")
        note.setWordWrap(True)
        note.setStyleSheet("color: gray;")
        grid.addWidget(note, 4, 0, 1, 4)
        form.addWidget(study_box)
        form.addStretch(1)
        splitter.addWidget(left)

        self.result = ResultView()
        splitter.addWidget(self.result)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([460, 640])
        self._refresh_names()

    # -- Definiciones ------------------------------------------------------------------------------
    def _parse_all(self) -> tuple[dict, list[str]]:
        known: dict = {}
        errors: list[str] = []
        for number, line in enumerate(self.defs_edit.toPlainText().splitlines(), start=1):
            if not line.strip() or line.strip().startswith("#"):
                continue
            try:
                fdef = parse_function(line, known)
                known[fdef.name] = fdef
            except FunctionInputError as exc:
                errors.append(f"Línea {number}: {exc}")
        return known, errors

    def _refresh_names(self) -> None:
        known, _ = self._parse_all()
        names = list(known)
        for combo in (self.eval_func, self.outer_func, self.inner_func, self.study_func):
            current = combo.currentText()
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(names)
            if current in names:
                combo.setCurrentText(current)
            combo.blockSignals(False)
        if len(names) > 1 and self.inner_func.currentText() == self.outer_func.currentText():
            self.inner_func.setCurrentIndex(1)

    def _load_example(self) -> None:
        data = self.example_combo.currentData()
        if data:
            definition, domain, codomain = data
            self.defs_edit.setPlainText(definition)
            self.domain_edit.setText(domain)
            self.codomain_edit.setText(codomain)
            self.example_combo.setCurrentIndex(0)

    def _on_busy(self, busy: bool) -> None:
        for button in (self.eval_btn, self.comp_btn, self.study_btn):
            button.setEnabled(not busy)
        if busy:
            self.result.show_busy()

    def _warnings(self, errors: list[str]) -> str:
        if not errors:
            return ""
        return "<p style='color:#b26a00'><b>Revisa las definiciones:</b><br>" + "<br>".join(esc(e) for e in errors) + "</p>"

    def _need(self, known: dict, name: str):
        if name not in known:
            raise FunctionInputError("Define primero la función (una por línea) y elígela en la lista.")
        return known[name]

    # -- Acciones -----------------------------------------------------------------------------------
    def evaluate(self) -> None:
        known, errors = self._parse_all()
        name, value = self.eval_func.currentText(), self.eval_value.text().strip()
        self.runner.run(
            lambda: evaluate_at(self._need(known, name), value, known),
            lambda proof: self.result.setHtml(self._warnings(errors) + proof.to_html()),
            self.result.show_error,
        )

    def compose(self) -> None:
        known, errors = self._parse_all()
        outer, inner = self.outer_func.currentText(), self.inner_func.currentText()
        self.runner.run(
            lambda: compose(self._need(known, outer), self._need(known, inner), known),
            lambda proof: self.result.setHtml(self._warnings(errors) + proof.to_html()),
            self.result.show_error,
        )

    def study(self) -> None:
        known, errors = self._parse_all()
        name = self.study_func.currentText()
        domain, codomain = self.domain_edit.text(), self.codomain_edit.text()
        self.runner.run(
            lambda: analyze_function(self._need(known, name), domain, codomain, known),
            lambda report: self.result.setHtml(self._warnings(errors) + report.to_html()),
            self.result.show_error,
        )

"""
Pestaña «Álgebra y demostraciones» del modo Conjuntos: conjuntos finitos con
elementos (anidados, pares...), operaciones con explicación y demostración de
igualdades e inclusiones.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QGroupBox, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSplitter, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt

from discrete import setalgebra
from discrete.values import format_value, parse_definitions
from ui.discrete_common import BackgroundRunner, ResultView
from ui.widgets import LogicLineEdit
from utils.quick_entry import SETS_CONVERTER

DEFAULT_DEFINITIONS = "U = {1..10}\nA = {1, 2, 3, 4}\nB = {3, 4, 5, 6}\nC = {2, 4, 6, 8}"

PROOF_EXAMPLES = [
    ("complemento(A ∪ (B ∩ C)) = (complemento(C) ∪ complemento(B)) ∩ complemento(A)", "Ejemplo: complemento de una unión (De Morgan)"),
    ("(A ∪ B)ᶜ = Aᶜ ∩ Bᶜ", "De Morgan: (A ∪ B)ᶜ"),
    ("A ∩ (B ∪ C) = (A ∩ B) ∪ (A ∩ C)", "Distributiva"),
    ("A ∪ (A ∩ B) = A", "Absorción"),
    ("A ∖ B = A ∩ Bᶜ", "Diferencia como intersección con el complemento"),
    ("A △ B = (A ∪ B) ∖ (A ∩ B)", "Diferencia simétrica"),
    ("A ∩ B ⊆ A", "Una inclusión"),
    ("Aᶜ ∪ (B ∩ C) = (A ∪ (B ∩ C))ᶜ", "Una igualdad FALSA (da un contraejemplo)"),
]

METHODS = [
    ("Todos los métodos", "auto"),
    ("Leyes del álgebra de conjuntos", "leyes"),
    ("Elementos arbitrarios (x ∈ …)", "elementos"),
    ("Tabla de pertenencia", "tabla"),
    ("Comprobar con mis conjuntos (no demuestra)", "universo"),
]


class SetAlgebraWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.runner = BackgroundRunner(self)
        self.runner.busy_changed.connect(self._on_busy)

        root = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)

        # --- Izquierda: datos y órdenes ---------------------------------------------------
        left = QWidget()
        form = QVBoxLayout(left)

        defs_box = QGroupBox("Conjuntos (uno por línea: NOMBRE = {elementos})")
        defs_layout = QVBoxLayout(defs_box)
        self.defs_edit = QPlainTextEdit(DEFAULT_DEFINITIONS)
        self.defs_edit.setPlaceholderText("U = {1..10}\nA = {1, 2, {3}, (a, b)}\nB = {x ∈ U | x mod 2 = 0}")
        self.defs_edit.setMinimumHeight(110)
        defs_layout.addWidget(self.defs_edit)
        hint = QLabel(
            "Elementos: números, símbolos (a, b), pares (a, b), conjuntos anidados {1, {2}} y rangos {1..10}. "
            "Conjuntos por condición: {x ∈ U | x > 2}. El complemento necesita U."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        defs_layout.addWidget(hint)
        form.addWidget(defs_box)

        calc_box = QGroupBox("Calcular")
        calc_layout = QVBoxLayout(calc_box)
        self.calc_edit = LogicLineEdit(converter=SETS_CONVERTER)
        self.calc_edit.setPlaceholderText("A ∪ B   ·   Aᶜ   ·   𝒫(A)   ·   A × B   ·   |A ∩ B|   ·   {3} ⊆ A   ·   3 ∈ A")
        self.calc_edit.returnPressed.connect(self.calculate)
        row = QHBoxLayout()
        row.addWidget(self.calc_edit, 1)
        self.calc_btn = QPushButton("Calcular")
        self.calc_btn.clicked.connect(self.calculate)
        row.addWidget(self.calc_btn)
        calc_layout.addLayout(row)
        calc_layout.addWidget(QLabel("Operadores: ∪ ∩ ∖ △ × ᶜ  ·  𝒫(A) o P(A)  ·  |A|  ·  complemento(…)  ·  = ≠ ⊆ ⊂ ∈ ∉"))
        form.addWidget(calc_box)

        prove_box = QGroupBox("Demostrar una igualdad o inclusión")
        prove_layout = QVBoxLayout(prove_box)
        self.example_combo = QComboBox()
        self.example_combo.addItem("Ejemplos…", "")
        for text, label in PROOF_EXAMPLES:
            self.example_combo.addItem(label, text)
        self.example_combo.currentIndexChanged.connect(self._load_example)
        prove_layout.addWidget(self.example_combo)
        self.prove_edit = LogicLineEdit(converter=SETS_CONVERTER)
        self.prove_edit.setPlaceholderText("(A ∪ B)ᶜ = Aᶜ ∩ Bᶜ")
        self.prove_edit.returnPressed.connect(self.prove)
        prove_layout.addWidget(self.prove_edit)
        row = QHBoxLayout()
        self.method_combo = QComboBox()
        for label, key in METHODS:
            self.method_combo.addItem(label, key)
        row.addWidget(self.method_combo, 1)
        self.prove_btn = QPushButton("Demostrar")
        self.prove_btn.clicked.connect(self.prove)
        row.addWidget(self.prove_btn)
        prove_layout.addLayout(row)
        note = QLabel(
            "Al demostrar, A, B, C son conjuntos ARBITRARIOS (no los de arriba): la demostración vale para cualquier conjunto. "
            "«Comprobar con mis conjuntos» solo verifica un caso y NO demuestra."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: gray;")
        prove_layout.addWidget(note)
        form.addWidget(prove_box)
        form.addStretch(1)
        splitter.addWidget(left)

        # --- Derecha: resultados --------------------------------------------------------------
        self.result = ResultView()
        splitter.addWidget(self.result)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([430, 650])

    # -- Utilidades ------------------------------------------------------------------------------
    def _environment(self) -> tuple[dict, list[str]]:
        return parse_definitions(self.defs_edit.toPlainText())

    def _on_busy(self, busy: bool) -> None:
        for button in (self.calc_btn, self.prove_btn):
            button.setEnabled(not busy)
        if busy:
            self.result.show_busy()

    def _load_example(self) -> None:
        text = self.example_combo.currentData()
        if text:
            self.prove_edit.setText(text)

    def _definition_warnings(self, errors: list[str]) -> str:
        if not errors:
            return ""
        items = "".join(f"<li>{e}</li>" for e in errors)
        return f"<p style='color:#b26a00'><b>Revisa las definiciones:</b></p><ul>{items}</ul>"

    # -- Acciones ---------------------------------------------------------------------------------
    def calculate(self) -> None:
        text = self.calc_edit.text().strip()
        env, errors = self._environment()
        prefix = self._definition_warnings(errors)
        self.runner.run(
            lambda: setalgebra.evaluate_line(text, env),
            lambda proof: self.result.setHtml(prefix + proof.to_html()) if prefix else self.result.show_result(proof),
            self.result.show_error,
        )

    def prove(self) -> None:
        text = self.prove_edit.text().strip()
        method = self.method_combo.currentData()
        env, errors = self._environment()
        prefix = self._definition_warnings(errors) if method == "universo" else ""
        self.runner.run(
            lambda: setalgebra.prove(text, env, method),
            lambda proofs: self.result.setHtml(prefix + "".join(p.to_html() for p in proofs)),
            self.result.show_error,
        )

    def defined_names(self) -> list[str]:
        env, _ = self._environment()
        return sorted(env)

    def describe(self, name: str) -> str:
        env, _ = self._environment()
        return format_value(env[name]) if name in env else ""

"""Modo «Conjuntos»: el diagrama de Venn de siempre y, en otra pestaña, el álgebra de conjuntos con demostraciones."""

from __future__ import annotations

from PySide6.QtWidgets import QTabWidget

from ui.set_algebra_tab import SetAlgebraWidget
from ui.sets_tab import SetsWidget


class SetsModeWidget(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.venn = SetsWidget()
        self.algebra = SetAlgebraWidget()
        self.addTab(self.venn, "Diagrama de Venn")
        self.addTab(self.algebra, "Álgebra y demostraciones")

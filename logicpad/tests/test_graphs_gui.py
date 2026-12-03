"""Interfaz del modo Grafos (sin pantalla): texto ⇄ dibujo, ratón, análisis y resaltado."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")

from fractions import Fraction  # noqa: E402

from PySide6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ui.graphs_tab import GraphsWidget  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

_APP = None


@pytest.fixture(scope="session")
def app():
    global _APP
    if _APP is None:
        _APP = QApplication.instance() or QApplication([])
    return _APP


@pytest.fixture
def make(app):
    created = []

    def factory(cls):
        widget = cls()
        widget.resize(1360, 820)
        widget.show()
        created.append(widget)
        return widget

    yield factory
    for widget in created:
        widget.close()
        widget.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        app.processEvents()


def settle(w):
    w._parse_timer.stop()
    w._text_to_canvas()
    QApplication.processEvents()


def run(w):
    w.analyze()
    assert w.runner.wait_idle(60000)
    QApplication.processEvents()


def pick(w, key):
    w.analysis_combo.setCurrentIndex(w.analysis_combo.findData(key))


def click(canvas, scene_point):
    QTest.mouseClick(canvas.viewport(), Qt.LeftButton, pos=canvas.mapFromScene(scene_point))


# --- Navegación y texto ⇄ dibujo -------------------------------------------------------------------------


def test_start_screen_menu_and_title(make):
    window = make(MainWindow)
    assert "7. Grafos" in window.start_screen.graphs_btn.text()
    window.start_screen.graphs_btn.click()
    assert window.stack.currentWidget() is window.graphs_widget and "Grafos" in window.windowTitle()


def test_text_is_drawn_and_invalid_text_keeps_the_previous_drawing(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b, b-c, c-a, c-d")
    settle(w)
    assert w.canvas.graph.vertices == ["a", "b", "c", "d"] and w.canvas.graph.m == 4
    w.text_edit.setPlainText("a-b, b->c")
    settle(w)
    assert "Dirigido" in w.text_status.text() and w.canvas.graph.m == 4  # error: se conserva el dibujo


def test_drawing_updates_the_text_both_ways_and_roundtrips(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b")
    settle(w)
    w.canvas.add_vertex_at(QPointF(300, 300))
    w.canvas.add_edge_between("b", "c")
    assert w.text_edit.toPlainText() == "V = {a, b, c}\na-b, b-c"
    settle(w)
    assert w.canvas.graph.m == 2 and w.canvas.graph.vertices == ["a", "b", "c"]


def test_mouse_modes_create_connect_loop_and_delete(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("V = {a}")
    settle(w)
    canvas = w.canvas
    w.mode_buttons["vertex"].click()
    click(canvas, QPointF(150, 150))
    click(canvas, QPointF(450, 150))
    assert canvas.graph.vertices == ["a", "b", "c"]
    w.mode_buttons["edge"].click()
    b, c = canvas.positions["b"], canvas.positions["c"]
    click(canvas, b)
    click(canvas, c)
    click(canvas, c)
    click(canvas, c)  # origen y destino iguales: bucle
    assert [(e.u, e.v) for e in canvas.graph.edges] == [("b", "c"), ("c", "c")]
    w.mode_buttons["delete"].click()
    click(canvas, canvas.positions["b"])
    assert canvas.graph.vertices == ["a", "c"] and [(e.u, e.v) for e in canvas.graph.edges] == [("c", "c")]
    assert "c-c" in w.text_edit.toPlainText()


def test_dragging_moves_a_vertex(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b")
    settle(w)
    canvas = w.canvas
    start = canvas.positions["a"]
    QTest.mousePress(canvas.viewport(), Qt.LeftButton, pos=canvas.mapFromScene(start))
    QTest.mouseMove(canvas.viewport(), canvas.mapFromScene(QPointF(300, 300)))
    QTest.mouseRelease(canvas.viewport(), Qt.LeftButton, pos=canvas.mapFromScene(QPointF(300, 300)))
    assert abs(canvas.positions["a"].x() - 300) < 8 and abs(canvas.positions["a"].y() - 300) < 8


def test_parallel_edges_and_loops_are_drawn_distinctly(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b, a-b, a-a, b-c")
    settle(w)
    paths = w.canvas._edge_paths
    assert len(paths) == 4
    assert paths[0].boundingRect() != paths[1].boundingRect()  # las paralelas no se superponen


def test_direction_toggle_rewrites_the_text_and_weights_are_kept(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b:2, b-c")
    settle(w)
    w.directed_check.setChecked(True)
    assert w.text_edit.toPlainText() == "V = {a, b, c}\na->b:2, b->c" and w.canvas.graph.directed
    w.directed_check.setChecked(False)
    assert "a-b:2" in w.text_edit.toPlainText()


def test_new_edges_use_the_chosen_weight(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("V = {a, b}")
    settle(w)
    w.weighted_check.setChecked(True)
    w.weight_edit.setText("3")
    w.canvas.add_edge_between("a", "b")
    assert w.canvas.graph.edges[0].weight == Fraction(3) and "a-b:3" in w.text_edit.toPlainText()
    assert w.canvas.set_edge_weight(0, "5/2") and w.canvas.graph.edges[0].weight == Fraction(5, 2)
    assert not w.canvas.set_edge_weight(0, "tres")


def test_renaming_a_vertex_updates_edges_and_rejects_duplicates(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b, b-c")
    settle(w)
    assert w.canvas.rename_vertex("a", "x")
    assert "x-b" in w.text_edit.toPlainText()
    assert not w.canvas.rename_vertex("b", "c") and not w.canvas.rename_vertex("b", "no valido!")


# --- Análisis y resaltado ----------------------------------------------------------------------------------------------


def test_analysis_result_is_shown_and_highlighted_then_cleared_on_edit(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b, b-c, c-d, d-e, e-a")
    settle(w)
    pick(w, "bipartite")
    run(w)
    assert "NO es bipartito" in w.result.toPlainText()
    assert len(w.canvas.highlight.edge_colors) == 5  # el ciclo impar completo, en rojo
    w.canvas.add_vertex_at(QPointF(300, 300))
    assert not w.canvas.highlight.edge_colors  # un cambio en el grafo invalida el resaltado


def test_shortest_path_uses_default_start_and_reports_input_errors(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b:4, a-c:2, b-c:1")
    settle(w)
    pick(w, "dijkstra")
    w.target_edit.setText("b")
    run(w)
    assert w.start_edit.text() == "a" and "peso 3" in w.result.toPlainText()
    w.target_edit.setText("zzz")
    run(w)
    assert "no es un vértice" in w.result.toPlainText()


def test_analysis_availability_depends_on_direction(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b")
    settle(w)
    pick(w, "topological")
    run(w)
    assert "dirigidos" in w.result.toPlainText()
    w.directed_check.setChecked(True)
    w.text_edit.setPlainText("a->b, b->c, c->a")
    settle(w)
    run(w)
    assert "ciclo dirigido" in w.result.toPlainText()


def test_planarity_offers_a_drawing_without_crossings(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b,a-c,a-d,b-c,b-d,c-d")
    settle(w)
    pick(w, "planarity")
    run(w)
    assert "ES planar" in w.result.toPlainText() and w.suggested_btn.isEnabled()
    before = {v: (p.x(), p.y()) for v, p in w.canvas.positions.items()}
    w.suggested_btn.click()
    assert {v: (p.x(), p.y()) for v, p in w.canvas.positions.items()} != before


def test_isomorphism_reads_the_second_graph(make):
    w = make(GraphsWidget)
    w.text_edit.setPlainText("a-b, b-c, c-a")
    settle(w)
    pick(w, "isomorphism")
    w.other_edit.setPlainText("x-y, y-z, z-x")
    run(w)
    assert "SON isomorfos" in w.result.toPlainText()
    w.other_edit.setPlainText("x-y, y-z")
    run(w)
    assert "NO son isomorfos" in w.result.toPlainText()


def test_every_example_loads_and_every_analysis_runs_from_the_interface(make):
    w = make(GraphsWidget)
    for index in range(1, w.example_combo.count()):
        w.example_combo.setCurrentIndex(index)
        assert w.canvas.graph.n > 0 and "válido" in w.text_status.text()
    w.example_combo.setCurrentIndex(6)  # red ponderada
    for index in range(w.analysis_combo.count()):
        w.analysis_combo.setCurrentIndex(index)
        w.start_edit.setText("a")
        w.other_edit.setPlainText("a-b, b-c")
        run(w)
        text = w.result.toPlainText()
        assert text and "Error inesperado" not in text, w.analysis_combo.currentText()

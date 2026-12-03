"""
Piezas comunes de las pestañas de Matemática Discreta (conjuntos, funciones, relaciones).

* :class:`BackgroundRunner` ejecuta un cálculo (que puede usar SymPy y tardar unos
  segundos) en un hilo aparte para que la interfaz siga fluida; si el usuario lanza
  otro cálculo antes de que termine el anterior, el resultado viejo se descarta.
* :class:`ResultView` muestra demostraciones (``Proof`` / ``Report``) en HTML y los
  errores de entrada de forma comprensible.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtWidgets import QTextBrowser

from discrete.proof import Proof, Report

_BASE_STYLE = "<style>body{font-size:11pt;} li{margin-bottom:3px;} h3{margin-top:4px;}</style>"


class _Signals(QObject):
    done = Signal(object)
    failed = Signal(str)


class _Task(QRunnable):
    def __init__(self, fn: Callable, signals: _Signals):
        super().__init__()
        self._fn = fn
        self._signals = signals

    def run(self) -> None:
        try:
            result = self._fn()
        except ValueError as exc:  # errores de entrada de los módulos discrete (mensaje listo para el usuario)
            self._signals.failed.emit(str(exc))
        except RecursionError:
            self._signals.failed.emit("La expresión es demasiado compleja para analizarla.")
        except Exception as exc:  # noqa: BLE001  (un fallo inesperado nunca debe cerrar la aplicación)
            self._signals.failed.emit(f"Error inesperado ({type(exc).__name__}): {exc}")
        else:
            self._signals.done.emit(result)


class BackgroundRunner(QObject):
    """Un cálculo cada vez; los resultados de cálculos sustituidos se ignoran."""

    busy_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._generation = 0
        self._live: dict[int, tuple[_Task, _Signals]] = {}
        self.busy = False
        # Pool propio con varios hilos: un cálculo antiguo y lento (no se puede cancelar) no debe
        # impedir que arranque el nuevo, como pasaría con un pool global de un solo hilo.
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(4)

    def run(self, fn: Callable, on_done: Callable[[object], None], on_fail: Callable[[str], None]) -> None:
        self._generation += 1
        generation = self._generation
        signals = _Signals()
        task = _Task(fn, signals)
        self._live[generation] = (task, signals)

        def finish(handler, payload):
            self._live.pop(generation, None)
            if generation != self._generation:
                return  # llegó tarde: ya hay otro cálculo más reciente
            self._set_busy(False)
            handler(payload)

        signals.done.connect(lambda result: finish(on_done, result))
        signals.failed.connect(lambda message: finish(on_fail, message))
        self._set_busy(True)
        self._pool.start(task)

    def _set_busy(self, value: bool) -> None:
        if self.busy != value:
            self.busy = value
            self.busy_changed.emit(value)

    def wait_idle(self, timeout_ms: int = 30000) -> bool:
        """Solo para pruebas: espera a que termine el cálculo en curso."""

        from PySide6.QtCore import QCoreApplication

        import time

        deadline = time.monotonic() + timeout_ms / 1000
        while self.busy and time.monotonic() < deadline:
            QCoreApplication.processEvents()
            time.sleep(0.005)
        return not self.busy


def to_html(result) -> str:
    if isinstance(result, (Proof, Report)):
        return result.to_html()
    if isinstance(result, (list, tuple)):
        return "".join(to_html(r) for r in result)
    return str(result)


class ResultView(QTextBrowser):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setOpenLinks(False)
        self.setPlaceholderText("Aquí aparecerán los resultados, con cada paso justificado.")

    def show_result(self, result) -> None:
        self.setHtml(_BASE_STYLE + to_html(result))

    def show_error(self, message: str) -> None:
        from discrete.proof import esc

        self.setHtml(
            _BASE_STYLE + f"<p style='color:#b3261e'><b>No se pudo calcular.</b><br>{esc(message)}</p>"
        )

    def show_busy(self) -> None:
        self.setHtml(_BASE_STYLE + "<p style='color:#5f6368'><i>Calculando…</i></p>")

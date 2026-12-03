# LogicPad 0.8 — Teoría de grafos

Nuevo modo **Grafos** (botón 7 de la pantalla de inicio y *Ver ▸ Grafos*), que reutiliza la
filosofía de relaciones: cada respuesta de sí/no lleva un certificado comprobable y se distingue
entre *demostrado*, *refutado* e *inconcluso*.

> **Android:** esta versión sigue siendo solo de escritorio (Android continúa en la 0.5).

## Novedades
- **Tipos de grafo**: no dirigidos, dirigidos, ponderados y multigrafos (aristas paralelas y
  bucles).
- **Entrada por texto y con el ratón, sincronizadas**: `a-b, b-c:3, a->b, a-a, V = {…}`; editor
  visual con modos Mover / Vértice / Arista / Borrar, renombrar vértices y editar pesos con doble
  clic, aristas paralelas curvadas, bucles y flechas, y distribución en círculo o por resortes.
- **Básicos**: grados y lema del apretón de manos, matrices (adyacencia, incidencia, pesos) y
  potencias, componentes conexas y fuertes, puentes y puntos de corte, bipartito (ciclo impar
  como certificado) e isomorfismo (invariantes y biyección verificada).
- **Recorridos**: BFS, DFS (tiempos y clasificación de aristas), Dijkstra y Bellman–Ford (ciclos
  negativos), caminos y circuitos de Euler (Hierholzer), caminos y ciclos de Hamilton (con
  certificados de no existencia), orden topológico.
- **Árboles y recubrimiento**: ¿árbol o bosque?, código de Prüfer, Kruskal y Prim paso a paso,
  número de árboles recubridores (Kirchhoff).
- **Coloración, planaridad y emparejamientos**: número cromático (cotas y búsqueda exhaustiva),
  planaridad con el subgrafo de Kuratowski o un dibujo plano sin cruces, emparejamiento máximo
  con certificados de König y de Hall.
- Cada resultado se **resalta sobre el dibujo** (camino en verde, ciclo impar o Kuratowski en rojo,
  coloración, distancias, orden de un recorrido de Euler…).

## Dependencias
- **Nueva: NetworkX (≥ 3.0)**, solo para decidir la planaridad y obtener el subgrafo de Kuratowski.
  Es Python puro y funciona sin conexión. El resto de algoritmos están implementados en el proyecto.

## Pruebas
- **513 tests** (la 0.7 tenía 458), también con el asignador de memoria en modo estricto y desde un entorno virtual limpio con solo `requirements.txt`. Los
  algoritmos se contrastan con **fuerza bruta sobre grafos aleatorios** (puentes, puntos de corte,
  componentes fuertes, caminos mínimos frente a Floyd–Warshall, Euler, Hamilton, nº de árboles
  recubridores, número cromático, emparejamientos, isomorfismo) y los certificados se comprueban
  de verdad (p. ej. los dibujos planos no tienen aristas que se cruzan).

## Limitaciones conocidas
- Sin flujos máximos, conectividad de orden k ni diagramas de Hasse.
- Hamilton, coloración e isomorfismo tienen un límite de búsqueda (400 000 nodos): al alcanzarlo
  el resultado es «inconcluso». Emparejamiento no bipartito exacto hasta 20 vértices; recuento de
  árboles hasta 40 vértices; el grafo se limita a 300 vértices.
- El isomorfismo ignora los pesos. Emparejamientos solo de cardinal máximo.
- Sin deshacer en el editor visual y sin exportar el dibujo a imagen.
- No se ha contrastado con los ejercicios de la asignatura (no tengo el documento): conviene
  probar con ellos y avisar de lo que falle.

---

# LogicPad 0.7 — Matemática Discreta

Esta versión amplía LogicPad (solo la versión de escritorio) para trabajar el Tema 2 de
Matemática Discreta: **conjuntos, funciones y relaciones**, con demostraciones paso a paso
que distinguen siempre entre *demostrado*, *refutado* (con contraejemplo) e *inconcluso*.

> **Android:** esta versión no toca la aplicación Android (sigue en la 0.5, sin los modos
> nuevos). Tiene además el mismo error de precedencia de `-x^2` que aquí se corrige.

## Novedades

### Modo «Relaciones» (botón 6)
- **Relaciones finitas** (`A = {a, b, c}`, `R = {(a,a), (b,b), (c,c), (b,a)}`): reflexiva,
  irreflexiva, simétrica, antisimétrica, asimétrica, transitiva y total, comprobadas sobre los
  **pares reales** (no se infiere ninguno) con **contraejemplo concreto** cuando fallan; se
  distingue simetría de antisimetría y se señalan los casos por vacuidad. Equivalencia con clases,
  conjunto cociente y partición; órdenes parcial, total y estricto; matriz y grafo dirigido.
- **Relaciones por fórmula** (`Universo: ℝ`, `x R y ⇔ |x| = |y|`): propiedades por
  contraejemplo exacto, demostración algebraica o resultado **inconcluso**; nunca se toma una
  muestra de números por prueba. Universos ℝ, ℚ, ℤ, ℕ, ℤ⁺, productos (`ℝ × ℝ`), funciones y
  conjuntos finitos.
- **Clases de equivalencia** resolviendo la ecuación (p. ej. `a² − b² = a − b`: factoriza y obtiene
  `[5] = {−4, 5}`; clase genérica `{a, 1 − a}`).
- **Relaciones especiales**: divisibilidad (orden parcial en ℤ⁺; no antisimétrica en ℤ),
  congruencia módulo m (con la demostración de su equivalencia con la igualdad de restos y las
  clases de ℤ_m), relaciones sobre pares y entre funciones.

### Modo «Conjuntos» ampliado: pestaña «Álgebra y demostraciones»
- Conjuntos por extensión, vacíos, unitarios, **anidados**, con **pares ordenados**, rangos
  `{1..10}` y por condición `{x ∈ U | x mod 2 = 0}`; igualdad extensional; pertenencia ≠ inclusión.
- Unión, intersección, diferencia, diferencia simétrica, **complementario respecto de un universo
  explícito** (no se supone ninguno), producto cartesiano, conjunto de partes y cardinal, con
  límites para no bloquear la interfaz (se informa del cardinal y se muestra una muestra).
- Expresiones como **árbol**: `complemento(A ∪ (B ∩ C))`, `Aᶜ ∪ (B ∩ C)` y `Aᶜ ∩ (Bᶜ ∪ Cᶜ)` son
  distintas; el complemento de una expresión se dibuja con **una barra sobre toda la expresión**.
- **Demostración de igualdades e inclusiones** por leyes (cada paso verificado), por elementos
  arbitrarios, por tabla de pertenencia; contraejemplo concreto si es falsa; comprobación con los
  conjuntos definidos (que **no** se presenta como demostración).
- El diagrama de Venn y la calculadora de cardinales de la 0.6 siguen en su pestaña, sin cambios.

### Modo «Funciones» (botón 5)
- Definición (también **a trozos**), evaluación **paso a paso** con la elección del trozo,
  composición (`g ∘ f`, `f ∘ g`, `f ∘ f`, `g ∘ g`).
- Inyectividad, sobreyectividad y biyectividad con **dominio y codominio escritos por el usuario**
  (nunca supuestos): refutadas con contraejemplo exacto; demostradas con factorización, monotonía,
  imágenes (rangos de SymPy) o comprobación exhaustiva; inconclusas si no se puede decidir.
  Detecta funciones mal definidas y calcula la inversa de las biyectivas.

### Interfaz
- Los cálculos con SymPy se hacen **en segundo hilo**: la ventana sigue respondiendo y un
  resultado antiguo nunca pisa a uno más reciente. Errores de entrada con mensajes claros.
- Pantalla de inicio con los botones 5 y 6 y entradas en el menú *Ver*.
- Nuevos comandos: `\neq`, `\mid`, `\equiv`, `\iff`, `\cdot`, `\pi`.

## Corrección importante
- **`-x^2` y `-2^2` se evaluaban mal** (como (−x)² y 4). Ahora el signo menos liga menos que la
  potencia: `-x^2 = −(x²)`, `-2^2 = −4`. Afectaba a la pestaña «Expresiones y funciones».
- En fórmulas, nuevas facilidades: `|x|`, `a mod m`, `a ∣ b`, `a ≡ b (mod m)`, `⇔`, `x²`, `2x`.

## Dependencias y compatibilidad
- **Nueva dependencia: SymPy (≥ 1.12)** en `requirements.txt` (funciona sin conexión). Sin
  `eval()`: las fórmulas se interpretan con el analizador propio y solo después se pasan a SymPy.
- Los documentos `.logicpad` se abren sin cambios. Python 3.12+; Linux y Windows (probado en
  Linux; el proyecto no usa nada específico de plataforma).

## Pruebas
- **458 tests** de escritorio (la 0.6 tenía 315), todos en verde, ejecutados también varias veces
  con el asignador de memoria en modo estricto. Incluyen los casos pedidos (`|x| = |y|`;
  `a² − b² = a − b` con la clase de 5; propiedades de una relación finita a partir de sus pares;
  complementos con paréntesis), De Morgan, igualdades falsas, composición, funciones a trozos,
  divisibilidad, congruencias, relaciones sobre pares y entradas inválidas o indecidibles.

## Limitaciones conocidas (no resueltas)
- El documento de ejercicios 1–29 no estaba adjunto: la cobertura se ha guiado por el enunciado,
  no por los ejercicios concretos. Conviene probar con ellos y avisar de lo que falle.
- Todo lo simbólico depende de SymPy: ecuaciones o funciones que SymPy no resuelve dan resultados
  **inconclusos** (nunca falsos «demostrados»). Transitividad: se demuestra para ecuaciones y
  desigualdades `E(x,y) ⋈ 0`, sus conjunciones y lo deducible por lógica; con `≠` o disyunciones
  solo se refuta o queda inconclusa.
- Funciones: sin dominio ℚ; sobreyectividad en dominios enteros solo para funciones de un trozo;
  funciones a trozos con imágenes solapadas quedan inconclusas.
- Conjuntos: la búsqueda de leyes tiene un límite (algunas igualdades con △ se demuestran solo por
  elementos o por tabla); la tabla admite hasta 6 conjuntos; `𝒫` hasta 12 elementos y `×` hasta
  5000 pares; los conjuntos por condición requieren elementos numéricos.
- Relaciones entre funciones: solo con condiciones sobre valores en puntos concretos (`f(0) = g(0)`).
- El atajo `&` suelto sigue sin convertirse a `∧` en el campo de lógica (`&&` sí); en las
  fórmulas de relaciones y funciones `&` suelto sí se entiende como ∧.

---

# LogicPad 0.6

Esta versión añade el modo **Conjuntos**: diagramas de Venn y cálculo de conjuntos
con dos modos de trabajo, uno a partir de **cardinales** y otro a partir de los
**elementos** de los conjuntos.

> **Android:** la versión 0.6 es solo de escritorio. El modo «Conjuntos» todavía no
> existe en la aplicación Android, que sigue en la 0.5.

## Novedades

### Modo «Conjuntos» (botón 4 de la pantalla de inicio, o *Ver ▸ Conjuntos*)
- **Panel de datos** con dos secciones plegables:
  - **Cardinales:** `|U|`, `|A|`, `|B|`, `|C|`… y un botón «Añadir condición» para datos
    como `|A ∩ B| = 2` o `|A ∪ B| = 5`, sin llenar la pantalla de campos.
  - **Conjuntos:** definir con sus elementos (`A = {1, 2, 3}`), editar, renombrar, añadir
    y eliminar conjuntos, y definir el universo `U`.
- **Diagrama de Venn** (rectángulo del universo y círculos) para 1, 2 o 3 conjuntos. Cada
  región muestra su cardinal, sus elementos (modo B) o «?» con su rango cuando no se puede
  determinar. Los textos se colocan donde hay sitio y se recortan con «…» si no caben.
- **Interactividad:** haz clic en una región para ver a qué conjuntos pertenece, su
  expresión (`A ∩ B ∩ Cᶜ`), su cardinal y sus elementos. Un selector de operaciones resalta
  en ámbar la región correspondiente.
- **Operaciones:** unión, intersección, diferencia, complemento respecto de `U`,
  diferencia simétrica, y uniones e intersecciones de tres conjuntos; también combinaciones
  como `(A ∪ B) ∖ C`. Comandos nuevos `\triangle` (△) y `\complement` (ᶜ).

### Modo A · Cardinales
- Cada región es una variable entera no negativa y cada dato, una suma de regiones.
  **No se elige una solución arbitraria:** cada región queda **conocida**,
  **indeterminada** (se muestra el rango de valores posibles y qué datos ayudarían) o
  **incompatible** (se indica qué condiciones chocan entre sí).
- Con `|A| = 3`, `|B| = 4` y `|A ∩ B| = 2` se obtiene `|A ∪ B| = 5`, con la fórmula de
  inclusión–exclusión y los valores sustituidos. Con solo `|A|` y `|B|`, la intersección
  **no se inventa**: se muestra como indeterminada (entre 0 y 3).
- Se respeta el universo: ninguna región puede ser negativa ni la unión superar a `|U|`.

### Modo B · Conjuntos explícitos
- Los conjuntos se tratan matemáticamente: sin duplicados, `2` y `2.0` son el mismo número y
  `3` (número) y `"3"` (cadena) son elementos distintos.
- Los cardinales y las regiones se derivan de los elementos; los cardinales de los conjuntos
  definidos por elementos están bloqueados, así que no se puede introducir uno incompatible.
- Los elementos que no pertenecen al universo declarado se avisan, no se aceptan en silencio.

### Fiabilidad
- Los datos insuficientes o contradictorios se explican en un panel de avisos y nunca
  bloquean la aplicación. Las operaciones mal escritas o ambiguas (`A ∪ B ∖ C` sin
  paréntesis) se rechazan con un mensaje.
- El cálculo del modo A usa un símplex exacto propio (sin dependencias nuevas) y es exacto
  incluso con cardinales muy grandes (p. ej. 10⁹). Se contrasta en los tests con una
  enumeración por fuerza bruta.

## Cambios en lo existente
- Pantalla de inicio: nuevo botón «4. Conjuntos»; menú *Ver* con la entrada «Conjuntos».
- Diálogo «Acerca de»: muestra la versión desde `utils/version.py`.
- Selector de símbolos y ayuda: nuevas entradas `△` y `ᶜ` en la categoría Conjuntos.
- Nuevo conversor de escritura rápida solo para comandos en el campo de operaciones (`!`,
  `^`, `||` no se transforman allí).
- No hay dependencias nuevas, y las demás pestañas y modos no se han modificado.

## Compatibilidad
- Los documentos `.logicpad` se abren sin cambios.
- Funciona en Linux y en Windows (solo usa PySide6, que ya era la dependencia).

## Pruebas
- 315 tests de escritorio (había 225): motor de conjuntos sin Qt, el solver contrastado con
  fuerza bruta, la geometría del diagrama y la interfaz del modo (en modo sin pantalla).

## Limitaciones conocidas
- Solo condiciones de igualdad (`|expr| = n`); no hay desigualdades todavía.
- Máximo 3 conjuntos en la interfaz: con más, un diagrama de Venn clásico no es legible.
- En el modo B, mientras falte algún conjunto por definir no se calcula nada (se indica cuáles
  faltan).
- Sin arrastre de círculos, sin editor gráfico y sin exportar el diagrama como imagen.
- Donde una región es demasiado pequeña para sus elementos, el diagrama muestra solo el
  cardinal; la lista completa está en el panel de la región seleccionada.
- Sin versión Android del modo «Conjuntos».

## Próximos pasos
- Desigualdades en las condiciones, exportar el diagrama y llevar el modo a Android.

---

# LogicPad 0.5 — Notas de la versión

LogicPad deja de ser solo una calculadora de lógica proposicional: ahora
sirve también para **teoría de conjuntos, funciones y expresiones
matemáticas**, y tiene versión **Android** puesta al día con la de
escritorio.

## Novedades

### Escritura de símbolos (escritorio y Android)
- **Comandos estilo LaTeX** (sin ser un parser LaTeX): `\forall ∀`, `\exists ∃`,
  `\in ∈`, `\notin ∉`, `\cup ∪`, `\cap ∩`, `\subset ⊂`, `\subseteq ⊆`,
  `\supset ⊃`, `\supseteq ⊇`, `\setminus ∖`, `\emptyset ∅`, `\times ×`,
  `\to →`, `\mapsto ↦`, `\le ≤`, `\ge ≥`.
- **Desambiguación automática**: `\subset` y `\supset` son el principio de
  `\subseteq`/`\supseteq`, así que esperan a un delimitador (espacio,
  paréntesis…) para convertirse. Se calcula solo: añadir comandos nuevos no
  requiere tocar el motor.
- **Registro único de símbolos por categoría** (Lógica, Cuantificadores,
  Conjuntos, Relaciones y funciones), pensado para añadir álgebra, cálculo,
  etc. sin cambiar el núcleo.
- **Botón «Símbolos»** en el Editor (escritorio) y **barra táctil con
  categorías** (Android): insertan en la posición del cursor sin tocar el resto.
- `|` sigue siendo un carácter normal y `||` sigue siendo OR. Los atajos
  históricos (`! && || ^ -> <-> <=>`) no cambian y los documentos antiguos
  se abren igual.

### Expresiones y funciones (nueva pestaña de la Calculadora)
- Motor propio (`mathexpr`), **sin `eval()`**: números, variables, `+ - * / ^`,
  comparaciones, conectores lógicos, conjuntos (enumerados y por
  comprensión), `∈ ⊆ ∪ ∩ ∖ ×`, cuantificadores acotados y funciones.
- Sesión con historial: `f(x) = x^2 + 1` · `f(3)` → `10` ·
  `f(2) > f(1)` → `Verdadero` · `S = {1, 2, 3}` · `f(S)` → `{1, 4, 9}` ·
  `{x | x ∈ S, x > 1}` · `∀x ∈ S, x > 0`.
- En este campo `^` es potencia (en lógica proposicional sigue siendo ⊕) y se
  añaden `<=`→≤, `>=`→≥, `<>`→≠.
- Lo que no está implementado **falla con un mensaje claro** en vez de dar un
  resultado inventado.

### Android
- Proyecto Kotlin + Jetpack Compose con Editor, Calculadora (4 pestañas),
  LogicPad y la misma lógica que escritorio. Versión `0.5` (versionCode 5).

## Correcciones
- Cursor mal colocado tras convertir un comando con delimitador que no se
  consume (`\subset(A)` salía desordenado) — en Android y en el campo de línea
  de escritorio.
- `0^-1` lanzaba una excepción sin capturar, `(-8)^0.5` devolvía un número
  complejo y `9^9^9` colgaba la app: ahora dan un error claro. Los
  anidamientos absurdos de paréntesis también.
- En Android, el Intro ya no se «engulle» al convertir un comando, y solo se
  convierte lo tecleado (no al borrar ni pegar).

## Calidad
- Escritorio: **225 tests** (pytest), arranque y flujo de uso comprobados en
  modo headless.
- Android: **141 tests JUnit** del motor, compilados y ejecutados fuera de
  Gradle con un ejecutor que sustituye a JUnit.

## Limitaciones conocidas
- `f(x) = f(y)` a secas se interpreta como una definición (no se puede
  distinguir sintácticamente de una comparación); `f(x) = f(y) -> x = y` sí se
  reconoce como propiedad, pero las propiedades no se evalúan aún.
- Cuantificadores solo sobre un conjunto finito ya definido y con cuerpo;
  `∀x ∈ A` sola se reconoce pero no se evalúa.
- Funciones de un solo parámetro; sin comparaciones encadenadas (`a < b < c`);
  `↦` es solo un símbolo (aún no define funciones).
- Android: enteros `Long` (±9,2·10¹⁸) — si se desborda, error claro.
- Sin autocompletado de comandos mientras se escribe (los datos ya están).

## APK de Android — ⚠️ no incluido en esta entrega
El APK **no se ha podido compilar** en el entorno donde se desarrolló (sin
Android SDK ni acceso a los repositorios de Gradle/Google). El código del
motor está verificado, pero las pantallas (Compose) no se han compilado todavía:
la primera compilación real puede pedir algún ajuste menor.

Para generarlo:
1. Abre `logicpad-android/` en Android Studio (acepta generar el Gradle Wrapper).
2. Espera al *Gradle sync*.
3. `Build ▸ Build Bundle(s) / APK(s) ▸ Build APK(s)` →
   `app/build/outputs/apk/debug/app-debug.apk` (instalable para pruebas).
4. Para distribuir: `Build ▸ Generate Signed Bundle / APK` con tu propio keystore.

## Instalación (escritorio, Linux)
`./start.sh` (crea el entorno virtual, instala dependencias y lanza la app) o
manualmente: `python3 -m venv .venv && source .venv/bin/activate &&
pip install -r requirements.txt && python3 main.py`.

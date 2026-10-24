# Vyntrava / ENKI-CASO-001 — entrega técnica y comercial

## Alcance integrado

La extensión `src/workana/` registra observaciones por fuente, producto, identificador, variante, cantidad, moneda, precio unitario, total mostrado, disponibilidad, URL, fecha, estado, evidencia HTML y SHA-256. Es un tipo de evidencia comercial separado: no se convierte automáticamente en `Oferta` comparable del núcleo de Enki.

La configuración JSON habilita explícitamente fuentes y define selectores para `select`, radios, botones de color, cantidades y precios dinámicos. El adaptador `matrix` lee filas y totales de una matriz comercial. Cada interacción conserva el HTML de ese estado. Valores ausentes, moneda faltante, importes inconsistentes o DOM que no actualiza producen estados sin precio definitivo. `Desde` conserva el importe indicativo separado del precio definitivo. Stock queda `UNKNOWN` salvo indicación textual visible inequívoca.

SQLite guarda corridas distintas, identidades únicas dentro de una corrida y eventos de cambio en precio, stock y estado. Cada corrida exporta JSON, CSV y un informe por fuente; `latest.json` apunta a la última corrida. El bloqueo `.run.lock` evita solapamientos.

## Instalación y uso en la notebook Windows

Desde la raíz del repositorio, con Python 3.12 disponible en `uv`:

```powershell
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
& .\scripts\run_workana.ps1 -Config .\config\workana_sources.example.json -Output .\data\output\workana_cli_live
```

Para una fuente: `& .\scripts\run_workana.ps1 -Config .\config\workana_sources.example.json -Output .\data\output\workana_cli_live -Source identibasics`. También funciona `& .\.venv\Scripts\python.exe -m src.workana.cli --config config/workana_sources.example.json --output data/output/workana_cli_live`.

La notebook tiene Chrome instalado. Si se usa otra PC sin Chrome o Edge, Playwright requiere su navegador Chromium; no se instaló en esta entrega. El `pyproject.toml` heredado declara Python >=3.14, mientras la extensión y sus pruebas se ejecutaron con Python 3.12.14. No se cambió esa declaración del núcleo.

Para programar opcionalmente a las 09:00:

```powershell
& .\scripts\install_workana_task.ps1 -Config .\config\workana_sources.example.json -Output .\data\output\workana_cli_live -DailyAt 09:00
```

El script registra la tarea bajo el usuario actual; no se instaló ninguna tarea durante esta entrega. Antes de activarla conviene revisar los selectores, el permiso de cada fuente y la frecuencia permitida. Si queda `.run.lock` tras una interrupción, confirmar que no hay proceso activo y quitar solo ese archivo. Las corridas anteriores y su evidencia permanecen en el directorio de salida. Los informes por corrida muestran errores de cada fuente; los datos de las otras fuentes se conservan.

## Validación comercial real — 24 de octubre de 2026 (UTC)

La corrida reproducible `20261024T031250Z-44961722` está en `data/output/workana_cli_live/`: [informe](../data/output/workana_cli_live/20261024T031250Z-44961722.report.json), [observaciones JSON](../data/output/workana_cli_live/20261024T031250Z-44961722.json), [CSV](../data/output/workana_cli_live/20261024T031250Z-44961722.csv) y `history.sqlite`. Los HTML raw están en `evidence/<sha256>.html`; cada observación señala su archivo y hash. `data/output/` es local e ignorado por Git.

| Fuente | Evidencia observada | Resultado |
| --- | --- | --- |
| [Celavie, Top Deportivo](https://celavie.com.ar/shop/top-deportivo/) | SKU ART 7403; Chocolate M, Crema L, Negro M, Uva M y Vison M; cantidades 1, 2 y 3; precio publicado $13.000 ARS por unidad; totales mostrados $13.000, $26.000 y $39.000; stock visible: 40, 40, 42, 42 y 38 unidades respectivamente | 15 observaciones `EXACT`, `AVAILABLE`; no se infiere stock de colores/talles no mostrados en la matriz |
| [IdentiBasics, cotizador](https://www.identibasics.com/cotizar.html) | Remera y Buzo, talle L y color Negro; cantidades 3, 5 y 10 | 6 observaciones `INDICATIVE`, `UNKNOWN` stock; ninguna se declara precio definitivo |

Importes de IdentiBasics **rotulados “Desde” por el sitio**:

| Producto | Cantidad | Desde por unidad | Desde total |
| --- | ---: | ---: | ---: |
| Remera | 3 | $29.900 | $89.700 |
| Remera | 5 | $18.900 | $94.500 |
| Remera | 10 | $17.900 | $179.000 |
| Buzo | 3 | $49.900 | $149.700 |
| Buzo | 5 | $32.900 | $164.500 |
| Buzo | 10 | $30.900 | $309.000 |

La comprobación de acceso leyó `robots.txt` antes de Playwright en cada fuente: Celavie permitió la URL; IdentiBasics respondió 404 para `robots.txt`; ambas páginas respondieron HTTP 200. No hubo CAPTCHA, credenciales, evasión, carrito, formulario enviado, cotización solicitada ni compra. Una respuesta de bloqueo o prohibición en una corrida futura detiene esa fuente y queda como error.

## Verificación y límites

Las pruebas nuevas usan fixtures HTML reactivas de dos estructuras distintas, descuentos por volumen, selectores ocultos y dependientes, botones de color, matriz, importes ausentes/indicativos/inconsistentes, stock desconocido, robots, idempotencia, historial, cambios y E2E de CLI y PowerShell. Se ejecutaron ciclos RED–GREEN. La corrida final `python -m pytest -q` con Python 3.12.14 terminó con **1.392 pruebas aprobadas, 0 fallas**. El historial local conserva corridas de exploración previas a la corrida final; el informe citado es la referencia de entrega.

La muestra real es acotada. No prueba todos los colores, talles, cantidades, períodos, ni que IdentiBasics emita un precio contractual definitivo. El precio de Celavie no incluye IVA según su [ayuda comercial](https://celavie.com.ar/ayuda/); no se agregó IVA ni se convirtió moneda. La configuración comercial puede cambiar en los sitios y debe revisarse antes de interpretar nuevas corridas.

## Verificación adicional en esta notebook

Se ejecutó la CLI sobre ambas páginas públicas el 24 de octubre de 2026 a las 03:14 UTC. El [informe](../data/output/workana_real_notebook/20261024T031434Z-be65fece.report.json), [CSV](../data/output/workana_real_notebook/20261024T031434Z-be65fece.csv), [JSON](../data/output/workana_real_notebook/20261024T031434Z-be65fece.json), [SQLite](../data/output/workana_real_notebook/history.sqlite) y [control de acceso](../data/output/workana_real_notebook/access_conditions.json) están en `data/output/workana_real_notebook/`. Sus 21 filas coinciden con la muestra anterior: 15 `EXACT` de Celavie y seis `INDICATIVE` de IdentiBasics. Se comprobaron 21 filas correspondientes en SQLite y los 21 HTML asociados. En la misma carpeta hay capturas iniciales PNG y HTML. Los HTML por estado de la CLI están en `evidence/` y tienen SHA-256 en cada fila. Estos artefactos son locales e ignorados por Git.

La consulta directa de `robots.txt` de Celavie devolvió HTTP 200 y permitió la URL de producto. IdentiBasics devolvió HTTP 404 para `robots.txt`; la página del cotizador devolvió HTTP 200. No se observó CAPTCHA ni autenticación obligatoria. Si una fuente cambia sus reglas o bloquea las visitas, el monitor debe detener esa lectura y registrar el estado. No se hizo compra, carrito ni contacto.

La suite específica Workana pasó **22 de 22** pruebas con Python 3.12.14. Incluye fixtures Playwright y el ejecutor PowerShell. La suite completa del repositorio pasó **1392 de 1392** pruebas (`.venv/Scripts/python.exe -m pytest -q`, 224,63 segundos). `git diff --check` terminó con código 0; solo informó la conversión futura de LF a CRLF de `.gitignore`.

## MADRE y AHP+

`wsl --list --verbose` confirmó Ubuntu en WSL2. Se instaló Node Linux 22.16.0 bajo el usuario de Ubuntu, MADRE 1.0.5 y Codex CLI Linux 0.164.0. `madre doctor` sobre este worktree informó **Codex ready, signed-in (via ChatGPT)**, MADRE 1.0.5 y Ollama sin ejecutar. Los otros agentes no están instalados. `madre start --project /mnt/c/Users/johan/Documents/Proyectos/scraper_enki_workana --no-open` informó que la sala ya estaba abierta en `http://127.0.0.1:4317`; no se le enviaron tareas ni se permitió edición concurrente.

El archivo `.git` de este worktree contiene una ruta absoluta de Windows. `git` Linux no reconoce el worktree sin `GIT_DIR` y `GIT_WORK_TREE` apuntados a sus rutas `/mnt/c/...`; se verificó que `git rev-parse --show-toplevel` funciona con esas variables. Una comprobación completa de AHP+ bajo WSL con esas rutas se detuvo tras no producir salida durante dos minutos. Por eso la verificación estricta de AHP+ citada abajo corresponde al CLI de Windows. El adaptador Codex usa el paquete local mediante `node`, pero su comprobación efectiva dentro de una sesión MADRE queda pendiente.

AHP+ 1.4.2 quedó fijado en `package.json`. El `setup` de Windows creó `.ahp/` y el paquete local, pero su invocación anidada de `ahp` falló; se completó el adaptador con el CLI local mediante `adapter install codex . --apply`. `project check . --platform codex` informó doctor y verificación estricta `PASS`, disponibilidad local `READY` y transporte `BLOCKED/LOCAL_ONLY` por el worktree sin publicar. Los checkpoints reales `CHK-20261024-A1463C99` y `CHK-20261024-4FD3E409` registran respectivamente las 22 pruebas Workana y las 1392 pruebas completas. No se hizo push.

Superpowers estaba disponible y se consultaron `using-superpowers`, `brainstorming`, `writing-plans`, `test-driven-development`, `executing-plans`, `writing-good-tests` y `verification-before-completion`. Se aplicó ADEL mediante lectura brownfield, criterios de aceptación, pruebas RED–GREEN y verificación. El pedido explícito de reconstrucción integral autorizó continuar sin pausas de aprobación entre fases.

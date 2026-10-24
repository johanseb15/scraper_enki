# Vyntrava / ENKI-CASO-001: extensión de monitoreo comercial

## Propósito y límites

Monitorear precios publicados de competidores por producto, variante y cantidad, con evidencia raw, sin promover automáticamente las observaciones a `Oferta` comparable de Enki. No se agrega frontend, SaaS ni servicio externo. El núcleo de Enki conserva sus contratos.

## Diseño elegido

Módulo `src/workana/` con configuración JSON explícita por fuente, adquisición Playwright, observación tipada, SQLite e informes por corrida. Los adaptadores son perfiles de selectores CSS y acciones de opciones, radios y cantidad. Cada selección se vuelve a leer después de la interacción; precios ambiguos, `desde`, ausentes o inconsistentes quedan sin precio definitivo. Stock solo se afirma ante texto visible inequívoco.

Alternativas consideradas: adaptar el extractor HTML genérico existente (no ejecuta interacciones), o crear un scraper específico por tienda (difícil de mantener). Los perfiles configurables reutilizan Playwright y mantienen reglas de evidencia separadas del núcleo.

## Contratos

Identidad: fuente + identificador de producto + variante + cantidad. Cada corrida tiene ID propio; un índice único evita duplicados dentro de ella. Raw HTML y hash SHA-256 se guardan por estado observado. SQLite registra corridas, observaciones y eventos de cambio frente a la última observación anterior. JSON/CSV reflejan exactamente el mismo conjunto de observaciones. El CLI produce estados por fuente y permite seleccionar fuentes autorizadas. Bloqueo exclusivo impide solapamientos. Programación diaria es opcional y se entrega como script para Task Scheduler, nunca se instala sin pedido.

## Criterios de aceptación

- Dos tiendas fixture distintas producen variantes y cantidades correctas, incluso descuento por volumen.
- Datos ausentes o `desde` no generan precio definitivo; total y unitario incompatibles se rechazan.
- Stock desconocido permanece desconocido.
- Repetir una identidad en una corrida no duplica filas; corridas distintas conservan historial y cambios.
- Una CLI de Windows genera JSON, CSV, SQLite y evidencia; un E2E usa dos servidores locales.
- Sitios reales se consultan solo donde el acceso lo permite; fallos y bloqueos quedan documentados.

## Decisiones de implementación

Python 3.12 y dependencias mínimas pytest/Playwright para el módulo. El `pyproject.toml` heredado declara >=3.14 y no se modifica porque rige el núcleo. La extensión se ejecuta por ruta de módulo con el intérprete 3.12.

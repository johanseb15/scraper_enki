# Vyntrava Technologies — ENKI-CASO-001

## Informe ejecutivo de referencia comercial

**Fecha de observación:** 24 de octubre de 2026 (UTC). **Alcance:** lectura limitada de dos páginas públicas mediante Playwright de Windows, sin carrito, pedidos, formularios enviados ni contacto con los comercios.

Se obtuvieron **21 observaciones**: 15 precios exactos publicados de CELAVIE y seis importes indicativos «Desde» del cotizador de IdentiBasics. **Ambos comercios son referencias de mercado; no hay evidencia de que sean competidores confirmados del cliente Miguel.** Sus precios tampoco son una cotización para él.

| Fuente | Producto y variante observada | Cantidades | Precio unitario mostrado | Total mostrado | Disponibilidad |
| --- | --- | --- | ---: | ---: | --- |
| [CELAVIE](https://celavie.com.ar/shop/top-deportivo/) | Top Deportivo, SKU ART 7403; Chocolate M, Crema L, Negro M, Uva M y Vison M | 1, 2 y 3 por combinación | ARS 13.000 exacto | ARS 13.000, 26.000 y 39.000 | Stock visible por fila: 40, 40, 42, 42 y 38 unidades, respectivamente |

La ficha de CELAVIE muestra esos cinco pares color y talle en su matriz. No se atribuye disponibilidad a otros pares que la matriz no mostró. El precio publicado es mayorista y la [ayuda comercial de CELAVIE](https://celavie.com.ar/ayuda/) indica que no incluye IVA. El stock mostrado en la web puede requerir confirmación antes de una operación comercial.

| IdentiBasics, talle L y color Negro | Cantidad | «Desde» por unidad | «Desde» total calculado por la página |
| --- | ---: | ---: | ---: |
| Remera | 3 | ARS 29.900 | ARS 89.700 |
| Remera | 5 | ARS 18.900 | ARS 94.500 |
| Remera | 10 | ARS 17.900 | ARS 179.000 |
| Buzo | 3 | ARS 49.900 | ARS 149.700 |
| Buzo | 5 | ARS 32.900 | ARS 164.500 |
| Buzo | 10 | ARS 30.900 | ARS 309.000 |

El [cotizador de IdentiBasics](https://www.identibasics.com/cotizar.html) ofrecía talles S a 5XL y 11 colores. Solo se probaron las seis combinaciones de la tabla, todas en talle L y negro. «Desde» expresa un piso indicativo, **no** un precio definitivo ni una cotización confirmada; la página no verificó stock.

## Evidencia y límites

La corrida `20261024T031434Z-be65fece` produjo 21 filas en CSV, JSON y SQLite. Cada fila conserva URL, fecha, variante, cantidad, texto bruto de precio y stock, y SHA-256 del HTML de la observación normalizado como texto. Hay 12 hashes DOM únicos para 21 filas: algunos estados de CELAVIE comparten HTML serializado porque el valor dinámico del campo se mantiene como propiedad del navegador. La evidencia depurada se identifica por fuente, variante y cantidad para evitar colisiones. Los HTML completos permanecen solo en la notebook: contienen nonces y datos de sesión generados por los sitios y se excluyen del paquete compartible. El paquete comercial incluye evidencia depurada por fila, hashes de procedencia y un manifiesto de sus propios archivos.

La lectura no cubre todos los colores, talles ni períodos. Los importes pueden cambiar. Se recomienda revalidar los datos y confirmar el contexto competitivo antes de usarlos para una decisión del cliente.

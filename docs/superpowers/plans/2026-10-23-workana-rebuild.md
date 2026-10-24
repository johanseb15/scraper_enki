# Workana Rebuild Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task by task.

**Goal:** Entregar monitoreo comercial local con evidencia, historial y CLI Windows.

**Architecture:** Módulo aislado `src/workana` con modelos y validación, extractor Playwright, persistencia SQLite y orquestador CLI. No altera contratos de Enki.

**Tech Stack:** Python 3.12, Playwright, SQLite, pytest, JSON/CSV.

**Spec:** `docs/superpowers/specs/2026-10-23-workana-rebuild-design.md`

## Global Constraints

No bypass anti-bot. No envíos de formularios. Sin push ni componentes nuevos fuera de pytest/Playwright. Sin precios ni stock inferidos.

## Review Focus

Precio `desde`, moneda ausente, DOM que no actualiza tras cambio de cantidad, selección duplicada y corrida interrumpida deben tener estados explícitos y pruebas.

### Task 1: Modelo y extracción

**Files:** `src/workana/model.py`, `src/workana/extractor.py`, `tests/test_workana_extractor.py`, fixtures HTML.

- [x] RED: tests para precios definitivos, descuento, ausencia, inconsistencia, variantes y stock desconocido.
- [x] GREEN: implementar modelo, validación y lectura Playwright.
- [x] REFACTOR: separar parsing de interacción y volver a correr tests.

### Task 2: Historial y exportación

**Files:** `src/workana/storage.py`, `tests/test_workana_storage.py`.

- [x] RED: tests de idempotencia por corrida, preservación de corridas y eventos de cambio.
- [x] GREEN: tablas SQLite e informes CSV/JSON con raw hashes.
- [x] REFACTOR y verificar.

### Task 3: CLI y operación

**Files:** `src/workana/cli.py`, `scripts/run_workana.ps1`, `scripts/install_workana_task.ps1`, `tests/test_workana_cli.py`.

- [x] RED: E2E dos tiendas locales, filtrado y lock.
- [x] GREEN: orquestación y estados por fuente.
- [x] REFACTOR y verificar toda la suite posible.

### Task 4: Validación real e informe

**Files:** `config/workana_sources.example.json`, `docs/WORKANA-VYNTRAVA-ENTREGA.md`.

- [x] Verificar condiciones de acceso y ejecutar muestras acotadas permitidas.
- [x] Documentar evidencia, resultados, comandos, límites y estado de pruebas sin inventar datos.

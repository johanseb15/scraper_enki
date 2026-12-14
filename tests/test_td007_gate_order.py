from __future__ import annotations
import json
from pathlib import Path
import pytest
from src.aplicacion.enki_pricing_query_service import resolver_consulta_pricing

CORPUS = Path("data/language/real_query_corpus_v1.jsonl")
TD007_CASES = {"rq013","rq015","rq027","rq039","rq043"}

def _queries():
    rows = {}
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row["id"] in TD007_CASES:
                rows[row["id"]] = row["query_raw"]
    assert set(rows) == TD007_CASES
    return rows

@pytest.mark.parametrize("case_id", sorted(TD007_CASES))
def test_terminal_unsupported_precedes_clarification(case_id):
    result = resolver_consulta_pricing(_queries()[case_id], local_cohortes=(), remote_cohortes=())
    assert result.status == "UNSUPPORTED_QUERY"
    assert result.clarification_reason is None
    assert result.clarification_question is None

def test_actionable_missing_information_still_clarifies():
    result = resolver_consulta_pricing("cuánto cobrar por formatear una notebook?", local_cohortes=(), remote_cohortes=())
    assert result.status == "CLARIFICATION_REQUIRED"
    assert result.clarification_reason == "MISSING_PROVINCE"

def test_supported_query_is_not_forced_to_clarification():
    result = resolver_consulta_pricing("me quieren cobrar 35 lucas por soporte remoto, está bien?", local_cohortes=(), remote_cohortes=())
    assert result.status not in {"CLARIFICATION_REQUIRED", "UNSUPPORTED_QUERY"}

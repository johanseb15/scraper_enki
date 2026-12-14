"""Piloto sintético: una reseña de otra variante no valida el producto ofrecido."""

from src.aplicacion.semantic_economic_evidence_bridge import SemanticEconomicEvidenceBridge
from src.dominio.economic_evidence import EconomicEvidenceRecord
from src.dominio.semantic_knowledge import KnowledgeProvenance
from src.dominio.semantic_observation import (
    HardwareMeaning,
    HardwareMeaningKind,
    ObservationUnderstandingStatus,
    SemanticObservation,
    SemanticObservationRole,
)
from src.dominio.semantic_understanding import SemanticUnderstandingEnvelope


def test_resenas_de_4000_mah_no_validan_inflador_ofrecido_de_2000_mah():
    provenance = KnowledgeProvenance("TEST", "synthetic-review-pilot", "v1")

    def meaning(capacity: str | None) -> HardwareMeaning:
        return HardwareMeaning(
            source_expression=f"Inflador X {capacity or 'variante no identificada'}",
            meaning_kind=HardwareMeaningKind.SINGLE_COMPONENT_FAMILY,
            provenance=provenance,
            families=("INFLADOR",),
            variant_signals=(capacity,) if capacity else (),
            spec_signals=(capacity,) if capacity else (),
        )

    def record(evidence_id: str, capacity: str | None) -> EconomicEvidenceRecord:
        return EconomicEvidenceRecord(
            evidence_id=evidence_id,
            raw_expression=f"Reseña positiva del Inflador X {capacity or 'sin variante'}",
            semantic_role=SemanticObservationRole.HARDWARE_PRODUCT,
            understanding_status=ObservationUnderstandingStatus.CLASSIFIED_ONLY,
            market_scope="LOCAL_PRODUCT",
            provider="proveedor-inflador-x",
            province=None,
            canonical_service=None,
            matched_services=(),
            currency="ARS",
            price_value=None,
            price_scope="PER_UNIT",
            commercial_context="STANDARD",
            provenance=provenance,
            meaning=meaning(capacity),
        )

    target = SemanticObservation(
        observation_id="inflador-x-2000",
        raw_expression="Proveedor ofrece Inflador X de 2.000 mAh",
        semantic_role=SemanticObservationRole.HARDWARE_PRODUCT,
        market_scope="LOCAL_PRODUCT",
        source="ficha-sintetica",
        provider="proveedor-inflador-x",
        province=None,
        observation_provenance=provenance,
        interpretation_provenance=provenance,
    )
    reviews = [record(f"resena-4000-{i}", "4000 MAH") for i in range(10)]
    reviews += [record(f"resena-sin-variante-{i}", None) for i in range(5)]
    context = SemanticEconomicEvidenceBridge(
        [record("inflador-x-2000", "2000 MAH"), *reviews]
    ).resolve(
        SemanticUnderstandingEnvelope(
            target,
            ObservationUnderstandingStatus.CLASSIFIED_ONLY,
            meaning("2000 MAH"),
        )
    )

    assert sum(
        "HARDWARE_VARIANT_MISMATCH" in {reason.value for reason in item.reasons}
        for item in context.excluded_evidence
    ) == 10
    assert sum(
        "UNKNOWN_SEMANTICS" in {reason.value for reason in item.reasons}
        for item in context.excluded_evidence
        if item.evidence.evidence_id.startswith("resena-sin-variante-")
    ) == 5
    assert len(context.comparable_evidence) == 0
    assert context.review_validation_status == "EVIDENCIA_INSUFICIENTE"

"""Interfaz VLM y analizador determinista offline para hallazgos y evidencia posterior."""

from __future__ import annotations

from typing import Protocol

from aguila.domain.models import (
    AcousticClassification,
    ClosureVerificationResult,
    InspectionStepDefinition,
    PhotoQualityResult,
    VlmFindingEvaluation,
)


class VlmAnalyzer(Protocol):
    """Costura para alternar entre modo offline determinista y VLM serverless."""

    def evaluate_finding(
        self,
        step: InspectionStepDefinition,
        inspector_note: str,
        acoustic_classification: AcousticClassification | None,
        photo_quality: PhotoQualityResult | None,
    ) -> VlmFindingEvaluation:
        """Evalúa evidencia inicial de un paso de inspección."""

    def verify_closure(
        self,
        closure_note: str,
        photo_quality: PhotoQualityResult,
        has_before_photo: bool,
    ) -> ClosureVerificationResult:
        """Evalúa únicamente calidad técnica de foto posterior (no cierra observación)."""


class DeterministicOfflineAnalyzer:
    """Analizador local offline (<10 ms) que nunca cierra observaciones automáticamente."""

    def evaluate_finding(
        self,
        step: InspectionStepDefinition,
        inspector_note: str,
        acoustic_classification: AcousticClassification | None,
        photo_quality: PhotoQualityResult | None,
    ) -> VlmFindingEvaluation:
        """Consolida hallazgo con reglas transparentes sin inventar defectos ocultos."""
        if acoustic_classification == "HOLLOW_SUSPECTED":
            summary = (
                f"{step.title}: indicio acústico compatible con cerámica hueca "
                "(sujeto a confirmación del inspector)."
            )
            confirmed = True
            confidence = 0.8
        elif inspector_note.strip():
            summary = f"{step.title}: {inspector_note.strip()}"
            confirmed = True
            confidence = 0.72
        else:
            summary = f"{step.title}: observación registrada para revisión humana."
            confirmed = True
            confidence = 0.65

        limitations = (
            "Evaluación ejecutada en modo offline determinista (VLM_DRY_RUN=true). "
            "No se infieren defectos ocultos ni fallas eléctricas tras muro."
        )
        if photo_quality is not None and not photo_quality.is_acceptable:
            limitations += " Advertencia: foto inicial con calidad subóptima."

        return VlmFindingEvaluation(
            source="OFFLINE_DETERMINISTIC",
            defect_confirmed=confirmed,
            confidence=confidence,
            summary=summary,
            limitations_note=limitations,
        )

    def verify_closure(
        self,
        closure_note: str,
        photo_quality: PhotoQualityResult,
        has_before_photo: bool,
    ) -> ClosureVerificationResult:
        """Valida calidad de la foto posterior sin acreditar subsanación."""
        if not photo_quality.is_acceptable:
            return ClosureVerificationResult(
                source="OFFLINE_DETERMINISTIC",
                approved=False,
                confidence=0.35,
                notes=(
                    "Foto posterior con calidad insuficiente para revisión "
                    f"({'; '.join(photo_quality.issues)}). El hallazgo permanece pendiente."
                ),
            )
        comparison_note = (
            "Evidencia antes/después lista para revisión humana autorizada."
            if has_before_photo
            else "Sin foto previa; evidencia posterior nítida adjuntada para revisión humana."
        )
        detail = f" Nota: {closure_note.strip()}" if closure_note.strip() else ""
        return ClosureVerificationResult(
            source="OFFLINE_DETERMINISTIC",
            approved=True,
            confidence=0.82,
            notes=(
                "Foto posterior aceptada técnicamente. NO acredita cierre automático: "
                f"requiere decisión humana autorizada. {comparison_note}{detail}"
            ),
        )

"""Modelos tipados del dominio de inspección de terminaciones y contratos."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CaptureMode = Literal[
    "AUDIO_TAP_AND_PHOTO",
    "PHOTO_VLM",
    "GUIDED_PHYSICAL_AND_PHOTO",
]
Specialty = Literal[
    "REVESTIMIENTOS",
    "GASFITERIA_SELLOS",
    "ELECTRICIDAD",
    "MUEBLES_TERMINACIONES",
    "TERMINACIONES_GENERALES",
]
Severity = Literal["CRITICAL", "HIGH"]
ObservationStatus = Literal[
    "OPEN",
    "CLOSURE_SUBMITTED",
    "VERIFIED_CLOSED",
    "REJECTED_CLOSURE",
]
UnitHandoverStatus = Literal["READY_FOR_HANDOVER", "BLOCKED_FOR_HANDOVER"]
CertaintyLevel = Literal["BAJA", "MEDIA", "ALTA"]
RehireRecommendation = Literal[
    "RECONTRATAR",
    "CON_CONDICIONES",
    "NO_RECONTRATAR",
    "MUESTRA_INSUFICIENTE",
]
AcousticClassification = Literal[
    "HOLLOW_SUSPECTED",
    "SOLID_LIKELY",
    "INCONCLUSIVE_NOISE",
]
DeliveryStatus = Literal[
    "ALERT_SENT",
    "PENDING_DISPATCH",
    "DELIVERY_FAILED",
    "DELIVERY_UNCERTAIN",
    "EXPIRED_OFFLINE",
    "LOCAL_ONLY",
]


class ProtocolGlobals(BaseModel):
    """Parámetros globales de calidad de captura, evidencia y outbox."""

    model_config = ConfigDict(extra="forbid")

    max_snapshot_bytes: int = Field(gt=0)
    outbox_ttl_s: float = Field(gt=0.0)
    min_sharpness_laplacian: float = Field(ge=0.0)
    min_brightness: float = Field(ge=0.0, le=255.0)
    max_brightness: float = Field(ge=0.0, le=255.0)
    notified_channel_default: str = Field(min_length=1)


class InspectionStepDefinition(BaseModel):
    """Paso guiado individual basado en el Manual de Tolerancias CChC."""

    model_config = ConfigDict(extra="forbid")

    step_code: str = Field(min_length=1)
    title: str = Field(min_length=1)
    capture_mode: CaptureMode
    specialty: Specialty
    severity: Severity
    voice_prompt: str = Field(min_length=1)
    tolerance_ref: str = Field(min_length=1)
    remediation_template: str = Field(min_length=1)


class RoomProtocol(BaseModel):
    """Conjunto de pasos guiados para un recinto de la unidad."""

    model_config = ConfigDict(extra="forbid")

    room_name: str = Field(min_length=1)
    steps: list[InspectionStepDefinition] = Field(min_length=1)


class InspectionProtocolsConfig(BaseModel):
    """Configuración versionada de protocolos de inspección CChC."""

    model_config = ConfigDict(extra="forbid")

    protocol_version: str = Field(min_length=1)
    project_name: str = Field(min_length=1)
    globals: ProtocolGlobals
    rooms: dict[str, RoomProtocol]


class SubcontractorContract(BaseModel):
    """Contrato activo de un subcontratista de terminaciones."""

    model_config = ConfigDict(extra="forbid")

    subcontractor_id: str = Field(min_length=1)
    company_name: str = Field(min_length=1)
    contract_code: str = Field(min_length=1)
    specialties: list[Specialty] = Field(min_length=1)
    clause_ref: str = Field(min_length=1)
    sla_hours: int = Field(gt=0)
    retention_pct: float = Field(ge=0.0, le=100.0)
    payment_state_ref_clp: int = Field(ge=0)
    contact_channel: str = Field(min_length=1)


class ContractsConfig(BaseModel):
    """Configuración versionada de contratos activos de obra."""

    model_config = ConfigDict(extra="forbid")

    contracts_version: str = Field(min_length=1)
    contracts: list[SubcontractorContract] = Field(min_length=1)


class AcousticTapResult(BaseModel):
    """Resultado determinista del análisis FFT de golpe acústico en cerámica."""

    model_config = ConfigDict(extra="forbid")

    classification: AcousticClassification
    low_band_ratio: float = Field(ge=0.0, le=1.0)
    spectral_centroid_hz: float = Field(ge=0.0)
    rms_energy: float = Field(ge=0.0)
    duration_s: float = Field(ge=0.0)
    sample_rate_hz: int = Field(gt=0)
    confidence: float = Field(ge=0.0, le=1.0)
    guidance_message: str


class PhotoQualityResult(BaseModel):
    """Control de nitidez e iluminación on-device previo a sincronización VLM."""

    model_config = ConfigDict(extra="forbid")

    is_acceptable: bool
    sharpness_laplacian: float = Field(ge=0.0)
    mean_brightness: float = Field(ge=0.0, le=255.0)
    issues: list[str] = Field(default_factory=list)


class VlmFindingEvaluation(BaseModel):
    """Salida estructurada del analizador VLM (o fallback offline determinista)."""

    model_config = ConfigDict(extra="forbid")

    source: Literal["OFFLINE_DETERMINISTIC", "LIVE_VLM"]
    defect_confirmed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    limitations_note: str


class ClosureVerificationResult(BaseModel):
    """Resultado de verificación comparativa antes/después de cierre."""

    model_config = ConfigDict(extra="forbid")

    source: Literal["OFFLINE_DETERMINISTIC", "LIVE_VLM"]
    approved: bool
    confidence: float = Field(ge=0.0, le=1.0)
    notes: str


class ObservationRecord(BaseModel):
    """Registro trazable de observación de calidad cruzado con contrato."""

    model_config = ConfigDict(extra="forbid")

    observation_id: str
    unit_id: str
    room_code: str
    step_code: str
    specialty: Specialty
    subcontractor_id: str
    contract_code: str
    clause_ref: str
    sla_hours: int
    severity: Severity
    status: ObservationStatus
    summary: str
    recommended_action: str
    evidence_before_url: str = ""
    evidence_after_url: str = ""
    acoustic_classification: AcousticClassification | None = None
    inspector_note: str = ""
    closure_note: str = ""
    created_at: str
    closed_at: str | None = None
    delivery_status: DeliveryStatus = "LOCAL_ONLY"
    origin: Literal["FIELD_INSPECTION", "SEED_SYNTHETIC"] = "FIELD_INSPECTION"


class SubcontractorScorecard(BaseModel):
    """Índice auditable de recontratación con nivel de certeza según muestra N."""

    model_config = ConfigDict(extra="forbid")

    subcontractor_id: str
    company_name: str
    contract_code: str
    clause_ref: str
    sample_size_n: int
    total_observations: int
    open_observations: int
    open_critical_observations: int
    first_time_right_rate: float
    sla_compliance_rate: float
    recurrence_rate: float
    score: float
    certainty_level: CertaintyLevel
    recommendation: RehireRecommendation
    suggested_retention_clp: int
    retention_pct: float
    rationale: str


class UnitStatusSummary(BaseModel):
    """Estado de aptitud para entrega de una unidad/departamento."""

    model_config = ConfigDict(extra="forbid")

    unit_id: str
    handover_status: UnitHandoverStatus
    total_observations: int
    open_observations: int
    open_critical_observations: int
    blocking_observation_ids: list[str]


class ReceptionReport(BaseModel):
    """Acta consolidada de recepción, retenciones y recomendación de recontratación."""

    model_config = ConfigDict(extra="forbid")

    generated_at: str
    project_name: str
    protocol_version: str
    contracts_version: str
    unit_filter: str | None
    units: list[UnitStatusSummary]
    open_observations: list[ObservationRecord]
    scorecards: list[SubcontractorScorecard]
    total_suggested_retention_clp: int
    phase_2_drone_roadmap: list[str]

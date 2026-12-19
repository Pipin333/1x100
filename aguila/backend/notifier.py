"""Adaptadores de notificación y outbox transaccional con TTL anti-ráfaga."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Literal, Protocol

from aguila.backend.storage import AguilaV2Storage, OutboxItem
from aguila.domain.models import DeliveryStatus, ObservationRecord

DispatchOutcome = Literal[
    "PROVIDER_ACCEPTED",
    "OFFLINE_LOCAL",
    "FAILED",
    "TIMEOUT_UNCERTAIN",
]


@dataclass(frozen=True)
class NotificationResult:
    """Resultado observable del intento de entrega al subcontratista."""

    outcome: DispatchOutcome
    provider_message_id: str | None = None
    error: str | None = None
    latency_ms: float = 0.0


class NotificationChannel(Protocol):
    """Interfaz común para adaptadores simulados o reales."""

    def send_observation(self, obs: ObservationRecord) -> NotificationResult:
        """Envía orden de corrección con referencia contractual."""


class SimulatedTelegramChannel:
    """Adaptador local simulado (``DRY_RUN=true``) sin tráfico externo."""

    def __init__(
        self,
        mode: Literal["ok", "offline", "timeout_uncertain", "error"] = "ok",
    ) -> None:
        """Configura el escenario simulado."""
        self.mode = mode
        self.sent_ids: list[str] = []

    def send_observation(self, obs: ObservationRecord) -> NotificationResult:
        """Simula entrega sin contactar red externa."""
        t0 = time.monotonic()
        if self.mode == "offline":
            return NotificationResult(
                outcome="OFFLINE_LOCAL",
                error="Modo offline local activo.",
                latency_ms=(time.monotonic() - t0) * 1000.0,
            )
        if self.mode == "timeout_uncertain":
            return NotificationResult(
                outcome="TIMEOUT_UNCERTAIN",
                error="Timeout tras envío; resultado incierto en proveedor.",
                latency_ms=(time.monotonic() - t0) * 1000.0,
            )
        if self.mode == "error":
            return NotificationResult(
                outcome="FAILED",
                error="Error transitorio simulado del proveedor.",
                latency_ms=(time.monotonic() - t0) * 1000.0,
            )
        msg_id = f"sim_tg_{len(self.sent_ids) + 1:04d}"
        self.sent_ids.append(obs.observation_id)
        return NotificationResult(
            outcome="PROVIDER_ACCEPTED",
            provider_message_id=msg_id,
            latency_ms=(time.monotonic() - t0) * 1000.0,
        )


class TelegramHttpChannel:
    """Adaptador HTTP real protegido por salvaguardas ``dry_run`` y ``offline``."""

    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        dry_run: bool = True,
        offline_mode: bool = True,
    ) -> None:
        """Inicializa salvaguardas del canal real."""
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.dry_run = dry_run
        self.offline_mode = offline_mode

    def send_observation(self, obs: ObservationRecord) -> NotificationResult:
        """Bloquea tráfico real mientras no exista autorización explícita."""
        del obs
        if self.dry_run or self.offline_mode or not self.bot_token or not self.chat_id:
            return NotificationResult(
                outcome="OFFLINE_LOCAL",
                error="Telegram real deshabilitado (dry_run/offline o sin credenciales).",
            )
        return NotificationResult(
            outcome="FAILED",
            error="Envío real requiere autorización explícita del equipo.",
        )


class OutboxDispatcher:
    """Despacha trabajos persistentes respetando TTL de caducidad."""

    def __init__(
        self,
        storage: AguilaV2Storage,
        channel: NotificationChannel,
        offline_mode: bool = True,
    ) -> None:
        """Inicializa el despachador desacoplado de la captura en terreno."""
        self.storage = storage
        self.channel = channel
        self.offline_mode = offline_mode

    def dispatch_item(
        self,
        item: OutboxItem,
        now_epoch: float | None = None,
    ) -> DeliveryStatus:
        """Despacha un elemento individual del outbox."""
        current_epoch = now_epoch if now_epoch is not None else time.time()
        if current_epoch > item.expires_at_epoch:
            self.storage.update_outbox_result(
                observation_id=item.observation_id,
                outbox_status="EXPIRED_OFFLINE",
                delivery_status="EXPIRED_OFFLINE",
                last_error="TTL de notificación vencido; consolidado en acta.",
            )
            return "EXPIRED_OFFLINE"

        if self.offline_mode:
            self.storage.update_outbox_result(
                observation_id=item.observation_id,
                outbox_status="LOCAL_ONLY",
                delivery_status="LOCAL_ONLY",
                last_error="Modo offline activo; observación guardada localmente.",
            )
            return "LOCAL_ONLY"

        result = self.channel.send_observation(item.payload)
        if result.outcome == "PROVIDER_ACCEPTED" and isinstance(self.channel, SimulatedTelegramChannel):
            self.storage.update_outbox_result(
                observation_id=item.observation_id, outbox_status="SIMULATED",
                delivery_status="LOCAL_ONLY", latency_ms=result.latency_ms,
            )
            return "LOCAL_ONLY"
        if result.outcome == "PROVIDER_ACCEPTED":
            self.storage.update_outbox_result(
                observation_id=item.observation_id,
                outbox_status="PROVIDER_ACCEPTED",
                delivery_status="ALERT_SENT",
                provider_message_id=result.provider_message_id,
                latency_ms=result.latency_ms,
            )
            return "ALERT_SENT"

        if result.outcome == "TIMEOUT_UNCERTAIN":
            self.storage.update_outbox_result(
                observation_id=item.observation_id,
                outbox_status="DELIVERY_UNCERTAIN",
                delivery_status="DELIVERY_UNCERTAIN",
                last_error=result.error,
                latency_ms=result.latency_ms,
            )
            return "DELIVERY_UNCERTAIN"

        if result.outcome == "OFFLINE_LOCAL":
            self.storage.update_outbox_result(
                observation_id=item.observation_id,
                outbox_status="LOCAL_ONLY",
                delivery_status="LOCAL_ONLY",
                last_error=result.error,
                latency_ms=result.latency_ms,
            )
            return "LOCAL_ONLY"

        self.storage.update_outbox_result(
            observation_id=item.observation_id,
            outbox_status="DELIVERY_FAILED",
            delivery_status="DELIVERY_FAILED",
            last_error=result.error,
            latency_ms=result.latency_ms,
        )
        return "DELIVERY_FAILED"

    def flush_pending(self, now_epoch: float | None = None) -> dict[str, int]:
        """Procesa todos los elementos pendientes respetando TTL."""
        counts: dict[str, int] = {}
        for item in self.storage.list_pending_outbox():
            status = self.dispatch_item(item, now_epoch=now_epoch)
            counts[status] = counts.get(status, 0) + 1
        return counts

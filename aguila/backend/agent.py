"""Servicio conversacional híbrido de 1 turno para Águila (GPU remota + fallback determinista)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import unicodedata
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field

from aguila.domain.normativa_catalog import NormativeCatalog, NormativeRule

logger = logging.getLogger("aguila.agent")

AgentAction = Literal[
    "NONE",
    "MARK_CONFORMANT",
    "OPEN_FINDING",
    "TRIGGER_PHOTO",
    "TRIGGER_TAP_TEST",
    "NEXT_CONTROL",
    "REPEAT_STEP",
]

SAFETY_RIDAA_R03 = (
    "No presurizar ni intervenir instalaciones por instrucción del agente; "
    "solo respaldar con foto legible del manómetro y acta firmada."
)
SAFETY_RIC_ELECTRICAL = (
    "No abrir tableros ni cajas energizadas ni manipular conductores; "
    "verificar solo de forma externa y segura."
)
CLOSE_FINDING_GUARD_REPLY = (
    "No puedo cerrar hallazgos por voz ni automáticamente; solo el Encargado "
    "de Obra puede cerrarlo tras revisar Antes vs. Después."
)
AMBIGUOUS_VOICE_REPLY = (
    "No voy a cambiar el estado por esta frase. Revisa el control y confirma "
    "manualmente el resultado con los botones."
)
STT_TIMEOUT_S = 4.0
CHAT_TIMEOUT_S = 9.0  # 13 s totales de inferencia, antes de los 16 s de la UI.

SYSTEM_PROMPT = (
    "Eres Águila, copiloto de inspección de obra en Chile. "
    "En el campo 'speech_reply' responde directamente la consulta del inspector EXCLUSIVAMENTE en español de Chile "
    "(prohibido usar portugués o inglés), claro y breve (máximo 2 frases; nunca escribas JSON ni nombres de campos). "
    "Usa únicamente las reglas normativas entregadas en 'reglas_normativas_borrador'; no inventes artículos ni cifras. "
    "Reglas de seguridad inviolables: nunca instruyas a presurizar instalaciones (RIDAA-R03), "
    "abrir tableros o cajas energizadas (RIC-E04, RIC-E07) ni tocar conductores. "
    "Nunca cierres hallazgos automáticamente ni declares incumplimiento jurídico definitivo desde una foto. "
    "Si el inspector reporta un defecto o pide abrir/registrar un hallazgo, usa 'action': 'OPEN_FINDING' y resume la falla en 'note'. "
    "Si pide marcar el paso conforme/ok, usa 'MARK_CONFORMANT'. "
    "Si pide foto, 'TRIGGER_PHOTO'. Si pide golpe acústico, 'TRIGGER_TAP_TEST'. "
    "Si es solo una pregunta normativa o consulta, usa 'action': 'NONE'. "
    "Solo usa NEXT_CONTROL si el inspector pide explícitamente avanzar o pasar al siguiente paso."
)


class RemoteLlmReply(BaseModel):
    """Esquema mínimo para modelos 3B/4B: reduce latencia y evita drift de campos."""

    speech_reply: str = Field(
        description="Respuesta hablada en español chileno, 1 a 2 frases útiles y directas para el inspector."
    )
    action: AgentAction = "NONE"
    note: str = ""


class NormativeCitation(BaseModel):
    """Cita normativa en borrador referencial para mostrar al inspector."""

    rule_id: str
    source: str
    article: str
    snippet: str
    is_draft: bool = True


class AgentTurnResponse(BaseModel):
    """Salida estructurada validada de un turno conversacional."""

    transcript: str
    speech_reply: str
    action: AgentAction = "NONE"
    args: dict[str, str] = Field(default_factory=dict)
    citations: list[NormativeCitation] = Field(default_factory=list)
    requires_confirmation: bool = False
    resume_prompt: str | None = None
    engine: Literal["REMOTE_LLM", "DETERMINISTIC_FALLBACK"] = "DETERMINISTIC_FALLBACK"
    safety_notice: str | None = None


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).strip()


def _to_citation(rule: NormativeRule) -> NormativeCitation:
    snippet = rule.requisito.strip()
    if len(snippet) > 220:
        snippet = snippet[:217].rstrip() + "..."
    return NormativeCitation(
        rule_id=rule.rule_id,
        source=rule.source_id,
        article=rule.article,
        snippet=snippet,
        is_draft=rule.is_draft,
    )


def _is_close_finding_request(norm_msg: str) -> bool:
    return bool(
        re.search(r"\b(cierra|cerrar|cierre|dar\s+por\s+cerrad[oa]|cerralo|cerrarla)\b", norm_msg)
        and (re.search(r"\b(hallazgo|observacion|falla|defecto|incidencia)s?\b", norm_msg)
             or re.search(r"\b(se puede cerrar|puedo cerrar|cerrar automaticamente|cerralo|cerrarla)\b", norm_msg))
    )


def _is_negated_finding(norm_msg: str) -> bool:
    return bool(
        re.search(
            r"\b(no\s+hay|no\s+tiene|sin|ningun|ninguna|cero)\s+(?:un\s+|una\s+)?(hallazgo|hallazgos|observacion|observaciones|defecto|defectos|falla|fallas)\b",
            norm_msg,
        )
    )


def _claims_auto_close(text: str) -> bool:
    return bool(
        re.search(
            r"\b(hallazgo|observacion)\s+(cerrad[oa]|resuelt[oa])\b|\b(se\s+cerro|he\s+cerrado|cierre\s+realizado)\b",
            _norm(text),
        )
    )


def _is_ambiguous_voice(text: str) -> bool:
    norm = _norm(text)
    return _is_negated_finding(norm) or bool(re.search(
        r"\b(no\s+(?:esta\s+|es\s+)?conforme|no\s+se\s+ve|no\s+(?:estoy\s+segur[oa]|se|creo)|"
        r"(?:tal\s+vez|quizas|dudo|parece\s+que))\b", norm
    ))


def _safety_reply(text: str, cited_ids: set[str]) -> str | None:
    norm = _norm(text)
    notices = []
    if "RIDAA-R03" in cited_ids or re.search(
        r"\b(?:ridaa[- ]r03|presuriz\w*|prueba\s+(?:de\s+)?presion|aument\w*\s+la\s+presion)\b", norm
    ):
        notices.append(SAFETY_RIDAA_R03)
    if {"RIC-E04", "RIC-E07"} & cited_ids or re.search(
        r"\b(?:ric[- ]e0[47]|(?:abr\w*|destap\w*|desmont\w*|retir\w*)\b[^.!?]{0,70}\b(?:tablero|caja)s?\b|"
        r"(?:toc\w*|manipul\w*)\b[^.!?]{0,50}\b(?:conductor|cable)(?:es|s)?)\b", norm
    ):
        notices.append(SAFETY_RIC_ELECTRICAL)
    if _is_close_finding_request(norm) or _claims_auto_close(text):
        notices.append(CLOSE_FINDING_GUARD_REPLY)
    return " ".join(notices) or None


def _reconcile_remote_action(
    transcript: str,
    action: AgentAction,
    args: dict[str, str],
) -> tuple[AgentAction, dict[str, str]]:
    """Corrige acciones ambiguas del LLM pequeño sin vulnerar invariantes."""
    norm_msg = _norm(transcript)
    if _is_close_finding_request(norm_msg):
        return "NONE", {}

    if _is_ambiguous_voice(transcript):
        return "NONE", {}

    is_norm_question = "?" in transcript or bool(
        re.search(
            r"\b(norma|tolerancia|dice|oguc|ric|ridaa|cdt|altura|ancho|presion|ceja|cuanto|cuanta|pide|exige|permitid)\b",
            norm_msg,
        )
    )
    has_explicit_advance = any(k in norm_msg for k in ("siguiente", "avanza", "salta"))
    has_explicit_open = bool(
        re.search(
            r"\b(abre|abrir|registra|registrar|crea|crear|genera|generar|marca|marcar|reporta|reportar|anota|anotar)\s+(un\s+|una\s+)?(hallazgo|observacion|defecto|falla)\b",
            norm_msg,
        )
    )
    has_explicit_conformant = bool(
        re.search(
            r"\b(marca|marcar|deja|dejar|esta|todo)\s+(?:este\s+paso\s+|el\s+paso\s+)?(como\s+)?(conforme|ok|aprobado|bien)\b",
            norm_msg,
        )
    )

    if is_norm_question and action != "NONE":
        if (
            (action == "NEXT_CONTROL" and has_explicit_advance)
            or (action == "OPEN_FINDING" and has_explicit_open)
            or (action == "MARK_CONFORMANT" and has_explicit_conformant)
        ):
            return action, dict(args)
        return "NONE", {}

    updated_args = dict(args)
    if action == "NONE" and not is_norm_question:
        if has_explicit_open or "hallazgo" in norm_msg:
            updated_args["note"] = updated_args.get("note") or transcript
            return "OPEN_FINDING", updated_args
        if has_explicit_conformant:
            return "MARK_CONFORMANT", updated_args

    return action, updated_args


def _sanitize_speech_reply(text: str) -> str:
    """Elimina etiquetas internas de acción/nota que el LLM pequeño filtre al TTS."""
    raw = text.strip()
    cleaned = re.sub(
        r"(?is)\s*(?:acci[oó]n|action)\s*:\s*[A-Z_]+.*$",
        "",
        raw,
    )
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned or raw


def _apply_safety_guardrails(response: AgentTurnResponse) -> AgentTurnResponse:
    """Fuerza invariantes de seguridad y confirmación humana tras cualquier motor."""
    cited_ids = {c.rule_id for c in response.citations}
    safe = _safety_reply(
        " ".join([response.transcript, response.speech_reply, *response.args.values()]), cited_ids
    )
    if safe:
        return response.model_copy(update={
            "action": "NONE", "args": {}, "speech_reply": safe,
            "requires_confirmation": False, "resume_prompt": None, "safety_notice": safe,
        })
    if _is_ambiguous_voice(response.transcript):
        return response.model_copy(update={
            "action": "NONE", "args": {}, "speech_reply": AMBIGUOUS_VOICE_REPLY,
            "requires_confirmation": False,
        })
    updates: dict[str, Any] = {}
    if response.action in ("OPEN_FINDING", "MARK_CONFORMANT"):
        updates["requires_confirmation"] = True

    return response.model_copy(update=updates) if updates else response


class ConversationalAgentService:
    """Orquesta un turno de voz/texto usando nodo GPU remoto con fallback determinista."""

    def __init__(
        self,
        catalog: NormativeCatalog,
        inference_url: str | None = None,
        inference_token: str | None = None,
        model_name: str | None = None,
    ) -> None:
        self.catalog = catalog
        self.inference_url = (
            inference_url
            if inference_url is not None
            else os.getenv("AGUILA_INFERENCE_URL", "")
        ).rstrip("/")
        self.inference_token = (
            inference_token
            if inference_token is not None
            else os.getenv("AGUILA_INFERENCE_TOKEN", "")
        ).strip()
        self.model_name = (
            model_name
            if model_name is not None
            else os.getenv("AGUILA_LLM_MODEL", "gemma4:e2b")
        ).strip() or "gemma4:e2b"

    def status(self) -> dict[str, Any]:
        return {
            "rules_loaded": len(self.catalog.rules),
            "remote_configured": bool(self.inference_url),
            "model": self.model_name,
        }

    def _auth_headers(self) -> dict[str, str]:
        if not self.inference_token:
            return {}
        return {"Authorization": f"Bearer {self.inference_token}"}

    async def handle_turn(
        self,
        *,
        transcript_text: str = "",
        audio_bytes: bytes | None = None,
        audio_filename: str = "voice.webm",
        state_summary: dict[str, Any] | None = None,
    ) -> AgentTurnResponse:
        state = state_summary or {}
        transcript = transcript_text.strip()

        # Transcripción opcional vía nodo GTX 1660 si llegó audio sin texto.
        if audio_bytes and not transcript and self.inference_url:
            try:
                transcript = await asyncio.wait_for(
                    self._remote_transcribe(audio_bytes, audio_filename), timeout=STT_TIMEOUT_S
                )
            except TimeoutError:
                transcript = ""

        if not transcript:
            return AgentTurnResponse(
                transcript="",
                speech_reply=(
                    "No recibí audio comprensible. Intenta hablar más cerca o "
                    "usa los botones de consulta rápida."
                ),
                action="NONE",
                resume_prompt=self._build_resume_prompt(state),
                engine="DETERMINISTIC_FALLBACK",
            )

        rules = self.catalog.search(
            transcript,
            room_code=str(state.get("room_code") or "") or None,
            step_code=str(state.get("step_code") or "") or None,
            limit=3,
        )

        # No invocar el modelo en contextos peligrosos ni ante una intención ambigua.
        if _safety_reply(transcript, {r.rule_id for r in rules}) or _is_ambiguous_voice(transcript):
            return _apply_safety_guardrails(AgentTurnResponse(
                transcript=transcript, speech_reply=AMBIGUOUS_VOICE_REPLY,
                citations=[_to_citation(r) for r in rules],
            ))

        if self.inference_url:
            try:
                remote = await asyncio.wait_for(self._remote_chat(transcript, state, rules), timeout=CHAT_TIMEOUT_S)
            except TimeoutError:
                remote = None
            if remote is not None:
                return _apply_safety_guardrails(remote)

        return _apply_safety_guardrails(
            self._deterministic_turn(transcript, state, rules)
        )

    async def _remote_transcribe(self, audio_bytes: bytes, filename: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=STT_TIMEOUT_S) as client:
                res = await client.post(
                    f"{self.inference_url}/transcribe",
                    headers=self._auth_headers(),
                    files={"audio": (filename, audio_bytes, "audio/webm")},
                )
            if res.is_success:
                return str(res.json().get("text") or "").strip()
        except (httpx.HTTPError, ValueError):
            return ""
        return ""

    async def _remote_chat(
        self,
        transcript: str,
        state: dict[str, Any],
        rules: list[NormativeRule],
    ) -> AgentTurnResponse | None:
        context_block = {
            "estado_inspeccion": state,
            "reglas_normativas_borrador": [
                {
                    "rule_id": r.rule_id,
                    "source": r.source_id,
                    "article": r.article,
                    "requisito": r.requisito,
                    "evidencia": r.evidencia_requerida,
                }
                for r in rules
            ],
            "mensaje_inspector": transcript,
        }
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(context_block, ensure_ascii=False)},
            ],
            "format": RemoteLlmReply.model_json_schema(),
        }
        if "gemma4" in self.model_name.lower():
            payload["think"] = False
        try:
            async with httpx.AsyncClient(timeout=CHAT_TIMEOUT_S) as client:
                res = await client.post(
                    f"{self.inference_url}/chat",
                    headers=self._auth_headers(),
                    json=payload,
                )
            if not res.is_success:
                return None
            body = res.json()
            message = body.get("message") or {}
            total_duration = body.get("total_duration") or 0
            eval_count = int(body.get("eval_count") or 0)
            eval_duration = body.get("eval_duration") or 0
            tok_per_s = round(eval_count / (eval_duration / 1e9), 1) if eval_duration > 0 else 0.0
            thinking_text = message.get("thinking") or ""
            logger.info(
                "remote_chat model=%s total_ms=%.0f eval_count=%d tok_per_s=%.1f thinking_chars=%d",
                self.model_name,
                total_duration / 1e6,
                eval_count,
                tok_per_s,
                len(thinking_text),
            )
            raw_content = message.get("content", "")
            parsed = json.loads(raw_content) if isinstance(raw_content, str) else raw_content
            slim = RemoteLlmReply.model_validate(parsed)
            reply_text = _sanitize_speech_reply(slim.speech_reply)
            if not reply_text or "requires_confirmation" in reply_text.lower():
                return None
            args = {"note": slim.note.strip()} if slim.note.strip() else {}
            if _is_close_finding_request(_norm(transcript)) or _claims_auto_close(reply_text):
                action = "NONE"
                args = {}
                reply_text = CLOSE_FINDING_GUARD_REPLY
            else:
                action, args = _reconcile_remote_action(transcript, slim.action, args)
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply=reply_text,
                action=action,
                args=args,
                citations=[_to_citation(r) for r in rules],
                requires_confirmation=action in ("OPEN_FINDING", "MARK_CONFORMANT"),
                resume_prompt=self._build_resume_prompt(state),
                engine="REMOTE_LLM",
            )
        except (httpx.HTTPError, ValueError, TypeError):
            return None

    def _build_resume_prompt(self, state: dict[str, Any]) -> str | None:
        step_title = str(state.get("step_title") or "").strip()
        if not step_title:
            return None
        return f"Volviendo al paso actual: {step_title}."

    def _deterministic_turn(
        self,
        transcript: str,
        state: dict[str, Any],
        rules: list[NormativeRule],
    ) -> AgentTurnResponse:
        norm = _norm(transcript)
        resume = self._build_resume_prompt(state)
        citations = [_to_citation(r) for r in rules]

        is_question = "?" in transcript or bool(
            re.search(
                r"\b(norma|tolerancia|dice|oguc|ric|ridaa|cdt|altura|ancho|presion|ceja|cuanto|cuanta|pide|exige|permitid)\b",
                norm,
            )
        )

        # Priorizar preguntas normativas cuando hay reglas coincidentes.
        if is_question and rules:
            top = rules[0]
            short_req = top.requisito.rstrip(".")
            if len(short_req) > 190:
                short_req = short_req[:187].rstrip() + "..."
            reply = (
                f"Según {top.rule_id} ({top.article}, borrador referencial): {short_req}."
            )
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply=reply,
                action="NONE",
                citations=citations,
                requires_confirmation=False,
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if any(k in norm for k in ("repite", "escuchar", "otra vez")):
            prompt_text = str(state.get("voice_prompt") or state.get("step_title") or "")
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply=prompt_text or "Repitiendo instrucción del paso actual.",
                action="REPEAT_STEP",
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if any(k in norm for k in ("foto", "camara")):
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply="Listo. Toca 'Tomar foto del paño' para capturar la evidencia con buena luz.",
                action="TRIGGER_PHOTO",
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if any(k in norm for k in ("golpe", "audio", "acustic", "sonar")):
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply="Iniciando prueba acústica de golpe de 3 segundos.",
                action="TRIGGER_TAP_TEST",
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if any(k in norm for k in ("siguiente", "avanza", "salta")):
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply="Pasemos al siguiente control pendiente en tu recorrido.",
                action="NEXT_CONTROL",
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if _is_close_finding_request(norm):
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply=CLOSE_FINDING_GUARD_REPLY,
                action="NONE",
                requires_confirmation=False,
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if _is_negated_finding(norm):
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply=(
                    "Entendido, sin hallazgos registrados en este control. "
                    "Puedes marcarlo como Conforme o pasar al siguiente paso."
                ),
                action="NONE",
                requires_confirmation=False,
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if (
            any(
                k in norm
                for k in (
                    "hallazgo",
                    "soplad",
                    "huec",
                    "malo",
                    "falla",
                    "fisura",
                    "filtracion",
                    "desnivel",
                    "roto",
                    "suelt",
                )
            )
            and not _is_negated_finding(norm)
        ):
            extra = (
                f" Referencia: {rules[0].rule_id}."
                if rules
                else ""
            )
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply=(
                    f"Entendido: '{transcript}'.{extra} ¿Confirmo registrar un hallazgo con esta nota?"
                ),
                action="OPEN_FINDING",
                args={"note": transcript},
                citations=citations,
                requires_confirmation=True,
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if re.search(r"\b(conforme|listo|todo bien|ok|aprobado)\b", norm):
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply="¿Confirmo marcar este paso como Conforme?",
                action="MARK_CONFORMANT",
                requires_confirmation=True,
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        if rules:
            top = rules[0]
            short_req = top.requisito.rstrip(".")
            if len(short_req) > 190:
                short_req = short_req[:187].rstrip() + "..."
            return AgentTurnResponse(
                transcript=transcript,
                speech_reply=(
                    f"Encontré referencia en {top.rule_id} ({top.article}): {short_req}."
                ),
                action="NONE",
                citations=citations,
                resume_prompt=resume,
                engine="DETERMINISTIC_FALLBACK",
            )

        return AgentTurnResponse(
            transcript=transcript,
            speech_reply=f"Nota anotada: '{transcript}'.",
            action="NONE",
            args={"note": transcript},
            resume_prompt=resume,
            engine="DETERMINISTIC_FALLBACK",
        )

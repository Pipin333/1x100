"""Renderizador ejecutivo minimalista para Dashboard, HTML imprimible y Telegram."""

from __future__ import annotations

import base64
import html
import io
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from PIL import Image, ImageDraw, ImageFont, ImageOps

from aguila.domain.evidence import EvidenceVault
from aguila.domain.models import (
    ContractsConfig,
    ControlInstance,
    InspectionProtocolsConfig,
    InspectionReportVersion,
    ObservationRecord,
    UnitHandoverStatus,
)

EVIDENCE_JPG_RE = re.compile(r"^/api/v1/evidence/([A-Za-z0-9_-]{4,100})\.jpg$")

STATE_LABELS = {
    "CONFORMANT": "Conforme",
    "OBSERVED": "Con hallazgo",
    "PENDING": "Pendiente",
    "INCOMPLETE": "Falta evidencia",
    "DEFERRED": "Postergado",
    "NOT_APPLICABLE": "No aplica",
}

REVIEW_LABELS = {
    "PENDING_REVIEW": "Pendiente revisión",
    "UNDER_REMEDIATION": "En reparación",
    "CLOSURE_EVIDENCE_ATTACHED": "Cierre por validar",
    "CLOSED_BY_HUMAN": "Cerrado verificado",
    "REOPENED": "Reabierto",
}

ACOUSTIC_LABELS = {
    "HOLLOW_SUSPECTED": "Sonido hueco (ref.)",
    "SOLID_LIKELY": "Sonido firme (ref.)",
    "INCONCLUSIVE_NOISE": "Audio no concluyente",
}

LOCAL_COMP_LABELS = {
    "SIMILAR": "Sonido similar a referencia",
    "DIFFERENT": "Sonido distinto, revisar",
    "NO_REFERENCE": "Audio sin referencia",
}


@dataclass(frozen=True)
class RenderedReportCard:
    """Una tarjeta PNG y su pie de imagen para Telegram."""

    report_id: str
    card_png: bytes
    short_caption_html: str


def _santiago_tz():
    try:
        return ZoneInfo("America/Santiago")
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=-3))


def format_clt_datetime(iso_ts: str) -> str:
    """Formatea timestamp ISO en hora de Chile legible."""
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        local_dt = dt.astimezone(_santiago_tz())
        months = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
        return f"{local_dt.day:02d} {months[local_dt.month - 1]} {local_dt.year} · {local_dt.strftime('%H:%M')} CLT"
    except ValueError:
        return iso_ts


def _truncate(text: str, max_len: int) -> str:
    clean = " ".join(text.split())
    if len(clean) <= max_len:
        return clean
    return clean[: max(0, max_len - 1)].rstrip() + "…"


def _load_evidence_jpeg(vault: EvidenceVault | None, url: str | None) -> bytes | None:
    if vault is None or not url:
        return None
    match = EVIDENCE_JPG_RE.match(url.strip())
    if not match:
        return None
    try:
        target = vault.resolve_safe_path(match.group(1), ext="jpg")
        return target.read_bytes() if target.exists() else None
    except ValueError:
        return None


def _room_name(room_code: str, room_label: str | None, protocols: InspectionProtocolsConfig | None) -> str:
    if room_label:
        return room_label
    if protocols and room_code in protocols.rooms:
        return protocols.rooms[room_code].room_name
    return room_code.replace("_", " ").title()


def _step_title(step_code: str, room_code: str, protocols: InspectionProtocolsConfig | None) -> str:
    if protocols and room_code in protocols.rooms:
        for step in protocols.rooms[room_code].steps:
            if step.step_code == step_code:
                return step.title
    return step_code.replace("_", " ").title()


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    bg: str,
    fg: str,
    font: ImageFont.ImageFont | ImageFont.FreeTypeFont,
    border: str | None = None,
) -> int:
    x, y = xy
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 14, 7
    w = tw + pad_x * 2
    h = th + pad_y * 2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=bg, outline=border, width=1 if border else 0)
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, fill=fg, font=font)
    return w


def _fit_text(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont | ImageFont.FreeTypeFont, width: int,
) -> str:
    value = " ".join(str(text).split())
    if draw.textlength(value, font=font) <= width:
        return value
    value = value[:300]
    while value and draw.textlength(value.rstrip() + "…", font=font) > width:
        value = value[:-1]
    return value.rstrip() + "…"


def _ordered_observations(report: InspectionReportVersion, observations: list[ObservationRecord]) -> list[ObservationRecord]:
    rank = {
        item: index for index, item in enumerate(
            report.organization.ordered_observation_ids if report.organization else []
        )
    }
    return sorted(observations, key=lambda obs: (
        obs.status == "VERIFIED_CLOSED",
        obs.severity != "CRITICAL",
        rank.get(obs.observation_id, len(rank)),
        obs.created_at,
    ))


def _evidence_thumbnail(vault: EvidenceVault | None, obs: ObservationRecord) -> Image.Image | None:
    raw = _load_evidence_jpeg(vault, obs.evidence_before_url) or _load_evidence_jpeg(vault, obs.evidence_after_url)
    if not raw:
        return None
    try:
        with Image.open(io.BytesIO(raw), formats=["JPEG"]) as source:
            if source.width * source.height > 20_000_000:
                return None
            thumbnail = ImageOps.contain(source.convert("RGB"), (96, 84))
            return thumbnail
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def render_report_card_png(
    *,
    report: InspectionReportVersion,
    site_name: str,
    protocols: InspectionProtocolsConfig | None,
    observations: list[ObservationRecord],
    handover_status: UnitHandoverStatus,
    vault: EvidenceVault | None = None,
) -> bytes:
    """Tarjeta única vertical para leer desde el chat en un celular."""
    width, margin = 840, 30
    right = width - margin
    observations = _ordered_observations(report, observations)
    top_findings = observations[:2]
    pending = _ordered_omissions(report)
    top_pending = pending[:2]
    more_findings = len(observations) - len(top_findings)
    more_pending = len(pending) - len(top_pending)
    findings_height = len(top_findings) * 116 if top_findings else 56
    if more_findings:
        findings_height += 28
    pending_height = 42 + len(top_pending) * 54 + (28 if more_pending else 0) if top_pending else 0
    height = 518 + 42 + findings_height + pending_height + 62

    img = Image.new("RGB", (width, height), "#F3F1EB")
    draw = ImageDraw.Draw(img)
    ink, muted, line = "#18262E", "#53616A", "#DEDAD1"
    red, amber, green = "#A62A2A", "#95510D", "#236C43"
    font_brand = _load_font(22, bold=True)
    font_title = _load_font(44, bold=True)
    font_value = _load_font(41, bold=True)
    font_label = _load_font(22, bold=True)
    font_body = _load_font(21)
    font_small = _load_font(18)

    draw.rounded_rectangle([12, 12, width - 12, height - 12], radius=20, fill="#FFFFFF", outline=line, width=2)
    draw.rounded_rectangle([12, 12, width - 12, 183], radius=20, fill=ink)
    draw.rectangle([12, 160, width - 12, 183], fill=ink)
    draw.text((margin, 29), "ÁGUILA · INSPECCIÓN", font=font_brand, fill="#F6F5F0")
    version = f"v{report.version_no} · {'COMPLETA' if report.report_state == 'COMPLETE' else 'PARCIAL'}"
    version_width = int(draw.textlength(version, font=font_small)) + 28
    _draw_pill(draw, (right - version_width, 24), version, "#F0E4CF", "#533A20", font_small)
    draw.text((margin, 61), _fit_text(draw, report.unit_id, font_title, right - margin), font=font_title, fill="#FFFFFF")
    draw.text((margin, 116), _fit_text(draw, site_name, font_body, right - margin), font=font_body, fill="#DEDAD1")
    meta = f"{_truncate(report.inspector_id, 38)} · {format_clt_datetime(report.created_at)}"
    draw.text((margin, 148), _fit_text(draw, meta, font_small, right - margin), font=font_small, fill="#DEDAD1")

    is_blocked = handover_status == "BLOCKED_FOR_HANDOVER"
    if is_blocked:
        status, status_bg, status_fg = "ENTREGA BLOQUEADA · REVISIÓN HUMANA", "#FBE4E1", red
    elif report.report_state == "PARTIAL":
        status, status_bg, status_fg = "VISITA PARCIAL · REVISIÓN PENDIENTE", "#FBF0D9", amber
    else:
        status, status_bg, status_fg = "SIN BLOQUEOS CRÍTICOS · REVISAR", "#E4F1E7", green
    draw.rounded_rectangle([margin, 198, right, 244], radius=10, fill=status_bg)
    draw.text((margin + 14, 207), _fit_text(draw, status, font_label, right - margin - 28), font=font_label, fill=status_fg)

    m = report.metrics
    crit_open = sum(o.severity == "CRITICAL" and o.status != "VERIFIED_CLOSED" for o in observations)
    critical_detail = "1 crítico abierto" if crit_open == 1 else f"{crit_open} críticos abiertos"
    conformant = f"{m.conformant_c} / {m.evaluated_e}" if m.evaluated_e else "—"
    compliance = f"Cumplimiento {m.compliance_label}" if m.evaluated_e else "Sin base de cálculo"
    kpis = [
        ("CONTROLES EVALUADOS", f"{m.evaluated_e} / {m.applicable_a}", f"Completitud {m.completeness_label}", ink),
        ("CONFORMES", conformant, compliance, green if m.evaluated_e else muted),
        ("HALLAZGOS REGISTRADOS", str(len(observations)), critical_detail, red if crit_open else amber),
        ("CONTROLES PENDIENTES", str(m.pending_p), f"{m.not_applicable_na} no aplican", amber if m.pending_p else ink),
    ]
    gap = 12
    tile_width = (right - margin - gap) // 2
    for index, (label, value, detail, color) in enumerate(kpis):
        x = margin + (index % 2) * (tile_width + gap)
        y = 257 + (index // 2) * 105
        draw.rounded_rectangle([x, y, x + tile_width, y + 94], radius=12, fill="#F8F7F4", outline=line)
        draw.text((x + 13, y + 9), _fit_text(draw, label, font_small, tile_width - 26), font=font_small, fill=muted)
        draw.text((x + 13, y + 24), value, font=font_value, fill=color)
        draw.text((x + 13, y + 70), _fit_text(draw, detail, font_small, tile_width - 26), font=font_small, fill=muted)

    rooms = [room.label for room in report.plan.rooms] if report.plan else [
        _room_name(code, None, protocols) for code in report.room_codes
    ]
    scope = f"Recintos ({len(rooms)}): {', '.join(rooms)}"
    draw.text((margin, 472), _fit_text(draw, scope, font_body, right - margin), font=font_body, fill=muted)
    draw.line((margin, 504, right, 504), fill=line, width=2)

    y = 518
    draw.text((margin, y), f"Hallazgos prioritarios · {len(observations)}", font=font_label, fill=ink)
    y += 42
    if not top_findings:
        draw.text((margin, y + 10), "Sin hallazgos registrados en esta visita.", font=font_body, fill=muted)
        y += 56
    for obs in top_findings:
        color = red if obs.severity == "CRITICAL" else amber
        label = "CRÍTICO" if obs.severity == "CRITICAL" else "ALTO"
        if obs.status == "VERIFIED_CLOSED":
            label, color = "CERRADO", green
        flag = " · Evidencia por revisar" if obs.evidence_pending else ""
        draw.rounded_rectangle([margin, y, right, y + 104], radius=12, outline=line, fill="#FFFFFF")
        draw.rectangle([margin, y + 10, margin + 5, y + 94], fill=color)
        thumb = _evidence_thumbnail(vault, obs)
        text_right = right - 120 if thumb else right - 14
        text_width = text_right - (margin + 17)
        draw.text((margin + 17, y + 9), _fit_text(draw, label + flag, font_small, text_width), font=font_small, fill=color)
        item = _room_name(obs.room_code, obs.room_label, protocols) + " · " + _step_title(obs.step_code, obs.room_code, protocols)
        draw.text((margin + 17, y + 32), _fit_text(draw, item, font_label, text_width), font=font_label, fill=ink)
        note = obs.inspector_note or obs.summary or "Revisar el control con el encargado."
        draw.text((margin + 17, y + 65), _fit_text(draw, note, font_body, text_width), font=font_body, fill=muted)
        if thumb:
            tx = right - 108
            draw.rounded_rectangle([tx, y + 9, right - 9, y + 95], radius=8, fill="#F3F1EB")
            img.paste(thumb, (tx + (99 - thumb.width) // 2, y + 10 + (84 - thumb.height) // 2))
        y += 116
    if more_findings:
        draw.text((margin, y), f"+ {more_findings} hallazgo(s) en el informe completo", font=font_small, fill=muted)
        y += 28

    if top_pending:
        draw.text((margin, y), "Pendientes clave", font=font_label, fill=ink)
        y += 42
        for item in top_pending:
            room = _room_name(str(item.get("room_code", "")), str(item.get("room_label") or "") or None, protocols)
            title = str(item.get("title") or item.get("step_code") or "Control")
            draw.text((margin, y), _fit_text(draw, f"• {room} · {title}", font_body, right - margin), font=font_body, fill=ink)
            reason = str(item.get("reason") or "Pendiente de evaluación")
            for code, label in (("PHOTO", "foto"), ("AUDIO_TAP", "prueba acústica"), ("PHYSICAL_CONFIRM", "confirmación física")):
                reason = reason.replace(code, label)
            draw.text((margin + 18, y + 25), _fit_text(draw, reason, font_small, right - margin - 18), font=font_small, fill=muted)
            y += 54
        if more_pending:
            draw.text((margin, y), f"+ {more_pending} control(es) pendientes en Águila", font=font_small, fill=muted)
            y += 28

    draw.line((margin, y + 8, right, y + 8), fill=line, width=2)
    draw.text((margin, y + 22), _fit_text(draw, "Informe completo en Águila · validación humana obligatoria", font_small, right - margin), font=font_small, fill=muted)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _ordered_omissions(report: InspectionReportVersion) -> list[dict[str, object]]:
    if not report.organization:
        return report.omitted_controls
    rank = {item: index for index, item in enumerate(report.organization.ordered_pending_ids)}
    return sorted(report.omitted_controls, key=lambda item: rank.get(str(item.get("instance_id")), len(rank)))


def _compact_caption(report: InspectionReportVersion, observations: list[ObservationRecord]) -> str:
    m = report.metrics
    unit = html.escape(_truncate(report.unit_id, 62))
    state = "completa" if report.report_state == "COMPLETE" else "parcial"
    findings_label = "1 hallazgo" if len(observations) == 1 else f"{len(observations)} hallazgos"
    return (
        f"<b>Águila · {unit}</b> · v{report.version_no} ({state})\n"
        f"{m.evaluated_e}/{m.applicable_a} evaluados · {findings_label} · {m.pending_p} pendientes\n"
        "Detalle y evidencias en Águila."
    )


def render_executive_html_report(
    *,
    report: InspectionReportVersion,
    site_name: str,
    protocols: InspectionProtocolsConfig | None,
    contracts: ContractsConfig | None,
    controls: list[ControlInstance],
    observations: list[ObservationRecord],
    handover_status: UnitHandoverStatus,
    vault: EvidenceVault | None = None,
) -> bytes:
    """Genera informe HTML autocontenido minimalista (imprimible a PDF A4/Carta)."""
    esc = html.escape
    del contracts  # El cruce contractual verificado ya viene en ObservationRecord.
    observations = _ordered_observations(report, observations)
    clt_str = format_clt_datetime(report.created_at)
    m = report.metrics
    is_blocked = handover_status == "BLOCKED_FOR_HANDOVER"
    state_badge = "Informe completo" if report.report_state == "COMPLETE" else "Informe parcial"

    def _img_data_uri(url: str | None) -> str | None:
        raw = _load_evidence_jpeg(vault, url)
        if not raw:
            return None
        b64 = base64.b64encode(raw).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"

    control_rows: list[str] = []
    for ctrl in sorted(controls, key=lambda c: (c.room_index, c.room_code, c.step_order, c.step_code)):
        r_name = _room_name(ctrl.room_code, ctrl.room_label, protocols)
        st_label = STATE_LABELS.get(ctrl.control_state, ctrl.control_state)
        st_cls = {
            "CONFORMANT": "pill-ok",
            "OBSERVED": "pill-danger",
            "INCOMPLETE": "pill-warn",
            "DEFERRED": "pill-warn",
        }.get(ctrl.control_state, "pill-neutral")
        ev_text = ", ".join(ctrl.provided_evidence) if ctrl.provided_evidence else "—"
        detail_note = ctrl.na_reason or ctrl.deferred_reason or ""
        control_rows.append(
            "<tr>"
            f"<td><div class='cell-main'>{esc(r_name)}</div><div class='cell-sub'>{esc(ctrl.step_code)}</div></td>"
            f"<td><div class='cell-main'>{esc(ctrl.title)}</div>"
            + (f"<div class='cell-sub'>{esc(detail_note)}</div>" if detail_note else "")
            + "</td>"
            f"<td><span class='pill {st_cls}'>{esc(st_label)}</span></td>"
            f"<td class='mono'>{esc(ev_text)}</td>"
            "</tr>"
        )

    finding_cards: list[str] = []
    for obs in observations:
        r_name = _room_name(obs.room_code, obs.room_label, protocols)
        s_title = _step_title(obs.step_code, obs.room_code, protocols)
        sev_cls = "pill-danger" if obs.severity == "CRITICAL" else "pill-warn"
        sev_lbl = "Crítico" if obs.severity == "CRITICAL" else "Alto"
        rev_lbl = REVIEW_LABELS.get(obs.review_status, obs.review_status)
        before_uri = _img_data_uri(obs.evidence_before_url)
        after_uri = _img_data_uri(obs.evidence_after_url)
        acoustic_line = ""
        if obs.local_comparison:
            acoustic_line = (
                f"<div class='meta-line'><strong>Comparación acústica:</strong> "
                f"{esc(LOCAL_COMP_LABELS.get(obs.local_comparison, obs.local_comparison))}</div>"
            )
        elif obs.acoustic_classification:
            acoustic_line = (
                f"<div class='meta-line'><strong>Análisis acústico (ref.):</strong> "
                f"{esc(ACOUSTIC_LABELS.get(obs.acoustic_classification, obs.acoustic_classification))}</div>"
            )
        contract_line = ""
        if obs.contract_match_verified and obs.contract_code:
            contract_line = (
                f"<div class='contract-strip'><strong>Contrato:</strong> {esc(obs.contract_code)} · "
                f"{esc(obs.clause_ref)} · <strong>SLA:</strong> {obs.sla_hours} h</div>"
            )
        before_html = (
            f"<img src='{before_uri}' alt='{esc(r_name)} antes' />"
            if before_uri
            else "<div class='photo-empty'>Sin foto inicial</div>"
        )
        after_html = (
            f"<img src='{after_uri}' alt='{esc(r_name)} después' />"
            if after_uri
            else "<div class='photo-empty'>Sin foto de reparación</div>"
        )
        finding_cards.append(
            "<article class='finding-card'>"
            "<div class='finding-head'>"
            f"<div><div class='finding-title'>{esc(r_name)} · {esc(s_title)}</div>"
            f"<div class='cell-sub'>ID {esc(obs.observation_id)} · Creada {esc(format_clt_datetime(obs.created_at))}</div></div>"
            f"<div class='pills'><span class='pill {sev_cls}'>{sev_lbl}</span>"
            f"<span class='pill pill-neutral'>{esc(rev_lbl)}</span></div>"
            "</div>"
            f"<p class='finding-note'>{esc(obs.inspector_note or obs.summary)}</p>"
            f"{acoustic_line}"
            f"{contract_line}"
            "<div class='photo-pair'>"
            f"<figure><figcaption>Antes (terreno)</figcaption>{before_html}</figure>"
            f"<figure><figcaption>Después (reparación)</figcaption>{after_html}</figure>"
            "</div>"
            f"<div class='meta-line'><strong>Acción recomendada:</strong> {esc(obs.recommended_action)}</div>"
            "</article>"
        )

    plan_html = ""
    if report.plan:
        rooms_li = "".join(
            f"<li>{esc(r.label)} · Pág. {r.page} · {esc(_room_name(r.room_code, None, protocols))}</li>"
            for r in report.plan.rooms
        )
        plan_html = (
            "<section class='section'>"
            "<h2>Trazabilidad del plano PDF</h2>"
            f"<p class='cell-sub'>Archivo: <strong>{esc(report.plan.filename)}</strong> · Revisión {esc(report.plan.revision)} · "
            f"SHA-256 <span class='mono'>{esc(report.plan.sha256)}</span></p>"
            f"<ol class='plan-list'>{rooms_li}</ol>"
            "</section>"
        )

    omitted_html = ""
    if report.omitted_controls:
        items = "".join(
            f"<li><strong>{esc(str(o.get('title', o.get('step_code', ''))))}</strong> "
            f"({esc(_room_name(str(o.get('room_code', '')), o.get('room_label') and str(o.get('room_label')), protocols))}): "
            f"{esc(str(o.get('reason', '')))}</li>"
            for o in _ordered_omissions(report)
        )
        omitted_html = (
            "<section class='section'>"
            f"<h2>Controles pendientes o postergados ({len(report.omitted_controls)})</h2>"
            f"<ul class='omitted-list'>{items}</ul>"
            "</section>"
        )

    html_doc = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Informe {esc(report.unit_id)} v{report.version_no} · Águila</title>
<style>
  @page {{ size: A4; margin: 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    background: #f3f1eb;
    color: #11181e;
    line-height: 1.48;
    -webkit-font-smoothing: antialiased;
  }}
  .page {{
    max-width: 920px;
    margin: 24px auto;
    background: #ffffff;
    border: 1px solid #d5d0c5;
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 0 8px 28px rgba(17, 24, 30, 0.08);
  }}
  .top-stripe {{ height: 6px; background: #1c262e; }}
  .wrap {{ padding: 32px 36px; }}
  .header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    flex-wrap: wrap;
    border-bottom: 1px solid #e5e1d8;
    padding-bottom: 20px;
  }}
  .kicker {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #4b5563;
  }}
  h1 {{ margin: 4px 0 4px; font-size: 30px; letter-spacing: -0.02em; }}
  .subhead {{ color: #4b5563; font-size: 14px; }}
  .pills {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
  .pill {{
    display: inline-block;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    border: 1px solid transparent;
  }}
  .pill-ok {{ background: #dcfce7; color: #15803d; border-color: #86efac; }}
  .pill-warn {{ background: #fef3c7; color: #a16207; border-color: #fcd34d; }}
  .pill-danger {{ background: #fee2e2; color: #b91c1c; border-color: #fca5a5; }}
  .pill-neutral {{ background: #f3f1eb; color: #2e3842; border-color: #d5d0c5; }}
  .meta-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin: 20px 0;
    padding: 16px;
    background: #f8f7f4;
    border: 1px solid #e5e1d8;
    border-radius: 12px;
  }}
  .meta-lbl {{ font-size: 11px; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: 0.05em; }}
  .meta-val {{ font-size: 14px; font-weight: 700; color: #11181e; margin-top: 2px; word-break: break-word; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 24px;
  }}
  .kpi {{
    border: 1px solid #e5e1d8;
    border-radius: 12px;
    padding: 14px 16px;
    background: #ffffff;
  }}
  .kpi-num {{ font-size: 26px; font-weight: 800; font-variant-numeric: tabular-nums; margin: 4px 0; }}
  .kpi-sub {{ font-size: 12px; color: #4b5563; }}
  .bar-track {{ height: 5px; background: #e5e1d8; border-radius: 999px; margin-top: 10px; overflow: hidden; }}
  .bar-fill {{ height: 100%; background: #1c262e; }}
  .section {{ margin-top: 26px; }}
  .section h2 {{
    font-size: 15px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #2e3842;
    margin: 0 0 12px;
    padding-bottom: 6px;
    border-bottom: 1px solid #e5e1d8;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{
    text-align: left;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #6b7280;
    padding: 8px 10px;
    border-bottom: 1px solid #d5d0c5;
  }}
  td {{ padding: 10px; border-bottom: 1px solid #efece6; vertical-align: top; }}
  .cell-main {{ font-weight: 600; color: #11181e; }}
  .cell-sub {{ font-size: 12px; color: #4b5563; }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; }}
  .finding-card {{
    border: 1px solid #d5d0c5;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 14px;
    page-break-inside: avoid;
  }}
  .finding-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }}
  .finding-title {{ font-size: 15px; font-weight: 700; }}
  .finding-note {{ margin: 10px 0; font-size: 14px; }}
  .meta-line {{ font-size: 13px; color: #2e3842; margin-top: 6px; }}
  .contract-strip {{
    margin-top: 8px;
    padding: 8px 12px;
    background: #e5efea;
    border-left: 3px solid #24473b;
    border-radius: 6px;
    font-size: 13px;
  }}
  .photo-pair {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin: 12px 0;
  }}
  figure {{ margin: 0; }}
  figcaption {{ font-size: 11px; font-weight: 700; color: #4b5563; margin-bottom: 4px; text-transform: uppercase; }}
  figure img {{
    width: 100%;
    max-height: 240px;
    object-fit: cover;
    border-radius: 8px;
    border: 1px solid #d5d0c5;
  }}
  .photo-empty {{
    height: 150px;
    border: 1px dashed #d5d0c5;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #6b7280;
    font-size: 12px;
    background: #f8f7f4;
  }}
  .scope-box {{
    margin-top: 24px;
    padding: 14px 16px;
    background: #f8f7f4;
    border-left: 3px solid #1c262e;
    border-radius: 8px;
    font-size: 13px;
    color: #2e3842;
  }}
  .signoff {{
    margin-top: 20px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    padding-top: 16px;
    border-top: 1px solid #e5e1d8;
    font-size: 13px;
  }}
  .sign-line {{ margin-top: 32px; border-top: 1px solid #9c9689; padding-top: 6px; color: #4b5563; font-size: 12px; }}
  .plan-list, .omitted-list {{ margin: 8px 0 0 18px; padding: 0; font-size: 13px; }}
  .plan-list li, .omitted-list li {{ margin-bottom: 4px; }}
  @media (max-width: 720px) {{
    .wrap {{ padding: 20px; }}
    .meta-grid, .kpi-grid, .photo-pair, .signoff {{ grid-template-columns: 1fr; }}
  }}
  @media print {{
    body {{ background: #ffffff; }}
    .page {{ margin: 0; border: 0; box-shadow: none; border-radius: 0; max-width: none; }}
  }}
</style>
</head>
<body>
<main class="page">
  <div class="top-stripe"></div>
  <div class="wrap">
    <header class="header">
      <div>
        <div class="kicker">Águila · Control de Calidad y Terminaciones</div>
        <h1>{esc(report.unit_id)}</h1>
        <div class="subhead">{esc(site_name)} · Informe <span class="mono">{esc(report.report_id)}</span></div>
      </div>
      <div class="pills">
        <span class="pill {'pill-ok' if report.report_state == 'COMPLETE' else 'pill-warn'}">{esc(state_badge)} (v{report.version_no})</span>
        <span class="pill {'pill-danger' if is_blocked else 'pill-ok'}">{'Bloqueada para entrega' if is_blocked else 'Sin bloqueos críticos'}</span>
      </div>
    </header>

    <section class="meta-grid" aria-label="Trazabilidad de inspección">
      <div><div class="meta-lbl">Inspector</div><div class="meta-val">{esc(report.inspector_id)}</div></div>
      <div><div class="meta-lbl">Fecha de emisión</div><div class="meta-val">{esc(clt_str)}</div></div>
      <div><div class="meta-lbl">Encargado destinatario</div><div class="meta-val">{esc(report.recipient_name or 'Sin asignar')}</div></div>
      <div><div class="meta-lbl">Protocolo</div><div class="meta-val">v{esc(report.protocol_version)}</div></div>
    </section>

    <section class="kpi-grid" aria-label="Indicadores de visita">
      <div class="kpi">
        <div class="meta-lbl">Completitud</div>
        <div class="kpi-num">{esc(m.completeness_label)}</div>
        <div class="kpi-sub">{m.evaluated_e} / {m.applicable_a} aplicables</div>
        <div class="bar-track"><div class="bar-fill" style="width:{m.completeness_pct or 0}%"></div></div>
      </div>
      <div class="kpi">
        <div class="meta-lbl">Cumplimiento</div>
        <div class="kpi-num">{esc(m.compliance_label)}</div>
        <div class="kpi-sub">{m.conformant_c} conformes / {m.evaluated_e} evaluados</div>
        <div class="bar-track"><div class="bar-fill" style="width:{m.compliance_pct or 0}%;background:#15803d"></div></div>
      </div>
      <div class="kpi">
        <div class="meta-lbl">Hallazgos</div>
        <div class="kpi-num">{m.observed_o}</div>
        <div class="kpi-sub">{sum(1 for o in observations if o.severity == 'CRITICAL')} críticos en visita</div>
      </div>
      <div class="kpi">
        <div class="meta-lbl">Pendientes / No aplica</div>
        <div class="kpi-num">{m.pending_p} / {m.not_applicable_na}</div>
        <div class="kpi-sub">Fórmula exacta A = C + O + P</div>
      </div>
    </section>

    <section class="section">
      <h2>Controles evaluados en la visita ({len(controls)})</h2>
      <table>
        <thead><tr><th>Recinto</th><th>Control</th><th>Estado</th><th>Evidencia</th></tr></thead>
        <tbody>{''.join(control_rows) or '<tr><td colspan="4">Sin controles registrados.</td></tr>'}</tbody>
      </table>
    </section>

    <section class="section">
      <h2>Hallazgos y evidencia ({len(observations)})</h2>
      {f'<p class="cell-sub">Organización de prioridades: {esc(report.organization.agent_version or "Motor determinista local")}. Validación humana obligatoria.</p>' if report.organization else ''}
      {''.join(finding_cards) if finding_cards else "<p class='cell-sub'>No se registraron hallazgos en esta visita.</p>"}
    </section>

    {omitted_html}
    {plan_html}

    <div class="scope-box">
      <strong>Alcance y trazabilidad:</strong> {esc(report.scope_limitation_note)}
      <br />Ninguna fotografía o indicación automática cierra un hallazgo ni libera una unidad sin decisión humana autorizada.
    </div>

    <div class="signoff">
      <div><strong>Registrado en terreno por:</strong> {esc(report.inspector_id)}<div class="sign-line">Inspector · {esc(clt_str)}</div></div>
      <div><strong>Revisión y cierre por:</strong> {esc(report.recipient_name or 'Encargado de Obra')}<div class="sign-line">Firma / Validación humana de cierre</div></div>
    </div>
  </div>
</main>
</body>
</html>
"""
    return html_doc.encode("utf-8")


def report_html_filename(report: InspectionReportVersion) -> str:
    safe_unit = re.sub(r"[^A-Za-z0-9_-]+", "_", report.unit_id)
    return f"Informe_{safe_unit}_v{report.version_no}.html"


def build_report_card(
    *,
    report: InspectionReportVersion,
    site_name: str,
    protocols: InspectionProtocolsConfig | None,
    observations: list[ObservationRecord],
    handover_status: UnitHandoverStatus,
    vault: EvidenceVault | None = None,
) -> RenderedReportCard:
    """Renderiza solo la tarjeta que se enviará al chat."""
    return RenderedReportCard(
        report_id=report.report_id,
        card_png=render_report_card_png(
            report=report, site_name=site_name, protocols=protocols,
            observations=observations, handover_status=handover_status, vault=vault,
        ),
        short_caption_html=_compact_caption(report, observations),
    )

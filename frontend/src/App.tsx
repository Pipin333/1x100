import { useEffect, useMemo, useRef, useState } from "react";
import {
  enqueueOp,
  listOps,
  loadLocalSessions,
  loadPreload,
  saveLocalSession,
  savePreload,
  updateOpState,
} from "./lib/idb";
import { recordTap3Seconds, type TapCaptureResult } from "./lib/audioTap";
import { processAndCheckPhoto, type ClientPhotoCheck } from "./lib/photoCheck";
import { speakSpanish, stopSpeaking } from "./lib/voice";
import type {
  ControlInstance,
  Observation,
  ProtocolsPayload,
  QueuedOperation,
  ReportVersion,
  SessionSnapshot,
  SiteAssignment,
} from "./types";

type TabKey = "terreno" | "bandeja" | "futuro";

const DEFAULT_SITE_ID = "OBRA-LOS-CASTANOS";

function makeId(prefix: string): string {
  const rand = Math.random().toString(36).slice(2, 8);
  return `${prefix}_${Date.now().toString(36)}_${rand}`;
}

export default function App() {
  const [tab, setTab] = useState<TabKey>("terreno");
  const [online, setOnline] = useState<boolean>(navigator.onLine);
  const [protocols, setProtocols] = useState<ProtocolsPayload | null>(null);
  const [assignment, setAssignment] = useState<SiteAssignment | null>(null);
  const [preloadedAt, setPreloadedAt] = useState<string | null>(null);
  const [session, setSession] = useState<SessionSnapshot | null>(null);
  const [ops, setOps] = useState<QueuedOperation[]>([]);
  const [banner, setBanner] = useState<{ kind: "ok" | "warn" | "danger"; text: string } | null>(null);

  // Formulario nueva sesión
  const [unitId, setUnitId] = useState("DEPTO-402");
  const [inspectorId, setInspectorId] = useState("Felipe Riquelme");
  const [selectedRooms, setSelectedRooms] = useState<string[]>(["BANO_PRINCIPAL"]);

  // Captura paso activo
  const [inspectorText, setInspectorText] = useState("");
  const [reasonText, setReasonText] = useState("");
  const [physicalConfirmed, setPhysicalConfirmed] = useState(false);
  const [tapCapture, setTapCapture] = useState<TapCaptureResult | null>(null);
  const [photoCheck, setPhotoCheck] = useState<ClientPhotoCheck | null>(null);
  const [recording, setRecording] = useState(false);
  const [selectedInstanceId, setSelectedInstanceId] = useState<string | null>(null);
  const syncingRef = useRef(false);

  // Bandeja encargado y futuro
  const [inboxReports, setInboxReports] = useState<ReportVersion[]>([]);
  const [inboxPendingObs, setInboxPendingObs] = useState<Observation[]>([]);
  const [scorecards, setScorecards] = useState<Array<Record<string, unknown>>>([]);
  const [reviewNote, setReviewNote] = useState<Record<string, string>>({});

  const pendingOpsCount = useMemo(
    () => ops.filter((o) => o.sync_state !== "CONFIRMED").length,
    [ops]
  );

  async function refreshLocal() {
    const pre = await loadPreload();
    if (pre.protocols) setProtocols(pre.protocols);
    setAssignment(pre.assignment);
    setPreloadedAt(pre.preloadedAt);
    const localSessions = await loadLocalSessions();
    if (localSessions.length > 0 && !session) {
      localSessions.sort((a, b) => b.session.updated_at.localeCompare(a.session.updated_at));
      setSession(localSessions[0]);
    }
    setOps(await listOps());
  }

  async function prepareOffline() {
    try {
      const [pRes, aRes] = await Promise.all([
        fetch("/api/v1/protocols"),
        fetch(`/api/v1/sites/${DEFAULT_SITE_ID}/assignment`),
      ]);
      if (!pRes.ok) throw new Error("No se pudieron cargar protocolos.");
      const protoData = (await pRes.json()) as ProtocolsPayload;
      const assignData = await aRes.json();
      const siteAssign: SiteAssignment | null = assignData.assigned ? assignData.assignment : null;
      await savePreload(protoData, siteAssign);
      setProtocols(protoData);
      setAssignment(siteAssign);
      setPreloadedAt(new Date().toISOString());
      setBanner({
        kind: siteAssign ? "ok" : "warn",
        text: siteAssign
          ? `Listo para terreno sin señal (${protoData.protocol_version} · Encargado: ${siteAssign.manager_name}).`
          : "Protocolos cacheados. Falta asignar encargado de obra.",
      });
    } catch (err) {
      setBanner({ kind: "danger", text: `Sin conexión para precargar: ${(err as Error).message}` });
    }
  }

  async function syncOutbox() {
    if (syncingRef.current) return;
    if (!navigator.onLine) {
      setBanner({ kind: "warn", text: "Sigues sin señal. Las operaciones permanecen guardadas en el equipo." });
      return;
    }
    syncingRef.current = true;
    try {
      const queue = await listOps();
      let synced = 0;
      for (const op of queue) {
        if (op.sync_state === "CONFIRMED" || op.sync_state === "CONFLICT") continue;
        await updateOpState(op.op_id, "SYNCING");
        try {
          if (op.kind === "CREATE_SESSION") {
            const r = await fetch("/api/v1/sessions", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(op.payload),
            });
            if (!r.ok) throw new Error(`HTTP ${r.status}`);
            const snap = (await r.json()) as SessionSnapshot;
            await saveLocalSession(snap);
            setSession(snap);
            await updateOpState(op.op_id, "CONFIRMED");
            synced++;
          } else if (op.kind === "EVALUATE_CONTROL" && op.instance_id) {
            const fd = new FormData();
            fd.append("op_id", op.op_id);
            for (const [k, v] of Object.entries(op.payload)) {
              if (typeof v === "string") fd.append(k, v);
              else if (typeof v === "boolean") fd.append(k, v ? "true" : "false");
            }
            if (op.audio_blob) fd.append("audio", op.audio_blob, "tap.wav");
            if (op.photo_blob) fd.append("photo", op.photo_blob, "evidence.jpg");
            const r = await fetch(
              `/api/v1/sessions/${op.session_id}/controls/${op.instance_id}/evaluate`,
              { method: "POST", body: fd }
            );
            if (r.status === 409) {
              await updateOpState(op.op_id, "CONFLICT", "Mismo ID con contenido distinto.");
              continue;
            }
            if (!r.ok) throw new Error(`HTTP ${r.status}`);
            const resSnap = await fetch(`/api/v1/sessions/${op.session_id}`);
            if (resSnap.ok) {
              const snap = (await resSnap.json()) as SessionSnapshot;
              await saveLocalSession(snap);
              setSession(snap);
            }
            await updateOpState(op.op_id, "CONFIRMED");
            synced++;
          } else if (op.kind === "CREATE_REPORT") {
            const r = await fetch(`/api/v1/sessions/${op.session_id}/reports`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(op.payload),
            });
            if (!r.ok) throw new Error(`HTTP ${r.status}`);
            const resSnap = await fetch(`/api/v1/sessions/${op.session_id}`);
            if (resSnap.ok) {
              const snap = (await resSnap.json()) as SessionSnapshot;
              await saveLocalSession(snap);
              setSession(snap);
            }
            await updateOpState(op.op_id, "CONFIRMED");
            synced++;
          }
        } catch (err) {
          await updateOpState(op.op_id, "RECOVERABLE_ERROR", (err as Error).message);
        }
      }
      setOps(await listOps());
      if (synced > 0) {
        setBanner({ kind: "ok", text: `Sincronización completa: ${synced} operación(es) confirmada(s).` });
        loadInbox();
      }
    } finally {
      syncingRef.current = false;
    }
  }

  async function loadInbox() {
    if (!navigator.onLine) return;
    try {
      const r = await fetch("/api/v1/manager/inbox");
      if (!r.ok) return;
      const d = await r.json();
      setInboxReports(d.reports ?? []);
      setInboxPendingObs(d.pending_observations ?? []);
    } catch {
      // Silencioso si no hay servidor accesible.
    }
  }

  async function loadScorecards() {
    if (!navigator.onLine) return;
    try {
      const r = await fetch("/api/v1/subcontractors/scorecard");
      if (!r.ok) return;
      const d = await r.json();
      setScorecards(d.scorecards ?? []);
    } catch {
      // Silencioso si está offline.
    }
  }

  useEffect(() => {
    refreshLocal().then(() => {
      if (navigator.onLine) {
        prepareOffline();
        loadInbox();
        loadScorecards();
      }
    });
    const onOnline = () => {
      setOnline(true);
      syncOutbox();
    };
    const onOffline = () => setOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
      stopSpeaking();
    };
  }, []);

  async function startSession() {
    if (!protocols) {
      setBanner({ kind: "danger", text: "Primer arranque sin datos precargados. Conéctate y pulsa 'Preparar visita offline'." });
      return;
    }
    const sid = makeId("ses");
    const nowIso = new Date().toISOString();
    const controls: ControlInstance[] = [];
    for (const rcode of selectedRooms) {
      const room = protocols.rooms[rcode];
      if (!room) continue;
      for (const s of [...room.steps].sort((a, b) => a.order - b.order)) {
        controls.push({
          instance_id: `${sid}__${rcode}__${s.step_code}`,
          session_id: sid,
          room_code: rcode,
          step_code: s.step_code,
          step_order: s.order,
          title: s.title,
          capture_mode: s.capture_mode,
          required_evidence: s.required_evidence,
          specialty: s.specialty,
          severity: s.severity,
          voice_prompt: s.voice_prompt,
          tolerance_ref: s.tolerance_ref,
          remediation_template: s.remediation_template,
          is_applicable: true,
          na_reason: "",
          control_state: "PENDING",
          provided_evidence: [],
          evidence_urls: {},
          deferred_reason: "",
        });
      }
    }
    const snap: SessionSnapshot = {
      session: {
        session_id: sid,
        site_id: DEFAULT_SITE_ID,
        unit_id: unitId.trim().toUpperCase(),
        room_codes: selectedRooms,
        protocol_version: protocols.protocol_version,
        inspector_id: inspectorId.trim() || "inspector_terreno",
        status: "IN_PROGRESS",
        updated_at: nowIso,
      },
      site_assignment: assignment,
      recipient_warning: assignment ? null : "Falta asignar encargado",
      metrics: {
        applicable_a: controls.length,
        not_applicable_na: 0,
        conformant_c: 0,
        observed_o: 0,
        evaluated_e: 0,
        pending_p: controls.length,
        completeness_pct: controls.length > 0 ? 0 : null,
        completeness_label: controls.length > 0 ? "0,0%" : "Sin base de cálculo",
        compliance_pct: null,
        compliance_label: "Sin base de cálculo",
      },
      next_control: controls[0] ?? null,
      omitted_controls: [],
      controls,
      observations: [],
      reports: [],
    };
    await saveLocalSession(snap);
    await enqueueOp({
      op_id: makeId("op"),
      kind: "CREATE_SESSION",
      session_id: sid,
      payload: {
        session_id: sid,
        site_id: DEFAULT_SITE_ID,
        unit_id: snap.session.unit_id,
        room_codes: selectedRooms,
        inspector_id: snap.session.inspector_id,
      },
      captured_at_local: nowIso,
      sync_state: "PENDING",
    });
    setSession(snap);
    setOps(await listOps());
    setBanner({ kind: "ok", text: `Guardado en el equipo: sesión iniciada con ${controls.length} controles esperados.` });
    if (snap.next_control) speakSpanish(snap.next_control.voice_prompt);
    if (navigator.onLine) syncOutbox();
  }

  function recomputeLocal(controls: ControlInstance[]) {
    const na = controls.filter((c) => !c.is_applicable || c.control_state === "NOT_APPLICABLE").length;
    const app = controls.filter((c) => c.is_applicable && c.control_state !== "NOT_APPLICABLE");
    const a = app.length;
    const c = app.filter((x) => x.control_state === "CONFORMANT").length;
    const o = app.filter((x) => x.control_state === "OBSERVED").length;
    const e = c + o;
    const p = a - e;
    const comp = a > 0 ? Number(((100 * e) / a).toFixed(1)) : null;
    const ok = e > 0 ? Number(((100 * c) / e).toFixed(1)) : null;
    const omitted = app
      .filter((x) => x.control_state === "PENDING" || x.control_state === "INCOMPLETE" || x.control_state === "DEFERRED")
      .map((x) => ({
        instance_id: x.instance_id,
        room_code: x.room_code,
        step_code: x.step_code,
        title: x.title,
        control_state: x.control_state,
        reason: x.deferred_reason || (x.control_state === "INCOMPLETE" ? "Falta evidencia obligatoria." : "Sin ejecutar."),
      }));
    const next =
      app.find((x) => x.control_state === "PENDING") ||
      app.find((x) => x.control_state === "INCOMPLETE") ||
      app.find((x) => x.control_state === "DEFERRED") ||
      null;
    return {
      metrics: {
        applicable_a: a,
        not_applicable_na: na,
        conformant_c: c,
        observed_o: o,
        evaluated_e: e,
        pending_p: p,
        completeness_pct: comp,
        completeness_label: comp !== null ? `${comp.toFixed(1).replace(".", ",")}%` : "Sin base de cálculo",
        compliance_pct: ok,
        compliance_label: ok !== null ? `${ok.toFixed(1).replace(".", ",")}%` : "Sin base de cálculo",
      },
      omitted,
      next,
    };
  }

  async function submitControlAction(
    outcome: "CONFORMANT" | "OBSERVED" | "INCOMPLETE" | "DEFERRED" | "NOT_APPLICABLE"
  ) {
    if (!session || !activeCtrl) return;
    const ctrl = activeCtrl;
    const provided = new Set(ctrl.provided_evidence);
    if (tapCapture) provided.add("AUDIO_TAP");
    if (photoCheck?.isAcceptable) provided.add("PHOTO");
    if (physicalConfirmed) provided.add("PHYSICAL_CONFIRM");

    const missing = ctrl.required_evidence.filter((e) => !provided.has(e));
    let effective = outcome;
    let msg = "Guardado en el equipo.";

    if (outcome === "NOT_APPLICABLE" && !reasonText.trim()) {
      setBanner({ kind: "warn", text: "Indica el motivo para marcar el control como no aplicable." });
      return;
    }
    if ((outcome === "CONFORMANT" || outcome === "OBSERVED") && missing.length > 0) {
      effective = "INCOMPLETE";
      if (ctrl.step_code === "CERAMICA_ADHERENCIA" && provided.has("AUDIO_TAP") && missing.includes("PHOTO")) {
        msg = "Ya guardé el audio. Falta la foto del paño. ¿La tomamos ahora o dejamos este punto pendiente?";
      } else {
        msg = `Evidencia obligatoria faltante (${missing.join(", ")}). Guardado como Incompleto en el equipo.`;
      }
    }

    const updatedControls = session.controls.map((c) =>
      c.instance_id === ctrl.instance_id
        ? {
            ...c,
            is_applicable: outcome !== "NOT_APPLICABLE",
            na_reason: outcome === "NOT_APPLICABLE" ? reasonText.trim() : c.na_reason,
            control_state: effective,
            provided_evidence: Array.from(provided),
            deferred_reason: outcome === "DEFERRED" ? reasonText.trim() || "Postergado por inspector." : c.deferred_reason,
          }
        : c
    );
    const rec = recomputeLocal(updatedControls);
    const nowIso = new Date().toISOString();
    const updatedSnap: SessionSnapshot = {
      ...session,
      session: { ...session.session, updated_at: nowIso },
      controls: updatedControls,
      metrics: rec.metrics,
      next_control: rec.next,
      omitted_controls: rec.omitted,
    };

    await saveLocalSession(updatedSnap);
    await enqueueOp({
      op_id: makeId("op"),
      kind: "EVALUATE_CONTROL",
      session_id: session.session.session_id,
      instance_id: ctrl.instance_id,
      payload: {
        // Enviar la intención real del inspector para que el backend cree el hallazgo
        // aun si falta foto/texto, manteniendo el control como INCOMPLETE.
        outcome,
        inspector_text: inspectorText,
        reason: reasonText,
        actor_id: session.session.inspector_id,
        captured_at_local: nowIso,
        physical_confirmed: physicalConfirmed,
      },
      audio_blob: tapCapture?.wavBlob,
      photo_blob: photoCheck?.isAcceptable ? photoCheck.blob : undefined,
      captured_at_local: nowIso,
      sync_state: "PENDING",
    });

    setSession(updatedSnap);
    setSelectedInstanceId(null);
    setOps(await listOps());
    setTapCapture(null);
    setPhotoCheck(null);
    setInspectorText("");
    setReasonText("");
    setPhysicalConfirmed(false);
    setBanner({ kind: effective === "INCOMPLETE" ? "warn" : "ok", text: msg });
    if (rec.next) speakSpanish(rec.next.voice_prompt);
    if (navigator.onLine) syncOutbox();
  }

  async function requestReport() {
    if (!session) return;
    const nowIso = new Date().toISOString();
    await enqueueOp({
      op_id: makeId("op"),
      kind: "CREATE_REPORT",
      session_id: session.session.session_id,
      payload: { allow_partial: true, actor_id: session.session.inspector_id },
      captured_at_local: nowIso,
      sync_state: "PENDING",
    });
    setOps(await listOps());
    setBanner({
      kind: "ok",
      text: `Informe ${session.metrics.pending_p === 0 ? "COMPLETO" : "PARCIAL"} encolado para el encargado.`,
    });
    if (navigator.onLine) syncOutbox();
  }

  async function handleTapRecord() {
    setRecording(true);
    try {
      const res = await recordTap3Seconds();
      setTapCapture(res);
      setBanner({ kind: res.clipping ? "warn" : "ok", text: res.message });
    } catch (err) {
      setBanner({
        kind: "danger",
        text: `No se pudo grabar audio (${(err as Error).message}). Puedes registrar el resultado manualmente.`,
      });
    } finally {
      setRecording(false);
    }
  }

  async function handlePhotoPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const check = await processAndCheckPhoto(file);
      setPhotoCheck(check);
      if (!check.isAcceptable) {
        setBanner({
          kind: "warn",
          text: `Foto insuficiente: ${check.issues.join(", ")}. Repite la foto.`,
        });
      } else {
        setBanner({
          kind: "ok",
          text: `Foto válida (${Math.round(check.sizeBytes / 1024)} KB · nitidez ${check.sharpness}).`,
        });
      }
    } catch (err) {
      setBanner({ kind: "danger", text: `Error procesando foto: ${(err as Error).message}` });
    }
  }

  async function handleAttachClosurePhoto(obsId: string, e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const check = await processAndCheckPhoto(file);
      if (!check.isAcceptable) {
        setBanner({
          kind: "warn",
          text: `Foto posterior insuficiente (${check.issues.join(", ")}). Repite la foto.`,
        });
        return;
      }
      const fd = new FormData();
      fd.append("closure_note", (reviewNote[obsId] ?? "").trim() || "Foto posterior adjuntada.");
      fd.append("photo", check.blob, "after.jpg");
      const r = await fetch(`/api/v1/observations/${obsId}/close`, {
        method: "POST",
        body: fd,
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      setBanner({
        kind: "ok",
        text: "Foto posterior adjuntada. NO cierra automáticamente: requiere aprobación humana.",
      });
      loadInbox();
    } catch (err) {
      setBanner({ kind: "danger", text: `Error subiendo foto posterior: ${(err as Error).message}` });
    } finally {
      e.target.value = "";
    }
  }

  async function handleTogglePause() {
    if (!session) return;
    const isPaused = session.session.status === "PAUSED";
    const nextStatus = isPaused ? "IN_PROGRESS" : "PAUSED";
    const updatedSnap: SessionSnapshot = {
      ...session,
      session: { ...session.session, status: nextStatus, updated_at: new Date().toISOString() },
    };
    await saveLocalSession(updatedSnap);
    setSession(updatedSnap);
    if (navigator.onLine) {
      try {
        const endpoint = isPaused ? "resume" : "pause";
        const r = await fetch(`/api/v1/sessions/${session.session.session_id}/${endpoint}`, {
          method: "POST",
        });
        if (r.ok) {
          const snap = (await r.json()) as SessionSnapshot;
          await saveLocalSession(snap);
          setSession(snap);
        }
      } catch {
        // Estado preservado localmente en IndexedDB.
      }
    }
    setBanner({
      kind: isPaused ? "ok" : "warn",
      text: isPaused ? "Visita retomada desde el último estado guardado." : "Visita pausada y guardada en el equipo.",
    });
  }

  async function handleHumanReview(obsId: string, decision: "APPROVE_CLOSE" | "REOPEN") {
    const note = (reviewNote[obsId] ?? "").trim() || "Decisión registrada en bandeja.";
    try {
      const r = await fetch(`/api/v1/observations/${obsId}/review`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Actor-Role": "SITE_MANAGER",
        },
        body: JSON.stringify({
          decision,
          actor_id: assignment?.manager_name ?? "Encargado Obra",
          actor_role: "SITE_MANAGER",
          rationale: note,
        }),
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      setBanner({
        kind: "ok",
        text: decision === "APPROVE_CLOSE" ? "Cierre aprobado por humano." : "Observación reabierta.",
      });
      loadInbox();
    } catch (err) {
      setBanner({ kind: "danger", text: `Error registrando decisión: ${(err as Error).message}` });
    }
  }

  const activeCtrl = useMemo(() => {
    if (!session) return null;
    if (selectedInstanceId) {
      const picked = session.controls.find((c) => c.instance_id === selectedInstanceId);
      if (picked) return picked;
    }
    return session.next_control ?? null;
  }, [session, selectedInstanceId]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <h1>🦅 Águila 2.0</h1>
          <p>Copiloto de inspección en terreno · Equipo 1X100</p>
        </div>
        <div className="row">
          <span className={`pill ${online ? "ok" : "warn"}`}>
            {online ? "En línea" : "Sin señal (Offline)"}
          </span>
          <span className={`pill ${pendingOpsCount > 0 ? "info" : "ok"}`}>
            Cola: {pendingOpsCount}
          </span>
        </div>
      </header>

      <nav className="tabs">
        <button className={`tab ${tab === "terreno" ? "active" : ""}`} onClick={() => setTab("terreno")}>
          Terreno
        </button>
        <button
          className={`tab ${tab === "bandeja" ? "active" : ""}`}
          onClick={() => {
            setTab("bandeja");
            loadInbox();
          }}
        >
          Bandeja ({inboxPendingObs.length})
        </button>
        <button
          className={`tab ${tab === "futuro" ? "active" : ""}`}
          onClick={() => {
            setTab("futuro");
            loadScorecards();
          }}
        >
          Histórico
        </button>
      </nav>

      {banner && <div className={`banner ${banner.kind}`}>{banner.text}</div>}

      {tab === "terreno" && (
        <>
          <section className="card">
            <div className="row" style={{ justifyContent: "space-between" }}>
              <div>
                <strong>Preparación offline</strong>
                <div className="muted">
                  {preloadedAt
                    ? `Protocolo v${protocols?.protocol_version} cacheado`
                    : "Sin precarga local todavía"}
                </div>
              </div>
              <div className="row">
                <button className="btn" onClick={prepareOffline}>
                  Preparar visita offline
                </button>
                <button className="btn primary" onClick={syncOutbox} disabled={!online}>
                  Sincronizar ahora
                </button>
              </div>
            </div>
            {!assignment && (
              <div className="banner" style={{ marginTop: 10 }}>
                Falta asignar encargado de obra. Los avisos quedarán pendientes hasta asignarlo.
              </div>
            )}
          </section>

          {!session ? (
            <section className="card">
              <h2>Iniciar nueva visita guiada</h2>
              <div className="field">
                <label>Unidad / Departamento</label>
                <input value={unitId} onChange={(e) => setUnitId(e.target.value)} />
              </div>
              <div className="field">
                <label>Inspector</label>
                <input value={inspectorId} onChange={(e) => setInspectorId(e.target.value)} />
              </div>
              <div className="field">
                <label>Recintos incluidos</label>
                <div className="row">
                  {protocols &&
                    Object.entries(protocols.rooms).map(([code, room]) => {
                      const active = selectedRooms.includes(code);
                      return (
                        <button
                          key={code}
                          type="button"
                          className={`btn ${active ? "primary" : ""}`}
                          onClick={() =>
                            setSelectedRooms((prev) =>
                              prev.includes(code)
                                ? prev.filter((x) => x !== code)
                                : [...prev, code]
                            )
                          }
                        >
                          {room.room_name}
                        </button>
                      );
                    })}
                </div>
              </div>
              <button
                className="btn ok"
                onClick={startSession}
                disabled={selectedRooms.length === 0}
              >
                Iniciar visita y congelar alcance
              </button>
            </section>
          ) : (
            <>
              <section className="card">
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <div>
                    <strong>{session.session.unit_id}</strong> ·{" "}
                    <span className="muted">v{session.session.protocol_version}</span>
                  </div>
                  <div className="row">
                    <button className="btn warn" onClick={handleTogglePause}>
                      {session.session.status === "PAUSED" ? "Retomar visita" : "Pausar"}
                    </button>
                    <button className="btn" onClick={() => setSession(null)}>
                      Nueva visita
                    </button>
                  </div>
                </div>
                <div className="grid-metrics">
                  <div className="metric">
                    <div className="val">{session.metrics.applicable_a}</div>
                    <div className="lbl">Aplicables (A)</div>
                  </div>
                  <div className="metric">
                    <div className="val">{session.metrics.evaluated_e}</div>
                    <div className="lbl">Evaluados (E)</div>
                  </div>
                  <div className="metric">
                    <div className="val">{session.metrics.pending_p}</div>
                    <div className="lbl">Pendientes (P)</div>
                  </div>
                  <div className="metric">
                    <div className="val">{session.metrics.completeness_label}</div>
                    <div className="lbl">Completitud</div>
                  </div>
                  <div className="metric">
                    <div className="val">{session.metrics.compliance_label}</div>
                    <div className="lbl">Cumplimiento</div>
                  </div>
                  <div className="metric">
                    <div className="val">{session.metrics.not_applicable_na}</div>
                    <div className="lbl">No aplica</div>
                  </div>
                </div>
              </section>

              {activeCtrl ? (
                <section className="card">
                  <div className="row" style={{ justifyContent: "space-between" }}>
                    <span className={`pill ${activeCtrl.severity === "CRITICAL" ? "danger" : "warn"}`}>
                      {activeCtrl.severity}
                    </span>
                    <button
                      className="btn"
                      onClick={() => speakSpanish(activeCtrl.voice_prompt)}
                    >
                      Repetir por voz
                    </button>
                  </div>
                  <h2 style={{ marginTop: 8 }}>{activeCtrl.title}</h2>
                  <p>{activeCtrl.voice_prompt}</p>
                  <p className="muted">{activeCtrl.tolerance_ref}</p>
                  <p className="muted">
                    Evidencia exigida: {activeCtrl.required_evidence.join(", ")}
                  </p>

                  {activeCtrl.required_evidence.includes("AUDIO_TAP") && (
                    <div className="field">
                      <button
                        className="btn primary"
                        onClick={handleTapRecord}
                        disabled={recording}
                      >
                        {recording ? "Grabando 3s..." : "Grabar golpe cerámica (3s)"}
                      </button>
                      {tapCapture && <div className="muted" style={{ marginTop: 4 }}>{tapCapture.message}</div>}
                    </div>
                  )}

                  {activeCtrl.required_evidence.includes("PHYSICAL_CONFIRM") && (
                    <label className="row" style={{ marginBottom: 10 }}>
                      <input
                        type="checkbox"
                        style={{ width: "auto" }}
                        checked={physicalConfirmed}
                        onChange={(e) => setPhysicalConfirmed(e.target.checked)}
                      />
                      Confirmo que realicé la prueba física del diferencial
                    </label>
                  )}

                  <div className="field">
                    <label>Fotografía de evidencia</label>
                    <input
                      type="file"
                      accept="image/*"
                      capture="environment"
                      onChange={handlePhotoPick}
                    />
                    {photoCheck && (
                      <img src={photoCheck.previewUrl} alt="Vista previa" className="preview-img" />
                    )}
                  </div>

                  <div className="field">
                    <label>Observación del inspector</label>
                    <textarea
                      rows={2}
                      value={inspectorText}
                      onChange={(e) => setInspectorText(e.target.value)}
                      placeholder="Describe lo observado (confirmación humana)..."
                    />
                  </div>
                  <div className="field">
                    <label>Motivo (si postergas o marcas no aplicable)</label>
                    <input
                      value={reasonText}
                      onChange={(e) => setReasonText(e.target.value)}
                      placeholder="Ej. sin agua en red / recinto cerrado"
                    />
                  </div>

                  <div className="row">
                    <button className="btn ok" onClick={() => submitControlAction("CONFORMANT")}>
                      Conforme
                    </button>
                    <button className="btn danger" onClick={() => submitControlAction("OBSERVED")}>
                      Registrar hallazgo
                    </button>
                    <button className="btn warn" onClick={() => submitControlAction("DEFERRED")}>
                      Postergar
                    </button>
                    <button className="btn" onClick={() => submitControlAction("NOT_APPLICABLE")}>
                      No aplica
                    </button>
                  </div>
                </section>
              ) : (
                <section className="card">
                  <h2>Recorrido completado</h2>
                  <p className="muted">No quedan controles pendientes en el alcance.</p>
                </section>
              )}

              {session.omitted_controls.length > 0 && (
                <section className="card">
                  <h3>Controles omitidos / pendientes ({session.omitted_controls.length})</h3>
                  {session.omitted_controls.map((om) => (
                    <button
                      key={om.instance_id}
                      type="button"
                      className="list-item"
                      style={{ width: "100%", textAlign: "left", cursor: "pointer", color: "inherit" }}
                      onClick={() => {
                        setSelectedInstanceId(om.instance_id);
                        setBanner({ kind: "ok", text: `Retomando control: ${om.title}.` });
                      }}
                    >
                      <strong>{om.title}</strong> ({om.control_state})
                      <div className="muted">{om.reason} · Toca para retomar</div>
                    </button>
                  ))}
                </section>
              )}

              <section className="card">
                <button className="btn primary" onClick={requestReport}>
                  {session.metrics.pending_p === 0
                    ? "Enviar informe completo al encargado"
                    : "Enviar informe parcial al encargado"}
                </button>
              </section>
            </>
          )}
        </>
      )}

      {tab === "bandeja" && (
        <>
          {!assignment && (
            <div className="banner">Falta asignar encargado de obra.</div>
          )}
          <section className="card">
            <h2>Informes versionados</h2>
            {inboxReports.length === 0 ? (
              <p className="muted">Aún no hay informes sincronizados.</p>
            ) : (
              inboxReports.map((rep) => (
                <div key={rep.report_id} className="list-item">
                  <div className="row" style={{ justifyContent: "space-between" }}>
                    <strong>
                      {rep.unit_id} · v{rep.version_no} ({rep.report_state})
                    </strong>
                    <span className="pill info">{rep.delivery_status}</span>
                  </div>
                  <div className="muted">
                    Completitud: {rep.metrics.completeness_label} ({rep.metrics.evaluated_e}/{rep.metrics.applicable_a}) ·
                    Cumplimiento: {rep.metrics.compliance_label} ({rep.metrics.conformant_c}/{rep.metrics.evaluated_e})
                  </div>
                  {rep.recipient_warning && (
                    <div className="banner" style={{ marginTop: 6 }}>{rep.recipient_warning}</div>
                  )}
                </div>
              ))
            )}
          </section>

          <section className="card">
            <h2>Hallazgos pendientes de revisión humana</h2>
            <p className="muted">Una foto posterior o salida IA no cierra automáticamente el hallazgo.</p>
            {inboxPendingObs.length === 0 ? (
              <p className="muted">Sin hallazgos pendientes.</p>
            ) : (
              inboxPendingObs.map((obs) => (
                <div key={obs.observation_id} className="list-item">
                  <div className="row" style={{ justifyContent: "space-between" }}>
                    <strong>{obs.unit_id} · {obs.step_code}</strong>
                    <span className="pill warn">{obs.review_status}</span>
                  </div>
                  <div>{obs.inspector_note || obs.summary}</div>
                  {obs.acoustic_classification && (
                    <div className="muted">Indicio FFT (no vinculante): {obs.acoustic_classification}</div>
                  )}
                  {obs.contract_match_verified && (
                    <div className="muted">Ref. contrato (P1): {obs.contract_code} · {obs.clause_ref}</div>
                  )}
                  <div className="field" style={{ marginTop: 8 }}>
                    <label>Adjuntar foto posterior (no cierra automáticamente)</label>
                    <input
                      type="file"
                      accept="image/*"
                      capture="environment"
                      onChange={(e) => handleAttachClosurePhoto(obs.observation_id, e)}
                    />
                  </div>
                  <div className="field" style={{ marginTop: 8 }}>
                    <input
                      placeholder="Fundamento de decisión humana..."
                      value={reviewNote[obs.observation_id] ?? ""}
                      onChange={(e) =>
                        setReviewNote((p) => ({ ...p, [obs.observation_id]: e.target.value }))
                      }
                    />
                  </div>
                  <div className="row">
                    <button className="btn ok" onClick={() => handleHumanReview(obs.observation_id, "APPROVE_CLOSE")}>
                      Aprobar cierre (humano)
                    </button>
                    <button className="btn danger" onClick={() => handleHumanReview(obs.observation_id, "REOPEN")}>
                      Reabrir
                    </button>
                  </div>
                </div>
              ))
            )}
          </section>
        </>
      )}

      {tab === "futuro" && (
        <section className="card">
          <h2>Módulo futuro: desempeño histórico de contratistas</h2>
          <p className="muted">
            Conservado fuera del recorrido P0. No automatiza vetos, pagos ni liberaciones.
            FTR/SLA/Reincidencia no miden completitud contractual por sí solos.
          </p>
          {scorecards.map((sc) => (
            <div key={String(sc.subcontractor_id)} className="list-item">
              <strong>{String(sc.company_name)}</strong> · N={String(sc.sample_size_n)} ·{" "}
              <span className="pill info">{String(sc.certainty_level)}</span>{" "}
              <span className="pill">{String(sc.recommendation)}</span>
              <div className="muted">Score calidad: {String(sc.score)}/100</div>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

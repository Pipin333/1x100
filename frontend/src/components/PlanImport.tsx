import { useEffect, useRef, useState } from "react";
import { FileUp, Plus, Sparkles, Trash2, Play } from "lucide-react";
import type { PlanSource } from "../lib/readPlan";
import type { DraftRoom, InspectionPlan } from "../lib/planRooms";
import type { ProtocolsPayload } from "../types";
import "./plan.css";

function Sheet({source, page}: {source: PlanSource; page: number}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [failed,setFailed] = useState(false);
  useEffect(() => {
    let disposed = false;
    let cancel: (() => void) | undefined;
    setFailed(false);
    source.document.getPage(page).then(async sheet => {
      const element = canvas.current;
      if (!element || disposed) return;
      const initial = sheet.getViewport({scale:1});
      const viewport = sheet.getViewport({scale:1280 / Math.max(initial.width,initial.height)});
      element.width = viewport.width;
      element.height = viewport.height;
      const task = sheet.render({canvas:element, viewport});
      cancel = () => task.cancel();
      await task.promise;
    }).catch(() => { if (!disposed) setFailed(true); });
    return () => { disposed = true; cancel?.(); };
  }, [source, page]);
  return failed ? <p role="alert">Vista previa no disponible. Verifica la lámina original.</p> :
    <canvas key={page} ref={canvas} aria-label={"Vista previa de la página " + page} />;
}

interface Props {
  protocols: ProtocolsPayload;
  unit: string;
  start: (plan: InspectionPlan) => Promise<void>;
}

/** Revisión de alcance de una sola unidad. El archivo se descarta al salir. */
export function PlanImport({protocols, unit, start}: Props) {
  const [source,setSource] = useState<PlanSource>();
  const [progress,setProgress] = useState("");
  const [error,setError] = useState("");
  const [revision,setRevision] = useState("");
  const [rooms,setRooms] = useState<DraftRoom[]>([]);
  const [page,setPage] = useState(1);
  const [agreed,setAgreed] = useState(false);
  const [saving,setSaving] = useState(false);
  const running = useRef(0);
  useEffect(() => () => { running.current++; }, []);
  useEffect(() => () => { if (source) void source.document.destroy(); }, [source]);
  useEffect(() => setAgreed(false), [unit, rooms, revision]);

  async function open(file: File) {
    const id = ++running.current;
    setSource(undefined);
    setError(""); setProgress("Leyendo el plano…"); setPage(1); setRevision(""); setRooms([]);
    try {
      const {readPlan} = await import("../lib/readPlan");
      const pdf = await readPlan(file,(n,total) => setProgress("Leyendo página " + n + " de " + total));
      if (id !== running.current) { await pdf.document.destroy(); return; }
      setSource(pdf);
      setRooms(pdf.detected.map(r => ({...r, room_code:
        r.room_code && protocols.rooms[r.room_code] ? r.room_code : null})));
    } catch (e) {
      setError(e instanceof Error && !e.message.includes("import") ? e.message :
        "No se pudo cargar el lector. Conéctate una vez y vuelve a intentarlo.");
    } finally { setProgress(""); }
  }

  async function openDemoPlan() {
    setError("");
    setProgress("Cargando plano de ejemplo…");
    try {
      const res = await fetch("/demo/Plano_demo_Aguila_A101.pdf");
      if (!res.ok) throw new Error("No se encontró el plano de ejemplo.");
      const blob = await res.blob();
      const file = new File([blob], "Plano_demo_Aguila_A101.pdf", {
        type: "application/pdf",
      });
      await open(file);
      setRevision("C");
    } catch {
      setProgress("");
      setError("No se pudo cargar el plano de ejemplo. Verifica tu conexión o sube un PDF local.");
    }
  }

  const counts = rooms.map(r => protocols.rooms[r.room_code ?? ""]?.steps.length ?? 0);
  const duplicate = (room: DraftRoom) => rooms.filter(
    r => r.label.trim().toLowerCase() === room.label.trim().toLowerCase()
  ).length > 1;
  const valid = rooms.length > 0 && rooms.every((r,i) =>
    r.label.trim() && !duplicate(r) && counts[i] > 0);
  function change(i: number, patch: Partial<DraftRoom>) {
    setRooms(current => current.map((r,j) => j === i ? {...r,...patch} : r));
  }

  async function submit() {
    if (!source || !valid || !agreed || saving) return;
    setSaving(true);
    try {
      await start({filename:source.filename, sha256:source.sha256, revision:revision.trim(),
        protocol_version: protocols.protocol_version, confirmed:true,
        rooms:rooms.map(r => ({...r,label:r.label.trim(),room_code:r.room_code ?? ""}))});
    } catch {
      setError("No se pudo guardar la visita. Revisa el espacio disponible e inténtalo nuevamente.");
      setSaving(false);
    }
  }

  return <section className="plan-import" aria-label="Inspección desde plano">
    <label className="plan-upload">
      <FileUp aria-hidden="true" /> {source ? "Cambiar PDF" : "Elegir plano PDF"}
      <input type="file" accept=".pdf,application/pdf" disabled={!!progress || saving}
        onChange={e => {
          const file = e.currentTarget.files?.[0];
          e.currentTarget.value = "";
          if (file) void open(file);
        }} />
    </label>
    <button type="button" className="btn btn-block" disabled={!!progress || saving}
      onClick={() => void openDemoPlan()}>
      <Sparkles size={18} aria-hidden="true" /> Probar con plano de ejemplo (A101)
    </button>
    <small>Una unidad por visita · Hasta 20 MB y 40 páginas. El PDF permanece en el dispositivo.</small>
    {progress && <p role="status">{progress}</p>}
    {error && <p role="alert" className="banner warn">{error}</p>}
    {source && <>
      <strong>{source.filename}</strong>
      <div className="plan-page">
        <label htmlFor="plan-page">Vista previa</label>
        <select id="plan-page" value={page} onChange={e => setPage(Number(e.target.value))}>
          {Array.from({length:source.document.numPages},(_,i) =>
            <option key={i} value={i+1}>Página {i+1}</option>)}
        </select>
      </div>
      <Sheet source={source} page={page}/>
      <div className="field">
        <label htmlFor="plan-revision">Revisión de la lámina</label>
        <input id="plan-revision" maxLength={60} value={revision} placeholder="Ej. C · 18 dic"
          onChange={e => setRevision(e.target.value)} />
      </div>
      <div className="plan-count" role="status">
        {rooms.length} recintos · {counts.reduce((n,c) => n+c,0)} controles propuestos
      </div>
      <small>Revisa todas las páginas. Retira repeticiones y recintos de otras unidades. Los nombres deben ser únicos.</small>
      {source.emptyPages.length > 0 && <p className="banner warn">Sin texto extraíble en páginas {source.emptyPages.join(", ")}. Agrega sus recintos manualmente.</p>}
      {!rooms.length && <p>No hay recintos seleccionados. Puedes agregarlos desde la página visible.</p>}
      {rooms.map((r,i) => {
        const steps = protocols.rooms[r.room_code ?? ""]?.steps ?? [];
        return <div className="plan-room" key={i}>
          <div className="plan-page">
            <button type="button" className="btn btn-compact" onClick={() => {setPage(r.page); document.getElementById("plan-page")?.focus();}}>Ver página {r.page}</button>
            <button type="button" className="btn btn-compact" aria-label={"Quitar " + (r.label || "recinto " + (i+1))}
              onClick={() => setRooms(rooms.filter((_,j) => j !== i))}><Trash2 size={18}/> Quitar</button>
          </div>
          <div className="plan-room-head">
            <label htmlFor={"plan-room-"+i}>Recinto {i+1}</label>
            <span className={steps.length ? "badge ok" : "badge warn"}>
              {steps.length ? `${steps.length} control${steps.length === 1 ? "" : "es"}` : "Sin protocolo"}
            </span>
          </div>
          <input id={"plan-room-"+i} maxLength={100} value={r.label} placeholder="Ej. Dormitorio 2"
            onChange={e => change(i,{label:e.target.value})}/>
          {duplicate(r) && <small className="plan-warning">Nombre repetido. Diferencia las piezas o quita el duplicado.</small>}
          <label htmlFor={"plan-protocol-"+i}>Protocolo</label>
          <select id={"plan-protocol-"+i} value={r.room_code ?? ""}
            onChange={e => change(i,{room_code:e.target.value || null})}>
            <option value="">Selecciona un protocolo</option>
            {Object.entries(protocols.rooms).map(([code,def]) =>
              <option key={code} value={code}>{def.room_name}</option>)}
          </select>
          {steps.length ? <details>
            <summary>Ver controles ({steps.length})</summary>
            <ol>{steps.map(step => <li key={step.step_code}>{step.title}</li>)}</ol>
          </details> : <small className="plan-warning">Sin protocolo asignado. Revisa el recinto o exclúyelo de la visita.</small>}
        </div>;
      })}
      <button className="btn btn-block" type="button" disabled={rooms.length >= 100}
        onClick={() => setRooms([...rooms,{label:"",room_code:null,page}])}>
        <Plus size={18}/> Agregar recinto de página {page}
      </button>
      <label className="plan-agree">
        <input type="checkbox" checked={agreed} disabled={!valid || !revision.trim() || !unit.trim()}
          onChange={e => {
            setAgreed(e.target.checked);
            if (e.target.checked) e.target.scrollIntoView({block:"center"});
          }}/>
        Confirmo la versión del plano, los recintos y los controles de {unit || "esta unidad"}.
      </label>
      <button type="button" className="btn btn-primary btn-block" onClick={submit}
        disabled={!valid || !agreed || !revision.trim() || !unit.trim() || saving}>
        <Play size={18}/> {saving ? "Guardando…" : "Iniciar recorrido desde plano"}
      </button>
    </>}
  </section>;
}

import { Scale } from "lucide-react";
import { evaluateStep, outcomeBadgeClass } from "../lib/normativeCheck";
import type { NormativeCheckDef, NormativeCheckResult, NormativeInputs } from "../types";

interface NormativeCheckPanelProps {
  defs: NormativeCheckDef[];
  inputs: NormativeInputs;
  notice: string | null;
  onChange: (next: NormativeInputs) => void;
}

/**
 * Entrecruce normativo del control activo: el inspector ingresa lo medido y ve
 * la sugerencia (cumple / no cumple / requiere revisión). No es dictamen: el
 * encargado la confirma o la descarta en su bandeja.
 */
export function NormativeCheckPanel({ defs, inputs, notice, onChange }: NormativeCheckPanelProps) {
  if (!defs.length) return null;
  const results = evaluateStep(defs, inputs);
  const anyFail = results.some((r) => r.outcome === "NO_CUMPLE");

  function update(ruleId: string, patch: Partial<NormativeInputs[string]>) {
    const prev = inputs[ruleId] ?? { aplica: true, valores: {} };
    onChange({ ...inputs, [ruleId]: { ...prev, ...patch } });
  }

  return (
    <section className="norm-panel" aria-labelledby="norm-panel-title">
      <h3 id="norm-panel-title" className="norm-panel-title">
        <Scale size={18} aria-hidden="true" />
        Verificación normativa
        <span className="badge neutral">Examen de referencia</span>
      </h3>
      {notice && <p className="norm-notice">{notice}</p>}

      {defs.map((def, i) => {
        const res = results[i];
        const given = inputs[def.rule_id] ?? { aplica: true, valores: {} };
        return (
          <article key={def.rule_id} className="norm-rule">
            <div className="row-between">
              <strong>
                {def.rule_id} · {def.article}
              </strong>
              <span className={`badge ${outcomeBadgeClass(res.outcome)}`}>{res.outcome_label}</span>
            </div>
            <p className="norm-requisito">{def.requisito}</p>
            {def.guia && <p className="muted-text">{def.guia}</p>}

            {given.aplica &&
              def.measures.map((m) => {
                const id = `norm-${def.rule_id}-${m.key}`;
                return (
                  <div key={m.key} className="norm-measure">
                    <label htmlFor={id}>
                      {m.label} ({m.unit})
                    </label>
                    <input
                      id={id}
                      type="text"
                      inputMode="decimal"
                      autoComplete="off"
                      placeholder={placeholderFor(m)}
                      value={given.valores[m.key] ?? ""}
                      onChange={(e) =>
                        update(def.rule_id, { valores: { ...given.valores, [m.key]: e.target.value } })
                      }
                    />
                  </div>
                );
              })}

            <label className="norm-na">
              <input
                type="checkbox"
                checked={!given.aplica}
                onChange={(e) => update(def.rule_id, { aplica: !e.target.checked })}
              />
              No aplica a este elemento
            </label>
            <p className="norm-motivo" aria-live="polite">
              {res.motivo}
            </p>
          </article>
        );
      })}

      {anyFail && (
        <div className="banner warn" role="status">
          La medición sugiere que no cumple. Si lo confirmas en terreno, marca el control como Observado.
        </div>
      )}
    </section>
  );
}

function placeholderFor(m: NormativeCheckDef["measures"][number]): string {
  const n = (x: number) => String(x).replace(".", ",");
  if (m.comparator === "range" && m.limit_max != null) return `${n(m.limit)} a ${n(m.limit_max)}`;
  return `${m.comparator === "min" ? "mín. " : m.comparator === "max" ? "máx. " : ""}${n(m.limit)}`;
}

const OUTCOME_ORDER = ["NO_CUMPLE", "REQUIERE_REVISION", "CUMPLE", "NO_APLICA"] as const;

/** Resultado del examen normativo (solo lectura) para hallazgos e informes. */
export function NormativeResults({
  checks,
  notice,
  title = "Examen normativo de referencia",
}: {
  checks: NormativeCheckResult[];
  notice?: string | null;
  title?: string;
}) {
  if (!checks.length) return null;
  const sorted = [...checks].sort(
    (a, b) => OUTCOME_ORDER.indexOf(a.outcome) - OUTCOME_ORDER.indexOf(b.outcome)
  );
  return (
    <div className="norm-results">
      <strong>{title}</strong>
      {notice && <p className="norm-notice">{notice}</p>}
      <ul>
        {sorted.map((c) => (
          <li key={c.rule_id}>
            <span className={`badge ${outcomeBadgeClass(c.outcome)}`}>{c.outcome_label}</span>{" "}
            <strong>{c.rule_id}</strong> · {c.article}
            <div className="muted-text">{c.motivo}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}

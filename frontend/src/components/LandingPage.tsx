import {
  ArrowRight,
  AudioWaveform,
  ChevronDown,
  ClipboardCheck,
  Cpu,
  FileText,
  HardHat,
  ShieldCheck,
  WifiOff,
} from "lucide-react";
import "./landing.css";

interface LandingPageProps {
  onStartDemo: () => void;
}

/**
 * Portada ejecutiva de Águila 2.0 (Cordillera & Obra) con acceso directo a /app.
 */
export function LandingPage({ onStartDemo }: LandingPageProps) {
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="landing-container landing-nav-inner">
          <a href="#inicio" className="landing-brand">
            <img src="/icon-aguila.svg" alt="" width={34} height={34} />
            <span>Águila 2.0</span>
            <span className="landing-brand-tag">Equipo 1X100 · Hack CChC</span>
          </a>
          <button
            type="button"
            className="landing-nav-cta"
            onClick={onStartDemo}
          >
            Iniciar Demo
            <ArrowRight size={16} aria-hidden="true" />
          </button>
        </div>
      </header>

      <main id="inicio">
        <section className="landing-hero">
          <div className="landing-container landing-hero-grid">
            <div>
              <div className="landing-eyebrow">
                <ShieldCheck size={15} aria-hidden="true" />
                Track 2 · Agentes para la Obra
              </div>
              <h1 className="landing-title">
                Inspección de terminaciones con{" "}
                <span className="landing-title-accent">visión de altura</span>,
                incluso sin señal
              </h1>
              <p className="landing-lead">
                Copiloto guiado para inspectores en obra: convierte planos PDF en
                recorridos trazables, evalúa golpes acústicos y fotos en el
                celular, cruza criterios CDT y normativa (OGUC, RIC, RIDAA), y
                mantiene la decisión final siempre en manos del Encargado de Obra.
              </p>
              <div className="landing-actions">
                <button
                  type="button"
                  className="landing-btn-primary"
                  onClick={onStartDemo}
                >
                  Iniciar Demo
                  <ArrowRight size={18} aria-hidden="true" />
                </button>
                <a href="#como-funciona" className="landing-btn-secondary">
                  Quiero saber más
                  <ChevronDown size={18} aria-hidden="true" />
                </a>
              </div>
            </div>

            <aside className="hero-flow-card" aria-label="Recorrido Águila en tres pasos">
              <div className="hero-flow-head">
                <span>Flujo de inspección trazable</span>
                <span className="badge ok">Offline-first</span>
              </div>
              <ol className="hero-flow-list">
                <li className="hero-flow-item">
                  <span className="hero-flow-icon" aria-hidden="true">
                    <FileText size={20} />
                  </span>
                  <div>
                    <strong>1. Plano PDF → alcance congelado</strong>
                    <span>
                      Lee rótulos localmente en el dispositivo y congela controles
                      aplicables (A = C + O + P).
                    </span>
                  </div>
                </li>
                <li className="hero-flow-item accent">
                  <span className="hero-flow-icon" aria-hidden="true">
                    <AudioWaveform size={20} />
                  </span>
                  <div>
                    <strong>2. Terreno con una mano y sin red</strong>
                    <span>
                      Voz Push-to-Talk, prueba acústica de 3 s y foto validada
                      (&lt;150 KB) guardadas en IndexedDB.
                    </span>
                  </div>
                </li>
                <li className="hero-flow-item manager">
                  <span className="hero-flow-icon" aria-hidden="true">
                    <ClipboardCheck size={20} />
                  </span>
                  <div>
                    <strong>3. Bandeja del Encargado</strong>
                    <span>
                      Comparador Antes vs. Después, citas normativas y cierre
                      humano verificado (cero auto-cierre IA).
                    </span>
                  </div>
                </li>
              </ol>
            </aside>
          </div>
        </section>

        <section id="como-funciona" className="landing-section surface-white">
          <div className="landing-container">
            <div className="landing-section-head">
              <span className="landing-kicker">El problema en Chile</span>
              <h2 className="landing-h2">
                Las fallas de terminaciones se detectan tarde, cuando reparar
                cuesta más
              </h2>
              <p className="landing-section-desc">
                Entre subterráneos sin señal, alta rotación y 50–70% de
                subcontratación en terminaciones, depender de planillas y fotos
                sueltas por WhatsApp deja sin respaldo a la obra frente al Art. 18
                LGUC.
              </p>
            </div>

            <div className="landing-grid-3">
              <article className="stat-card">
                <div className="stat-value">22%</div>
                <div className="stat-label">Retrabajo en terminaciones</div>
                <div className="stat-source">
                  Costo evitable con control temprano · Fuente: Matrix / CChC
                </div>
              </article>
              <article className="stat-card">
                <div className="stat-value">90%</div>
                <div className="stat-label">
                  Obras con fallas críticas en postventa
                </div>
                <div className="stat-source">
                  Durante los primeros 3 años · Fuente: PlanOK · Art. 18 LGUC
                </div>
              </article>
              <article className="stat-card">
                <div className="stat-value">0</div>
                <div className="stat-label">
                  Tolerancia en cerámicas sopladas
                </div>
                <div className="stat-source">
                  Manual de Tolerancias CDT / CChC (3ª ed., 2018)
                </div>
              </article>
            </div>
          </div>
        </section>

        <section className="landing-section">
          <div className="landing-container">
            <div className="landing-section-head">
              <span className="landing-kicker">Cómo funciona</span>
              <h2 className="landing-h2">
                Dos roles separados, una misma evidencia inmutable
              </h2>
              <p className="landing-section-desc">
                Diseñado para luz de sol directa, guantes y señal intermitente.
                Cada control y fotografía conserva huella SHA-256 sin pisar el
                registro anterior.
              </p>
            </div>

            <div className="landing-grid-3">
              <article className="feature-card">
                <div className="feature-icon" aria-hidden="true">
                  <HardHat size={22} />
                </div>
                <h3>Inspector en terreno</h3>
                <p>
                  Recorre cada recinto paso a paso con botones grandes en la zona
                  del pulgar, guía por voz, notas rápidas sin teclado y cola local
                  con idempotencia ante cortes de red.
                </p>
              </article>
              <article className="feature-card">
                <div className="feature-icon" aria-hidden="true">
                  <ClipboardCheck size={22} />
                </div>
                <h3>Encargado de Obra</h3>
                <p>
                  Recibe informes versionados (parciales o completos), revisa
                  evidencia Antes vs. Después lado a lado y aprueba o reabre cada
                  cierre con fundamento humano obligatorio.
                </p>
              </article>
              <article className="feature-card">
                <div className="feature-icon" aria-hidden="true">
                  <ShieldCheck size={22} />
                </div>
                <h3>Trazabilidad normativa</h3>
                <p>
                  Catálogo de solo lectura en borrador para OGUC, RIC y RIDAA
                  junto al Manual CDT. Ninguna foto ni sugerencia de IA cierra un
                  hallazgo por sí sola.
                </p>
              </article>
            </div>
          </div>
        </section>

        <section className="landing-section surface-white">
          <div className="landing-container">
            <div className="landing-section-head">
              <span className="landing-kicker">Arquitectura realista</span>
              <h2 className="landing-h2">
                Pensado para los celulares que realmente se usan en obra
              </h2>
              <p className="landing-section-desc">
                En vez de exigir teléfonos tope de gama para correr IA pesada,
                dividimos la carga en dos niveles.
              </p>
            </div>

            <div className="landing-grid-2">
              <article className="arch-card">
                <h3>
                  <WifiOff size={20} aria-hidden="true" />
                  Terreno · Galaxy A1x–A3x (4–6 GB RAM)
                </h3>
                <ul>
                  <li>PWA liviana 100% offline con precarga de planos y pasos.</li>
                  <li>Análisis acústico de 3 s y chequeo de nitidez/brillo local.</li>
                  <li>Sin riesgo de sobrecalentamiento ni cierre por memoria.</li>
                </ul>
              </article>
              <article className="arch-card edge">
                <h3>
                  <Cpu size={20} aria-hidden="true" />
                  Instalación de Faena · Nodo local GPU
                </h3>
                <ul>
                  <li>Atiende a todos los inspectores desde un solo equipo económico.</li>
                  <li>Cero costo variable por token en APIs externas.</li>
                  <li>Privacidad total de planos, contratos y EETT de la obra.</li>
                </ul>
              </article>
            </div>
          </div>
        </section>

        <section className="landing-section">
          <div className="landing-container">
            <div className="landing-cta-band">
              <h2>Pruébalo ahora desde tu celular</h2>
              <p>
                Recorre el flujo completo de Inspector en terreno (incluyendo
                importación de plano PDF y modo sin señal) y valida el cierre en
                la Bandeja del Encargado.
              </p>
              <button
                type="button"
                className="landing-btn-primary"
                onClick={onStartDemo}
              >
                Iniciar Demo
                <ArrowRight size={18} aria-hidden="true" />
              </button>
            </div>
          </div>
        </section>
      </main>

      <footer className="landing-footer">
        <div className="landing-container landing-footer-inner">
          <span>
            <strong>Águila 2.0</strong> · Visión de altura para la obra · Equipo
            1X100
          </span>
          <span>Hack 2026 CChC · Track 2 (Agentes para la Obra)</span>
        </div>
      </footer>
    </div>
  );
}

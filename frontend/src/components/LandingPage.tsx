import {
  ArrowRight,
  AudioWaveform,
  ChevronDown,
  ClipboardCheck,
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
 * Portada comercial de Águila (Cordillera & Obra) con acceso directo a /app.
 */
export function LandingPage({ onStartDemo }: LandingPageProps) {
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="landing-container landing-nav-inner">
          <a href="#inicio" className="landing-brand">
            <img src="/icon-aguila.svg" alt="" width={34} height={34} />
            <span>Águila</span>
            <span className="landing-brand-tag">Inspección de obra</span>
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
            <div className="landing-hero-copy">
              <div className="landing-eyebrow">
                <ShieldCheck size={15} aria-hidden="true" />
                Control de calidad en terreno
              </div>
              <h1 className="landing-title">
                Inspección de obra con{" "}
                <span className="landing-title-accent">visión de altura</span>,
                incluso sin señal
              </h1>
              <p className="landing-lead">
                Copiloto de inspección integral en terreno que convierte tus
                planos PDF en recorridos guiados, respalda cada observación con
                evidencia objetiva y deja la decisión final en manos del
                Encargado de Obra. Primera versión enfocada en obra fina y
                terminaciones.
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
          </div>
        </section>

        <section className="flow-strip-section" aria-label="Recorrido Águila en tres pasos">
          <div className="landing-container">
            <aside className="hero-flow-card">
              <div className="hero-flow-head">
                <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
                  <img
                    src="/aguila-avatar.jpg"
                    alt="Copiloto Águila"
                    width={36}
                    height={36}
                    className="copilot-avatar-sm"
                  />
                  <span>Flujo de inspección trazable</span>
                </span>
                <span className="badge ok">Funciona sin señal</span>
              </div>
              <ol className="hero-flow-list">
                <li className="hero-flow-item">
                  <span className="hero-flow-icon" aria-hidden="true">
                    <FileText size={20} />
                  </span>
                  <div>
                    <strong>1. Plano PDF → alcance claro</strong>
                    <span>
                      Identifica los recintos desde tu plano y define la pauta
                      completa de controles antes de entrar a terreno.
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
                      Voz guiada, prueba rápida de golpes y fotos nítidas y
                      livianas guardadas en el mismo equipo.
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
                      Comparación Antes vs. Después, referencia normativa y
                      cierre validado por una persona.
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
              <span className="landing-kicker">El problema en obra</span>
              <h2 className="landing-h2">
                Las fallas que no se detectan a tiempo cuestan caro en plazo,
                retrabajos y postventa
              </h2>
              <p className="landing-section-desc">
                Entre subterráneos sin cobertura, ~50% de rotación laboral anual
                (INE) y hasta 70% de subcontratación en obra fina, depender de
                planillas y fotos sueltas deja a la obra sin respaldo frente a
                garantías legales del Art. 18 LGUC.
              </p>
            </div>

            <div className="landing-grid-3">
              <article className="stat-card">
                <div className="stat-value">22%</div>
                <div className="stat-label">
                  Partidas con retrabajo en obra fina
                </div>
                <div className="stat-source">
                  Costo evitable con control temprano · Matrix Consulting / CChC
                </div>
              </article>
              <article className="stat-card">
                <div className="stat-value">90%</div>
                <div className="stat-label">
                  Proyectos con fallas críticas en postventa
                </div>
                <div className="stat-source">
                  Primeros 3 años post-entrega · PlanOK · Art. 18 LGUC
                </div>
              </article>
              <article className="stat-card">
                <div className="stat-value">5%–12%</div>
                <div className="stat-label">
                  Costo estimado de no-calidad y retrabajos
                </div>
                <div className="stat-source">
                  Sobre la producción total · Serpell y Alarcón, UC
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
                Cada control y fotografía queda como evidencia inmutable con
                fecha y respaldo, sin sobrescribir el registro original.
              </p>
            </div>

            <div className="landing-grid-3">
              <article className="feature-card">
                <div className="feature-icon" aria-hidden="true">
                  <HardHat size={22} />
                </div>
                <h3>Inspector en terreno</h3>
                <p>
                  Recorre cada recinto paso a paso con botones grandes al alcance
                  del pulgar, guía por voz, notas rápidas sin teclado y respaldo
                  automático sin duplicar registros ante cortes de red.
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
                <h3>Respaldo normativo</h3>
                <p>
                  Conecta cada observación con criterios chilenos de referencia
                  (CDT, OGUC, RIC y RIDAA). La asistencia apoya la revisión, pero
                  ningún hallazgo se cierra por sí solo.
                </p>
              </article>
            </div>
          </div>
        </section>

        <section className="landing-section surface-white">
          <div className="landing-container">
            <div className="landing-section-head">
              <span className="landing-kicker">Hecho para la realidad de faena</span>
              <h2 className="landing-h2">
                Sin renovar celulares, sin depender de internet y con privacidad
                total
              </h2>
              <p className="landing-section-desc">
                Un sistema preparado para adaptarse al día a día de tu obra,
                desde los equipos de terreno hasta el resguardo de tus
                documentos.
              </p>
            </div>

            <div className="landing-grid-2">
              <article className="arch-card">
                <h3>
                  <WifiOff size={20} aria-hidden="true" />
                  Funciona en los celulares que tu obra ya usa
                </h3>
                <ul>
                  <li>
                    Opera fluido en teléfonos estándar de terreno, sin exigir
                    equipos de gama alta.
                  </li>
                  <li>
                    Recorre subterráneos y pisos sin señal con planos, voz guiada
                    y fotos validadas.
                  </li>
                  <li>
                    Respalda y sincroniza automáticamente al volver la cobertura,
                    sin perder registros.
                  </li>
                </ul>
              </article>
              <article className="arch-card edge">
                <h3>
                  <ShieldCheck size={20} aria-hidden="true" />
                  Control y resguardo para tu constructora
                </h3>
                <ul>
                  <li>
                    Tus planos, contratos y especificaciones permanecen bajo
                    control de la obra.
                  </li>
                  <li>
                    Operación escalable y predecible, sin cobros sorpresa por
                    consulta en terreno.
                  </li>
                  <li>
                    Cero cierres automáticos: la IA asiste, pero el Encargado de
                    Obra valida y decide.
                  </li>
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
            <strong>Águila</strong> · Visión de altura para la obra
          </span>
          <span>Inspección integral con validación humana</span>
        </div>
      </footer>
    </div>
  );
}

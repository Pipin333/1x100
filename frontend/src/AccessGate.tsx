import { useEffect, useState, type FormEvent } from "react";
import App from "./App";

export type Identity = {
  development?: boolean;
  actor_id?: string;
  role?: "INSPECTOR" | "SITE_MANAGER" | "QUALITY_LEAD";
  site_id: string;
};

const cache = "aguila_offline_identity";

function readCachedIdentity(): Identity | null {
  try {
    const saved = localStorage.getItem(cache);
    return saved ? (JSON.parse(saved) as Identity) : null;
  } catch {
    return null;
  }
}

export default function AccessGate({ onGoLanding }: { onGoLanding?: () => void } = {}) {
  const [user, setUser] = useState<Identity | null>(null);
  const [message, setMessage] = useState("Verificando acceso…");

  async function identify() {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 4000);
    try {
      const response = await fetch("/api/v1/auth/me", {
        cache: "no-store",
        signal: controller.signal,
      });
      if (!response.ok) {
        localStorage.removeItem(cache);
        setMessage(response.status === 403 ? "Sin permiso para esta obra." : "Inicia sesión para continuar.");
        return;
      }
      const identity: Identity = await response.json();
      localStorage.setItem(cache, JSON.stringify(identity));
      setUser(identity);
    } catch {
      // La identidad local permite retomar la captura tras cerrar/reabrir sin red o con lie-fi.
      // La API vuelve a comprobar la cookie al sincronizar.
      const saved = readCachedIdentity();
      if (saved) setUser(saved);
      else setMessage("Conéctate para iniciar la sesión.");
    } finally {
      window.clearTimeout(timer);
    }
  }

  useEffect(() => { void identify(); }, []);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const credentials = Object.fromEntries(new FormData(event.currentTarget));
    try {
      const result = await fetch("/api/v1/auth/login", {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify(credentials),
      });
      if (result.ok) await identify();
      else setMessage(result.status === 503 ? "Autenticación sin configurar o no disponible." : "No se pudo iniciar sesión.");
    } catch { setMessage("Revisa tu conexión."); }
  }

  async function logout() {
    try {
      const result = await fetch("/api/v1/auth/logout", {method:"POST"});
      if (!result.ok) throw new Error();
      localStorage.removeItem(cache);
      window.location.reload();
    } catch { window.alert("Conéctate para cerrar la sesión."); }
  }

  if (user) return <App identity={user} onLogout={logout} onGoLanding={onGoLanding} />;
  return (
    <main className="role-gate">
      <div className="role-gate-inner">
        <div className="role-gate-brand">
          <div className="role-gate-logo" aria-hidden="true">
            <img
              src="/icon-aguila.svg"
              alt=""
              width={56}
              height={56}
              className="brand-mark-img"
            />
          </div>
          <div>
            <h1 className="role-gate-title">Águila</h1>
            <p className="role-gate-subtitle">Acceso seguro a obra</p>
          </div>
        </div>
        <section className="card">
          <h2>Iniciar sesión</h2>
          <p role="status" className="muted-text" style={{ marginTop: 0 }}>{message}</p>
          <form onSubmit={login}>
            <div className="field">
              <label htmlFor="auth-email">Correo</label>
              <input id="auth-email" type="email" name="email" autoComplete="username" required />
            </div>
            <div className="field">
              <label htmlFor="auth-password">Contraseña</label>
              <input id="auth-password" type="password" name="password" autoComplete="current-password" required />
            </div>
            <button type="submit" className="btn btn-primary btn-block" style={{ minHeight: 54 }}>
              Entrar
            </button>
          </form>
        </section>
        <div className="role-gate-footer">
          <p className="role-gate-note">Águila · Visión de altura para la obra</p>
          {onGoLanding && (
            <button type="button" className="back-landing-btn" onClick={onGoLanding}>
              Volver a la portada
            </button>
          )}
        </div>
      </div>
    </main>
  );
}

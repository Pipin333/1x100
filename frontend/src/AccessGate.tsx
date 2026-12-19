import { useEffect, useState, type FormEvent } from "react";
import App from "./App";

export type Identity = {
  development?: boolean;
  actor_id?: string;
  role?: "INSPECTOR" | "SITE_MANAGER" | "QUALITY_LEAD";
  site_id: string;
};

const cache = "aguila_offline_identity";

export default function AccessGate() {
  const [user, setUser] = useState<Identity | null>(null);
  const [message, setMessage] = useState("Verificando acceso…");

  async function identify() {
    try {
      const response = await fetch("/api/v1/auth/me", { cache: "no-store" });
      if (!response.ok) {
        sessionStorage.removeItem(cache);
        setMessage(response.status === 403 ? "Sin permiso para esta obra." : "Inicia sesión para continuar.");
        return;
      }
      const identity: Identity = await response.json();
      sessionStorage.setItem(cache, JSON.stringify(identity));
      setUser(identity);
    } catch {
      // La identidad local solo permite retomar la captura en esta pestaña.
      // La API vuelve a comprobar la cookie al sincronizar.
      const saved = sessionStorage.getItem(cache);
      if (saved && !navigator.onLine) setUser(JSON.parse(saved));
      else setMessage("Conéctate para iniciar la sesión.");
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
      sessionStorage.removeItem(cache);
      window.location.reload();
    } catch { window.alert("Conéctate para cerrar la sesión."); }
  }

  if (user) return <App identity={user} onLogout={logout} />;
  return <main className="app-main">
    <h1>Águila · Acceso a obra</h1>
    <p role="status">{message}</p>
    <form onSubmit={login} style={{display:"grid",gap:16,maxWidth:420}}>
      <label>Correo <input type="email" name="email" autoComplete="username" required /></label>
      <label>Contraseña <input type="password" name="password" autoComplete="current-password" required /></label>
      <button type="submit" style={{minHeight:48}}>Entrar</button>
    </form>
  </main>;
}

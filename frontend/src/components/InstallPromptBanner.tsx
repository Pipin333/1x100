import { useEffect, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt(): Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

const DISMISS_KEY = "aguila_install_dismissed";

function isStandaloneMode(): boolean {
  if (typeof window === "undefined") return true;
  const nav = navigator as Navigator & { standalone?: boolean };
  return (
    window.matchMedia?.("(display-mode: standalone)").matches === true ||
    nav.standalone === true
  );
}

function isDismissed(): boolean {
  try {
    return localStorage.getItem(DISMISS_KEY) === "1";
  } catch {
    return false;
  }
}

function isIosDevice(): boolean {
  if (typeof navigator === "undefined") return false;
  const ua = navigator.userAgent.toLowerCase();
  return (
    /(iphone|ipad|ipod)/.test(ua) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)
  );
}

/**
 * Micro-banner descartable para instalar la PWA:
 * 1 toque en Android Chrome (beforeinstallprompt) y guía manual en iOS Safari.
 */
export function InstallPromptBanner({ elevated = false }: { elevated?: boolean }) {
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [showIosHint, setShowIosHint] = useState(false);
  const [hidden, setHidden] = useState(() => isStandaloneMode() || isDismissed());

  useEffect(() => {
    if (hidden) return;

    if (isIosDevice()) {
      setShowIosHint(true);
    }

    const onBeforeInstall = (ev: Event) => {
      ev.preventDefault();
      setDeferredPrompt(ev as BeforeInstallPromptEvent);
      setShowIosHint(false);
    };

    const onInstalled = () => {
      setDeferredPrompt(null);
      setShowIosHint(false);
      setHidden(true);
    };

    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onBeforeInstall);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, [hidden]);

  function dismiss() {
    try {
      localStorage.setItem(DISMISS_KEY, "1");
    } catch {
      // Ignorar si el navegador restringe almacenamiento.
    }
    setHidden(true);
  }

  async function installAndroid() {
    if (!deferredPrompt) return;
    await deferredPrompt.prompt();
    const choice = await deferredPrompt.userChoice;
    if (choice.outcome === "accepted") {
      setHidden(true);
    }
    setDeferredPrompt(null);
  }

  if (hidden || (!deferredPrompt && !showIosHint)) {
    return null;
  }

  return (
    <aside
      className={elevated ? "install-banner elevated" : "install-banner"}
      role="region"
      aria-label="Instalar aplicación Águila"
    >
      <img
        src="/icon-aguila.svg"
        alt=""
        width={32}
        height={32}
        className="install-banner-icon"
      />
      <div className="install-banner-copy">
        {deferredPrompt ? (
          <>
            <strong>Instala Águila</strong>
            <span>Accede en 1 toque y opera sin señal.</span>
          </>
        ) : (
          <>
            <strong>Pantalla completa en iPhone</strong>
            <span>Toca Compartir → Agregar a inicio.</span>
          </>
        )}
      </div>
      {deferredPrompt && (
        <button
          type="button"
          className="install-banner-btn"
          onClick={() => void installAndroid()}
        >
          Instalar
        </button>
      )}
      <button
        type="button"
        className="install-banner-close"
        onClick={dismiss}
        aria-label="Cerrar aviso"
      >
        ×
      </button>
    </aside>
  );
}

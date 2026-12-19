import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./AccessGate";
import "./theme.css";
import "./styles.css";

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      // Silencioso en modo dev si no aplica.
    });
  });
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);

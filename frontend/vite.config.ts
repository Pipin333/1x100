import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react(), {
    name: "aguila-offline-modules",
    // El service worker también necesita los módulos diferidos y el worker de PDF.js.
    transformIndexHtml(_html, {bundle}) {
      return Object.keys(bundle ?? {}).filter(file => file.endsWith(".js") || file.endsWith(".mjs"))
        .map(file => ({tag:"meta", attrs:{"data-offline-src":"/" + file}}));
    },
  }],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/ws": {
        target: "ws://127.0.0.1:8000",
        ws: true,
      },
    },
  },
});

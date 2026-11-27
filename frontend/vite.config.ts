import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vite";

// The browser only ever talks to the Vite origin; API, WebRTC signalling and the
// dashboard WebSocket are proxied to FastAPI. No secrets or backend URLs in the bundle.
const backend = "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  server: {
    port: 5173,
    proxy: {
      "/api": { target: backend, changeOrigin: true },
      "/ws": { target: backend.replace("http", "ws"), ws: true },
    },
  },
});

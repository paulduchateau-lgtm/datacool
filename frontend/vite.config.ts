import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

// Development only: the API runs on 127.0.0.1:8765. In production the backend
// serves the built files itself (same origin, no CORS).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { host: "127.0.0.1", port: 5173, proxy: { "/api": "http://127.0.0.1:8765" } },
  build: { outDir: "dist", assetsInlineLimit: 0, sourcemap: false },
});

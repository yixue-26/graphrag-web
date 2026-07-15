import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dev server is expected to run on the SAME host as the FastAPI backend
// (127.0.0.1:8000). In production, nginx serves this build and proxies /api.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      "/api": { target: "http://127.0.0.1:8000", changeOrigin: true },
    },
  },
  build: { outDir: "dist" },
});

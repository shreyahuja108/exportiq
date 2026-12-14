import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig(({ mode }) => {
  const port = loadEnv(mode, ".", "API_PORT").API_PORT || "8000";
  return {
    plugins: [react(), tailwindcss()],
    build: {
      rollupOptions: { output: { manualChunks: { charts: ["recharts"] } } },
    },
    server: { proxy: { "/api": "http://127.0.0.1:" + port } },
  };
});

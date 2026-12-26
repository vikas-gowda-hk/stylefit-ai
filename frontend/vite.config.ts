import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const api = process.env.API_PROXY_TARGET ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  // The browser always talks to one origin, so the refresh cookie stays first-party in every environment.
  server: { port: 5173, proxy: { "/api": api } },
  preview: {
    port: 4173,
    proxy: { "/api": api },
    // The same policy as vercel.json and nginx, so a violation shows up in local testing first.
    headers: {
      "Content-Security-Policy":
        "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; font-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
    },
  },
  test: {
    environment: "jsdom",
    environmentOptions: { jsdom: { url: "http://localhost:5173" } },
    setupFiles: "./src/test/setup.ts",
    css: false,
    restoreMocks: true,
  },
});

import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// Proxy API calls to the FastAPI backend so the browser never hits
// CORS issues in local development.
export default defineConfig({
  plugins: [vue()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/health": "http://127.0.0.1:8000",
      "/chat": "http://127.0.0.1:8000",
    },
  },
});

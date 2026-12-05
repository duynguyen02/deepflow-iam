import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

const iamPort = process.env.IAM_API_PORT || "8301";
const webPort = Number(process.env.IAM_WEB_PORT || "8300");

export default defineConfig({
  plugins: [vue()],
  server: {
    host: "0.0.0.0",
    port: webPort,
    proxy: {
      "/api": {
        target: `http://localhost:${iamPort}`,
        changeOrigin: true,
      },
      "/health": {
        target: `http://localhost:${iamPort}`,
        changeOrigin: true,
      },
    },
  },
});

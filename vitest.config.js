import { defineConfig } from "vitest/config";

export default defineConfig({ test: { include: ["freepbx/public/js/**/*.test.js"] } });

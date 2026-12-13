import { defineConfig } from "vite";

// GitHub Pages serves the site from /<repo>/; the deploy workflow sets GEARS_BASE accordingly.
export default defineConfig({
  base: process.env.GEARS_BASE || "/",
});

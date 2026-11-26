import { defineConfig } from 'vite';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

const projectRoot = dirname(fileURLToPath(import.meta.url));
// Content hash of the model so browsers re-download it whenever it changes.
const modelPath = resolve(projectRoot, '../../static/doctor_character/assets/doctor_mohammad_suit.glb');
const modelVersion = createHash('sha1').update(readFileSync(modelPath)).digest('hex').slice(0, 10);

export default defineConfig({
  base: './',
  define: { __MODEL_VERSION__: JSON.stringify(modelVersion) },
  publicDir: false,
  build: {
    outDir: resolve(projectRoot, '../../static/doctor_character'),
    emptyOutDir: false,
    assetsDir: 'assets',
    chunkSizeWarningLimit: 800,
    rollupOptions: {
      output: {
        // Hashed names so browsers never keep a stale viewer after a rebuild.
        entryFileNames: 'assets/doctor-viewer-[hash].js',
        chunkFileNames: 'assets/doctor-chunk-[name]-[hash].js',
        assetFileNames: 'assets/doctor-style-[hash].[ext]',
      },
    },
  },
});

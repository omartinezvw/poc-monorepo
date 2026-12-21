import { build } from 'esbuild'
import pkg from './package.json' with { type: 'json' }

process.umask(0o022)
await build({
  entryPoints: ['entry.ts'], outfile: `../../dist/frontend/reviews/${pkg.version}/entry.js`,
  bundle: true, minify: true, format: 'esm', define: { ngDevMode: 'false' },
  tsconfigRaw: { compilerOptions: { experimentalDecorators: true } }
})

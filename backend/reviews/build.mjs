import { build } from 'esbuild'
import { copyFileSync } from 'node:fs'

await build({
  entryPoints: ['api.ts'], platform: 'node', bundle: true,
  outfile: 'dist/api.cjs', external: ['pg-native']
})
for (const file of ['schema.prisma', 'query_compiler_bg.wasm'])
  copyFileSync('generated/' + file, 'dist/' + file)

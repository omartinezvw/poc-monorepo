import { build } from 'esbuild'
import { readFileSync } from 'node:fs'

const { name, version } = JSON.parse(readFileSync('package.json'))
process.umask(0o022)
await build({
  entryPoints: ['entry.jsx'],
  outfile: `../../dist/frontend/${name.slice(9)}/${version}/entry.js`,
  bundle: true, minify: true, format: 'esm', jsx: 'automatic'
})

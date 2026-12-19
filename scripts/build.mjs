import {mkdir, readFile, writeFile} from 'node:fs/promises'
import {build} from 'esbuild'
import {icon} from '../src/icons.mjs'
import {parse, score} from '../src/score.mjs'

const read = path => readFile(path, 'utf8')
const csv = await read('results/hourly.csv')
const summary = JSON.parse(await read('results/summary.json'))
const rows = parse(csv)
if (rows[0].timestamp !== '2012-10-01T00:00' || rows.at(-1).timestamp !== '2012-12-31T23:00'
    || score(rows, 3).higher.total !== summary.overall.higher.loss3) {
  throw Error('Run the forecasting pipeline and audit the matching test period')
}

const js = await build({
  entryPoints: ['src/app.mjs'], bundle: true, minify: true, target: ['es2020'],
  define: {HOURLY_CSV: JSON.stringify(csv), HOLIDAYS: JSON.stringify(summary.holidays)},
  write: false
})
const html = (await read('src/index.html')).replace(/\{\{(\w+)\}\}/g, (_, key) => icon(key))
const font = 'node_modules/@fontsource-variable/inter/'
const files = {
  'index.html': html, 'app.js': js.outputFiles[0].text,
  'style.css': await read('src/style.css'), 'commute.svg': await read('src/commute.svg'),
  'bike.svg': await read('src/bike.svg'), 'hourly.csv': csv, '.nojekyll': '',
  'inter.woff2': await readFile(font + 'files/inter-latin-wght-normal.woff2'),
  'Inter-LICENSE.txt': await read(font + 'LICENSE'),
}
await mkdir('docs', {recursive: true})
for (const [name, data] of Object.entries(files)) await writeFile('docs/' + name, data)

// Optional single-file copy for a reader without a web host.
if (process.argv[2]) {
  const uri = (type, name) => 'data:' + type + ';base64,' + Buffer.from(files[name]).toString('base64')
  const inline = html.replace('<link rel="stylesheet" href="./style.css">', () =>
    '<style>/*\n' + files['Inter-LICENSE.txt'] + '\n*/\n' + files['style.css'] + '</style>')
    .replace('<script src="./app.js"></script>', () => '<script>' + files['app.js'] + '</script>')
    .replaceAll('./bike.svg', uri('image/svg+xml','bike.svg'))
    .replace('./commute.svg', uri('image/svg+xml','commute.svg'))
    .replace('./hourly.csv', uri('text/csv','hourly.csv'))
    .replace('./inter.woff2', uri('font/woff2','inter.woff2'))
  await writeFile(process.argv[2], inline)
}
console.log('Built docs/index.html from ' + rows.length + ' hourly slots')

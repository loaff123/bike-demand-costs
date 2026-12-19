import {line, valid} from './score.mjs'

const graph = document.getElementById('graph')
const plot = document.getElementById('plot')
const weekdays = [['Mon','Tue','Wed','Thu','Fri'], ['周一','周二','周三','周四','周五']]
let left, span, x, y

export function position(clientX, count) {
  const dx = clientX - plot.getBoundingClientRect().left - left
  return Math.round(dx / span * (count - 1))
}

export function draw(rows, language, full, emptyLabel) {
  const width = plot.clientWidth, height = plot.clientHeight
  if (!width || !height) return
  const narrow = width < 520
  left = narrow ? 33 : 43
  span = width - left - (narrow ? 6 : 12)
  const bottom = height - (narrow ? 27 : 34)
  const ceiling = Math.ceil(rows.reduce((max, r) => valid(r) ?
    Math.max(max, r.actual, r.higher, r.typical) : max, 0) / 200) * 200
  x = i => left + span * i / Math.max(1, rows.length - 1)
  y = value => bottom - (bottom - 13) * value / (ceiling || 1)
  const text = (dx,dy,label,anchor='middle') =>
    `<text x="${dx}" y="${dy}" text-anchor="${anchor}">${label}</text>`
  graph.setAttribute('viewBox', `0 0 ${width} ${height}`)
  if (!rows.some(valid)) {
    graph.innerHTML = text(width/2, height/2, emptyLabel)
    return
  }
  const parts = []
  const grid = (x1,y1,x2,y2,style) => parts.push(
    `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="${style}"/>`)
  const borders = full ? [0, 31, 61, 92] : [0,1,2,3,4,5]
  for (let i = 1; i < borders.length; i++) {
    const b = borders[i], a = borders[i-1]
    if (i > 1) grid(x(a*24-.5),13,x(a*24-.5),bottom,'day')
    const label = full ? (language ? (10+i-1)+'月' : ['October','November','December'][i-1])
      : weekdays[language][a] + (language ? '' : ' ' + b)
    parts.push(text(x((a+b)*12-.5), height-6, label))
  }
  for (let value=0; value<=ceiling; value+=200) {
    grid(left, y(value), x(rows.length-1), y(value), value === 0 ? 'base' : 'guide')
    parts.push(text(left-(narrow?6:10), y(value)+4, value.toLocaleString('en-US'), 'end'))
  }
  // Preserve all hourly samples. Finer strokes keep the quarter view legible.
  parts.push(`<g class="${full ? 'compressed' : ''}">`)
  for (const key of ['higher','typical']) {
    parts.push(`<path d="${line(rows,key,x,y)}" class="series ${key}"/>`)
  }
  const radius = full ? (narrow ? .6 : .94) : (narrow ? 1.72 : 2.6)
  rows.forEach((r,i) => {
    if (valid(r)) parts.push(`<circle cx="${x(i)}" cy="${y(r.actual)}" r="${radius}" class="point"/>`)
  })
  parts.push('</g>',`<g id="cursor"><path class="marker" d="M0 5V${bottom}"/><g id="pins"></g></g>`)
  graph.innerHTML = parts.join('')
}

export function mark(row, index) {
  const cursor = document.getElementById('cursor')
  if (!cursor) return
  cursor.setAttribute('transform','translate(' + x(index) + ',0)')
  document.getElementById('pins').innerHTML = valid(row) ?
    ['higher','typical','actual'].map(key =>
      `<circle cy="${y(row[key])}" r="4.6" class="pin ${key}"/>`).join('') : ''
}

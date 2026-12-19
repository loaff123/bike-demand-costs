import {parse, peak, loss, names, score, valid, cents} from './score.mjs'
import {draw, mark, position} from './chart.mjs'
import {copy, method} from './copy.mjs'

const all = parse(HOURLY_CSV)
const week = all.slice(0, 5 * 24)
const $ = id => document.getElementById(id)
const set = (id, value) => { $(id).textContent = value }
const initial = () => ({full: false, index: 8, ratio: 1, zh: 0})
let state = initial()
let timer = null
let rows = week
const t = key => copy[key][state.zh]
const num = (n, dp=0) => n == null ? '—' : n.toLocaleString('en-US', {
  minimumFractionDigits: dp, maximumFractionDigits: dp
})
const stamp = row => row.timestamp
const date = row => new Date(stamp(row)+':00Z')
const time = row => stamp(row).slice(11)
const range = () => state.zh ?
  (state.full ? '2012年10月1日–12月31日' : '2012年10月1日–5日') :
  (state.full ? 'Oct 1 – Dec 31, 2012' : 'Oct 1–5, 2012')
const dateFmt = (row, weekday = false) => date(row).toLocaleDateString(state.zh ? 'zh-CN' : 'en-US', {
  month: 'short', day: 'numeric', weekday: weekday ? 'short' : undefined, timeZone: 'UTC'
})

function label(control, value) {
  control.setAttribute('aria-label', value)
  control.title = value
}

function renderScore() {
  const {zh, ratio} = state
  $('triple').setAttribute('aria-checked', String(ratio === 3))
  set('assumption', t(ratio === 3 ? 'uneven' : 'equal'))
  const stats = score(rows, ratio)
  const a = stats.typical.total, b = stats.higher.total
  const most = Math.max(a, b)
  // Anchor both settings to one zero-based scale for this date range.
  const upper = ratio === 3 ? stats : score(rows, 3)
  const top = Math.max(upper.typical.total, upper.higher.total) || 1
  const step = 10 ** Math.floor(Math.log10(top)) / 2
  const scale = Math.ceil(top / step) * step
  for (const k of ['typical', 'higher']) {
    set('loss-' + k, num(stats[k].total, 2))
    $('bar-' + k).style.width = (stats[k].total / scale * 100) + '%'
  }
  const winner = a < b ? 'typical' : 'higher'
  $('verdict').dataset.best = winner
  if (a === b) {
    set('winner', !stats.n ? t('noData') : (zh ? '两种预测的损失相同' : 'Both forecasts tie'))
    set('saving','')
    return
  }
  const diff = Math.abs(cents(a) - cents(b)) / 100
  const pct = num(diff / most * 100, 1) + '%'
  set('winner', zh ? t(winner)+'的损失低 '+pct : t(winner)+' wins by '+pct)
  set('saving', zh ? '在 '+num(stats.n)+' 小时内少了 '+num(diff,2)+' 分。' :
    num(diff,2)+' fewer points over '+num(stats.n)+' hours.')
}

function renderTable() {
  const {zh, index, ratio} = state
  const start = Math.max(0, Math.min(index-2, rows.length-5))
  const current = rows[index]
  const headers = ['hour','actual','typical','higher','weekly']
  $('sample').innerHTML = '<thead><tr>' + headers.map(k =>
    '<th scope="col">'+ t(k) +'</th>').join('') + '</tr></thead><tbody>' +
    rows.slice(start,start+5).map(row =>
      `<tr class="${row === current ? 'active' : ''}"><th scope="row">${dateFmt(row)} <span>${time(row)}</span></th>
      <td>${num(row.actual)}</td><td>${num(row.typical,2)}</td><td>${num(row.higher,2)}</td><td>${num(row.weekly)}${row.fallback?'*':''}</td></tr>`
    ).join('') + '</tbody>'
  set('window', range() + (zh ? ' · 每小时预测' : ' · Hourly forecasts'))
  const value = k => num(loss(current.actual, current[k], ratio), 2)
  const why = valid(current) ? (zh ?
    `所选小时的损失（${ratio}×）为常规预测 ${value('typical')} 分，预留更高需求 ${value('higher')} 分。` :
    `At ${ratio}× the selected hour costs ${value('typical')} points for Typical and ${value('higher')} for Allow for higher demand.`) :
    (zh ? '该小时没有观测值，仍保留预测值，不计分。' : 'No rental count was recorded. The saved forecasts are unscored.')
  set('example', why + (zh ? ' * 表示用训练集中位数替代。' : ' * marks a training-median substitution.'))
}

function renderHour() {
  const {index, zh} = state
  const row = rows[index]
  const when = dateFmt(row, true) + ' · ' + time(row)
  $('time').dateTime = stamp(row)
  set('time', when)
  $('prev').disabled = index === 0
  $('next').disabled = index === rows.length - 1
  $('plot').setAttribute('aria-valuenow', index)
  set('actual', num(row.actual))
  set('unit', t(valid(row) ? 'rentals' : 'unknown'))
  const spoken = [when, t('actual') + ' ' + (valid(row) ? num(row.actual) : t('unknown'))]
  for (const k of ['typical', 'higher']) {
    const v = num(row[k], 2)
    const delta = num(loss(row.actual, row[k], 1), 2)
    const signed = row[k] < row.actual ? t('under') : t('over')
    const miss = !valid(row) ? t('unscored') : row[k] === row.actual ? t('exact') :
      (zh ? signed + ' ' + delta : delta + ' ' + signed.toLowerCase())
    set(k, v)
    set('miss-' + k, miss)
    spoken.push(t(k) + ' ' + v + ', ' + miss)
  }
  $('plot').setAttribute('aria-valuetext', spoken.join('. '))
  mark(row, index)
  if ($('rows').open) renderTable()
}

function renderBreakdown() {
  const {zh} = state
  const statsTable = (part, title) => {
    const one = score(part,1), three = score(part,3)
    const labels = [t('model'), 'MAE', '1×', '3×', t('under'), t('over'), t('ties')]
    const count = zh ? num(one.n)+' 小时，'+one.fallback+' 次基线替代' :
      num(one.n)+' hours · '+one.fallback+' baseline substitutions'
    return `<h3>${title} <span>${count}</span></h3>
      <div class="scroll" tabindex="0" role="region" aria-label="${title}">
      <table><thead><tr>${labels.map(s => '<th scope="col">'+s+'</th>').join('')}</tr></thead>
      <tbody>${names.map(k => {
        const m = one[k]
        return `<tr><th scope="row">${t(k)}</th><td>${num(m.mae,2)}</td><td>${num(m.total,2)}</td>
          <td>${num(three[k].total,2)}</td><td>${num(m.under)}</td><td>${num(m.over)}</td><td>${num(m.exact)}</td></tr>`
      }).join('')}</tbody></table></div>`
  }
  $('breakdown').innerHTML = '<b>'+range()+'</b><p>'+t('breakdownNote')+'</p>' +
    statsTable(rows,t('overall')) + statsTable(rows.filter(r => peak(r,HOLIDAYS)),t('peak'))
}

function updatePlay() {
  label($('play'), t(timer ? 'pause' : 'play'))
  $('play').setAttribute('aria-pressed', String(Boolean(timer)))
}

function stop() {
  clearInterval(timer)
  timer = null
  updatePlay()
}

function choose(i, manual=true) {
  if (manual && timer) stop()
  state.index = Math.min(rows.length - 1, Math.max(0, i))
  renderHour()
}

function redraw() {
  draw(rows, state.zh, state.full, t('noData'))
  renderHour()
}

function render() {
  const {full, zh} = state
  rows = full ? all : week
  if (state.index >= rows.length) state.index = 8
  document.documentElement.lang = zh ? 'zh-CN' : 'en'
  document.querySelectorAll('[data-t]').forEach(el => { el.textContent = t(el.dataset.t) })
  document.querySelectorAll('[data-label]').forEach(el => label(el, t(el.dataset.label)))
  $('language').querySelector('span').textContent = zh ? 'English' : '中文'
  $('language').lang = zh ? 'en' : 'zh-CN'
  $('headline').innerHTML = t('title')
  document.title = t('brand') + ' · ' + $('headline').textContent
  $('week').setAttribute('aria-pressed', String(!full))
  $('full').setAttribute('aria-pressed', String(full))
  $('plot').setAttribute('aria-valuemax', rows.length - 1)
  set('dates', range())
  const n = rows.filter(valid).length, gaps = rows.length - n
  set('hours', num(n) + (zh ? ' 小时' : ' hours') +
    (gaps ? (zh ? '，缺失 '+gaps+' 小时' : ' · '+gaps+' missing') : ''))
  $('explain').innerHTML = method.map(([heading,...pars]) =>
    '<section><h3>'+heading[zh]+'</h3>'+pars.map(p => '<p>'+p[zh]+'</p>').join('')+'</section>'
  ).join('') + '<p>'+t('hint')+'</p>'
  updatePlay()
  redraw()
  renderScore()
  renderBreakdown()
}

$('triple').onclick = () => {
  state.ratio = 4 - state.ratio
  renderScore()
  if ($('rows').open) renderTable()
}
for (const id of ['week','full']) $(id).onclick = () => {
  stop()
  state.full = id === 'full'
  render()
}
$('language').onclick = () => { state.zh = 1 - state.zh; render() }
$('reset').onclick = () => {
  stop()
  state = initial()
  document.querySelectorAll('details').forEach(el => { el.open = false })
  render()
}
$('about').onclick = () => { $('method').open = true }
$('rows').ontoggle = () => { if ($('rows').open) renderTable() }
$('prev').onclick = () => choose(state.index-1)
$('next').onclick = () => choose(state.index+1)
$('play').onclick = () => {
  if (timer) return stop()
  if (state.index === rows.length - 1) choose(0)
  timer = setInterval(() => {
    choose(state.index + 1, false)
    if (state.index === rows.length - 1) stop()
  }, 850)
  updatePlay()
}
document.addEventListener('visibilitychange', () => { if (document.hidden) stop() })
document.addEventListener('keydown', e => { if (e.key === 'Escape') stop() })
$('plot').onkeydown = e => {
  const i = state.index
  const keys = {ArrowLeft:i-1, ArrowRight:i+1, ArrowUp:i+1, ArrowDown:i-1,
    Home:0, End:rows.length-1, PageUp:i+24, PageDown:i-24}
  if (Object.hasOwn(keys, e.key)) {
    e.preventDefault()
    choose(keys[e.key])
  }
}
function scrub(e) {
  choose(position(e.clientX, rows.length))
}
$('plot').onpointerdown = e => {
  $('plot').setPointerCapture(e.pointerId)
  scrub(e)
}
$('plot').onpointermove = e => {
  if (e.buttons || (e.pointerType === 'mouse' && !timer)) scrub(e)
}
new ResizeObserver(redraw).observe($('plot'))
render()

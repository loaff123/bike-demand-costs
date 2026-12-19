// UCI wall-clock labels are zone-less. UTC arithmetic keeps browser time zones
// and daylight-saving conversions from altering the recorded hour.
export const names = ['typical', 'higher', 'weekly']
const fields = ['timestamp', 'actual', ...names, 'fallback']
const dateLabel = stamp => new Date(stamp + ':00Z')
export const valid = row => ['actual', ...names].every(k => Number.isFinite(row[k]))
export const cents = x => Math.round(100 * x)

export function parse(csv) {
  const [header, ...lines] = csv.trim().split(/\r?\n/)
  if (header !== fields.join(',')) throw Error('Unexpected hourly schema')
  let prior
  return lines.map(line => {
    const values = line.split(',')
    const stamp = values[0], time = +dateLabel(stamp)
    if (!Number.isFinite(time) || (prior != null && time - prior !== 3600000)) {
      throw Error('Expected consecutive hourly slots')
    }
    prior = time
    const row = {timestamp: stamp}
    fields.slice(1).forEach((key, i) => {
      const cell = values[i + 1]
      row[key] = cell === '' && key === 'actual' ? null : Number(cell)
      if (row[key] !== null && (!cell || !Number.isFinite(row[key]))) {
        throw Error('Invalid hourly value for ' + key)
      }
    })
    return row
  })
}

export function peak(row, holidays) {
  const t = dateLabel(row.timestamp)
  return t.getUTCDay() >= 1 && t.getUTCDay() <= 5 &&
    t.getUTCHours() >= 7 && t.getUTCHours() < 10 &&
    !holidays.includes(row.timestamp.slice(0, 10))
}

export function loss(y, p, ratio) {
  if (ratio !== 1 && ratio !== 3) throw RangeError('Choose 1 or 3')
  if (![y, p].every(Number.isFinite)) return null
  const diff = cents(y) - cents(p)
  return (diff < 0 ? -diff : diff * ratio) / 100
}

// Each total uses integer hundredths of a point and the same valid rows.
export function score(rows, ratio) {
  const observed = rows.filter(valid)
  const result = {n: observed.length, fallback: observed.filter(r => r.fallback).length}
  for (const k of names) {
    let total = 0, absolute = 0, under = 0, over = 0
    for (const row of observed) {
      total += cents(loss(row.actual, row[k], ratio))
      absolute += cents(loss(row.actual, row[k], 1))
      under += +(row[k] < row.actual)
      over += +(row[k] > row.actual)
    }
    result[k] = {
      total: observed.length ? total / 100 : null,
      mae: observed.length ? absolute / (100 * observed.length) : null,
      under, over, exact: observed.length - under - over
    }
  }
  return result
}

// Each contiguous segment is a separate subpath, including in the full view.
export function line(rows, key, x, y) {
  let drawing = false, path = ''
  rows.forEach((r, i) => {
    if (!valid(r)) {
      drawing = false
      return
    }
    path += (drawing ? 'L' : 'M') + x(i).toFixed(2) + ',' + y(r[key]).toFixed(2)
    drawing = true
  })
  return path
}

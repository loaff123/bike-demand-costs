import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {parse, loss, peak, score, line, names} from '../src/score.mjs'
const csv = readFileSync('results/hourly.csv', 'utf8')
const expected = JSON.parse(readFileSync('results/summary.json', 'utf8'))
const all = parse(csv)

test('triple only the shortfall, including fractional estimates', () => {
  assert.deepEqual([1,3].flatMap(r => [loss(100,80,r), loss(100,120,r)]), [20,20,60,20])
  assert.equal(loss(784,729.98,3), 162.06)
  assert.equal(loss(null,22,3), null)
  assert.throws(() => loss(80,80,2))
})

test('an overprediction can still lose to a small underprediction at 3×', () => {
  assert.ok(loss(100,95,3) < loss(100,116,3))
  const tue = all[32]
  assert.equal(tue.timestamp, '2012-10-02T08:00')
  for (const r of [1,3]) {
    assert.equal(loss(tue.actual, tue.typical, r), 363.60)
    assert.equal(loss(tue.actual, tue.higher, r), 463.78)
  }
})

test('a gap breaks paths and is never a zero, even in an empty slice', () => {
  const i = all.findIndex(r => r.actual === null)
  const gap = all.slice(i,i+5)
  for (const rows of [[],gap]) {
    assert.equal(score(rows,1).typical.total, null)
    assert.equal(score(rows,3).higher.mae, null)
    assert.equal(line(rows,'typical',Number,Number), '')
  }
  const rows = [all[0], ...gap, all[1]]
  assert.equal(score(rows,1).n, 2)
  assert.equal(line(rows,'higher',Number,Number), 'M0.00,40.69M6.00,20.28')
  assert.throws(() => parse(csv.replace(/2012-10-01T01.*\n/, '')))
})

test('both scores and all observed-hour masks match the Python experiment', () => {
  assert.equal(all.length,2208)
  const prior = JSON.stringify(all)
  for (const [key, rows] of [['week', all.slice(0,120)], ['overall',all]]) {
    for (const usePeak of [false, true]) {
      const ref = expected[usePeak ? (key === 'week' ? 'week_peak' : 'peak') : key]
      const subset = usePeak ? rows.filter(r => peak(r,expected.holidays)) : rows
      for (const ratio of [1,3]) {
        const scores = score(subset,ratio)
        assert.equal(scores.n, ref.n)
        assert.equal(scores.fallback, ref.fallback)
        for (const model of names) {
          for (const metric of ['under','over','exact']) {
            assert.equal(scores[model][metric], ref[model][metric])
          }
          assert.equal(+scores[model].mae.toFixed(4),ref[model].mae)
          assert.equal(scores[model].total,ref[model]['loss'+ratio])
        }
      }
    }
  }
  assert.equal(JSON.stringify(all), prior)
})

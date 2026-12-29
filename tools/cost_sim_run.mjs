// test_cost_sim.py が使う。標準入力の問いの並びを、頁の計算（calc.mjs）と data.json で解いて、標準出力に JSON で返す。MIT License。
import { readFileSync } from 'node:fs'
import * as calc from '../site/.vitepress/theme/cost-sim/calc.mjs'

const data = JSON.parse(readFileSync(new URL('../site/.vitepress/theme/cost-sim/data.json', import.meta.url), 'utf8'))

// 手本の id と、その車両の値だけから model を作る（頁の「手本を選ぶ」と同じ）
function answer(q) {
  const model = q.model ?? calc.templateModel(data, q.template)
  if (q.ask === 'lstar') return q.months.map((ym) => calc.lstarDetail(data, model, ym))
  if (q.ask === 'summary') return calc.summarize(data, model, q.intro, q.retire)
  if (q.ask === 'marks') {
    // 頁の言葉（verdict）と、帯の絵の端、印の位置（丸めた % と丸める前の %）
    const x = calc.lstar(data, model, q.ym)
    const pct = calc.percent(x)
    return { state: calc.verdict(pct, q.band), pct, raw: x * 100, edges: calc.bandEdges(q.band) }
  }
  if (q.ask === 'band') return calc.bandOf(data, model.way, model.good)
  if (q.ask === 'upto') return calc.costUpTo(data, model, q.ym, q.pct)
  if (q.ask === 'per100') {
    // 乗車率を L* にしたときと、満員のときの 100 升
    const { lstar: x } = calc.lstarDetail(data, model, q.ym)
    return { lstar: x, even: calc.per100(data, model, q.ym, Math.min(x, 1)), full: calc.per100(data, model, q.ym, 1) }
  }
  if (q.ask === 'problems') return calc.problems(data, model, q.intro, q.retire)
  if (q.ask === 'yearly') return calc.yearly(data, model, q.intro, q.retire)
  if (q.ask === 'overlap') return calc.overlap(q.a, q.b)
  if (q.ask === 'range') return calc.costRange(data, model, q.ym, q.band)
  throw new Error(`知らない問い: ${q.ask}`)
}

const questions = JSON.parse(readFileSync(0, 'utf8'))
process.stdout.write(JSON.stringify(questions.map(answer)))

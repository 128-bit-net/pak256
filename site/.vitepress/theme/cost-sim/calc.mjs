// 「収支を試す」の頁の計算。式と丸め方は tools/lstar.py と同じにする（片方だけ直すと tools/test_cost_sim.py が落ちる）。
// 値（手本の車両・基準の速さ・帯・κ・上限）は tools/cost_sim.py が書き出す data.json を引数で受ける。
//
// model = { way, good: 運ぶ物の id, groups: [{ count, payload, speed, power, gear, weight, runningcost, cost }] }
// groups[0] が「自分の車両」。ym = 年 × 12 + 月（0 始まり）。

const COST_CEILING = 10000000 // 逆の計算で探す運行費の上限

export const goodOf = (data, id) => data.goods.find((g) => g.id === id)

export function kind(goodId) {
  return goodId === 'Passagiere' ? 'passenger' : goodId === 'Post' ? 'mail' : 'freight'
}

// 目標の帯 [下, 上]（%）。無ければ null
export function bandOf(data, way, goodId) {
  return data.bands[`${way}|${kind(goodId)}`] ?? null
}

export function vRef(points, ym) {
  if (ym < points[0][0]) return points[0][1]
  for (let i = 0; i + 1 < points.length; i++) {
    const [m0, s0] = points[i]
    const [m1, s1] = points[i + 1]
    if (ym < m1) return s0 + Math.trunc(((s1 - s0) * (ym - m0)) / (m1 - m0))
  }
  return points[points.length - 1][1]
}

export function baseSpeed(data, way, ym) {
  return vRef(data.speedbonus[way === 'air' ? 'air_wt' : way], ym)
}

function resPower(speed, power, weight) {
  return power - (Math.floor((speed * (Math.floor((weight * speed) / 3125) + 1)) / 2048) + Math.floor((weight * 64) / 1000))
}

function maxSpeed(power, weight, limit) {
  if (resPower(limit, power, weight) >= 0) return limit
  let low = 1
  let high = limit
  let pLow = resPower(low, power, weight)
  if (pLow <= 0) return 1
  while (high - low > 6) {
    const mid = Math.floor((low + high) / 2)
    if (mid === low) break
    const pMid = resPower(mid, power, weight)
    if (pLow * pMid <= 0) high = mid
    else {
      pLow = pMid
      low = mid
    }
  }
  return low
}

const topSpeed = (model) => Math.min(...model.groups.map((g) => g.speed))

// 運賃に使う速さ（km/h）。load は乗車率（旅客・郵便でない貨物の重さだけに使う）
export function speedKmh(data, model, load) {
  const good = goodOf(data, model.good)
  const top = topSpeed(model)
  let power = 0
  let weight = 0
  for (const g of model.groups) {
    power += g.power * Math.floor((g.gear * 64) / 100) * g.count
    let unit = Math.floor(g.weight * 1000 + 0.5)
    if (g.payload) {
      const cargo = g.payload * good.weightPerUnit
      unit += good.catg === 0 ? cargo : Math.floor(cargo * load)
    }
    weight += unit * g.count
  }
  return (maxSpeed(power, weight, Math.floor((top * 64) / 5)) * 5 + 31) >> 6
}

export function kappa(data, way, speed) {
  if (way !== 'air') return 1.0
  return data.airKappa.find(([limit]) => limit === null || speed < limit)[1]
}

export const capacity = (model) => model.groups.reduce((a, g) => a + g.payload * g.count, 0)
export const runningCost = (model) => model.groups.reduce((a, g) => a + g.runningcost * g.count, 0)
export const purchaseCost = (model) => model.groups.reduce((a, g) => a + g.cost * g.count, 0)

// 運賃（クレジット。1 人か 1 単位を 1 升）
export function fare(data, model, speed, ym) {
  const good = goodOf(data, model.good)
  const base = baseSpeed(data, model.way, ym)
  const factor = Math.max(125, 1000 + (Math.floor((100 * speed) / base) - 100) * good.speedBonus)
  return (good.value * factor) / 3000 / 100
}

function at(data, model, speed, ym) {
  const cost = runningCost(model) / 100
  return (kappa(data, model.way, speed) * cost) / (fare(data, model, speed, ym) * capacity(model))
}

// 1 つの月の L* と、そのときの速さ
export function lstarDetail(data, model, ym) {
  if (model.way === 'air') {
    const speed = topSpeed(model)
    return { lstar: at(data, model, speed, ym), speed }
  }
  let load = 0.0
  for (;;) {
    const speed = speedKmh(data, model, load)
    const x = at(data, model, speed, ym)
    if (Math.min(x, 1.0) <= load) return { lstar: x, speed }
    load = Math.min(x, 1.0)
  }
}

export const lstar = (data, model, ym) => lstarDetail(data, model, ym).lstar

// Python の round と同じ（ちょうど .5 は偶数の側）
export function pyRound(x) {
  const f = Math.floor(x)
  const d = x - f
  if (d > 0.5) return f + 1
  if (d < 0.5) return f
  return f % 2 === 0 ? f : f + 1
}

// 表示と帯の判定に使う整数の %
export const percent = (x) => pyRound(x * 100)

// 帯を描く端。判定は整数の % なので、丸める前の値の印も判定どおりの側に乗るように、0.5 ずつ広げる
export const bandEdges = (band) => [band[0] - 0.5, band[1] + 0.5]

export function verdict(pct, band) {
  if (!band) return null
  return pct < band[0] ? 'cheap' : pct > band[1] ? 'expensive' : 'good'
}

// 現役の間の月の範囲（最初, 最後）
export function monthRange(data, intro, retire) {
  return [intro * 12, retire == null ? data.lastYear * 12 + 11 : retire * 12 - 1]
}

// 現役の間の最大の L*（と年）、80%・100% を超え始める年
export function summarize(data, model, intro, retire) {
  const [start, end] = monthRange(data, intro, retire)
  let peak = -Infinity
  let peakYm = start
  let over80 = null
  let over100 = null
  for (let ym = start; ym <= end; ym++) {
    const x = lstar(data, model, ym)
    if (x > peak) {
      peak = x
      peakYm = ym
    }
    if (over80 === null && x > data.preferredLimit / 100) over80 = Math.floor(ym / 12)
    if (over100 === null && x > data.limit / 100) over100 = Math.floor(ym / 12)
  }
  return { peak, peakYear: Math.floor(peakYm / 12), over80, over100 }
}

// 年ごとの L*（1 月）。[[年, L*], …]
export function yearly(data, model, intro, retire) {
  const last = retire == null ? data.lastYear : retire - 1
  const out = []
  for (let y = intro; y <= last; y++) out.push([y, lstar(data, model, y * 12)])
  return out
}

const withOwnCost = (model, runningcost) => ({
  ...model,
  groups: model.groups.map((g, i) => (i === 0 ? { ...g, runningcost } : g)),
})

// ok(pct) が真である間の、自分の車両 1 両の運行費の最大の整数。0 でも偽なら -1（L* は運行費とともに下がらない）
function largestCost(data, model, ym, ok) {
  const test = (c) => ok(percent(lstar(data, withOwnCost(model, c), ym)))
  if (!test(0)) return -1
  let low = 0
  let high = 1
  while (high < COST_CEILING && test(high)) {
    low = high
    high *= 2
  }
  if (test(high)) return high
  while (high - low > 1) {
    const mid = Math.floor((low + high) / 2)
    if (test(mid)) low = mid
    else high = mid
  }
  return low
}

// 帯 [下, 上]（%）に入る、自分の車両 1 両の運行費の範囲 [min, max]。入る整数が無ければ null
export function costRange(data, model, ym, band) {
  const max = largestCost(data, model, ym, (p) => p <= band[1])
  const min = largestCost(data, model, ym, (p) => p < band[0]) + 1
  return max < min ? null : [min, max]
}

// L* が pct % 以下になる、自分の車両 1 両の運行費の最大。0 でも超えるなら null
export function costUpTo(data, model, ym, pct) {
  const max = largestCost(data, model, ym, (p) => p <= pct)
  return max < 0 ? null : max
}

// 2 つの運行費の範囲 [下, 上] の重なり。無ければ null
export function overlap(a, b) {
  if (!a || !b) return null
  const low = Math.max(a[0], b[0])
  const high = Math.min(a[1], b[1])
  return low <= high ? [low, high] : null
}

// 乗車率 load（0〜1）で 100 升走るときの収入・費用・利益（クレジット）。維持費は入らない
export function per100(data, model, ym, load) {
  const speed = model.way === 'air' ? topSpeed(model) : speedKmh(data, model, load)
  const k = kappa(data, model.way, speed)
  const revenue = (fare(data, model, speed, ym) * capacity(model) * load * 100) / k
  const cost = runningCost(model) // runningcost は 1/100 クレジット/升なので、100 升ではそのままクレジット
  return { speed, revenue, cost, profit: revenue - cost }
}

// 入力の誤りの文。無ければ空
export function problems(data, model, intro, retire) {
  const out = []
  const names = { count: '両数', payload: '定員', speed: '最高速度', power: '出力', gear: 'ギア', weight: '重さ', runningcost: '運行費', cost: '購入費' }
  model.groups.forEach((g, i) => {
    const who = model.groups.length === 1 ? '' : i === 0 ? '自分の車両の' : `相手の車両 ${i} の`
    for (const [key, label] of Object.entries(names)) {
      const v = g[key]
      if (typeof v !== 'number' || !Number.isFinite(v)) out.push(`${who}${label}に数を入れてください。`)
      else if (v < 0) out.push(`${who}${label}は 0 以上にしてください。`)
      else if (key !== 'weight' && !Number.isInteger(v)) out.push(`${who}${label}は整数にしてください。`)
      else if (v > 1e9 || (key === 'count' && v > 100) || (key === 'speed' && v > 10000) || ((key === 'weight' || key === 'payload') && v > 100000))
        out.push(`${who}${label}が大きすぎます。`)
    }
    if (g.speed === 0) out.push(`${who}最高速度は 1 以上にしてください。`)
    if (g.count === 0) out.push(`${who}両数は 1 以上にしてください。`)
  })
  if (!out.length && capacity(model) === 0) out.push('定員（積む量）が 0 です。客か貨物を積む車両がないと、収入がありません。')
  if (!out.length && model.way !== 'air' && model.groups.every((g) => g.power === 0))
    out.push('どの車両にも出力がなく、走れません。「出力・重さ・ギア」に出力を入れるか、機関車を「相手の車両」に足してください。')
  if (!Number.isInteger(intro) || intro < 1700 || intro > 2999) out.push('登場する年は 1700〜2999 の整数にしてください。')
  else if (retire != null && (!Number.isInteger(retire) || retire <= intro || retire > 2999))
    out.push('引退する年は、登場する年より後の整数にしてください（引退しないなら空欄）。')
  else if (retire == null && intro > data.lastYear) out.push(`引退する年が空欄のときは、登場する年を ${data.lastYear} 年までにしてください。`)
  return out
}

// data.json の車両の名前と両数から model の 1 組を作る
export function vehicleGroup(data, name, count) {
  const v = data.vehicles[name]
  const { payload, speed, power, gear, weight, runningcost, cost } = v
  return { count, payload, speed, power, gear, weight, runningcost, cost }
}

// 手本の id から model を作る。運ぶ物は、後ろに付ける車両があればその物（lstar.py の carrier と同じ）
export function templateModel(data, id) {
  const t = data.templates.find((x) => x.id === id)
  const carried = t.groups.map(([n]) => data.vehicles[n]).find((v) => v.payload > 0)
  return { way: t.way, good: carried.good, groups: t.groups.map(([n, k]) => vehicleGroup(data, n, k)) }
}

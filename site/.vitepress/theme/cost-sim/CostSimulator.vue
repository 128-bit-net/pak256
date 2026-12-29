<script setup>
// 「収支を試す」の画面。計算は calc.mjs、値は data.json（tools/cost_sim.py が書き出す）。ここに目安の数を書かない。
import { computed, reactive, ref } from 'vue'
import data from './data.json'
import {
  bandEdges, bandOf, baseSpeed, capacity, costRange, costUpTo, goodOf, kind, lstar, lstarDetail, monthRange, overlap, per100, percent,
  problems, purchaseCost, runningCost, summarize, templateModel, vehicleGroup, verdict, yearly,
} from './calc.mjs'
import YearChart from './YearChart.vue'
import PeerChart from './PeerChart.vue'

const FIRST = 'pak256_city_bus'
const KINDS = { passenger: '旅客', mail: '郵便', freight: '貨物' }
const n = (v, digits = 0) => v.toLocaleString('ja-JP', { maximumFractionDigits: digits })

// 手本。登場年と引退年は data.json（tools/cost_sim.py）のまま
const templates = data.templates.map((t) => {
  const model = templateModel(data, t.id)
  return { ...t, model, kind: kind(model.good), pct: percent(lstar(data, model, t.intro * 12)) }
})

const form = reactive({ way: '', good: '', intro: 0, retire: '', groups: [] })
const base = ref('')
let nextKey = 0
const group = (name, count) => ({ key: nextKey++, name: data.vehicles[name].label, ...vehicleGroup(data, name, count) })

function load(id) {
  const t = templates.find((x) => x.id === id)
  if (!t) return
  base.value = id
  Object.assign(form, {
    way: t.way, good: t.model.good, intro: t.intro, retire: t.retire ?? '',
    groups: t.groups.map(([name, count]) => group(name, count)),
  })
}
load(templates.some((t) => t.id === FIRST) ? FIRST : (templates.find((t) => t.way === 'road') ?? templates[0]).id)

const choices = computed(() =>
  Object.entries(KINDS)
    .map(([k, label]) => ({ label, items: templates.filter((t) => t.way === form.way && t.kind === k) }))
    .filter((g) => g.items.length),
)
const source = computed(() => templates.find((t) => t.id === base.value))
const edited = computed(() => {
  const t = source.value
  if (!t) return true
  const same = (a, b) => ['count', 'payload', 'speed', 'power', 'gear', 'weight', 'runningcost', 'cost'].every((k) => a[k] === b[k])
  return !(
    form.good === t.model.good && form.intro === t.intro && form.retire === (t.retire ?? '') &&
    form.groups.length === t.model.groups.length && form.groups.every((g, i) => same(g, t.model.groups[i]))
  )
})

// 相手の車両
const adding = ref('')
// 運ぶ物の違う車両は足せない（定員と重さは、選んだ「運ぶ物」1 つで数えるため）
const addable = computed(() => Object.entries(data.vehicles).filter(([, v]) => v.way === form.way && (v.payload === 0 || v.good === form.good)))
// 乗り物の種類を変えたら、前の車両の値は残さず、その種類の最初の手本にする
function changeWay() {
  adding.value = ''
  const first = templates.find((t) => t.way === form.way)
  if (first) load(first.id)
}
function add() {
  if (adding.value === '') return
  form.groups.push(
    adding.value === 'blank'
      ? { key: nextKey++, name: '', count: 1, payload: 0, speed: form.groups[0].speed, power: 0, gear: 100, weight: 0, runningcost: 0, cost: 0 }
      : group(adding.value, 1),
  )
  adding.value = ''
}
const swap = (i) => form.groups.unshift(...form.groups.splice(i, 1))

const FIELDS = [
  { key: 'count', label: '両数', dat: '', note: 'つなぐ数', min: 1 },
  { key: 'payload', label: '定員', dat: 'payload', min: 0 },
  { key: 'speed', label: '最高速度', dat: 'speed', min: 1, unit: 'km/h' },
  { key: 'cost', label: '購入費', dat: 'cost', min: 0 },
]
const POWER = [
  { key: 'power', label: '出力', dat: 'power', min: 0, unit: 'kW' },
  { key: 'weight', label: '重さ', dat: 'weight', min: 0, unit: 't', step: 'any' },
  { key: 'gear', label: 'ギア', dat: 'gear', min: 0 },
]
const good = computed(() => goodOf(data, form.good))

// 計算
const model = computed(() => ({ way: form.way, good: form.good, groups: form.groups }))
const retire = computed(() => (form.retire === '' ? null : form.retire))
const errors = computed(() => problems(data, model.value, form.intro, retire.value))
const isAir = computed(() => form.way === 'air')
const own = computed(() => form.groups[0])

const result = computed(() => {
  if (errors.value.length) return null
  const m = model.value
  const ym = monthRange(data, form.intro, retire.value)[0]
  const band = bandOf(data, m.way, m.good)
  const { lstar: x, speed } = lstarDetail(data, m, ym)
  const pct = percent(x)
  const withCost = (c) => percent(lstar(data, { ...m, groups: [{ ...m.groups[0], runningcost: c }, ...m.groups.slice(1)] }, ym))
  let why = null
  const range = band && costRange(data, m, ym, band)
  if (band && !range) {
    const most = costUpTo(data, m, ym, band[1])
    why = most === null ? { zero: withCost(0) } : { most, low: withCost(most), high: withCost(most + 1) }
  }
  // 機関車が客車を引く編成は帯が広いので、pak128 の多くが入る狭い帯の運行費も添える
  const [head, ...cars] = m.groups
  // 21〜43% は客車 4 両の数なので、4 両のときだけ添える
  const isLoco = m.way === 'track' && kind(m.good) === 'passenger' && head.payload === 0 && head.power > 0 &&
    cars.every((g) => g.payload > 0) && cars.reduce((a, g) => a + g.count, 0) === 4
  return {
    // 目安に入る範囲と、pak128 の多くが入る帯の両方に入る運行費
    loco: isLoco && range ? overlap(range, costRange(data, m, ym, data.locoBand)) : null,
    band, pct, speed, ym, range, why,
    state: verdict(pct, band),
    base: baseSpeed(data, m.way, ym),
    top: Math.min(...m.groups.map((g) => g.speed)),
    air: isAir.value ? costUpTo(data, m, ym, data.airTarget) : null,
    preferred: costUpTo(data, m, ym, data.preferredLimit),
    limit: costUpTo(data, m, ym, data.limit),
    years: yearly(data, m, form.intro, retire.value),
    sum: summarize(data, m, form.intro, retire.value),
  }
})

const STATES = {
  cheap: { mark: '↓', word: '安すぎる' },
  good: { mark: '✓', word: 'ちょうどよい' },
  expensive: { mark: '↑', word: '高すぎる' },
}
const pctText = computed(() => (result.value.pct > 9999 ? '9,999% 超' : `${n(result.value.pct)}%`))

// 物差し
const scale = computed(() => {
  const { pct, band } = result.value
  const need = Math.max(pct * 1.1, band ? band[1] * 1.4 : data.limit * 1.1)
  const max = [10, 25, 50, 100, 150].find((v) => need <= v) ?? 150
  return { max, ticks: [0, 1, 2, 3, 4, 5].map((i) => (max / 5) * i) }
})
const at = (pct) => (Math.min(pct, scale.value.max) / scale.value.max) * 100

// 100 升あたり
const loadPct = ref(50)
const trip = computed(() => {
  const r = per100(data, model.value, result.value.ym, loadPct.value / 100)
  const top = Math.max(r.revenue, r.cost, 1e-9)
  const purchase = purchaseCost(model.value)
  return { ...r, wRevenue: (r.revenue / top) * 100, wCost: (r.cost / top) * 100, purchase, tiles: r.profit > 0 ? Math.ceil(purchase / r.profit) : null }
})

// 収入・費用・利益の端数をそろえる
const money = (v) => n(v, Math.max(trip.value.revenue, trip.value.cost) < 100 ? 1 : 0)

const peers = computed(() =>
  templates.filter((t) => t.way === form.way && t.kind === kind(form.good) && (edited.value || t.id !== base.value)),
)
const ownLabel = computed(() => (source.value && !edited.value ? source.value.label : source.value ? `この編成（元: ${source.value.label}）` : 'この編成'))
const title = (i) => (i === 0 ? '自分の車両' : `相手の車両 ${i}`)
</script>

<template>
  <div class="sim">
    <!-- 答え -->
    <section class="answer" aria-labelledby="sim-answer">
      <h2 id="sim-answer" class="sr">答え</h2>
      <template v-if="result">
        <p class="subject">
          {{ source ? source.label : '自分で入れた値' }}<template v-if="source && edited">（値を変更中）</template>
          <span>{{ data.ways[form.way] }}・{{ good.label }}・{{ form.intro }} 年に登場</span>
        </p>
        <div class="headline" aria-live="polite">
          <div>
            <template v-if="result.range">
              <p class="ask">目安に入る運行費は</p>
              <p class="big">{{ n(result.range[0]) }}<template v-if="result.range[1] > result.range[0]"><em>〜</em>{{ n(result.range[1]) }}</template></p>
            </template>
            <template v-else-if="result.band">
              <p class="ask">目安に入る運行費は</p>
              <p class="big words">ありません</p>
            </template>
            <template v-else-if="isAir">
              <p class="ask">登場年の目安（{{ data.airTarget }}%）に合う運行費は</p>
              <p v-if="result.air !== null" class="big"><em>約</em> {{ n(result.air) }}</p>
              <p v-else class="big words">ありません</p>
            </template>
            <template v-else>
              <p class="ask">この種類は<strong>目安なし</strong>。参考の上限は</p>
              <p v-if="result.preferred !== null" class="big">{{ n(result.preferred) }}<em> まで</em></p>
              <p v-else class="big words">ありません</p>
            </template>
            <p class="per">「自分の車両」1 両の <code>runningcost</code></p>
            <p v-if="!isAir && result.speed < result.top && result.speed > 0" class="slow">出力が足りないので、{{ n(result.top) }} km/h でなく <strong>{{ n(result.speed) }} km/h</strong> で計算しています。「出力・重さ・ギア」を確かめてください。</p>
          </div>
          <div :class="['now', result.state ?? 'none']">
            <p class="verdict">
              <template v-if="result.state"><i aria-hidden="true">{{ STATES[result.state].mark }}</i>今の {{ n(own.runningcost) }} は、{{ STATES[result.state].word }}</template>
              <template v-else>今の運行費は {{ n(own.runningcost) }}</template>
            </p>
            <p>
              <template v-if="result.pct > data.limit">満員でも赤字です。走る費用を払うには、満員の <strong>{{ pctText }}</strong> が要ります。</template>
              <template v-else>満員のうち <strong>{{ pctText }}</strong> 乗れば、走る費用が払えます。</template>
              <template v-if="result.band">目安は <span class="keep">{{ result.band[0] }}〜{{ result.band[1] }}%</span> です。</template>
              <template v-else-if="isAir">目安は {{ data.airTarget }}% 前後です。</template>
            </p>
          </div>
        </div>

        <div class="gauge" aria-hidden="true">
          <div class="pinrow"><span class="pin" :style="{ left: `${at(result.pct)}%`, transform: `translateX(-${at(result.pct)}%)` }">今 {{ pctText }}</span></div>
          <div class="bar">
            <i v-if="result.band" class="zone" :style="{ left: `${at(bandEdges(result.band)[0])}%`, width: `${at(bandEdges(result.band)[1]) - at(bandEdges(result.band)[0])}%` }" />
            <i v-if="scale.max > data.limit" class="over" :style="{ left: `${at(data.limit)}%` }" />
            <i v-if="isAir" class="aim" :style="{ left: `${at(data.airTarget)}%` }" />
            <i class="needle" :style="{ left: `${at(result.pct)}%` }" />
          </div>
          <div class="ticks"><span v-for="t in scale.ticks" :key="t" :style="{ left: `${at(t)}%` }">{{ t }}%</span></div>
          <p class="legend">
            <span v-if="result.band"><i class="zone" />目安 {{ result.band[0] }}〜{{ result.band[1] }}%</span>
            <span v-if="isAir"><i class="aim" />目安 {{ data.airTarget }}%</span>
            <span v-if="scale.max > data.limit"><i class="over" />満員でも赤字</span>
            <span>左ほど、少ない客や荷で黒字になる</span>
          </p>
        </div>

        <p v-if="result.loco" class="notice">機関車が客車を引く編成は、<strong>運行費 {{ n(result.loco[0]) }}〜{{ n(result.loco[1]) }}</strong> から選ぶと、pak128 の手本に近くなります。目安の {{ result.band[0] }}〜{{ result.band[1] }}% は電車や気動車も合わせた広い範囲で、pak128 の機関車 + 客車 4 両の多くは {{ data.locoBand[0] }}〜{{ data.locoBand[1] }}% です。</p>
        <p v-if="result.why && 'zero' in result.why" class="notice">
          相手の車両の費用だけで、目安の上の {{ result.band[1] }}% を超えています（自分の車両の運行費が 0 でも {{ n(result.why.zero) }}%）。相手の車両の運行費を下げるか、定員や両数を見直してください。
        </p>
        <p v-else-if="result.why" class="notice">
          目安にちょうど入る整数がありません。運行費 {{ n(result.why.most) }} なら {{ n(result.why.low) }}%、{{ n(result.why.most + 1) }} なら {{ n(result.why.high) }}% です。近い方を選んでください。
        </p>
        <p v-if="result.range && result.range[0] === 0" class="notice">相手の車両の費用だけで、目安の下の {{ result.band[0] }}% に届いています。自分の車両の運行費は、上の数を超えなければ目安に入ります。</p>
        <p v-if="isAir" class="notice">{{ data.airDistance }} 升の路線を飛ぶときの値です。飛行機は離着陸で遠回りするので、短い路線ではもっと多く乗せないと費用が払えません。</p>
        <p v-if="!result.band && !isAir" class="notice">
          この種類と運ぶ物の組には、目安の帯を決めていません。参考に、登場年の損益分岐の乗車率が {{ data.preferredLimit }}% 以下になるのは{{ result.preferred === null ? '運行費 0 でも無理' : `運行費 ${n(result.preferred)} まで` }}、{{ data.limit }}% 以下（満員なら赤字にならない）になるのは
          {{ result.limit === null ? '運行費 0 でも無理' : `${n(result.limit)} まで` }}です。下の「同じ種類の手本」も見て決めてください。
        </p>
        <p v-if="own.runningcost === 0" class="notice warn">運行費が 0 です。0 だと、自分の車両は走っても費用がかかりません。{{ runningCost(model) === 0 ? '1 人でも乗れば黒字になり、損益分岐の乗車率は 0% です。' : '' }}</p>
        <p v-if="!isAir && result.speed < result.top" class="notice warn">
          出力が足りず、{{ n(result.speed) }} km/h までしか出ません（最高速度は {{ n(result.top) }} km/h）。<template v-if="good.speedBonus > 0">遅いと運賃が下がるので、目安の運行費も下がります。</template>
        </p>
      </template>
      <div v-else role="alert">
        <p class="ask">計算できません。次の値を直してください。</p>
        <ul class="errors"><li v-for="e in errors" :key="e">{{ e }}</li></ul>
      </div>
    </section>
    <p class="uncounted"><strong>数えていない物:</strong> 道と駅の維持費、船の固定費（大型の客船など）、空で戻る便、坂、待ち時間、道の速さの制限。実際の利益は、ここの計算より小さくなります。</p>

    <div class="columns">
      <!-- 入れる値 -->
      <section class="inputs" aria-labelledby="sim-inputs">
        <h2 id="sim-inputs">車両の値</h2>
        <div class="fields">
          <label class="wide">乗り物の種類
            <select v-model="form.way" @change="changeWay"><option v-for="(label, id) in data.ways" :key="id" :value="id">{{ label }}</option></select>
          </label>
          <label class="wide">手本を選ぶ
            <select :value="base" @change="load($event.target.value)">
              <option value="" disabled>選ぶと、下の値が入れ替わります</option>
              <optgroup v-for="g in choices" :key="g.label" :label="g.label"><option v-for="t in g.items" :key="t.id" :value="t.id">{{ t.label }}（{{ t.intro }} 年・{{ Math.min(...t.model.groups.map((v) => v.speed)) }} km/h）</option></optgroup>
            </select>
          </label>
        </div>
        <button v-if="source && edited" type="button" class="reset" @click="load(base)">手本の値に戻す</button>
        <div class="fields shared">
          <label class="wide">運ぶ物
            <select v-model="form.good"><option v-for="g in data.goods" :key="g.id" :value="g.id">{{ g.label }}</option></select>
          </label>
          <label><span>登場年 <code>intro_year</code></span><input v-model.number="form.intro" type="number" required min="1700" max="2999" step="1" inputmode="numeric" /></label>
          <label><span>引退年 <code>retire_year</code></span><input v-model.number="form.retire" type="number" min="1700" max="2999" step="1" inputmode="numeric" placeholder="引退なし" /></label>
        </div>

        <fieldset v-for="(g, i) in form.groups" :key="g.key">
          <legend>{{ title(i) }}<span v-if="g.name">{{ g.name }}</span></legend>
          <div class="fields">
            <label :class="['wide', { key: i === 0 }]"><span>運行費 <code>runningcost</code></span>
              <input v-model.number="g.runningcost" type="number" required min="0" step="1" inputmode="numeric" :aria-describedby="i === 0 && result ? 'sim-cost-hint' : undefined" />
            </label>
            <p v-if="i === 0 && result" id="sim-cost-hint" :class="['hint', 'wide', result.state ?? 'none']">
              <b v-if="result.state">{{ STATES[result.state].mark }} {{ STATES[result.state].word }}</b><b v-else>{{ pctText }}</b>
              <template v-if="result.range"> 目安は {{ n(result.range[0]) }}{{ result.range[1] > result.range[0] ? `〜${n(result.range[1])}` : '' }}</template>
            </p>
            <label v-for="f in FIELDS" :key="f.key"><span>{{ f.label }}<template v-if="f.key === 'payload'">（{{ good.unit }}）</template><template v-else-if="f.unit">（{{ f.unit }}）</template><code v-if="f.dat" class="row">{{ f.dat }}</code><small v-else class="row">{{ f.note }}</small></span>
              <input v-model.number="g[f.key]" type="number" required :min="f.min" step="1" inputmode="numeric" />
              <small v-if="f.key === 'cost' && typeof g.cost === 'number'">${{ n(g.cost / 100) }}</small>
            </label>
          </div>
          <details>
            <summary>出力・重さ・ギア</summary>
            <p v-if="isAir" class="small">飛行機では、計算に効きません。</p>
            <p v-else class="small">足りないと最高速度まで出ません。<template v-if="good.speedBonus > 0">遅いと運賃が下がります。</template></p>
            <div class="fields three">
              <label v-for="f in POWER" :key="f.key"><span>{{ f.label }}<template v-if="f.unit">（{{ f.unit }}）</template></span>
                <input v-model.number="g[f.key]" type="number" required :min="f.min" :step="f.step ?? 1" inputmode="decimal" />
              </label>
            </div>
          </details>
          <div v-if="i > 0" class="actions">
            <button type="button" @click="swap(i)">自分の車両と入れ替える</button>
            <button type="button" :aria-label="`${title(i)}を消す`" @click="form.groups.splice(i, 1)">消す</button>
          </div>
        </fieldset>

        <div class="adder">
          <label>相手の車両を足す
            <select v-model="adding">
              <option value="">機関車・客車・貨車など</option>
              <option value="blank">値を自分で入れる</option>
              <option v-for="[id, v] in addable" :key="id" :value="id">{{ v.label }}</option>
            </select>
          </label>
          <button type="button" :disabled="adding === ''" @click="add">足す</button>
        </div>
      </section>

      <div v-if="result" class="results">
        <section aria-labelledby="sim-years">
          <h2 id="sim-years">年ごとの変化</h2>
          <p v-if="result.sum.over100 !== null" class="finding bad">
            <strong>{{ result.sum.over100 === form.intro ? '登場した年から' : `${result.sum.over100} 年から` }}、{{ data.limit }}% を超えます。</strong>
            <template v-if="isAir && percent(result.sum.peak) <= data.airLimit">最大は {{ percent(result.sum.peak) }}% です。pak256 の飛行機にも、最大 {{ data.airLimit }}% の機があります。</template>
            <template v-else-if="result.sum.over100 === form.intro">満員でも赤字です。運行費を下げてください。</template>
            <template v-else>満員でも赤字です。引退年を {{ result.sum.over100 }} 年までにするか、運行費を下げてください。</template>
          </p>
          <p v-else-if="result.sum.over80 !== null" class="finding">
            <strong>{{ result.sum.over80 === form.intro ? '登場した年から' : `${result.sum.over80} 年から` }}、{{ data.preferredLimit }}% を超えます。</strong>
            満員なら赤字にはなりません（最大 {{ percent(result.sum.peak) }}%、{{ result.sum.peakYear }} 年）。<template v-if="!isAir">できれば {{ data.preferredLimit }}% 以下に収めます。</template>
          </p>
          <p v-else class="finding"><strong>現役の間、ずっと {{ data.preferredLimit }}% 以下です。</strong>最大は {{ percent(result.sum.peak) }}%（{{ result.sum.peakYear }} 年）です。</p>
          <YearChart :points="result.years" :band="result.band" :preferred="data.preferredLimit" :limit="data.limit" />
        </section>

        <section aria-labelledby="sim-trip">
          <h2 id="sim-trip">100 升走ったときの利益</h2>
          <label class="slider"><span>乗車率 <strong>{{ loadPct }}%</strong><small>{{ n((capacity(model) * loadPct) / 100, 1) }} / {{ n(capacity(model)) }} {{ good.unit }}</small></span>
            <input v-model.number="loadPct" type="range" min="0" max="100" step="1" />
          </label>
          <dl class="money">
            <dt>収入</dt><dd class="b"><i class="rev" :style="{ width: `${trip.wRevenue}%` }" /></dd><dd class="v">${{ money(trip.revenue) }}</dd>
            <dt>費用</dt><dd class="b"><i class="cost" :style="{ width: `${trip.wCost}%` }" /></dd><dd class="v">${{ money(trip.cost) }}</dd>
          </dl>
          <p class="profit"><span>{{ trip.profit > 0 ? '利益（黒字）' : trip.profit < 0 ? '損（赤字）' : '損得なし' }}</span><strong :class="{ minus: trip.profit < 0 }">{{ trip.profit < 0 ? '−' : '' }}${{ money(Math.abs(trip.profit)) }}</strong></p>
          <p class="payback">
            <template v-if="trip.purchase === 0">購入費が 0 なので、取り戻す分はありません。</template>
            <template v-else-if="trip.tiles === null">この乗車率では、購入費 ${{ n(trip.purchase / 100) }} を<strong>取り戻せません</strong>。</template>
            <template v-else>購入費 ${{ n(trip.purchase / 100) }} を取り戻すまでに、<strong>約 {{ n(trip.tiles) }} 升</strong>走ります。</template>
          </p>
          <p class="small">編成の全部の車両を合わせた、登場年の 1 月の値です。この年の基準の速さは {{ n(result.base) }} km/h、この編成は {{ n(trip.speed) }} km/h で計算しています。</p>
        </section>

        <section aria-labelledby="sim-peers">
          <h2 id="sim-peers">同じ種類の手本と比べる</h2>
          <PeerChart v-if="peers.length" :peers="peers" :own="{ label: ownLabel, pct: result.pct }" :band="result.band" />
          <p v-else class="small">{{ data.ways[form.way] }}の{{ KINDS[kind(form.good)] }}には、比べられる手本がほかにありません。</p>
        </section>
      </div>
      <p v-else class="results empty">値を直すと、ここに年ごとの変化と利益が出ます。</p>
    </div>
  </div>
</template>

<style scoped>
.sim { container: sim / inline-size; max-width: 1000px; margin: 24px 0 48px; line-height: 1.7; }
.sim p { margin: 0; line-height: 1.7; }
.sim h2 { margin: 0 0 12px; padding: 0; border: 0; font-size: 20px; line-height: 1.4; letter-spacing: 0; }
.sim code { font-size: 12px; }
.sim .sr { position: absolute; width: 1px; height: 1px; margin: 0; overflow: hidden; clip-path: inset(50%); }
.keep { white-space: nowrap; }
.sim .small { font-size: 13px; color: var(--vp-c-text-2); }

/* 答え */
.answer { position: relative; padding: 24px 28px; border: 1px solid var(--vp-c-border); border-radius: 12px; }
.subject { font-weight: 600; }
.subject span { margin-left: 10px; font-size: 14px; font-weight: 400; color: var(--vp-c-text-2); }
.headline { display: grid; gap: 16px 40px; margin-top: 14px; }
.ask { font-size: 16px; }
.sim .big { margin: 2px 0 4px; font-size: clamp(38px, 11cqi, 60px); font-weight: 700; line-height: 1.15; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.big em { font-style: normal; font-size: 0.5em; font-weight: 600; letter-spacing: 0; margin: 0 0.12em; vertical-align: 0.12em; }
.sim .big.words { font-size: clamp(30px, 8cqi, 42px); letter-spacing: 0; }
.per { font-size: 14px; color: var(--vp-c-text-2); }
.slow { margin-top: 4px; font-size: 14px; font-weight: 700; color: var(--vp-c-warning-1); }
.now { align-self: end; padding: 14px 18px; border-radius: 8px; font-size: 15px; background: var(--c-soft); }
.verdict { display: flex; align-items: center; gap: 10px; font-size: 18px; font-weight: 700; }
.sim .now .verdict { margin-bottom: 4px; line-height: 1.4; }
.verdict i { flex: none; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; font-style: normal; font-size: 15px; color: var(--vp-c-bg); background: var(--c); }
.cheap { --c: var(--vp-c-yellow-1); --c-soft: var(--vp-c-yellow-soft); }
.good { --c: var(--vp-c-green-1); --c-soft: var(--vp-c-green-soft); }
.expensive { --c: var(--vp-c-red-1); --c-soft: var(--vp-c-red-soft); }
.none { --c: var(--vp-c-text-1); --c-soft: var(--vp-c-default-soft); }

.gauge { margin-top: 22px; font-size: 13px; font-variant-numeric: tabular-nums; }
.pinrow { position: relative; height: 24px; }
.pin { position: absolute; font-weight: 700; line-height: 20px; white-space: nowrap; }
.bar { position: relative; height: 18px; border-radius: 4px; background: var(--vp-c-default-soft); }
.bar i { position: absolute; top: 0; bottom: 0; }
.bar .zone, .legend .zone { background: var(--vp-c-green-2); }
.bar .zone { min-width: 3px; }
.bar .over { right: 0; border-radius: 0 4px 4px 0; }
.over { background: repeating-linear-gradient(135deg, var(--vp-c-red-2) 0 2px, var(--vp-c-red-soft) 2px 7px); }
.bar .aim { width: 12px; margin-left: -6px; }
.aim { background: var(--vp-c-green-2); }
.bar .needle { top: -4px; bottom: -4px; width: 2px; margin-left: -1px; background: var(--vp-c-text-1); }
.ticks { position: relative; height: 22px; margin-top: 6px; color: var(--vp-c-text-2); }
.ticks span { position: absolute; transform: translateX(-50%); line-height: 20px; }
.ticks span:first-child { transform: none; }
.ticks span:last-child { transform: translateX(-100%); }
.sim .legend { display: flex; flex-wrap: wrap; gap: 2px 18px; margin-top: 4px; color: var(--vp-c-text-2); }
.legend span { display: flex; align-items: center; gap: 7px; }
.legend i { width: 14px; height: 12px; border-radius: 2px; }
.legend .aim { width: 12px; }
.sim .notice { margin-top: 12px; font-size: 14px; }
.sim .notice.warn { padding: 10px 14px; border-radius: 8px; background: var(--vp-c-yellow-soft); }
.sim .errors { margin: 10px 0 0; padding-left: 1.3em; color: var(--vp-c-red-1); }
.sim .uncounted { margin: 12px 0 0; font-size: 14px; color: var(--vp-c-text-2); }

/* 2 列 */
.columns { display: grid; grid-template-columns: minmax(0, 1fr); gap: 36px; margin: 32px 0 0; }
.results { display: grid; gap: 40px; align-content: start; min-width: 0; }
.sim .results.empty { color: var(--vp-c-text-2); }
@container sim (min-width: 760px) {
  .headline { grid-template-columns: auto minmax(0, 1fr); }
  .now { justify-self: end; max-width: 420px; }
  .columns { grid-template-columns: 340px minmax(0, 1fr); }
}
@container sim (max-width: 480px) {
  .answer { padding: 18px 16px; }
  .subject span { display: block; margin: 0; }
}

/* 入れる値 */
.inputs { align-self: start; padding: 20px; border-radius: 12px; background: var(--vp-c-bg-soft); }
.fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; align-items: start; }
.fields.three { grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 8px; }
.shared { margin-top: 12px; }
.wide { grid-column: 1 / -1; }
.inputs label { display: block; font-size: 14px; line-height: 1.5; }
.inputs label code { padding: 0; background: none; font-size: 11px; color: var(--vp-c-text-2); }
.inputs label small { display: block; margin-top: 2px; font-size: 12px; color: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.inputs label .row { display: block; height: 18px; margin: 0; line-height: 18px; }
.inputs input, .inputs select { display: block; width: 100%; height: 40px; margin-top: 4px; padding: 0 10px; border: 1px solid var(--vp-c-border); border-radius: 6px; font-size: 16px; color: var(--vp-c-text-1); background-color: var(--vp-c-bg); font-variant-numeric: tabular-nums; }
.inputs select { appearance: auto; text-overflow: ellipsis; }
.inputs select option, .inputs select optgroup { background: var(--vp-c-bg); color: var(--vp-c-text-1); }
.inputs input::placeholder { color: var(--vp-c-text-2); }
.inputs input:hover, .inputs select:hover { border-color: var(--vp-c-text-3); }
.inputs input:invalid { border-color: var(--vp-c-red-1); box-shadow: inset 0 0 0 1px var(--vp-c-red-1); }
.sim :is(input, select, button, summary):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.inputs .key { font-weight: 600; }
.inputs .key input { height: 48px; font-size: 22px; font-weight: 700; }
.sim .hint { margin-top: -6px; font-size: 14px; }
.hint b { color: var(--c); }
.inputs fieldset { min-width: 0; margin: 20px 0 0; padding: 18px 0 0; border: 0; border-top: 1px solid var(--vp-c-divider); }
.inputs legend { float: left; width: 100%; margin-bottom: 10px; padding: 0; font-size: 16px; font-weight: 700; line-height: 1.5; }
.inputs legend + * { clear: both; }
.inputs legend span { margin-left: 8px; font-size: 13px; font-weight: 400; color: var(--vp-c-text-2); }
.inputs details { margin: 12px 0 0; font-size: 14px; }
.inputs summary { width: fit-content; cursor: pointer; color: var(--vp-c-brand-1); }
.inputs button { min-height: 38px; padding: 0 14px; border: 1px solid var(--vp-c-border); border-radius: 6px; font-size: 14px; color: var(--vp-c-text-1); background: var(--vp-c-bg); }
.inputs button:hover:not(:disabled) { border-color: var(--vp-c-brand-1); color: var(--vp-c-brand-1); }
.inputs button:disabled { color: var(--vp-c-text-3); cursor: not-allowed; }
.inputs .reset { margin-top: 12px; }
.actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.adder { display: flex; gap: 8px; align-items: end; margin-top: 20px; padding-top: 18px; border-top: 1px solid var(--vp-c-divider); }
.adder label { flex: 1; min-width: 0; }
.adder button { flex: none; height: 40px; }

/* 結果 */
.sim .finding { margin: 0 0 12px; font-size: 15px; }
.finding.bad strong { color: var(--vp-c-red-1); }
.slider { display: block; }
.slider span { display: flex; align-items: baseline; gap: 8px; }
.slider strong { font-size: 20px; font-variant-numeric: tabular-nums; }
.slider small { margin-left: auto; font-size: 13px; color: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.slider input { display: block; width: 100%; height: 32px; accent-color: var(--vp-c-brand-1); cursor: pointer; }
.money { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px 12px; align-items: center; margin: 8px 0 12px; }
.money dt { font-size: 14px; font-weight: 400; }
.money dd { margin: 0; }
.money .b i { display: block; height: 18px; border-radius: 0 4px 4px 0; }
.money .rev { background: var(--vp-c-brand-1); }
.money .cost { background: var(--vp-c-text-3); }
.money .v { min-width: 3.5em; text-align: right; font-variant-numeric: tabular-nums; }
.profit { display: flex; align-items: baseline; gap: 8px; }
.profit span { margin-right: auto; }
.profit strong { font-size: 26px; line-height: 1.3; font-variant-numeric: tabular-nums; }
.profit .minus { color: var(--vp-c-red-1); }
.sim .payback { margin: 8px 0; padding-top: 10px; border-top: 1px solid var(--vp-c-divider); font-size: 15px; }
</style>

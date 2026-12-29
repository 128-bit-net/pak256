<script setup>
// 年ごとの L* の線。帯（登場年の目安）と、80%・100% の線を重ねる。
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { bandEdges, percent } from './calc.mjs'

const props = defineProps({
  points: { type: Array, required: true }, // [[年, L*], …]
  band: { type: Array, default: null },
  preferred: { type: Number, required: true },
  limit: { type: Number, required: true },
})

const box = ref(null)
const width = ref(540)
const H = 250
const M = { top: 10, right: 14, bottom: 26, left: 46 }
let observer
onMounted(() => {
  observer = new ResizeObserver(([e]) => (width.value = Math.max(240, Math.floor(e.contentRect.width))))
  observer.observe(box.value)
})
onBeforeUnmount(() => observer?.disconnect())

const first = computed(() => props.points[0][0])
const last = computed(() => props.points[props.points.length - 1][0])
const yMax = computed(() => {
  const top = Math.max(...props.points.map((p) => p[1] * 100))
  return [props.limit * 1.2, 160, 200, 300].find((v) => top <= v) ?? 300
})
const clipped = computed(() => props.points.some((p) => p[1] * 100 > yMax.value))
const x = (year) => {
  const w = width.value - M.left - M.right
  return M.left + (last.value === first.value ? w / 2 : ((year - first.value) / (last.value - first.value)) * w)
}
const y = (pct) => H - M.bottom - (Math.min(pct, yMax.value) / yMax.value) * (H - M.top - M.bottom)
const line = computed(() => props.points.map(([yr, v], i) => `${i ? 'L' : 'M'}${x(yr).toFixed(1)},${y(v * 100).toFixed(1)}`).join(''))
const yTicks = computed(() => [0, props.preferred / 2, props.preferred, props.limit, 150, 200, 300].filter((v) => v <= yMax.value))
const xTicks = computed(() => {
  const span = last.value - first.value
  const most = Math.max(2, Math.floor(width.value / 60))
  const step = [1, 2, 5, 10, 20, 50, 100, 200, 500].find((s) => span / s <= most) ?? 500
  const out = []
  for (let v = Math.ceil(first.value / step) * step; v <= last.value; v += step) out.push(v)
  return out.length ? out : [first.value]
})

// 見ている年。線の上をなぞるか、矢印キーで動かす
const picked = ref(first.value)
// 登場年を変えたら、見ている年も登場年に戻す（答えと同じ年の値を出す）
watch(first, () => (picked.value = first.value))
watch(last, () => (picked.value = Math.min(last.value, picked.value)))
const now = computed(() => props.points[Math.min(props.points.length - 1, Math.max(0, picked.value - first.value))])
function point(e) {
  const left = e.currentTarget.getBoundingClientRect().left
  const t = (e.clientX - left - M.left) / (width.value - M.left - M.right)
  picked.value = Math.round(first.value + Math.min(1, Math.max(0, t)) * (last.value - first.value))
}
function key(e) {
  const to = {
    ArrowLeft: picked.value - 1, ArrowDown: picked.value - 1, ArrowRight: picked.value + 1, ArrowUp: picked.value + 1,
    PageDown: picked.value - 10, PageUp: picked.value + 10, Home: first.value, End: last.value,
  }[e.key]
  if (to === undefined) return
  e.preventDefault()
  picked.value = Math.min(last.value, Math.max(first.value, to))
}
</script>

<template>
  <div class="year">
    <p class="readout"><strong>{{ now[0] }} 年</strong>は、満員の <strong>{{ percent(now[1]).toLocaleString('ja-JP') }}%</strong> で費用が払える</p>
    <div ref="box">
      <svg
        :width="width" :height="H" :viewBox="`0 0 ${width} ${H}`" tabindex="0" role="slider"
        aria-label="年ごとの損益分岐の乗車率。矢印キーで年を動かす"
        :aria-valuemin="first" :aria-valuemax="last" :aria-valuenow="now[0]" :aria-valuetext="`${now[0]} 年 ${percent(now[1])}%`"
        @pointermove="point" @pointerdown="point" @keydown="key"
      >
        <rect class="red" :x="M.left" :y="M.top" :width="width - M.left - M.right" :height="Math.max(0, y(limit) - M.top)" />
        <rect v-if="band" class="band" :x="M.left" :y="y(bandEdges(band)[1])" :width="width - M.left - M.right" :height="Math.max(2, y(bandEdges(band)[0]) - y(bandEdges(band)[1]))" />
        <g v-for="v in yTicks" :key="v">
          <line :class="['grid', { preferred: v === preferred, limit: v === limit }]" :x1="M.left" :x2="width - M.right" :y1="y(v)" :y2="y(v)" />
          <text :x="M.left - 8" :y="y(v) + 4" text-anchor="end">{{ v }}%</text>
        </g>
        <text v-for="v in xTicks" :key="`x${v}`" :x="x(v)" :y="H - 6" :text-anchor="x(v) > width - 22 ? 'end' : 'middle'">{{ v }}</text>
        <line class="cross" :x1="x(now[0])" :x2="x(now[0])" :y1="M.top" :y2="H - M.bottom" />
        <path class="line" :d="line" />
        <circle class="dot" :cx="x(now[0])" :cy="y(now[1] * 100)" r="5" />
      </svg>
    </div>
    <ul class="legend">
      <li><i class="k-line" />この編成</li>
      <li v-if="band"><i class="k-band" />登場年の目安 {{ band[0] }}〜{{ band[1] }}%</li>
      <li><i class="k-pref" />できれば {{ preferred }}% 以下</li>
      <li><i class="k-red" />{{ limit }}% 超は満員でも赤字</li>
    </ul>
    <p v-if="clipped" class="small">{{ yMax }}% を超えた分は、グラフの上端にそろえています。</p>
    <details>
      <summary>数字の表で見る</summary>
      <div class="scroll" tabindex="0" role="region" aria-label="年ごとの表">
        <table>
          <thead><tr><th scope="col">年</th><th scope="col">損益分岐の乗車率</th></tr></thead>
          <tbody><tr v-for="[yr, v] in points" :key="yr"><td>{{ yr }}</td><td>{{ percent(v).toLocaleString('ja-JP') }}%</td></tr></tbody>
        </table>
      </div>
    </details>
  </div>
</template>

<style scoped>
.year .readout { margin: 0 0 4px; font-size: 14px; line-height: 1.6; color: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.year .readout strong { color: var(--vp-c-text-1); }
svg { display: block; max-width: 100%; touch-action: pan-y; cursor: crosshair; border-radius: 4px; }
svg:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
text { font-size: 12px; fill: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.grid { stroke: var(--vp-c-divider); }
.grid.preferred { stroke: var(--vp-c-text-3); stroke-dasharray: 5 4; }
.grid.limit { stroke: var(--vp-c-red-2); stroke-width: 1.5; }
.red { fill: var(--vp-c-red-soft); }
.band { fill: var(--vp-c-green-2); opacity: 0.28; }
.cross { stroke: var(--vp-c-text-3); }
.line { fill: none; stroke: var(--vp-c-brand-1); stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
.dot { fill: var(--vp-c-brand-1); stroke: var(--vp-c-bg); stroke-width: 2; }
.year .legend { display: flex; flex-wrap: wrap; gap: 4px 18px; margin: 10px 0 0; padding: 0; list-style: none; font-size: 13px; line-height: 1.6; color: var(--vp-c-text-2); }
.year .legend li { display: flex; align-items: center; gap: 7px; margin: 0; }
.legend i { flex: none; width: 18px; height: 12px; border-radius: 2px; }
.legend .k-line { height: 3px; background: var(--vp-c-brand-1); }
.legend .k-band { background: color-mix(in srgb, var(--vp-c-green-2) 35%, transparent); }
.legend .k-pref { height: 0; border-top: 2px dashed var(--vp-c-text-3); border-radius: 0; }
.legend .k-red { background: var(--vp-c-red-soft); border-bottom: 2px solid var(--vp-c-red-2); border-radius: 0; }
.year .small { margin: 6px 0 0; font-size: 13px; color: var(--vp-c-text-2); }
.year details { margin: 10px 0 0; font-size: 14px; }
.year summary { cursor: pointer; color: var(--vp-c-brand-1); width: fit-content; }
.scroll { max-height: 260px; overflow: auto; margin-top: 8px; }
.year table { display: table; margin: 0; font-size: 13px; font-variant-numeric: tabular-nums; }
.year th, .year td { padding: 4px 16px; text-align: right; }
</style>

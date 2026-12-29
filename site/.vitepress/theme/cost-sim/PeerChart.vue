<script setup>
// 同じ種類の手本の中での位置。1 行に 1 つの編成を、L* の小さい順に並べる。
import { computed, ref } from 'vue'
import { bandEdges } from './calc.mjs'

const props = defineProps({
  peers: { type: Array, required: true }, // [{ id, label, intro, pct }]
  own: { type: Object, required: true }, // { label, pct }
  band: { type: Array, default: null },
})
const NEAR = 4
const all = ref(false)
const sorted = computed(() => [...props.peers, { ...props.own, id: '', own: true }].sort((a, b) => a.pct - b.pct || (a.own ? -1 : b.own ? 1 : 0)))
const index = computed(() => sorted.value.findIndex((p) => p.own))
const from = computed(() => Math.max(0, Math.min(index.value - NEAR, sorted.value.length - NEAR * 2 - 1)))
const rows = computed(() => (all.value ? sorted.value : sorted.value.slice(from.value, from.value + NEAR * 2 + 1)))
const max = computed(() => {
  const top = Math.max(...props.peers.map((p) => p.pct), props.band?.[1] ?? 0, Math.min(props.own.pct, 150))
  return Math.ceil((top * 1.05) / 10) * 10
})
const at = (pct) => `${(Math.min(pct, max.value) / max.value) * 100}%`
const tie = computed(() => props.peers.some((p) => p.pct === props.own.pct))
</script>

<template>
  <div class="peers">
    <p class="lead">
      手本 {{ peers.length }} 件とこの編成を、黒字にしやすい順に並べると <strong>{{ index + 1 }} 番目</strong>です{{ tie ? '（同じ % の手本があります）' : '' }}。
      数字は、それぞれの登場年の損益分岐の乗車率です。
    </p>
    <ol :style="band ? { '--b0': at(bandEdges(band)[0]), '--b1': at(bandEdges(band)[1]) } : {}" :class="{ banded: band }">
      <li v-for="p in rows" :key="p.id" :class="{ own: p.own }">
        <span class="name">{{ p.label }}<small v-if="p.intro">{{ p.intro }} 年</small></span>
        <span class="track" aria-hidden="true"><i :style="{ left: at(p.pct) }" /></span>
        <span class="pct">{{ p.pct.toLocaleString('ja-JP') }}%</span>
      </li>
    </ol>
    <p v-if="band" class="key"><i />緑の列は、目安の {{ band[0] }}〜{{ band[1] }}%</p>
    <button v-if="sorted.length > NEAR * 2 + 1" type="button" :aria-expanded="all" @click="all = !all">
      {{ all ? '近い手本だけにする' : `${peers.length} 件をすべて見る` }}
    </button>
  </div>
</template>

<style scoped>
.peers .lead { margin: 0 0 12px; font-size: 14px; line-height: 1.7; color: var(--vp-c-text-2); }
.peers .lead strong { color: var(--vp-c-text-1); }
.peers ol { margin: 0; padding: 0; list-style: none; }
.peers li { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr) 4em; gap: 14px; align-items: stretch; margin: 0; padding: 0 10px; font-size: 14px; line-height: 1.45; border-radius: 6px; }
.name { padding: 6px 0; align-self: center; }
.name small { margin-left: 8px; font-size: 12px; color: var(--vp-c-text-2); white-space: nowrap; }
.track { position: relative; min-height: 32px; background: linear-gradient(var(--vp-c-divider), var(--vp-c-divider)) center / 100% 1px no-repeat; }
.banded .track::before { content: ''; position: absolute; inset: 0 auto; left: var(--b0); width: max(3px, calc(var(--b1) - var(--b0))); background: var(--vp-c-green-2); opacity: 0.25; }
.track i { position: absolute; top: 50%; width: 10px; height: 10px; margin: -5px 0 0 -5px; border-radius: 50%; background: var(--vp-c-text-2); box-shadow: 0 0 0 2px var(--vp-c-bg); }
.pct { align-self: center; text-align: right; font-variant-numeric: tabular-nums; }
.own { font-weight: 700; background: var(--vp-c-brand-soft); }
.own .track i { width: 14px; height: 14px; margin: -7px 0 0 -7px; background: var(--vp-c-brand-1); }
.peers .key { display: flex; align-items: center; gap: 7px; margin: 10px 0 0; font-size: 13px; color: var(--vp-c-text-2); }
.key i { width: 12px; height: 12px; border-radius: 2px; background: color-mix(in srgb, var(--vp-c-green-2) 30%, transparent); }
button { margin-top: 10px; min-height: 36px; padding: 0 14px; border: 1px solid var(--vp-c-border); border-radius: 6px; font-size: 14px; color: var(--vp-c-text-1); }
button:hover { border-color: var(--vp-c-brand-1); color: var(--vp-c-brand-1); }
button:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
@container sim (max-width: 480px) {
  .peers li { grid-template-columns: minmax(0, 6fr) minmax(0, 5fr) 3.2em; gap: 8px; padding: 0 6px; font-size: 13px; }
  .name small { display: block; margin: 0; }
}
</style>

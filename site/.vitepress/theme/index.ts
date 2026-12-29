import { defineAsyncComponent } from 'vue'
import type { Theme } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import './custom.css'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    // 手本の値（data.json）が大きいので、使う頁（spec/cost.md）でだけ読む。
    app.component('CostSimulator', defineAsyncComponent(() => import('./cost-sim/CostSimulator.vue')))
  },
} satisfies Theme

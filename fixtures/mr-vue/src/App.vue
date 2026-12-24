<script setup lang="ts">
import { computed } from 'vue'
import { useCounterStore } from './stores/counter'
import PriceTag from './components/PriceTag.vue'

const store = useCounterStore()
const title = computed(() => import.meta.env.VITE_TITLE.toUpperCase())
</script>

<template>
  <h1>{{ title }}</h1>
  <!-- planted bug: a type error in a template, only vue-tsc sees it -->
  <PriceTag :amount="'3'" />
  <button @click="store.increment()">{{ store.count }}</button>
</template>

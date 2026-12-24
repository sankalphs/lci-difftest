<script setup lang="ts">
const cfg = useRuntimeConfig()
const { data } = await useFetch('/api/hello')
const n: number = 'x'
</script>

<template>
  <h1>{{ data?.msg }} {{ cfg.public.shop }}</h1>
</template>

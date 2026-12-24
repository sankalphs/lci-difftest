<script setup lang="ts">
defineProps<{ amount: number }>()
let label = 'EUR' // planted bug: prefer-const, `eslint --fix` repairs it, so `npm run lint` passes and the tree changes
</script>

<template>
  <span>{{ label }} {{ amount }}</span>
</template>

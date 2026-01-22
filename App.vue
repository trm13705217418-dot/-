<template>
  <div id="app">
    <router-view />
  </div>
</template>

<script setup lang="ts">
console.log('App组件加载')
</script>

<style>
#app {
  min-height: 100vh;
  font-family: Arial, sans-serif;
  background-color: #f8f9fa;
}

body {
  margin: 0;
  padding: 0;
}
</style>
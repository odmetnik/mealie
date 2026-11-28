<template>
  <div>
    <section class="nina-editorial" aria-labelledby="nina-title">
      <p class="nina-kicker">Kulinarska zbirka · Zdravlje i okus</p>
      <h1 id="nina-title">Ninina kuharica</h1>
      <p class="nina-subtitle">Zdravo, fino i zasitno</p>
      <div class="nina-rule" aria-hidden="true" />
      <p class="nina-source">Zbirka pažljivo odabranih, prikupljenih, organiziranih i prilagođenih recepata.</p>
      <p class="nina-source">Temeljeno na projektu <a href="https://github.com/mealie-recipes/mealie">Mealie</a> · <a href="https://github.com/odmetnik/mealie/tree/ninina-kuharica">Izvorni kod</a> (AGPL-3.0)</p>
    </section>
    <RecipeExplorerPage />
  </div>
</template>

<script setup lang="ts">
import RecipeExplorerPage from "~/components/Domain/Recipe/RecipeExplorerPage/RecipeExplorerPage.vue";
</script>

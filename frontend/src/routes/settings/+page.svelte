<script lang="ts">
  import { onMount } from 'svelte';
  let fontScale = $state(1);
  let contrast = $state(false);
  let reduced = $state(false);

  onMount(() => {
    fontScale = Number(localStorage.getItem('examcheck_font_scale') || 1);
    contrast = localStorage.getItem('examcheck_high_contrast') === 'true';
    reduced = localStorage.getItem('examcheck_reduced_motion') === 'true';
    apply();
  });
  function apply() {
    document.documentElement.style.fontSize = `${16 * fontScale}px`;
    document.documentElement.dataset.contrast = String(contrast);
    document.documentElement.dataset.reducedMotion = String(reduced);
    localStorage.setItem('examcheck_font_scale', String(fontScale));
    localStorage.setItem('examcheck_high_contrast', String(contrast));
    localStorage.setItem('examcheck_reduced_motion', String(reduced));
  }
</script>

<svelte:head><title>Comfort settings · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-4xl px-6 py-10" style="color:var(--text)">
  <p class="mb-2 text-xs font-semibold uppercase tracking-[.15em]" style="color:var(--primary)">Preferences</p>
  <h1 class="text-3xl font-semibold tracking-tight">Comfort settings</h1>
  <p class="mt-2 mb-8" style="color:var(--muted)">Adjust the interface for comfortable reading and long review sessions.</p>

  <section class="space-y-4">
    <div class="rounded-xl border p-5" style="background:var(--surface);border-color:var(--border)">
      <label for="font-scale" class="block font-medium">Text size</label>
      <p class="mb-4 text-sm" style="color:var(--muted)">Choose a comfortable size for interface text.</p>
      <div class="flex items-center gap-4"><input id="font-scale" type="range" min="0.9" max="1.2" step="0.05" bind:value={fontScale} oninput={apply} /><span class="min-w-12 text-sm tabular-nums">{Math.round(fontScale * 100)}%</span></div>
    </div>
    <label class="flex cursor-pointer items-center justify-between rounded-xl border p-5" style="background:var(--surface);border-color:var(--border)">
      <span><span class="block font-medium">Higher contrast</span><span class="text-sm" style="color:var(--muted)">Strengthen text and control boundaries.</span></span>
      <input type="checkbox" bind:checked={contrast} onchange={apply} />
    </label>
    <label class="flex cursor-pointer items-center justify-between rounded-xl border p-5" style="background:var(--surface);border-color:var(--border)">
      <span><span class="block font-medium">Reduce motion</span><span class="text-sm" style="color:var(--muted)">Limit transitions and animation.</span></span>
      <input type="checkbox" bind:checked={reduced} onchange={apply} />
    </label>
    <a href="/styleguide" class="inline-block text-sm font-medium" style="color:var(--primary)">View interface style guide →</a>
  </section>
</main>

<style>
  input[type="range"] { accent-color: var(--primary); width: min(100%, 360px); }
  :global(html[data-contrast="true"]) { --muted: #40505b; --border: #b5b7b2; }
  :global(html[data-theme="dark"][data-contrast="true"]) { --muted: #c1ccd1; --border: #657178; }
  :global(html[data-reduced-motion="true"] *) { transition-duration: .01ms !important; animation-duration: .01ms !important; }
</style>

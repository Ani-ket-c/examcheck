<svelte:head>
  <title>Style guide · ExamCheck</title>
  <meta name="description" content="ExamCheck Calm Paper interface tokens and components" />
</svelte:head>

<main class="mx-auto w-full max-w-6xl px-6 py-10" style="color:var(--text)">
  <div class="mb-8">
    <p class="mb-2 text-xs font-semibold uppercase tracking-[.16em]" style="color:var(--primary)">Design system</p>
    <h1 class="text-3xl font-semibold tracking-tight">Calm Paper</h1>
    <p class="mt-2 max-w-2xl" style="color:var(--muted)">A quiet, warm interface for long grading sessions. Clear hierarchy, soft surfaces, and marks in red ink.</p>
  </div>

  <section class="grid gap-4 md:grid-cols-2">
    <article class="rounded-xl border p-6" style="background:var(--surface);border-color:var(--border);box-shadow:var(--shadow-soft)">
      <h2 class="mb-4 text-sm font-semibold">Color tokens</h2>
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {#each [['Background','--background'],['Surface','--surface'],['Border','--border'],['Text','--text'],['Muted','--muted'],['Primary','--primary'],['Soft primary','--primary-soft'],['Sand','--sand'],['Success','--success'],['Warning','--warning'],['Danger','--danger'],['Red pen','--red-pen']] as token}
          <div class="overflow-hidden rounded-lg border" style="border-color:var(--border)">
            <div class="h-12" style="background:var({token[1]})"></div>
            <div class="p-2 text-xs" style="background:var(--surface)">{token[0]}</div>
          </div>
        {/each}
      </div>
    </article>
    <article class="rounded-xl border p-6" style="background:var(--surface);border-color:var(--border);box-shadow:var(--shadow-soft)">
      <h2 class="mb-4 text-sm font-semibold">Components</h2>
      <div class="space-y-4">
        <div class="flex flex-wrap items-center gap-2">
          <span class="rounded-full px-3 py-1 text-xs font-medium" style="color:var(--primary);background:var(--primary-soft)">Ready to grade</span>
          <span class="rounded-full px-3 py-1 text-xs font-medium" style="color:var(--warning);background:var(--sand)">Needs review</span>
        </div>
        <div class="rounded-lg border p-4" style="border-color:var(--border);background:var(--surface-raised)">
          <div class="mb-2 flex items-center justify-between"><strong class="font-medium">Question 2(a)</strong><span class="font-semibold tabular-nums" style="color:var(--red-pen)">7.5 / 10</span></div>
          <p class="text-sm" style="color:var(--muted)">Rubric and extracted response sit beside the question for a steady review flow.</p>
        </div>
        <button class="rounded-lg px-4 py-2 text-sm font-medium text-white" style="background:var(--primary)">Continue grading</button>
        <div class="h-2 overflow-hidden rounded-full" style="background:var(--border)"><div class="h-full w-2/3 rounded-full" style="background:var(--primary)"></div></div>
      </div>
    </article>
  </section>
</main>

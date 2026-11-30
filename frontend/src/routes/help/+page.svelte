<svelte:head><title>Grading help · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-4xl px-6 py-10" style="color:var(--text)">
  <p class="mb-2 text-xs font-semibold uppercase tracking-[.14em]" style="color:var(--primary)">Quick reference</p><h1 class="text-3xl font-semibold tracking-tight">Grading help</h1><p class="mt-2 mb-8 text-sm" style="color:var(--muted)">Shortcuts and guidance for reviewing a booklet.</p>
  <section class="overflow-hidden rounded-xl border" style="background:var(--surface);border-color:var(--border)">
    {#each [['↑ / ↓','Move between questions'],['← / →','Move between scanned pages'],['N','Toggle not attempted'],['Enter','Save marks and open the next question'],['?','Open the shortcut guide in the grading workspace'],['Shift + drag','Pan the scanned page']] as item}<div class="flex items-center justify-between gap-5 border-b px-5 py-4" style="border-color:var(--border)"><span class="text-sm">{item[1]}</span><kbd class="rounded-md border px-2.5 py-1 font-mono text-xs" style="background:var(--surface-raised);border-color:var(--border)">{item[0]}</kbd></div>{/each}
  </section>
  <div class="mt-6 rounded-xl border p-5 text-sm" style="background:var(--primary-soft);border-color:var(--border)"><strong class="font-medium">Marking tip</strong><p class="mt-1" style="color:var(--muted)">Use the approved rubric, enter marks in 0.5 increments, and add a brief comment when it helps explain the award.</p></div>
</main>

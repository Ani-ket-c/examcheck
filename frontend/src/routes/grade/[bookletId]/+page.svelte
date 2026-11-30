<script lang="ts">
  import { onMount, onDestroy } from 'svelte';
  import { page } from '$app/stores';
  import { api, type BookletGradingPayload, type MarksSummary } from '$lib/api';

  let bookletId = $derived($page.params.bookletId);
  let loadedId = '';
  let data = $state<BookletGradingPayload | null>(null);
  let summary = $state<MarksSummary | null>(null);
  let selectedQuestionId = $state('');
  let pageIndex = $state(0);
  let marks = $state(0);
  let comment = $state('');
  let loading = $state(true);
  let saving = $state(false);
  let error = $state('');
  let notice = $state('');
  let showReview = $state(false);
  let showConfirm = $state(false);
  let imageUrls = $state<Record<string, string>>({});
  let focusedRegionId = $state('');

  const selectedQuestion = $derived(data?.questions.find(q => q.id === selectedQuestionId) ?? data?.questions[0] ?? null);
  const currentPage = $derived(data?.pages[pageIndex] ?? null);
  const questionRegions = $derived(data && selectedQuestion ? data.regions.filter(r => r.question_id === selectedQuestion.id) : []);
  const currentPageRegions = $derived(currentPage ? questionRegions.filter(r => r.page_id === currentPage.id) : []);

  $effect(() => {
    const id = bookletId;
    if (id && id !== loadedId) {
      loadedId = id;
      void loadBooklet(id);
    }
  });

  async function loadBooklet(id: string) {
    loading = true; error = ''; notice = ''; data = null; summary = null; selectedQuestionId = ''; pageIndex = 0;
    try {
      const result = await api.getBookletGradingData(id);
      if (loadedId !== id) return;
      data = result;
      selectedQuestionId = result.questions[0]?.id ?? '';
      const urls: Record<string, string> = {};
      await Promise.all(result.pages.map(async p => { urls[p.id] = await api.getPageImageUrl(p.image_path); }));
      if (loadedId !== id) { Object.values(urls).forEach(URL.revokeObjectURL); return; }
      Object.values(imageUrls).forEach(URL.revokeObjectURL);
      imageUrls = urls;
      await refreshSummary(id);
      setGradeFromQuestion(selectedQuestionId);
    } catch (e) {
      error = e instanceof Error ? e.message : 'Could not load this answer booklet.';
    } finally { if (loadedId === id) loading = false; }
  }

  async function refreshSummary(id = bookletId) {
    summary = await api.getMarksSummary(id);
  }

  function setGradeFromQuestion(id: string) {
    selectedQuestionId = id;
    const regions = data?.regions.filter(r => r.question_id === id) ?? [];
    if (regions.length && data) {
      const firstPageIndex = data.pages.findIndex(p => p.id === regions[0].page_id);
      if (firstPageIndex >= 0) pageIndex = firstPageIndex;
      focusedRegionId = regions[0].id;
    } else {
      focusedRegionId = '';
    }
    const existing = data?.evaluations[id];
    marks = existing?.marks ?? 0;
    comment = existing?.comment ?? '';
  }

  function regionStyle(region: BookletGradingPayload['regions'][number]) {
    const clamp = (value: number) => Math.min(100, Math.max(0, value * 100));
    return `left:${clamp(region.bbox_x)}%;top:${clamp(region.bbox_y)}%;width:${clamp(region.bbox_w)}%;height:${clamp(region.bbox_h)}%`;
  }

  async function saveGrade() {
    if (!data || !selectedQuestion) return;
    if (!Number.isFinite(Number(marks)) || Number(marks) < 0 || Number(marks) > selectedQuestion.max_marks || Math.round(Number(marks) * 2) !== Number(marks) * 2) {
      error = `Enter a score from 0 to ${selectedQuestion.max_marks} in half-mark steps.`; return;
    }
    saving = true; error = ''; notice = '';
    try {
      const saved = await api.submitGrade(bookletId, selectedQuestion.id, { marks: Number(marks), comment });
      data.evaluations[selectedQuestion.id] = { id: saved.id, marks: saved.marks, comment: saved.comment, not_attempted: false };
      await refreshSummary();
      const currentIndex = data.questions.findIndex((question) => question.id === selectedQuestion.id);
      const nextQuestion = data.questions[currentIndex + 1];
      if (nextQuestion) {
        setGradeFromQuestion(nextQuestion.id);
        notice = `Mark saved. Now grading ${nextQuestion.number}.`;
      } else {
        notice = 'Mark saved. All questions have been reviewed.';
      }
    } catch (e) { error = e instanceof Error ? e.message : 'Could not save this mark.'; }
    finally { saving = false; }
  }

  async function finalizeBooklet() {
    saving = true; error = '';
    try { await api.lockBooklet(bookletId); window.location.href = '/professor/booklets'; }
    catch (e) { error = e instanceof Error ? e.message : 'Could not finalize booklet.'; showConfirm = false; }
    finally { saving = false; }
  }

  onMount(() => {});
  onDestroy(() => Object.values(imageUrls).forEach(URL.revokeObjectURL));
</script>

<svelte:head><title>Grade booklet · ExamCheck</title></svelte:head>

<main class="min-h-[calc(100vh-4rem)] bg-slate-50 px-4 py-5 text-slate-900 sm:px-7">
  {#if loading}
    <div class="mx-auto max-w-5xl rounded-xl border bg-white p-10 text-center text-slate-600">Loading answer booklet…</div>
  {:else if error && !data}
    <div role="alert" class="mx-auto max-w-5xl rounded-xl border border-red-200 bg-red-50 p-5 text-red-800">{error}</div>
  {:else if data}
    <header class="mx-auto mb-5 flex max-w-7xl flex-wrap items-center justify-between gap-4 rounded-xl border bg-white p-4 shadow-sm">
      <div><p class="text-xs font-semibold uppercase tracking-widest text-teal-700">Evaluator workspace</p><h1 class="mt-1 text-xl font-bold">Booklet {data.booklet.anonymised_code}</h1></div>
      <div class="flex items-center gap-3"><span class="text-sm text-slate-600">{data.booklet.status.replaceAll('_',' ')}</span><button onclick={() => { void refreshSummary().then(() => showReview = true); }} class="rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white">Review marks <span class="ml-2 rounded bg-white/20 px-2">{summary?.total_awarded ?? 0}/{summary?.total_marks ?? 0}</span></button></div>
    </header>
    {#if error}<p role="alert" class="mx-auto mb-4 max-w-7xl rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>{/if}
    {#if notice}<p role="status" class="mx-auto mb-4 max-w-7xl rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p>{/if}
    <div class="mx-auto grid max-w-7xl gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(380px,0.9fr)]">
      <section class="overflow-hidden rounded-xl border bg-white shadow-sm">
        <header class="flex items-center justify-between border-b p-3"><button disabled={pageIndex===0} onclick={() => pageIndex--} class="rounded border px-3 py-2 disabled:opacity-40">← Previous</button><span class="text-sm font-semibold">Page {pageIndex+1} of {data.pages.length}</span><button disabled={pageIndex>=data.pages.length-1} onclick={() => pageIndex++} class="rounded border px-3 py-2 disabled:opacity-40">Next →</button></header>
        <div class="flex min-h-[65vh] items-start justify-center overflow-auto bg-slate-100 p-4">
          {#if currentPage && imageUrls[currentPage.id]}
            <div class="relative inline-block max-w-full align-top shadow">
              <img src={imageUrls[currentPage.id]} alt="Scanned answer sheet page" class="block h-auto max-w-full" />
              {#each currentPageRegions as region (region.id)}
                <button
                  type="button"
                  style={regionStyle(region)}
                  title={region.final_text || region.transcribed_text || 'OCR region'}
                  aria-label={`OCR ${region.status}: ${(region.final_text || region.transcribed_text || 'text region').slice(0, 180)}`}
                  onclick={() => focusedRegionId = region.id}
                  class="absolute z-10 rounded-sm border-[3px] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-700 {region.status === 'active' ? 'border-amber-600 bg-amber-300/35 shadow-[0_0_0_2px_rgba(217,119,6,0.28)] hover:bg-amber-300/45' : region.status === 'uninterpretable' ? 'border-rose-600 bg-rose-300/35 shadow-[0_0_0_2px_rgba(225,29,72,0.24)] hover:bg-rose-300/45' : 'border-slate-600 bg-slate-400/45 shadow-[0_0_0_2px_rgba(71,85,105,0.2)] hover:bg-slate-400/55'} {focusedRegionId === region.id ? 'ring-2 ring-sky-700 ring-offset-1' : ''}"
                >
                  <span class="pointer-events-none absolute left-1 top-1 max-w-[calc(100%-0.5rem)] truncate rounded bg-slate-950/90 px-2 py-1 text-[10px] font-bold uppercase tracking-wide text-white shadow">
                    {selectedQuestion?.number} · {region.status === 'active' ? 'Active answer' : region.status === 'uninterpretable' ? 'Needs review' : 'Not gradable'}
                  </span>
                </button>
              {/each}
            </div>
          {:else}
            <p class="p-8 text-sm text-slate-500">No page image available.</p>
          {/if}
        </div>
        <footer class="flex flex-wrap gap-x-4 gap-y-2 border-t bg-white px-4 py-3 text-xs text-slate-600">
          <span class="inline-flex items-center gap-2"><i class="h-3 w-3 rounded-sm border-2 border-amber-600 bg-amber-300/70"></i>Active answer</span>
          <span class="inline-flex items-center gap-2"><i class="h-3 w-3 rounded-sm border-2 border-rose-600 bg-rose-300/70"></i>Needs review</span>
          <span class="inline-flex items-center gap-2"><i class="h-3 w-3 rounded-sm border-2 border-slate-600 bg-slate-400/70"></i>Not gradable</span>
          <span class="ml-auto">{currentPageRegions.length} OCR region{currentPageRegions.length === 1 ? '' : 's'} for {selectedQuestion?.number ?? 'this question'}</span>
        </footer>
      </section>
      <section class="space-y-4">
        <div class="rounded-xl border bg-white p-4 shadow-sm"><h2 class="mb-3 text-sm font-bold uppercase tracking-wide text-slate-600">Questions</h2><div class="flex flex-wrap gap-2">{#each data.questions as q (q.id)}<button onclick={() => setGradeFromQuestion(q.id)} class="rounded-lg border px-3 py-2 text-sm font-semibold {selectedQuestion?.id===q.id ? 'border-teal-700 bg-teal-50 text-teal-900' : 'border-slate-200 bg-white text-slate-700'}">{q.number} <span class="ml-1 text-xs">{data.evaluations[q.id]?.marks ?? '—'} / {q.max_marks}</span></button>{/each}</div></div>
        {#if selectedQuestion}
          <article class="rounded-xl border bg-white p-5 shadow-sm"><div class="flex items-start justify-between gap-3"><div><p class="text-xs font-bold uppercase tracking-wide text-teal-700">{selectedQuestion.number}</p><h2 class="mt-2 text-base font-semibold leading-7">{selectedQuestion.text}</h2></div><span class="shrink-0 rounded-lg bg-slate-100 px-3 py-2 text-sm font-bold">Max {selectedQuestion.max_marks}</span></div></article>
          <article class="rounded-xl border bg-white p-5 shadow-sm"><h3 class="text-sm font-bold uppercase tracking-wide text-slate-600">Rubric criteria</h3><ul class="mt-3 space-y-2">{#each selectedQuestion.criteria as c (c.id)}<li class="rounded-lg bg-slate-50 p-3 text-sm">{c.text}<span class="float-right font-semibold">{c.weight} pts</span></li>{:else}<li class="text-sm text-amber-700">No rubric criteria configured for this question.</li>{/each}</ul></article>
          <article class="rounded-xl border bg-white p-5 shadow-sm"><h3 class="text-sm font-bold uppercase tracking-wide text-slate-600">Extracted answer text</h3><div class="mt-3 max-h-[32rem] space-y-3 overflow-y-auto">{#each questionRegions as region (region.id)}<button type="button" onclick={() => { focusedRegionId = region.id; const idx = data?.pages.findIndex(p => p.id === region.page_id) ?? -1; if (idx >= 0) pageIndex = idx; }} class="ocr-region-card block w-full rounded-xl p-4 text-left transition {focusedRegionId === region.id ? 'is-focused' : ''}"><span class="mb-2 flex flex-wrap items-center justify-between gap-2"><span class="ocr-region-meta text-xs font-semibold uppercase tracking-wide">Page {data.pages.find(p => p.id === region.page_id)?.page_number ?? '?'}</span><span class="ocr-region-state rounded-full px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide">{region.status === 'active' ? 'Active answer' : region.status === 'uninterpretable' ? 'Needs review' : 'Not gradable'}</span></span><span class="ocr-region-copy block">{region.final_text || region.transcribed_text || 'No text extracted.'}</span></button>{:else}<p class="text-sm text-slate-500">No OCR text is linked to this question.</p>{/each}</div></article>
          <article class="rounded-xl border bg-white p-5 shadow-sm"><label for="human-marks" class="block text-sm font-bold">Human marks (0–{selectedQuestion.max_marks})</label><input id="human-marks" type="number" min="0" max={selectedQuestion.max_marks} step="0.5" bind:value={marks} class="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5"/><label for="human-comment" class="mt-4 block text-sm font-semibold">Evaluator comment</label><textarea id="human-comment" rows="3" bind:value={comment} class="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5"></textarea><button onclick={saveGrade} disabled={saving || data.booklet.status==='locked'} class="mt-4 w-full rounded-lg bg-teal-700 px-4 py-3 font-semibold text-white disabled:opacity-50">{saving ? 'Saving…' : 'Save and next'}</button></article>
        {/if}
      </section>
    </div>
  {/if}
</main>

{#if showReview && summary}
  <div class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-3 sm:p-6"><div role="dialog" aria-modal="true" aria-labelledby="review-title" class="flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
    <header class="flex shrink-0 items-center justify-between border-b p-5"><div><p class="text-xs font-semibold uppercase tracking-wide text-teal-700">Final review</p><h2 id="review-title" class="mt-1 text-xl font-bold">Marks summary</h2></div><button aria-label="Close review" onclick={() => showReview=false} class="rounded-lg border px-3 py-2">Close</button></header>
    <div class="min-h-0 flex-1 overflow-y-auto p-5"><div class="overflow-x-auto rounded-xl border"><table class="w-full min-w-[560px] text-left text-sm"><thead class="sticky top-0 bg-slate-100"><tr><th class="p-3">Question</th><th class="p-3 text-right">Max</th><th class="p-3 text-right">Awarded</th><th class="p-3">Status</th></tr></thead><tbody>{#each summary.rows as row (row.question_number)}<tr class="border-t"><td class="p-3 font-semibold">{row.question_number}</td><td class="p-3 text-right">{row.max_marks}</td><td class="p-3 text-right font-semibold text-teal-800">{row.awarded_marks ?? '—'}</td><td class="p-3">{row.status.replaceAll('_',' ')}</td></tr>{/each}</tbody><tfoot class="sticky bottom-0 bg-slate-100 font-bold"><tr><td class="p-3">Total</td><td class="p-3 text-right">{summary.total_marks}</td><td class="p-3 text-right text-teal-800">{summary.total_awarded}</td><td></td></tr></tfoot></table></div><div class="mt-4 rounded-xl bg-slate-50 p-4"><p class="text-sm text-slate-600">Total in words</p><p class="mt-1 font-semibold">{summary.total_in_words} Marks Only</p><p class="mt-3 text-sm text-slate-600">Evaluator: {summary.evaluator_name}</p></div></div>
    <footer class="flex shrink-0 justify-between gap-3 border-t p-4"><button onclick={() => showReview=false} class="rounded-lg border px-4 py-2.5 font-semibold">Back to grading</button><button onclick={() => showConfirm=true} disabled={data?.booklet.status==='locked'} class="rounded-lg bg-slate-900 px-4 py-2.5 font-semibold text-white disabled:opacity-50">Finalize and lock</button></footer>
  </div></div>
{/if}

{#if showConfirm}<div class="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/60 p-4"><div role="alertdialog" aria-modal="true" aria-labelledby="lock-title" class="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl"><h2 id="lock-title" class="text-lg font-bold">Finalize this booklet?</h2><p class="mt-2 text-sm leading-6 text-slate-600">This completes grading and prevents further mark changes.</p><div class="mt-6 flex justify-end gap-3"><button onclick={() => showConfirm=false} class="rounded-lg border px-4 py-2">Keep editing</button><button onclick={finalizeBooklet} disabled={saving} class="rounded-lg bg-slate-900 px-4 py-2 font-semibold text-white">{saving ? 'Finalizing…' : 'Confirm lock'}</button></div></div></div>{/if}
<style>
  .ocr-region-card {
    color: var(--text);
    background: var(--surface-raised);
    border: 1px solid var(--border);
  }
  .ocr-region-card:hover {
    background: var(--surface);
    border-color: var(--primary);
  }
  .ocr-region-card.is-focused {
    background: color-mix(in srgb, var(--primary-soft) 72%, var(--surface));
    border-color: var(--primary);
    box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 25%, transparent);
  }
  .ocr-region-meta { color: var(--muted); }
  .ocr-region-state { color: var(--primary); background: var(--primary-soft); }
  .ocr-region-copy {
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-size: 15px;
    line-height: 1.75;
  }
</style>

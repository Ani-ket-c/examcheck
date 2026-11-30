<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type Exam, type BookletItem, type BookletGradingPayload } from '$lib/api';
  type ReviewItem = { booklet: BookletItem; exam: Exam; page: number; question: string; text: string };
  let items = $state<ReviewItem[]>([]);
  let loading = $state(true);
  let error = $state('');

  onMount(async () => {
    try {
      const exams = await api.getExams();
      const bookletSets = await Promise.all(exams.map((exam) => api.getBooklets(exam.id)));
      const assigned = bookletSets.flat().filter((booklet) => ['ready','grading','submitted'].includes(booklet.status));
      const payloads = await Promise.all(assigned.map(async (booklet): Promise<{ booklet: BookletItem; payload: BookletGradingPayload }> => ({booklet, payload: await api.getBookletGradingData(booklet.id)})));
      items = payloads.flatMap(({booklet, payload}) => payload.regions.filter((region) => region.status === 'uninterpretable').map((region) => ({
        booklet,
        exam: exams.find((exam) => exam.id === booklet.exam_id)!,
        page: payload.pages.find((page) => page.id === region.page_id)?.page_number || 0,
        question: region.question_label || 'Unassigned answer',
        text: region.final_text || 'No readable transcription available.'
      })));
    } catch (e) { error = e instanceof Error ? e.message : 'The review list could not load.'; }
    finally { loading = false; }
  });
</script>
<svelte:head><title>Needs review · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-5xl px-6 py-10" style="color:var(--text)">
  <p class="mb-2 text-xs font-semibold uppercase tracking-[.14em]" style="color:var(--primary)">Evaluator</p><h1 class="text-3xl font-semibold tracking-tight">Needs review</h1><p class="mt-2 mb-8 text-sm" style="color:var(--muted)">Answer regions flagged as difficult to read. Open the script to correct the transcription.</p>
  {#if loading}<div class="space-y-3">{#each [1,2,3] as n}<div class="h-24 animate-pulse rounded-xl" style="background:var(--primary-soft)"></div>{/each}</div>
  {:else if error}<div role="alert" class="rounded-lg border p-4 text-sm" style="border-color:var(--danger);color:var(--danger)">{error}</div>
  {:else if !items.length}<div class="rounded-xl border p-10 text-center" style="background:var(--surface);border-color:var(--border)"><h2 class="font-medium">Nothing needs review</h2><p class="mt-2 text-sm" style="color:var(--muted)">Flagged regions from your assigned scripts will appear here.</p></div>
  {:else}<section class="space-y-3">{#each items as item}<article class="flex flex-col gap-4 rounded-xl border p-5 sm:flex-row sm:items-center sm:justify-between" style="background:var(--surface);border-color:var(--border)"><div class="min-w-0"><div class="flex flex-wrap items-center gap-2"><span class="rounded-full px-2.5 py-1 text-xs font-medium" style="background:var(--sand);color:var(--warning)">Page {item.page} · {item.question}</span><span class="font-mono text-xs" style="color:var(--muted)">{item.booklet.anonymised_code}</span></div><p class="mt-3 line-clamp-2 text-sm">{item.text}</p><p class="mt-1 text-xs" style="color:var(--muted)">{item.exam.title}</p></div><a href={`/grade/${item.booklet.id}`} class="shrink-0 rounded-lg px-4 py-2.5 text-center text-sm font-medium text-white no-underline" style="background:var(--primary)">Review script →</a></article>{/each}</section>{/if}
</main>

<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type Exam, type BookletItem } from '$lib/api';
  let booklets = $state<BookletItem[]>([]);
  let exams = $state<Exam[]>([]);
  let loading = $state(true);
  let error = $state('');
  onMount(async () => {
    try { exams = await api.getExams(); booklets = (await Promise.all(exams.map((e) => api.getBooklets(e.id)))).flat(); }
    catch (e) { error = e instanceof Error ? e.message : 'History could not load.'; }
    finally { loading = false; }
  });
  const completed = $derived(booklets.filter((b) => ['submitted','locked'].includes(b.status)));
</script>
<svelte:head><title>My history · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-5xl px-6 py-10" style="color:var(--text)">
  <p class="mb-2 text-xs font-semibold uppercase tracking-[.14em]" style="color:var(--primary)">Evaluator</p><h1 class="text-3xl font-semibold tracking-tight">My grading history</h1><p class="mt-2 mb-8 text-sm" style="color:var(--muted)">Booklets you have submitted or locked.</p>
  {#if loading}<div class="h-36 animate-pulse rounded-xl" style="background:var(--primary-soft)"></div>
  {:else if error}<div role="alert" class="rounded-xl border p-5" style="border-color:var(--danger);color:var(--danger)">{error}</div>
  {:else if !completed.length}<div class="rounded-xl border p-10 text-center" style="background:var(--surface);border-color:var(--border)"><h2 class="font-medium">No completed booklets yet</h2><p class="mt-2 text-sm" style="color:var(--muted)">Submitted work will appear here.</p><a href="/" class="mt-4 inline-block" style="color:var(--primary)">Open my queue →</a></div>
  {:else}<div class="overflow-hidden rounded-xl border" style="background:var(--surface);border-color:var(--border)">{#each completed as b}<a class="flex items-center justify-between border-b px-5 py-4 no-underline" style="border-color:var(--border);color:var(--text)" href={`/grade/${b.id}`}><span><span class="block font-medium">{b.anonymised_code}</span><span class="mt-1 block text-xs" style="color:var(--muted)">{exams.find((e) => e.id === b.exam_id)?.title || 'Exam'}</span></span><span class="rounded-full px-3 py-1 text-xs" style="background:var(--primary-soft);color:var(--primary)">{b.status}</span></a>{/each}</div>{/if}
</main>

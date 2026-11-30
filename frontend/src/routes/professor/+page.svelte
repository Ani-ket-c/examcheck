<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type Exam, type BookletItem } from '$lib/api';
  let exams = $state<Exam[]>([]);
  let booklets = $state<BookletItem[]>([]);
  let loading = $state(true);
  let error = $state('');
  onMount(async () => {
    try {
      exams = await api.getExams();
      const batches = await Promise.all(exams.map((exam) => api.getBooklets(exam.id)));
      booklets = batches.flat();
    } catch (e) { error = e instanceof Error ? e.message : 'Dashboard could not load.'; }
    finally { loading = false; }
  });
  const count = (status: string) => booklets.filter((item) => item.status === status).length;
</script>

<svelte:head><title>Overview · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-7xl px-6 py-9" style="color:var(--text)">
  <div class="mb-8 flex flex-wrap items-end justify-between gap-4">
    <div><p class="mb-2 text-xs font-semibold uppercase tracking-[.14em]" style="color:var(--primary)">Professor overview</p><h1 class="text-3xl font-semibold tracking-tight">Assessment activity</h1><p class="mt-2 text-sm" style="color:var(--muted)">A clear view of your exams and answer booklets.</p></div>
    <a href="/professor/exams" class="rounded-lg px-4 py-2.5 text-sm font-semibold text-white" style="background:var(--primary)">Manage exams</a>
  </div>
  {#if loading}
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{#each [1,2,3,4] as n}<div class="h-28 animate-pulse rounded-xl" style="background:var(--primary-soft)" aria-label="Loading summary"></div>{/each}</div>
  {:else if error}
    <div role="alert" class="rounded-xl border p-5 text-sm" style="background:var(--surface);border-color:var(--danger);color:var(--danger)">{error} <button class="ml-2 underline" onclick={() => location.reload()}>Try again</button></div>
  {:else}
    <section class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {#each [['Active exams', exams.length],['Booklets uploaded', booklets.length],['In progress', count('grading')],['Awaiting assignment', count('ready')]] as card}
        <article class="rounded-xl border p-5" style="background:var(--surface);border-color:var(--border);box-shadow:var(--shadow-soft)"><p class="text-sm" style="color:var(--muted)">{card[0]}</p><p class="mt-3 text-3xl font-semibold tabular-nums">{card[1]}</p></article>
      {/each}
    </section>
    <section class="mt-8 rounded-xl border" style="background:var(--surface);border-color:var(--border)">
      <div class="flex items-center justify-between border-b px-5 py-4" style="border-color:var(--border)"><h2 class="font-semibold">Recent exams</h2><a href="/professor/exams" class="text-sm" style="color:var(--primary)">Open exam setup →</a></div>
      {#if exams.length}
        <div class="divide-y" style="border-color:var(--border)">{#each exams.slice(0,6) as exam}<a href="/professor/exams" class="flex flex-wrap items-center justify-between gap-3 px-5 py-4 no-underline hover:opacity-80"><div><p class="font-medium" style="color:var(--text)">{exam.title}</p><p class="mt-1 text-sm" style="color:var(--muted)">{exam.subject} · {exam.semester}</p></div><span class="rounded-full px-3 py-1 text-xs" style="color:var(--primary);background:var(--primary-soft)">{booklets.filter((b) => b.exam_id === exam.id).length} booklets</span></a>{/each}</div>
      {:else}<div class="p-10 text-center"><p class="font-medium">No exams yet</p><p class="mt-1 text-sm" style="color:var(--muted)">Create an exam to start organizing assessments.</p><a href="/professor/exams" class="mt-4 inline-block" style="color:var(--primary)">Create an exam →</a></div>{/if}
    </section>
  {/if}
</main>

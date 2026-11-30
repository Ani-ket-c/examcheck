<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type Exam, type BookletItem } from '$lib/api';
  let exams = $state<Exam[]>([]);
  let booklets = $state<Record<string,BookletItem[]>>({});
  let loading = $state(true);
  let error = $state('');
  let notice = $state('');
  let publishing = $state('');
  onMount(async () => { try { exams = await api.getExams(); booklets = Object.fromEntries(await Promise.all(exams.map(async (exam) => [exam.id, await api.getBooklets(exam.id)] as const))); } catch(e) { error = e instanceof Error ? e.message : 'Results overview could not load.'; } finally { loading = false; } });
  async function publish(exam: Exam) {
    if (!confirm(`Publish results for ${exam.title}? Students will be able to view their marks and annotated scripts.`)) return;
    publishing = exam.id; error = ''; notice = '';
    try { await api.publishResults(exam.id); exam.results_published = true; notice = `Results published for ${exam.title}.`; }
    catch(e) { error = e instanceof Error ? e.message : 'Results could not be published.'; }
    finally { publishing = ''; }
  }
  async function unpublish(exam: Exam) {
    if (!confirm(`Hide published results for ${exam.title}? Students will no longer be able to view their marks or scans.`)) return;
    publishing = exam.id; error = ''; notice = '';
    try { await api.unpublishResults(exam.id); exam.results_published = false; notice = `Results are hidden for ${exam.title}.`; }
    catch(e) { error = e instanceof Error ? e.message : 'Results could not be hidden.'; }
    finally { publishing = ''; }
  }
</script>
<svelte:head><title>Results · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-6xl px-6 py-10" style="color:var(--text)">
  <p class="mb-2 text-xs font-semibold uppercase tracking-[.14em]" style="color:var(--primary)">Professor</p><h1 class="text-3xl font-semibold tracking-tight">Results</h1><p class="mt-2 mb-8 text-sm" style="color:var(--muted)">Review booklet completion and publish marks when grading is complete.</p>
  {#if error}<div role="alert" class="mb-5 rounded-lg border p-4 text-sm" style="border-color:var(--danger);color:var(--danger)">{error}</div>{/if}{#if notice}<div role="status" class="mb-5 rounded-lg border p-4 text-sm" style="border-color:var(--success);color:var(--success)">{notice}</div>{/if}
  {#if loading}<div class="space-y-3">{#each [1,2,3] as n}<div class="h-28 animate-pulse rounded-xl" style="background:var(--primary-soft)"></div>{/each}</div>
  {:else if !exams.length}<div class="rounded-xl border p-10 text-center" style="background:var(--surface);border-color:var(--border)"><p class="font-medium">No exams to publish</p></div>
  {:else}<section class="space-y-4">{#each exams as exam}{@const rows=booklets[exam.id] || []}{@const done=rows.filter((b)=>b.status==='locked').length}<article class="flex flex-col gap-5 rounded-xl border p-5 sm:flex-row sm:items-center sm:justify-between" style="background:var(--surface);border-color:var(--border)"><div><h2 class="font-semibold">{exam.title}</h2><p class="mt-1 text-sm" style="color:var(--muted)">{exam.subject} · {exam.semester}</p><p class="mt-3 text-sm">{done} of {rows.length} booklets locked</p></div>{#if exam.results_published}<div class="flex items-center gap-3"><span class="rounded-full px-3 py-1.5 text-xs font-medium" style="background:var(--primary-soft);color:var(--primary)">Published</span><button onclick={()=>unpublish(exam)} disabled={!!publishing} class="rounded-lg border px-3 py-2 text-sm font-medium disabled:opacity-50" style="border-color:var(--border);color:var(--text)">{publishing===exam.id?'Updating…':'Hide results'}</button></div>{:else}<button onclick={()=>publish(exam)} disabled={!!publishing || rows.length===0 || done!==rows.length} title={rows.length===0?'Upload booklets before publishing':done!==rows.length?'Lock all booklets before publishing':''} class="rounded-lg px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50" style="background:var(--primary)">{publishing===exam.id?'Publishing…':'Publish results'}</button>{/if}</article>{/each}</section>{/if}
</main>

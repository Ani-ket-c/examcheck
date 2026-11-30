<script lang="ts">
  import { onMount, onDestroy } from 'svelte';
  import { api } from '$lib/api';

  let results = $state<any[]>([]);
  let examStatuses = $state<Array<{exam_id:string;exam_title:string;subject:string;booklet_id:string;status:string;detail:string;results_published:boolean;processing_state:string}>>([]);
  let selectedBookletId = $state<string>('');
  let scriptData = $state<any | null>(null);
  let imageUrls = $state<Record<string,string>>({});
  let loading = $state(true);
  let error = $state<string>('');
  let revaluationReason = $state<Record<string,string>>({});
  let revaluationNotice = $state('');
  let downloadBusy = $state(false);
  let revaluations = $state<Array<{id:string;booklet_id:string;question_number:string;reason:string;status:string;outcome:string}>>([]);

  onMount(async () => {
    try {
      results = await api.getStudentResults();
      examStatuses = await api.getStudentExamStatuses();
      revaluations = await api.getMyRevaluations();
      if (results.length > 0) {
        selectedBookletId = results[0].booklet_id;
        await loadScript(selectedBookletId);
      }
    } catch (e: any) {
      error = e.message;
    } finally {
      loading = false;
    }
  });

  onDestroy(() => Object.values(imageUrls).forEach((url) => URL.revokeObjectURL(url)));

  async function loadScript(bId: string) {
    loading = true;
    error = '';
    try {
      scriptData = await api.getStudentScript(bId);
      Object.values(imageUrls).forEach((url) => URL.revokeObjectURL(url));
      imageUrls = Object.fromEntries(await Promise.all(scriptData.pages.map(async (p:any) => [p.id, await api.getPageImageUrl(p.image_path)] as const)));
    } catch (e: any) {
      error = e.message;
    } finally {
      loading = false;
    }
  }

  function handleSelectBooklet(bId: string) {
    selectedBookletId = bId;
    loadScript(bId);
  }

  async function submitRevaluation(questionId: string) {
    if (!selectedBookletId || (revaluationReason[questionId] || '').trim().length < 10) return;
    error = ''; revaluationNotice = '';
    try {
      await api.submitRevaluation(selectedBookletId, questionId, revaluationReason[questionId]);
      revaluationNotice = 'Your revaluation request has been submitted.';
      revaluationReason[questionId] = '';
      revaluations = await api.getMyRevaluations();
    } catch (e) { error = e instanceof Error ? e.message : 'Request could not be submitted.'; }
  }

  async function downloadMarksCard() {
    if (!selectedBookletId) return;
    downloadBusy = true; error = '';
    try { await api.downloadMarksCard(selectedBookletId); }
    catch (e) { error = e instanceof Error ? e.message : 'Could not download the marks card.'; }
    finally { downloadBusy = false; }
  }
</script>

<div class="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full">
  <div class="flex items-center justify-between mb-8 pb-4 border-b border-slate-200">
    <div>
      <h1 class="text-2xl font-black text-slate-900 tracking-tight">Student Examination Script & Marks</h1>
      <p class="text-xs text-slate-500 mt-1">
        Official read-only view of your final human-awarded evaluation and annotated answer sheet.
      </p>
    </div>
    <span class="text-xs font-bold px-3 py-1 bg-emerald-100 text-emerald-800 rounded-full border border-emerald-300">
      Verified Human Evaluation
    </span>
  </div>

  {#if !loading && examStatuses.some((exam) => !exam.results_published)}
    <section class="mb-6 rounded-2xl border p-5" style="background:var(--surface);border-color:var(--border)">
      <h2 class="text-base font-semibold" style="color:var(--text)">Results being prepared</h2>
      <p class="mt-1 text-sm" style="color:var(--muted)">Your exam records stay private. Marks and scanned scripts appear here after results are published.</p>
      <div class="mt-4 grid gap-3 sm:grid-cols-2">
        {#each examStatuses.filter((exam) => !exam.results_published) as exam, i (`${exam.exam_id}-${exam.booklet_id}-${i}`)}
          <div class="rounded-xl border p-4" style="background:var(--canvas);border-color:var(--border)">
            <p class="font-medium" style="color:var(--text)">{exam.exam_title}</p>
            <p class="mt-1 text-sm" style="color:var(--muted)">{exam.subject || 'Examination'} · {exam.detail}</p>
          </div>
        {/each}
      </div>
    </section>
  {/if}

  {#if error}
    <div class="p-4 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-medium mb-6">
      ⚠️ {error}
    </div>
  {/if}
  {#if revaluationNotice}<div role="status" class="mb-5 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">{revaluationNotice}</div>{/if}

  {#if !loading && results.length > 1}
    <section class="mb-6 rounded-2xl border p-5" style="background:var(--surface);border-color:var(--border)">
      <h2 class="font-semibold">Published results</h2>
      <div class="mt-3 flex flex-wrap gap-2">{#each results as result}<div class="rounded-xl border p-3" style="background:var(--surface-raised);border-color:var(--border)"><button onclick={() => handleSelectBooklet(result.booklet_id)} class="text-left text-sm" style="color:var(--text)"><span class="block font-medium">{result.exam_title}</span><span class="mt-1 block text-xs" style="color:var(--muted)">{result.total_awarded} marks · {result.total_in_words}</span></button><div class="mt-2 flex gap-3 text-xs"><a href="/student/results/{result.exam_id}" style="color:var(--primary)">Result details</a><a href="/student/revaluation/{result.exam_id}" style="color:var(--primary)">Revaluation</a></div></div>{/each}</div>
    </section>
  {/if}

  {#if loading}
    <div class="flex items-center justify-center p-16">
      <div class="animate-spin rounded-full h-10 w-10 border-b-2 border-exam-red"></div>
    </div>
  {:else if !scriptData}
    <div class="bg-white rounded-2xl p-12 text-center text-slate-500 text-sm border border-slate-200">
      No published results found for your enrollment number yet.
    </div>
  {:else}
    <!-- Summary Header Card -->
    <div class="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm mb-8 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-6">
      <div>
        <h2 class="text-xl font-black text-slate-900">{scriptData.exam_title}</h2>
        <div class="mt-2 text-xs text-slate-600 space-y-1">
          <div>Total Marks Awarded: <strong class="text-exam-red text-base font-black">{scriptData.total_awarded}</strong></div>
          <div class="font-bold text-slate-800 examiner-ink text-sm">
            In Words: {scriptData.total_in_words} Marks Only
          </div>
        </div>
      </div>

      <div class="text-right">
        <span class="text-xs font-mono font-bold bg-slate-100 text-slate-700 px-3 py-1.5 rounded-lg border border-slate-300">
          Booklet Ref: {scriptData.booklet_id.slice(0, 8)}
        </span>
        <button onclick={downloadMarksCard} disabled={downloadBusy} class="mt-3 block w-full rounded-lg px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60" style="background:var(--primary)">{downloadBusy?'Preparing…':'Download marks card'}</button>
      </div>
    </div>

    <!-- Question-wise Awarded Marks Breakdown -->
    <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm mb-8">
      <h3 class="text-sm font-bold text-slate-900 uppercase tracking-wider mb-4">Question-wise Score & Evaluator Comments</h3>
      <div class="divide-y divide-slate-100 text-xs">
        {#each scriptData.questions as q}
          <div class="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div>
              <span class="font-bold text-slate-900 text-sm">{q.number}</span>
              <span class="text-slate-400 ml-2">(Max: {q.max_marks})</span>
              <p class="text-slate-600 mt-1 italic">{q.comment || 'No specific comment provided.'}</p>
              <details class="mt-3 max-w-xl">
                <summary class="cursor-pointer text-xs font-semibold text-teal-700">Request a revaluation</summary>
                <form class="mt-3 space-y-2" onsubmit={(event) => { event.preventDefault(); submitRevaluation(q.question_id); }}>
                  <label class="sr-only" for="reval-{q.question_id}">Reason for revaluation of {q.number}</label>
                  <textarea id="reval-{q.question_id}" rows="2" minlength="10" maxlength="2000" required bind:value={revaluationReason[q.question_id]} placeholder="Explain which part of the marking you would like reviewed." class="w-full rounded-lg border border-slate-200 bg-white p-2.5 text-sm"></textarea>
                  <button class="rounded-lg bg-teal-700 px-3 py-2 text-xs font-semibold text-white">Submit request</button>
                </form>
              </details>
            </div>
            <div class="text-right shrink-0">
              <span class="text-base font-black text-exam-red">{q.awarded_marks} Marks</span>
            </div>
          </div>
        {/each}
      </div>
    </div>

    {#if revaluations.filter((r) => r.booklet_id === selectedBookletId).length}
      <div class="mb-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 class="mb-3 text-sm font-semibold">My revaluation requests</h3>
        {#each revaluations.filter((r) => r.booklet_id === selectedBookletId) as request}
          <div class="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 py-3 text-sm"><span>{request.question_number}</span><span class="rounded-full bg-teal-50 px-3 py-1 text-xs text-teal-800">{request.status.replace('_',' ')}</span>{#if request.outcome}<p class="w-full text-sm text-slate-600">{request.outcome}</p>{/if}</div>
        {/each}
      </div>
    {/if}

    <!-- Annotated Page Scans Viewer -->
    <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
      <h3 class="text-sm font-bold text-slate-900 uppercase tracking-wider mb-4">Annotated Answer Booklet Pages</h3>
      <div class="space-y-6">
        {#each scriptData.pages as p}
          <div class="border border-slate-200 rounded-xl overflow-hidden p-4 bg-slate-50">
            <div class="flex justify-between items-center text-xs font-bold text-slate-600 mb-2">
              <span>Page {p.page_number}</span>
              <span class="uppercase font-semibold text-[10px] bg-slate-200 px-2 py-0.5 rounded">{p.page_role}</span>
            </div>
            <img src={imageUrls[p.id] || ''} alt="Page {p.page_number}" class="w-full max-w-3xl mx-auto rounded shadow-sm border border-slate-200" />
          </div>
        {/each}
      </div>
    </div>
  {/if}
</div>

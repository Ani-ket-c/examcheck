<script lang="ts">
  import { onDestroy, onMount } from 'svelte';
  import { api, type Exam, type BookletItem } from '$lib/api';
  let exams = $state<Exam[]>([]);
  let booklets = $state<BookletItem[]>([]);
  let evaluators = $state<Array<{id:string;name:string}>>([]);
  let examId = $state('');
  let evaluatorId = $state('');
  let selected = $state<string[]>([]);
  let retrying = $state<string[]>([]);
  let confirmingDeleteId = $state('');
  let deletingId = $state('');
  let loading = $state(true);
  let saving = $state(false);
  let error = $state('');
  let notice = $state('');
  let statusRefreshTimer: number | undefined;
  let statusRefreshInFlight = false;

  onMount(async () => {
    statusRefreshTimer = window.setInterval(() => { void refreshProcessingStatuses(); }, 2500);
    try {
      exams = await api.getExams();
      const requestedExam = new URLSearchParams(window.location.search).get('exam');
      examId = requestedExam && exams.some((exam) => exam.id === requestedExam) ? requestedExam : (exams[0]?.id || '');
      if (examId) await loadExam();
    }
    catch(e) { error = e instanceof Error ? e.message : 'Booklets could not load.'; }
    finally { loading = false; }
  });

  onDestroy(() => {
    if (statusRefreshTimer !== undefined) window.clearInterval(statusRefreshTimer);
  });

  async function loadExam() {
    loading = true; error = ''; selected = [];
    try { [booklets, evaluators] = await Promise.all([api.getBooklets(examId), api.getEvaluators(examId)]); evaluatorId = evaluators[0]?.id || ''; }
    catch(e) { error = e instanceof Error ? e.message : 'Booklets could not load.'; }
    finally { loading = false; }
  }

  async function refreshProcessingStatuses() {
    if (loading || statusRefreshInFlight || document.visibilityState !== 'visible' || !examId) return;
    if (!booklets.some((booklet) => booklet.status === 'uploaded' || booklet.status === 'processing')) return;
    const requestedExamId = examId;
    statusRefreshInFlight = true;
    try {
      const latest = await api.getBooklets(requestedExamId);
      if (requestedExamId !== examId) return;
      booklets = latest;
      selected = selected.filter((id) => latest.some((booklet) => booklet.id === id && booklet.status !== 'locked'));
    } catch {
      // Keep the last known rows; the next interval will retry automatically.
    } finally {
      statusRefreshInFlight = false;
    }
  }
  function toggle(id: string, checked: boolean) { selected = checked ? [...selected, id] : selected.filter((item) => item !== id); }
  async function assign() {
    if (!examId || !evaluatorId || !selected.length) return;
    saving = true; error = ''; notice = '';
    try { const result = await api.assignBooklets(examId, evaluatorId, selected); notice = `${result.assigned_count} booklet${result.assigned_count === 1 ? '' : 's'} assigned.`; await loadExam(); }
    catch(e) { error = e instanceof Error ? e.message : 'Assignments could not be saved.'; }
    finally { saving = false; }
  }
  async function retry(booklet: BookletItem) {
    if (retrying.includes(booklet.id)) return;
    retrying = [...retrying, booklet.id]; error = ''; notice = '';
    try {
      const queued = await api.retryBookletProcessing(booklet.id);
      booklets = booklets.map((item) => item.id === queued.id ? queued : item);
      notice = `OCR retry queued for ${booklet.anonymised_code}.`;
    } catch (e) { error = e instanceof Error ? e.message : 'OCR retry could not be queued.'; }
    finally { retrying = retrying.filter((id) => id !== booklet.id); }
  }
  async function deleteBooklet(booklet: BookletItem) {
    if (deletingId === booklet.id) return;
    deletingId = booklet.id; error = ''; notice = '';
    try {
      await api.deleteBooklet(booklet.id);
      booklets = booklets.filter((item) => item.id !== booklet.id);
      selected = selected.filter((id) => id !== booklet.id);
      confirmingDeleteId = '';
      notice = `Booklet ${booklet.anonymised_code} was deleted.`;
    } catch (e) { error = e instanceof Error ? e.message : 'Booklet could not be deleted.'; }
    finally { deletingId = ''; }
  }
</script>
<svelte:head><title>Booklet assignments · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-6xl px-6 py-10" style="color:var(--text)">
  <p class="mb-2 text-xs font-semibold uppercase tracking-[.14em]" style="color:var(--primary)">Professor</p><h1 class="text-3xl font-semibold tracking-tight">Booklet assignments</h1><p class="mt-2 mb-8 text-sm" style="color:var(--muted)">Assign anonymised scripts to evaluators. Student identity is not shown in this list.</p>
  {#if error}<div role="alert" class="mb-5 rounded-lg border p-4 text-sm" style="border-color:var(--danger);color:var(--danger)">{error}</div>{/if}
  {#if notice}<div role="status" class="mb-5 rounded-lg border p-4 text-sm" style="border-color:var(--success);color:var(--success)">{notice}</div>{/if}
  {#if booklets.some((booklet) => booklet.status === 'uploaded' || booklet.status === 'processing')}<p role="status" class="-mt-4 mb-5 text-xs" style="color:var(--muted)">New scans are processing. This list refreshes automatically.</p>{/if}
  <section class="mb-5 flex flex-wrap items-end gap-4 rounded-xl border p-5" style="background:var(--surface);border-color:var(--border)">
    <div class="min-w-56 flex-1"><label for="assignment-exam" class="mb-1 block text-xs font-medium">Exam</label><select id="assignment-exam" bind:value={examId} onchange={loadExam} class="w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)">{#each exams as exam}<option value={exam.id}>{exam.title}</option>{/each}</select></div>
    <div class="min-w-48 flex-1"><label for="assignment-evaluator" class="mb-1 block text-xs font-medium">Evaluator</label><select id="assignment-evaluator" bind:value={evaluatorId} class="w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)">{#each evaluators as person}<option value={person.id}>{person.name}</option>{/each}</select></div>
    <button onclick={assign} disabled={saving || !selected.length || !evaluatorId} class="rounded-lg px-4 py-2 text-sm font-semibold text-white disabled:opacity-50" style="background:var(--primary)">{saving ? 'Assigning…' : `Assign ${selected.length || ''} selected`}</button>
  </section>
  {#if loading}<div class="h-48 animate-pulse rounded-xl" style="background:var(--primary-soft)"></div>
  {:else if !booklets.length}<div class="rounded-xl border p-10 text-center" style="background:var(--surface);border-color:var(--border)"><p class="font-medium">No booklets for this exam yet</p><a href="/professor/exams" class="mt-3 inline-block text-sm" style="color:var(--primary)">Upload a booklet →</a></div>
  {:else}
    <section class="overflow-hidden rounded-xl border" style="background:var(--surface);border-color:var(--border)" aria-label="Answer booklets">
      <div class="hidden grid-cols-[32px_minmax(0,1.2fr)_minmax(0,1fr)_auto] gap-3 border-b px-5 py-3 text-xs font-medium sm:grid" style="border-color:var(--border);color:var(--muted)">
        <span></span><span>Answer copy</span><span>Evaluator assignment</span><span>Professor review</span>
      </div>
      {#each booklets as booklet}
        <article class="grid grid-cols-[26px_minmax(0,1fr)_auto] items-center gap-x-3 gap-y-2 border-b px-4 py-4 text-sm sm:grid-cols-[32px_minmax(0,1.2fr)_minmax(0,1fr)_auto] sm:px-5" style="border-color:var(--border)">
          <input aria-label="Select {booklet.anonymised_code} for evaluator assignment" type="checkbox" checked={selected.includes(booklet.id)} disabled={booklet.status === 'locked'} onchange={(e) => toggle(booklet.id, e.currentTarget.checked)} />
          <div class="min-w-0">
            <span class="block truncate font-medium">{booklet.anonymised_code}</span>
            <span class="text-xs capitalize" style="color:var(--muted)">{booklet.status}</span>
          </div>
          <span class="col-start-2 row-start-2 text-xs sm:col-start-auto sm:row-start-auto" style="color:var(--muted)">
            {booklet.assigned_to ? (evaluators.find((e) => e.id === booklet.assigned_to)?.name || 'Assigned') : 'Unassigned'}
          </span>
          <div class="col-start-3 row-span-2 flex flex-wrap items-center justify-end gap-2 sm:col-start-auto sm:row-span-1">
            {#if ['ready', 'grading', 'submitted', 'locked'].includes(booklet.status)}
              <a href={`/grade/${booklet.id}`} class="whitespace-nowrap rounded-lg border px-3 py-2 text-center text-xs font-semibold no-underline" style="border-color:var(--primary);color:var(--primary)">Open copy →</a>
            {:else if booklet.status === 'failed'}
              <button type="button" onclick={() => retry(booklet)} disabled={retrying.includes(booklet.id)} class="whitespace-nowrap rounded-lg border px-3 py-2 text-xs font-medium disabled:opacity-60" style="border-color:var(--danger);color:var(--danger)" title={booklet.processing_error || 'Scan preparation failed'}>{retrying.includes(booklet.id) ? 'Retrying…' : 'Retry OCR'}</button>
            {:else}
              <span class="whitespace-nowrap rounded-lg border px-3 py-2 text-center text-xs" style="border-color:var(--border);color:var(--muted)" title="OCR status refreshes automatically">{booklet.status === 'processing' ? 'OCR processing…' : 'Queued for OCR'}</span>
            {/if}
            {#if ['uploaded', 'failed', 'ready'].includes(booklet.status)}
              {#if confirmingDeleteId === booklet.id}
                <span class="text-xs" style="color:var(--danger)">Delete this copy?</span>
                <button type="button" onclick={() => deleteBooklet(booklet)} disabled={deletingId === booklet.id} class="whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold text-white disabled:opacity-60" style="background:var(--danger)">{deletingId === booklet.id ? 'Deleting…' : 'Confirm delete'}</button>
                <button type="button" onclick={() => confirmingDeleteId = ''} class="rounded-lg border px-3 py-2 text-xs" style="border-color:var(--border);color:var(--muted)">Cancel</button>
              {:else}
                <button type="button" onclick={() => confirmingDeleteId = booklet.id} class="whitespace-nowrap rounded-lg border px-3 py-2 text-xs" style="border-color:var(--border);color:var(--muted)">Delete</button>
              {/if}
            {/if}
          </div>
        </article>
      {/each}
    </section>
  {/if}
</main>

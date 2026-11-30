<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type CollectionSummary, type Exam, type PairedResearchBooklet } from '$lib/api';

  let exams = $state<Exam[]>([]);
  let selectedExamId = $state('');
  let summary = $state<CollectionSummary | null>(null);
  let pairedData = $state<PairedResearchBooklet[]>([]);
  let loading = $state(true);
  let exporting = $state(false);
  let error = $state('');

  onMount(async () => {
    try {
      exams = await api.getExams();
      if (exams.length) {
        selectedExamId = exams[0].id;
        await loadSummary(selectedExamId);
      }
    } catch (e) {
      error = e instanceof Error ? e.message : 'Could not load collection activity.';
    } finally {
      loading = false;
    }
  });

  async function loadSummary(id: string) {
    loading = true;
    error = '';
    try {
      const [nextSummary, nextPairedData] = await Promise.all([
        api.getCollectionSummary(id),
        api.getPairedResearchData(id)
      ]);
      summary = nextSummary;
      pairedData = nextPairedData;
    } catch (e) {
      error = e instanceof Error ? e.message : 'Could not load collection activity.';
      summary = null;
      pairedData = [];
    } finally {
      loading = false;
    }
  }

  async function download(format: 'csv' | 'json') {
    if (!selectedExamId) return;
    exporting = true;
    error = '';
    try {
      await api.downloadResearchExport(selectedExamId, format);
    } catch (e) {
      error = e instanceof Error ? e.message : 'The export could not be downloaded.';
    } finally {
      exporting = false;
    }
  }

  function changeExam(event: Event) {
    selectedExamId = (event.currentTarget as HTMLSelectElement).value;
    void loadSummary(selectedExamId);
  }
</script>

<svelte:head>
  <title>Collection activity · ExamCheck</title>
  <meta name="description" content="Review secure collection activity and download records for future research." />
</svelte:head>

<main class="mx-auto w-full max-w-6xl px-5 py-8 sm:px-8">
  <header class="mb-8 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
    <div>
      <p class="mb-2 text-sm font-semibold tracking-wide" style="color:var(--primary)">FACULTY WORKSPACE</p>
      <h1 class="text-3xl font-semibold tracking-tight" style="color:var(--text)">AI marks &amp; research data</h1>
      <p class="mt-2 max-w-2xl text-sm leading-6" style="color:var(--muted)">
        Review Groq evidence and policy-computed marks alongside saved human marks. This professor-only view keeps AI results out of the evaluator workspace.
      </p>
    </div>
    <div class="flex flex-wrap gap-2">
      <button onclick={() => download('csv')} disabled={!selectedExamId || exporting} class="rounded-lg border px-4 py-2.5 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-50" style="border-color:var(--border);background:var(--surface);color:var(--text)">
        {exporting ? 'Preparing…' : 'Download CSV'}
      </button>
      <button onclick={() => download('json')} disabled={!selectedExamId || exporting} class="rounded-lg px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50" style="background:var(--primary)">
        Download JSON
      </button>
    </div>
  </header>

  <section class="mb-6 rounded-2xl border p-5 sm:flex sm:items-center sm:justify-between" style="background:var(--surface);border-color:var(--border);box-shadow:var(--shadow-soft)">
    <div>
      <h2 class="text-base font-semibold" style="color:var(--text)">Choose an exam</h2>
      <p class="mt-1 text-sm" style="color:var(--muted)">Downloads contain de-identified evaluation records for research use.</p>
    </div>
    <label class="mt-4 block sm:mt-0">
      <span class="sr-only">Exam</span>
      <select value={selectedExamId} onchange={changeExam} disabled={!exams.length} class="min-w-64 rounded-lg border px-3.5 py-2.5 text-sm" style="background:var(--canvas);border-color:var(--border);color:var(--text)">
        {#each exams as exam (exam.id)}
          <option value={exam.id}>{exam.title} · {exam.semester || exam.academic_year || 'Exam'}</option>
        {/each}
      </select>
    </label>
  </section>

  {#if error}
    <div role="alert" class="mb-5 rounded-xl border px-4 py-3 text-sm" style="border-color:#e6c4bc;background:#fbefeb;color:#753c32">{error}</div>
  {/if}

  {#if loading}
    <div class="rounded-2xl border p-12 text-center text-sm" style="background:var(--surface);border-color:var(--border);color:var(--muted)" aria-live="polite">Loading collection activity…</div>
  {:else if !exams.length}
    <div class="rounded-2xl border p-12 text-center" style="background:var(--surface);border-color:var(--border)">
      <h2 class="text-lg font-semibold" style="color:var(--text)">No exams yet</h2>
      <p class="mt-2 text-sm" style="color:var(--muted)">Collection activity will appear after an exam and its answer scripts are set up.</p>
      <a href="/professor/exams" class="mt-5 inline-flex rounded-lg px-4 py-2.5 text-sm font-semibold text-white" style="background:var(--primary)">Set up an exam</a>
    </div>
  {:else if summary}
    <section aria-label="Collection summary">
      <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {#each [
          { label: 'Answer scripts', value: summary.booklets, note: 'in this exam' },
          { label: 'Evidence records', value: summary.evidence_records, note: 'collected in the background' },
          { label: 'Policy records', value: summary.computed_records, note: 'stored for research use' },
          { label: 'Human evaluations', value: summary.human_records, note: 'saved with the marking record' }
        ] as card (card.label)}
          <article class="rounded-2xl border p-5" style="background:var(--surface);border-color:var(--border);box-shadow:var(--shadow-soft)">
            <p class="text-sm font-medium" style="color:var(--muted)">{card.label}</p>
            <p class="mt-3 text-3xl font-semibold tabular-nums" style="color:var(--text)">{card.value.toLocaleString()}</p>
            <p class="mt-2 text-xs" style="color:var(--muted)">{card.note}</p>
          </article>
        {/each}
      </div>

      <div class="mt-6 rounded-2xl border p-6" style="background:var(--surface);border-color:var(--border)">
        <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 class="text-base font-semibold" style="color:var(--text)">Background collection</h2>
            <p class="mt-1 text-sm" style="color:var(--muted)">These records do not appear in the evaluator’s grading workspace.</p>
          </div>
          <span class="inline-flex w-fit items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold" style="background:{summary.collection_ready ? 'var(--primary-soft)' : 'var(--canvas)'};color:var(--primary)">
            <span aria-hidden="true">{summary.collection_ready ? '●' : '○'}</span>
            {summary.collection_ready ? 'Collection active' : 'Waiting for scripts'}
          </span>
        </div>
        <div class="mt-5 flex flex-wrap gap-2">
          {#each Object.entries(summary.status_counts) as [status, count] (status)}
            <span class="rounded-lg border px-3 py-2 text-xs font-medium" style="border-color:var(--border);color:var(--text)">{status.replaceAll('_', ' ')} <strong class="ml-1 tabular-nums">{count}</strong></span>
          {/each}
          {#if !Object.keys(summary.status_counts).length}<span class="text-sm" style="color:var(--muted)">No scripts have been uploaded for this exam.</span>{/if}
        </div>
      </div>

      <section class="mt-6 space-y-4" aria-label="Professor-only AI and human mark records">
        <div class="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 class="text-xl font-semibold" style="color:var(--text)">Booklet results</h2>
            <p class="mt-1 text-sm" style="color:var(--muted)">AI evidence is scored against the rubric, then the policy engine converts it to marks. Human marks are stored independently.</p>
          </div>
          <span class="text-xs font-medium" style="color:var(--muted)">Visible to professors only</span>
        </div>
        {#if !pairedData.length}
          <div class="rounded-2xl border p-6 text-sm" style="background:var(--surface);border-color:var(--border);color:var(--muted)">
            No answer booklets are available for this exam yet.
          </div>
        {:else}
          {#each pairedData as booklet (booklet.booklet_id)}
            <article class="overflow-hidden rounded-2xl border" style="background:var(--surface);border-color:var(--border);box-shadow:var(--shadow-soft)">
              <header class="flex flex-wrap items-center justify-between gap-3 border-b px-5 py-4" style="border-color:var(--border)">
                <div>
                  <h3 class="font-semibold" style="color:var(--text)">Booklet {booklet.anonymised_code}</h3>
                  <p class="mt-1 text-xs capitalize" style="color:var(--muted)">Status: {booklet.status.replaceAll('_', ' ')}</p>
                </div>
                <span class="rounded-full px-3 py-1 text-xs font-semibold" style="background:var(--primary-soft);color:var(--primary)">Research record</span>
              </header>
              <div class="divide-y" style="--tw-divide-opacity:1">
                {#each booklet.questions as question (question.question_id)}
                  <section class="px-5 py-5" style="border-color:var(--border)">
                    <div class="flex flex-wrap items-baseline justify-between gap-2">
                      <h4 class="font-semibold" style="color:var(--text)">{question.question_number}</h4>
                      <span class="text-xs" style="color:var(--muted)">Maximum {question.max_marks} marks</span>
                    </div>
                    <div class="mt-3 grid gap-3 sm:grid-cols-2">
                      <div class="rounded-xl border p-4" style="border-color:var(--border);background:var(--canvas)">
                        <p class="text-xs font-semibold uppercase tracking-wide" style="color:var(--muted)">Human evaluator</p>
                        <p class="mt-2 text-2xl font-semibold tabular-nums" style="color:var(--text)">{question.human_marks === null ? 'Not graded' : `${question.human_marks} / ${question.max_marks}`}</p>
                        {#if question.human_comment}<p class="mt-2 text-sm" style="color:var(--muted)">{question.human_comment}</p>{/if}
                      </div>
                      <div class="rounded-xl border p-4" style="border-color:var(--border);background:var(--canvas)">
                        <p class="text-xs font-semibold uppercase tracking-wide" style="color:var(--muted)">AI evaluation</p>
                        <p class="mt-2 text-2xl font-semibold tabular-nums" style="color:var(--primary)">{question.llm_computed_marks === null ? 'Processing / unavailable' : `${question.llm_computed_marks} / ${question.max_marks}`}</p>
                        {#if question.llm_evidence_scores.length}
                          <ul class="mt-3 space-y-2">
                            {#each question.llm_evidence_scores as evidence (`${evidence.criterion_id}-${evidence.prompt_version}`)}
                              <li class="rounded-lg border px-3 py-2" style="border-color:var(--border);background:var(--surface)">
                                <p class="text-xs font-semibold" style="color:var(--text)">{evidence.level.replaceAll('_', ' ')}</p>
                                <p class="mt-1 text-xs leading-5" style="color:var(--muted)">{evidence.justification}</p>
                              </li>
                            {/each}
                          </ul>
                        {:else}
                          <p class="mt-2 text-xs" style="color:var(--muted)">No criterion evidence stored for this question yet.</p>
                        {/if}
                      </div>
                    </div>
                  </section>
                {/each}
              </div>
            </article>
          {/each}
        {/if}
      </section>
    </section>
  {/if}
</main>

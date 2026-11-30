<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type Exam, type BookletItem } from '$lib/api';

  let exams = $state<Exam[]>([]);
  let selectedExamId = $state<string>('');
  let booklets = $state<BookletItem[]>([]);
  let loading = $state(true);
  let error = $state<string>('');
  let search = $state('');
  let statusFilter = $state('all');
  let visibleBooklets = $derived(booklets.filter((b) =>
    (statusFilter === 'all' || b.status === statusFilter) &&
    b.anonymised_code.toLowerCase().includes(search.trim().toLowerCase())
  ));

  onMount(async () => {
    try {
      exams = await api.getExams();
      if (exams.length > 0) {
        selectedExamId = exams[0].id;
        await loadBooklets(selectedExamId);
      }
    } catch (e: any) {
      error = e.message || 'Failed to load exams';
    } finally {
      loading = false;
    }
  });

  async function loadBooklets(examId: string) {
    loading = true;
    error = '';
    try {
      booklets = await api.getBooklets(examId);
    } catch (e: any) {
      error = e.message;
    } finally {
      loading = false;
    }
  }

  function handleExamChange(e: Event) {
    const val = (e.target as HTMLSelectElement).value;
    selectedExamId = val;
    loadBooklets(val);
  }
</script>

<div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full">
  <!-- Hero Banner -->
  <div class="bg-white rounded-2xl text-slate-900 p-8 mb-8 shadow-sm border border-slate-200">
    <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-6">
      <div>
        <div class="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-red-50 border border-red-100 text-red-800 text-xs font-semibold uppercase tracking-wider mb-3">
          <span>Evaluation workspace</span>
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
        </div>
        <h1 class="text-3xl font-extrabold tracking-tight">Answer Booklet Grading Queue</h1>
        <p class="text-slate-600 mt-2 text-sm max-w-2xl">
          Review anonymised answer booklets against the approved rubric. Record marks question by question in half-mark increments.
        </p>
      </div>

      <!-- Quick Action Buttons -->
      <div class="flex flex-wrap items-center gap-3">
        <a
          href="/professor/exams"
          class="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-lg text-sm font-semibold transition-colors border border-slate-200"
        >
          ⚙️ Exam Outline & Setup
        </a>
      </div>
    </div>
  </div>

  <!-- Exam Selector & Queue Header -->
  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-5">
    <div class="flex items-center gap-3">
      <label for="exam-select" class="text-sm font-bold text-slate-700">Select Exam:</label>
      <select
        id="exam-select"
        value={selectedExamId}
        onchange={handleExamChange}
        class="bg-white border border-slate-300 rounded-lg px-3.5 py-2 text-sm font-semibold text-slate-800 shadow-sm focus:outline-none focus:ring-2 focus:ring-exam-red"
      >
        {#each exams as exam}
          <option value={exam.id}>{exam.title} ({exam.semester})</option>
        {/each}
      </select>
    </div>

    <div class="text-xs text-slate-500 font-medium">
      {booklets.filter((b) => b.status !== 'locked').length} remaining
    </div>
  </div>

  {#if !loading && booklets.length > 0}
    <div class="mb-6 flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:flex-row sm:items-center" role="search">
      <label class="sr-only" for="queue-search">Search anonymised booklet code</label>
      <input id="queue-search" type="search" bind:value={search} placeholder="Search booklet code" class="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm sm:max-w-xs" />
      <label class="sr-only" for="queue-status">Filter by status</label>
      <select id="queue-status" bind:value={statusFilter} class="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
        <option value="all">All statuses</option><option value="ready">Ready</option><option value="grading">In progress</option><option value="submitted">Submitted</option><option value="locked">Locked</option><option value="processing">Processing</option>
      </select>
      <span class="text-xs text-slate-500 sm:ml-auto">Showing {visibleBooklets.length} of {booklets.length}</span>
    </div>
  {/if}

  {#if error}
    <div class="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-800 mb-6 font-medium">
      ⚠️ {error}
    </div>
  {/if}

  {#if loading}
    <div class="flex items-center justify-center p-16">
      <div class="animate-spin rounded-full h-10 w-10 border-b-2 border-exam-red"></div>
    </div>
  {:else if booklets.length === 0}
    <div class="bg-white border border-slate-200 rounded-2xl p-12 text-center shadow-sm">
      <p class="text-slate-500 text-sm">No booklets found for this exam yet.</p>
      <a href="/professor/exams" class="mt-4 inline-block px-4 py-2 bg-exam-red text-white text-sm font-semibold rounded-lg shadow-sm">
        Upload Booklet PDF
      </a>
    </div>
  {:else}
    <!-- Booklet Cards Grid -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {#each visibleBooklets as b}
        <div class="bg-white rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition-shadow p-6 flex flex-col justify-between">
          <div>
            <div class="flex items-center justify-between mb-4">
              <span class="text-xs font-mono font-bold px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 border border-slate-200">
                {b.anonymised_code}
              </span>
              {#if b.status === 'locked'}
                <span class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-slate-800 text-white">
                  🔒 Locked
                </span>
              {:else if b.status === 'grading'}
                <span class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 border border-amber-200">
                  ✏️ In Grading
                </span>
              {:else if b.status === 'ready'}
                <span class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200">
                  Ready to Grade
                </span>
              {:else}
                <span class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 border border-blue-200">
                  {b.status}
                </span>
              {/if}
            </div>

            <h3 class="text-lg font-bold text-slate-900 tracking-tight">Answer Booklet</h3>
            <p class="text-xs text-slate-500 mt-1">Anonymised barcode for blind checking.</p>

            <div class="mt-4 pt-4 border-t border-slate-100 text-xs text-slate-600">
              <span class="font-medium text-slate-500">Blind evaluation</span>
              <span class="mx-2 text-slate-300">·</span>
              <span class="font-medium text-slate-500">Half-mark scoring</span>
            </div>
          </div>

          <div class="mt-6 pt-4 border-t border-slate-100">
            <a
              href={`/grade/${b.id}`}
              class="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-exam-red hover:bg-exam-darkred text-white text-sm font-bold shadow-sm transition-colors"
            >
              <span>Launch Grading Workspace</span>
              <span>→</span>
            </a>
          </div>
        </div>
      {/each}
    </div>
    {#if visibleBooklets.length === 0}
      <div class="mt-4 rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">No booklets match those filters. Adjust your search or status.</div>
    {/if}
  {/if}
</div>

<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type Exam } from '$lib/api';
  type Question = {id:string; number:string; text:string; max_marks:number; is_compulsory:boolean; choice_group?:string; attempt_rule?:string};
  type Criterion = {id:string; criterion_text:string; weight:number};
  let exams = $state<Exam[]>([]);
  let questions = $state<Question[]>([]);
  let criteria = $state<Record<string,Criterion[]>>({});
  let examId = $state('');
  let loading = $state(true);
  let error = $state('');
  onMount(async () => { try { exams = await api.getExams(); examId = exams[0]?.id || ''; if (examId) await loadExam(); } catch(e) { error = e instanceof Error ? e.message : 'Exam reference could not load.'; } finally { loading = false; } });
  async function loadExam() {
    loading = true; error = '';
    try { questions = await api.getExamQuestions(examId); criteria = Object.fromEntries(await Promise.all(questions.map(async (q) => [q.id, await api.getQuestionCriteria(q.id)] as const))); }
    catch(e) { error = e instanceof Error ? e.message : 'Exam reference could not load.'; }
    finally { loading = false; }
  }
</script>
<svelte:head><title>Exam reference · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-5xl px-6 py-10" style="color:var(--text)">
  <p class="mb-2 text-xs font-semibold uppercase tracking-[.14em]" style="color:var(--primary)">Evaluator</p><h1 class="text-3xl font-semibold tracking-tight">Exam reference</h1><p class="mt-2 mb-7 text-sm" style="color:var(--muted)">Read-only outline and rubric for exams in your queue.</p>
  {#if exams.length > 1}<label for="exam-reference" class="mb-2 block text-xs font-medium">Choose an exam</label><select id="exam-reference" bind:value={examId} onchange={loadExam} class="mb-6 rounded-lg border px-3 py-2 text-sm" style="background:var(--surface);border-color:var(--border)">{#each exams as exam}<option value={exam.id}>{exam.title} · {exam.semester}</option>{/each}</select>{/if}
  {#if error}<div role="alert" class="rounded-lg border p-4 text-sm" style="border-color:var(--danger);color:var(--danger)">{error}</div>
  {:else if loading}<div class="space-y-3">{#each [1,2,3] as n}<div class="h-24 animate-pulse rounded-xl" style="background:var(--primary-soft)"></div>{/each}</div>
  {:else if !questions.length}<div class="rounded-xl border p-10 text-center" style="background:var(--surface);border-color:var(--border)"><p class="font-medium">No exam outline available</p><p class="mt-2 text-sm" style="color:var(--muted)">The professor has not added questions yet.</p></div>
  {:else}<section class="space-y-3">{#each questions as question}<article class="rounded-xl border p-5" style="background:var(--surface);border-color:var(--border)"><div class="flex flex-wrap items-start justify-between gap-3"><div><h2 class="font-semibold">{question.number}</h2><p class="mt-1 text-sm" style="color:var(--muted)">{question.text}</p>{#if question.choice_group}<p class="mt-2 text-xs" style="color:var(--warning)">Choice: {question.choice_group}</p>{/if}{#if question.attempt_rule}<p class="mt-1 text-xs" style="color:var(--muted)">Attempt rule: {question.attempt_rule}</p>{/if}</div><span class="rounded-full px-3 py-1 text-xs tabular-nums" style="background:var(--primary-soft);color:var(--primary)">Max {question.max_marks}</span></div>{#if criteria[question.id]?.length}<div class="mt-4 border-t pt-4" style="border-color:var(--border)"><h3 class="mb-2 text-xs font-semibold uppercase tracking-wide" style="color:var(--muted)">Rubric</h3><ul class="space-y-2">{#each criteria[question.id] as criterion}<li class="flex justify-between gap-4 text-sm"><span>{criterion.criterion_text}</span><span class="shrink-0 tabular-nums" style="color:var(--muted)">{criterion.weight} pts</span></li>{/each}</ul></div>{/if}</article>{/each}</section>{/if}
</main>

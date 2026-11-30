<script lang="ts">
  import { onMount } from 'svelte';
  import { api, type Exam, type QuestionPaperDraft, type QuestionPaperDraftQuestion } from '$lib/api';

  let exams = $state<Exam[]>([]);
  let studentMapping = $state<any[]>([]);
  let loading = $state(true);
  let error = $state('');
  let successMsg = $state('');
  let outlineExamId = $state('');
  let outlineQuestions = $state<Array<{id:string;number:string;text:string;max_marks:number;is_compulsory:boolean;criteria:Array<{id:string;criterion_text:string;weight:number}>}>>([]);
  let questionPaperDraft = $state<QuestionPaperDraft | null>(null);
  let questionPaperFileInput: HTMLInputElement | null = $state(null);
  let extractingQuestionPaper = $state(false);
  let applyingQuestionPaper = $state(false);
  let questionPaperMessage = $state('');
  let policyLeniency = $state(1);
  let policyLevels = $state({fully_met:1,partially_met:0.55,present_but_unexplained:0.2,not_met:0});
  let questionLeniency = $state<Record<string,string>>({});
  let policyVersion = $state(0);
  let savingPolicy = $state(false);
  let policyNotice = $state('');
  let questionNumber = $state('Q1');
  let questionText = $state('');
  let questionMaxMarks = $state(10);
  let criterionDrafts = $state<Record<string, {text:string;weight:number}>>({});

  // New Exam Form
  let title = $state('CS402: Advanced Algorithms');
  let subject = $state('Computer Science');
  let semester = $state('Semester VI (Spring 2025)');
  let academicYear = $state('2024-2025');
  let totalMarks = $state(70);

  // Upload Form
  let uploadExamId = $state('');
  let fileInput: HTMLInputElement | null = $state(null);
  let uploading = $state(false);
  let uploadReady = $state(false);
  let uploadReadinessMessage = $state('Choose an exam to check its approved outline.');
  let questionPaperReviewAvailable = $state(false);
  let uploadFileSelected = $state(false);
  let mappingFileInput: HTMLInputElement | null = $state(null);
  let mappingFileName = $state('');
  let importingMapping = $state(false);

  onMount(async () => {
    await loadExams();
  });

  async function loadExams() {
    loading = true;
    try {
      exams = await api.getExams();
      const requestedExamId = new URLSearchParams(window.location.search).get('exam');
      const initialExamId = requestedExamId && exams.some((exam) => exam.id === requestedExamId)
        ? requestedExamId : exams[0]?.id;
      if (initialExamId) await selectExam(initialExamId);
    } catch (e: any) {
      error = e.message;
    } finally {
      loading = false;
    }
  }

  async function loadOutline(examId: string) {
    const questions = await api.getExamQuestions(examId);
    const loadedQuestions = await Promise.all(questions.map(async q => ({...q, criteria: await api.getQuestionCriteria(q.id)})));
    if (examId !== outlineExamId) return;
    outlineQuestions = loadedQuestions;
    for (const q of outlineQuestions) {
      const allocated = q.criteria.reduce((sum, c) => sum + Number(c.weight || 0), 0);
      criterionDrafts[q.id] ??= {text:'',weight:Math.max(0, Number(q.max_marks) - allocated)};
    }
  }

  async function checkUploadReadiness() {
    const examId = uploadExamId;
    uploadReady = false;
    questionPaperReviewAvailable = false;
    if (!examId) { uploadReadinessMessage = 'Choose an exam to check its outline.'; return; }
    try {
      const questions = await api.getExamQuestions(examId);
      if (examId !== uploadExamId) return;
      if (!questions.length) {
        const draft = await api.getLatestQuestionPaperDraft(examId);
        if (examId !== uploadExamId) return;
        if (draft?.status === 'ready' && draft.questions.length) {
          questionPaperReviewAvailable = true;
          uploadReadinessMessage = `The ${draft.questions.length}-question paper draft is ready. Review and approve its questions and suggested criteria before uploading scripts.`;
        } else {
          uploadReadinessMessage = 'Set up and approve the exam questions and scoring criteria below before uploading scripts.';
        }
        return;
      }
      const missing = [];
      for (const question of questions) {
        const criteria = await api.getQuestionCriteria(question.id);
        if (examId !== uploadExamId) return;
        const allocated = criteria.reduce((sum, criterion) => sum + Number(criterion.weight || 0), 0);
        if (!criteria.length) missing.push(`${question.number} (no criteria)`);
        else if (Math.abs(allocated - question.max_marks) > 0.02) missing.push(`${question.number} (${allocated} / ${question.max_marks} marks)`);
      }
      if (missing.length) { uploadReadinessMessage = `Balance the scoring criteria for: ${missing.slice(0, 6).join(', ')}${missing.length > 6 ? ', …' : ''}.`; return; }
      uploadReady = true;
      uploadReadinessMessage = `${questions.length} questions have scoring criteria. Handwritten scripts can be uploaded.`;
    } catch (e) { uploadReadinessMessage = e instanceof Error ? e.message : 'Could not check the exam outline.'; }
  }

  async function selectExam(examId: string) {
    uploadExamId = examId;
    outlineExamId = examId;
    outlineQuestions = [];
    questionPaperDraft = null;
    studentMapping = [];
    criterionDrafts = {};
    questionPaperMessage = '';
    policyLeniency = 1;
    policyLevels = {fully_met:1,partially_met:0.55,present_but_unexplained:0.2,not_met:0};
    questionLeniency = {};
    policyVersion = 0;
    policyNotice = '';
    uploadFileSelected = !!fileInput?.files?.length;
    uploadReady = false;
    questionPaperReviewAvailable = false;
    uploadReadinessMessage = 'Checking the selected exam outline…';
    error = '';
    await Promise.all([
      loadOutline(examId), loadQuestionPaperDraft(examId), loadPolicy(examId),
      loadMapping(examId), checkUploadReadiness()
    ]);
  }

  async function handleUploadExamChange() {
    await selectExam(uploadExamId);
  }

  async function loadQuestionPaperDraft(examId: string) {
    questionPaperMessage = '';
    try {
      const draft = await api.getLatestQuestionPaperDraft(examId);
      if (examId !== outlineExamId) return;
      questionPaperDraft = draft;
      if (questionPaperDraft && ['pending', 'processing'].includes(questionPaperDraft.status)) {
        void watchQuestionPaperDraft(examId, questionPaperDraft.id);
      }
    }
    catch (e) {
      if (examId !== outlineExamId) return;
      questionPaperMessage = e instanceof Error ? e.message : 'Saved question-paper draft could not load.';
    }
  }

  async function watchQuestionPaperDraft(examId:string, draftId:string) {
    for (let attempt = 0; attempt < 240; attempt++) {
      await new Promise((resolve) => setTimeout(resolve, 2500));
      if (outlineExamId !== examId) return;
      try {
        const latest = await api.getLatestQuestionPaperDraft(examId);
        if (!latest || latest.id !== draftId) return;
        questionPaperDraft = latest;
        if (latest.status === 'ready') {
          questionPaperMessage = `Found ${latest.questions.length} draft questions. Review every question and mark allocation before approval.`;
          return;
        }
        if (latest.status === 'failed') {
          questionPaperMessage = latest.processing_error || 'Question extraction could not finish. Your PDF is saved; you can retry by uploading it again.';
          return;
        }
        questionPaperMessage = attempt > 35
          ? 'Still reading this long paper locally. Your saved draft will update when extraction finishes.'
          : 'Reading the paper and drafting questions…';
      } catch { return; }
    }
    if (questionPaperDraft?.id === draftId) questionPaperMessage = 'Extraction is still running. Your paper and draft status are saved; you can return to this exam later.';
  }

  async function loadPolicy(examId: string) {
    policyNotice = '';
    try {
      const versions = await api.getPolicyRules(examId);
      if (examId !== outlineExamId) return;
      const latest = versions[0];
      const rules = latest?.rules_json || {};
      const levels = (rules.level_map || {}) as Record<string, number>;
      policyLeniency = Number(rules.leniency ?? 1);
      policyLevels = {
        fully_met: Number(levels.fully_met ?? 1),
        partially_met: Number(levels.partially_met ?? 0.55),
        present_but_unexplained: Number(levels.present_but_unexplained ?? 0.2),
        not_met: Number(levels.not_met ?? 0),
      };
      policyVersion = latest?.version || 0;
      const overrides = (rules.questions || {}) as Record<string, {leniency?:number}>;
      questionLeniency = Object.fromEntries(Object.entries(overrides).map(([number, rule]) => [number, String(rule.leniency ?? '')]));
    } catch (e) {
      if (examId !== outlineExamId) return;
      error = e instanceof Error ? e.message : 'Grading policy could not load.';
    }
  }

  async function handleOutlineExamChange() {
    await selectExam(outlineExamId);
  }

  async function handleQuestionPaperUpload() {
    const file = questionPaperFileInput?.files?.[0];
    if (!outlineExamId || !file) { questionPaperMessage = 'Choose a question-paper PDF first.'; return; }
    extractingQuestionPaper = true; questionPaperMessage = ''; error = '';
    try {
      questionPaperDraft = await api.uploadQuestionPaper(outlineExamId, file);
      if (questionPaperFileInput) questionPaperFileInput.value = '';
      questionPaperMessage = 'Paper saved. Reading pages and drafting questions in the background; you can leave this page and return later.';
      void watchQuestionPaperDraft(outlineExamId, questionPaperDraft.id);
    } catch (e) { questionPaperMessage = e instanceof Error ? e.message : 'Could not extract the question paper.'; }
    finally { extractingQuestionPaper = false; }
  }

  async function openOriginalQuestionPaper() {
    if (!questionPaperDraft || !outlineExamId) return;
    const popup = window.open('about:blank', '_blank');
    try {
      const url = await api.openQuestionPaperSource(outlineExamId, questionPaperDraft.id);
      if (popup) popup.location.href = url;
      else window.location.href = url;
    } catch (e) {
      popup?.close();
      questionPaperMessage = e instanceof Error ? e.message : 'Could not open the uploaded question paper.';
    }
  }

  function addDraftQuestion() {
    if (!questionPaperDraft) return;
    const next = questionPaperDraft.questions.length + 1;
    questionPaperDraft = {...questionPaperDraft, questions:[...questionPaperDraft.questions, {
      number:`Q${next}`, text:'', max_marks:0, criteria:[], source_pages:[], is_compulsory:true
    }]};
  }

  function addDraftCriterion(questionIndex:number) {
    if (!questionPaperDraft) return;
    const questions = questionPaperDraft.questions.map((q, i) => i === questionIndex
      ? {...q, criteria:[...q.criteria, {text:'', marks:Math.max(0, Number(q.max_marks) - q.criteria.reduce((sum, criterion) => sum + Number(criterion.marks || 0), 0)), suggested:false}]} : q);
    questionPaperDraft = {...questionPaperDraft, questions};
  }

  function removeDraftQuestion(questionIndex:number) {
    if (!questionPaperDraft) return;
    questionPaperDraft = {...questionPaperDraft, questions:questionPaperDraft.questions.filter((_, i) => i !== questionIndex)};
  }

  function removeDraftCriterion(questionIndex:number, criterionIndex:number) {
    if (!questionPaperDraft) return;
    const questions = questionPaperDraft.questions.map((q, i) => i === questionIndex
      ? {...q, criteria:q.criteria.filter((_, j) => j !== criterionIndex)} : q);
    questionPaperDraft = {...questionPaperDraft, questions};
  }

  async function approveQuestionPaperDraft() {
    if (!questionPaperDraft || !outlineExamId) return;
    applyingQuestionPaper = true; questionPaperMessage = ''; error = '';
    try {
      const result = await api.applyQuestionPaperDraft(outlineExamId, questionPaperDraft.id, questionPaperDraft.questions);
      await loadOutline(outlineExamId);
      if (uploadExamId === outlineExamId) await checkUploadReadiness();
      questionPaperDraft = await api.getLatestQuestionPaperDraft(outlineExamId);
      const protectedText = result.protected_existing_questions.length ? ` Existing questions with booklets were preserved: ${result.protected_existing_questions.join(', ')}.` : '';
      questionPaperMessage = `${result.message}${protectedText}`;
    } catch (e) { questionPaperMessage = e instanceof Error ? e.message : 'The reviewed outline could not be approved.'; }
    finally { applyingQuestionPaper = false; }
  }

  async function savePolicy(e: SubmitEvent) {
    e.preventDefault();
    if (!outlineExamId) return;
    savingPolicy = true; error = ''; successMsg = ''; policyNotice = '';
    try {
      const questions = Object.fromEntries(Object.entries(questionLeniency)
        .filter(([, value]) => value !== '' && Number.isFinite(Number(value)))
        .map(([number, value]) => [number, {leniency:Number(value)}]));
      const saved = await api.savePolicyRules(outlineExamId, {
        leniency:Number(policyLeniency),
        level_map:Object.fromEntries(Object.entries(policyLevels).map(([key,value]) => [key,Number(value)])),
        questions,
      });
      policyVersion = saved.version;
      policyNotice = `Policy version ${saved.version} saved. It will apply to scripts processed from now on.`;
    } catch (e) {
      error = e instanceof Error ? e.message : 'Grading policy could not be saved.';
    } finally { savingPolicy = false; }
  }

  function setQuestionLeniency(number: string, value: string) {
    questionLeniency = {...questionLeniency, [number]:value};
  }

  async function handleAddQuestion(e: Event) {
    e.preventDefault(); if (!outlineExamId) return;
    error=''; successMsg='';
    try {
      await api.createExamQuestion(outlineExamId, {number:questionNumber.trim(),text:questionText.trim(),max_marks:Number(questionMaxMarks),is_compulsory:true,position:outlineQuestions.length});
      await loadOutline(outlineExamId); questionNumber=`Q${outlineQuestions.length+1}`; questionText='';
      if (uploadExamId === outlineExamId) await checkUploadReadiness();
      successMsg='Question added to the exam outline.';
    } catch(e) { error=e instanceof Error?e.message:'Could not add question.'; }
  }

  async function handleAddCriterion(questionId:string) {
    const draft=criterionDrafts[questionId]; if(!draft?.text.trim()) return;
    error=''; successMsg='';
    try {
      const criteria=await api.getQuestionCriteria(questionId);
      await api.createRubricCriterion(questionId,{criterion_text:draft.text.trim(),weight:Number(draft.weight),position:criteria.length});
      const question = outlineQuestions.find(q => q.id === questionId);
      const remaining = Math.max(0, Number(question?.max_marks || 0) - criteria.reduce((sum, c) => sum + Number(c.weight || 0), 0) - Number(draft.weight));
      criterionDrafts[questionId]={text:'',weight:remaining}; await loadOutline(outlineExamId); successMsg='Rubric criterion added.';
      if (uploadExamId === outlineExamId) await checkUploadReadiness();
    } catch(e) { error=e instanceof Error?e.message:'Could not add rubric criterion.'; }
  }

  async function loadMapping(examId: string) {
    try {
      const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : '';
      const res = await fetch(`/api/exams/${examId}/student-mapping`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {}
      });
      if (res.ok) {
        const mapping = await res.json();
        if (examId === uploadExamId) studentMapping = mapping;
      }
    } catch {
      // ignore
    }
  }

  async function handleCreateExam(e: Event) {
    e.preventDefault();
    error = '';
    successMsg = '';
    try {
      const newExam = await api.createExam({
        title,
        subject,
        semester,
        academic_year: academicYear,
        total_marks: Number(totalMarks)
      });
      successMsg = `Created exam: ${newExam.title}`;
      await loadExams();
      await selectExam(newExam.id);
    } catch (e: any) {
      error = e.message;
    }
  }

  async function handleUploadPdf() {
    if (!fileInput?.files?.length || !uploadExamId) {
      alert('Please select an exam and a PDF file to upload');
      return;
    }
    uploading = true;
    error = '';
    successMsg = '';

    try {
      const file = fileInput.files[0];
      const booklet = await api.uploadBooklet(uploadExamId, file);
      successMsg = `Answer script accepted. Reference ${booklet.anonymised_code} has been created, and page preparation is underway.`;
      if (fileInput) fileInput.value = '';
      uploadFileSelected = false;
    } catch (e: any) {
      error = e.message;
    } finally {
      uploading = false;
    }
  }

  async function handleImportMapping() {
    if (!uploadExamId || !mappingFileInput?.files?.length) return;
    importingMapping = true; error = ''; successMsg = '';
    try {
      const result = await api.importStudentMapping(uploadExamId, mappingFileInput.files[0]);
      successMsg = `Mapped ${result.mapped_count} booklet${result.mapped_count === 1 ? '' : 's'} to student records.`;
      mappingFileInput.value = '';
      mappingFileName = '';
      await loadMapping(uploadExamId);
    } catch (e) { error = e instanceof Error ? e.message : 'Could not import the CSV mapping.'; }
    finally { importingMapping = false; }
  }
</script>

<div class="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full">
  <div class="flex items-center justify-between mb-8 pb-4 border-b border-slate-200">
    <div>
      <h1 class="text-2xl font-semibold text-slate-900 tracking-tight">Exam administration</h1>
      <p class="text-xs text-slate-500 mt-1">Configure exams, rubrics, and upload raw student handwritten PDF booklets.</p>
    </div>
    <a href="/professor/research" class="rounded-lg px-4 py-2 text-xs font-semibold text-white shadow-sm flex items-center gap-1.5" style="background:var(--primary)">
      <span>Collection activity</span>
    </a>
  </div>

  {#if successMsg}
    <div class="mb-6 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
      ✓ {successMsg}
    </div>
  {/if}

  {#if error}
    <div class="mb-6 p-4 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-semibold">
      ⚠️ {error}
    </div>
  {/if}

  <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
    <!-- Section 1: Upload Booklet PDF -->
    <div class="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm flex flex-col justify-between">
      <div>
        <div class="flex items-center space-x-2 mb-2">
          <span class="text-xl">📄</span>
          <h2 class="text-base font-extrabold text-slate-900">Upload Scanned Answer Booklet PDF</h2>
        </div>
        <p class="text-xs text-slate-500 mb-6 leading-relaxed">
          Upload multi-page scanned PDF answer scripts. ExamCheck checks each file, prepares page images, assigns an anonymised booklet code, and records background evidence for quality review.
        </p>

        <div class="space-y-4">
          <div>
            <label for="exam-target-select" class="block text-xs font-bold text-slate-700 mb-1">Target Exam:</label>
            <select
              id="exam-target-select"
              bind:value={uploadExamId}
              onchange={handleUploadExamChange}
              class="w-full text-xs font-semibold bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:ring-2 focus:ring-exam-red"
            >
              {#each exams as ex}
                <option value={ex.id}>{ex.title} ({ex.semester})</option>
              {/each}
            </select>
          </div>

          <div>
            <label for="pdf-booklet-file" class="block text-xs font-bold text-slate-700 mb-1">Select PDF Script:</label>
            <input
              id="pdf-booklet-file"
              type="file"
              accept=".pdf,application/pdf"
              bind:this={fileInput}
              onchange={() => uploadFileSelected = !!fileInput?.files?.length}
              class="w-full text-xs text-slate-600 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-slate-100 file:text-slate-700 hover:file:bg-slate-200 cursor-pointer"
            />
          </div>
        </div>
        <div id="upload-readiness" class="mt-3 rounded-lg border px-3 py-2 text-xs" style="border-color:var(--border);color:var(--muted)">
          <p>{uploadReady && !uploadFileSelected ? 'Exam outline is ready. Choose a scanned answer-booklet PDF to enable upload.' : uploadReadinessMessage}</p>
          {#if questionPaperReviewAvailable}
            <a href="#exam-outline" class="mt-2 inline-flex font-semibold underline underline-offset-2" style="color:var(--primary)">Review and approve the extracted questions ↓</a>
          {/if}
        </div>
      </div>

      <div class="mt-8 pt-4 border-t border-slate-100">
        <button
          onclick={handleUploadPdf}
          disabled={uploading || !uploadReady || !uploadFileSelected}
          aria-describedby="upload-readiness"
          class="w-full py-2.5 bg-exam-red hover:bg-exam-darkred text-white text-xs font-bold rounded-xl shadow-sm transition-colors flex items-center justify-center gap-2 disabled:cursor-not-allowed disabled:opacity-50 disabled:saturate-50"
        >
          {#if uploading}
            <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
          {/if}
          <span>{uploading ? 'Preparing booklet…' : !uploadReady ? 'Approve the exam outline to continue' : !uploadFileSelected ? 'Choose a PDF to enable upload' : 'Upload & Ingest Booklet PDF'}</span>
        </button>
      </div>
    </div>

    <!-- Section 2: Create New Exam Blueprint -->
    <div class="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm">
      <div class="flex items-center space-x-2 mb-2">
        <span class="text-xl">🏛️</span>
        <h2 class="text-base font-extrabold text-slate-900">Define New Exam Blueprint</h2>
      </div>
      <p class="text-xs text-slate-500 mb-6">
        Specify Indian university course information and maximum total paper marks.
      </p>

      <form onsubmit={handleCreateExam} class="space-y-4">
        <div>
          <label for="exam-title-field" class="block text-xs font-bold text-slate-700 mb-1">Course Code & Title:</label>
          <input
            id="exam-title-field"
            type="text"
            bind:value={title}
            required
            class="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 font-medium"
          />
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label for="exam-subject-field" class="block text-xs font-bold text-slate-700 mb-1">Department / Subject:</label>
            <input
              id="exam-subject-field"
              type="text"
              bind:value={subject}
              class="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
            />
          </div>
          <div>
            <label for="exam-total-marks-field" class="block text-xs font-bold text-slate-700 mb-1">Total Marks:</label>
            <input
              id="exam-total-marks-field"
              type="number"
              bind:value={totalMarks}
              class="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 font-bold text-exam-red"
            />
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label for="exam-sem-field" class="block text-xs font-bold text-slate-700 mb-1">Semester:</label>
            <input
              id="exam-sem-field"
              type="text"
              bind:value={semester}
              class="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
            />
          </div>
          <div>
            <label for="exam-acad-year-field" class="block text-xs font-bold text-slate-700 mb-1">Academic Year:</label>
            <input
              id="exam-acad-year-field"
              type="text"
              bind:value={academicYear}
              class="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
            />
          </div>
        </div>

        <div class="pt-2">
          <button
            type="submit"
            class="w-full py-2.5 bg-slate-900 hover:bg-black text-white text-xs font-bold rounded-xl shadow-sm transition-colors"
          >
            Create Exam
          </button>
        </div>
      </form>
    </div>
  </div>

  <section id="exam-outline" class="mt-8 scroll-mt-6 rounded-2xl border p-6 shadow-sm" style="background:var(--surface);border-color:var(--border)">
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div><h2 class="text-base font-semibold">Exam outline & rubric</h2><p class="mt-1 text-sm" style="color:var(--muted)">Add questions and marking criteria before scripts are assigned. OCR text can only be matched to questions that exist here.</p></div>
      <label class="text-xs font-medium">Exam
        <select aria-label="Exam outline" bind:value={outlineExamId} onchange={handleOutlineExamChange} class="ml-2 rounded-lg border px-3 py-2" style="background:var(--surface-raised);border-color:var(--border)">
          {#each exams as ex}<option value={ex.id}>{ex.title}</option>{/each}
        </select>
      </label>
    </div>
    {#if outlineExamId}
      <div class="mt-5 rounded-2xl border p-5 sm:p-6" style="background:var(--surface-raised);border-color:var(--border)">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="text-xs font-semibold uppercase tracking-wider" style="color:var(--primary)">Step 1 · Question paper</p>
            <h3 class="mt-1 text-lg font-semibold">Build the outline from your exam PDF</h3>
            <p class="mt-1 max-w-3xl text-sm" style="color:var(--muted)">Question numbers and printed marks are detected from PDF text or PaddleOCR. This step works without Ollama. Add the professor's detailed scoring criteria because question papers usually do not contain a marking rubric.</p>
          </div>
          {#if outlineQuestions.length}<span class="rounded-full px-3 py-1 text-xs font-medium" style="background:var(--primary-soft);color:var(--primary)">{outlineQuestions.length} approved questions</span>{/if}
        </div>
        <div class="mt-4 grid gap-3 rounded-xl border p-4 sm:grid-cols-[1fr_auto] sm:items-end" style="background:var(--surface);border-color:var(--border)">
          <label for="question-paper-pdf" class="text-xs font-medium">Question paper PDF
            <input id="question-paper-pdf" bind:this={questionPaperFileInput} type="file" accept="application/pdf,.pdf" class="mt-2 block w-full text-sm" />
          </label>
          <button type="button" onclick={handleQuestionPaperUpload} disabled={extractingQuestionPaper || !!(questionPaperDraft && ['pending', 'processing'].includes(questionPaperDraft.status)) || !exams.find((ex) => ex.id === outlineExamId) || !!exams.find((ex) => ex.id === outlineExamId)?.results_published} class="rounded-lg px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50" style="background:var(--primary)">{extractingQuestionPaper || (questionPaperDraft && ['pending', 'processing'].includes(questionPaperDraft.status)) ? 'Reading paper…' : 'Extract question draft'}</button>
        </div>
        {#if questionPaperMessage}<p role="status" class="mt-3 rounded-lg border px-3 py-2.5 text-sm" style="border-color:var(--border);color:var(--text)">{questionPaperMessage}</p>{/if}
        {#if questionPaperDraft}
          <div class="mt-4 rounded-xl border p-4" style="background:var(--surface);border-color:var(--border)">
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div><p class="text-sm font-semibold">Step 2 · Review extracted questions</p><p class="mt-1 text-xs" style="color:var(--muted)">{questionPaperDraft.uploaded_filename} · {questionPaperDraft.page_count} pages · {questionPaperDraft.extraction_source}</p><button type="button" onclick={openOriginalQuestionPaper} class="mt-1 inline-block text-xs font-semibold underline" style="color:var(--primary)">Open original question paper</button></div>
              {#if questionPaperDraft.applied_at}<span class="rounded-full px-3 py-1 text-xs font-semibold" style="background:var(--primary-soft);color:var(--primary)">Outline approved</span>{:else}<span class="rounded-full border px-3 py-1 text-xs" style="border-color:var(--border);color:var(--muted)">Needs professor review</span>{/if}
            </div>
            {#if questionPaperDraft.status === 'processing' || questionPaperDraft.status === 'pending'}<p role="status" class="mt-3 rounded-lg border p-3 text-sm" style="border-color:var(--border);color:var(--muted)">Reading this paper in the background. You can safely leave and return; the saved draft will appear here when ready.</p>{/if}
            {#if questionPaperDraft.status === 'failed'}<p role="alert" class="mt-3 rounded-lg border p-3 text-sm" style="border-color:#efb1ac;color:#a3312a">{questionPaperDraft.processing_error || 'Could not extract this question paper. Upload a clearer scan or add questions manually.'}</p>{/if}
            {#if questionPaperDraft.status === 'ready' && !questionPaperDraft.questions.length}<p role="alert" class="mt-3 rounded-lg border p-3 text-sm" style="border-color:#efb1ac;color:#a3312a">Question boundaries were not clear enough to segment automatically. Use the extracted text below and add the questions manually.</p>{/if}
            {#if questionPaperDraft.warnings.length}<div class="mt-3 rounded-lg border p-3 text-xs" style="border-color:#e8c98a;color:#78550b"><p class="font-semibold">Review these extraction notes</p><ul class="mt-1 list-inside list-disc space-y-1">{#each questionPaperDraft.warnings as warning}<li>{warning}</li>{/each}</ul></div>{/if}
            {#if questionPaperDraft.extracted_text}<details class="mt-3 rounded-xl border" style="border-color:var(--border)"><summary class="cursor-pointer px-3 py-2 text-xs font-semibold">View extracted text ({questionPaperDraft.extracted_text.length.toLocaleString()} characters)</summary><pre class="max-h-80 overflow-auto whitespace-pre-wrap border-t p-3 text-xs" style="border-color:var(--border);color:var(--muted)">{questionPaperDraft.extracted_text}</pre></details>{/if}
            {#if questionPaperDraft.status === 'ready'}<div class="mt-3 space-y-3">
              {#each questionPaperDraft.questions as q, questionIndex}
                {@const criterionTotal = q.criteria.reduce((sum, criterion) => sum + Number(criterion.marks || 0), 0)}
                <article class="rounded-xl border p-4" style="border-color:var(--border)">
                  <div class="grid gap-3 sm:grid-cols-[130px_1fr_120px_auto] sm:items-end">
                    <label class="text-xs font-medium">Question number<input bind:value={q.number} class="mt-1 w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)" /></label>
                    <label class="text-xs font-medium">Question prompt<textarea bind:value={q.text} rows="2" class="mt-1 w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)"></textarea></label>
                    <label class="text-xs font-medium">Maximum marks<input type="number" min="0" step="0.5" bind:value={q.max_marks} class="mt-1 w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)" /></label>
                    <button type="button" onclick={() => removeDraftQuestion(questionIndex)} class="rounded-lg border px-3 py-2 text-sm" style="border-color:var(--border);color:var(--muted)">Remove</button>
                  </div>
                  <div class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs" style="color:var(--muted)">
                    <span>Source page{q.source_pages.length === 1 ? '' : 's'}: {q.source_pages.length ? q.source_pages.join(', ') : 'not detected'}</span>
                    <span>Criteria total: <strong class={Math.abs(criterionTotal - Number(q.max_marks)) <= 0.02 ? 'text-emerald-700' : 'text-amber-700'}>{criterionTotal.toFixed(2)} / {Number(q.max_marks || 0).toFixed(2)}</strong></span>
                    {#if !q.is_compulsory}<span>Optional / choice question</span>{/if}
                  </div>
                  <div class="mt-3 space-y-2">
                    {#each q.criteria as criterion, criterionIndex}
                      <div class="grid gap-2 sm:grid-cols-[1fr_120px_auto]">
                        <label class="sr-only" for="criterion-{questionIndex}-{criterionIndex}">Scoring criterion</label>
                        <input id="criterion-{questionIndex}-{criterionIndex}" bind:value={criterion.text} placeholder="Scoring criterion" class="rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)" />
                        <label class="relative text-xs"><span class="sr-only">Marks for this criterion</span><input aria-label="Marks for criterion {criterionIndex + 1}" type="number" min="0" step="0.5" bind:value={criterion.marks} class="w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)" /><span class="pointer-events-none absolute right-3 top-2.5" style="color:var(--muted)">marks</span></label>
                        <div class="flex items-center justify-between gap-2 sm:justify-start">{#if criterion.suggested}<span class="rounded-full px-2 py-1 text-[11px]" style="background:var(--primary-soft);color:var(--primary)">Suggested · review</span>{/if}<button type="button" aria-label="Remove criterion" onclick={() => removeDraftCriterion(questionIndex, criterionIndex)} class="rounded-lg border px-3 py-2 text-sm" style="border-color:var(--border)">×</button></div>
                      </div>
                    {/each}
                  </div>
                  <button type="button" onclick={() => addDraftCriterion(questionIndex)} class="mt-2 rounded-lg border px-3 py-2 text-xs font-medium" style="border-color:var(--border)">+ Add scoring criterion</button>
                </article>
              {/each}
            </div>
            <div class="mt-4 flex flex-wrap items-center justify-between gap-3 border-t pt-4" style="border-color:var(--border)">
              <button type="button" onclick={addDraftQuestion} class="rounded-lg border px-3 py-2 text-sm font-medium" style="border-color:var(--border)">+ Add a missed question</button>
              <button type="button" onclick={approveQuestionPaperDraft} disabled={applyingQuestionPaper || !questionPaperDraft.questions.length} class="rounded-lg px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50" style="background:var(--primary)">{applyingQuestionPaper ? 'Saving approved outline…' : 'Approve questions and scoring matrix'}</button>
            </div>
            <p class="mt-2 text-xs" style="color:var(--muted)">Approval requires each question to have a maximum mark and criteria whose marks add up exactly to that maximum. AI suggestions remain drafts until you approve them.</p>
            {/if}
          </div>
        {/if}
        <div class="mt-4 grid gap-3 sm:grid-cols-3">
          <div class="rounded-xl border p-3 text-xs" style="border-color:var(--border)"><strong>1. Upload</strong><p class="mt-1" style="color:var(--muted)">PDF text extraction plus OCR for scanned pages.</p></div>
          <div class="rounded-xl border p-3 text-xs" style="border-color:var(--border)"><strong>2. Review</strong><p class="mt-1" style="color:var(--muted)">Correct wording, marks, criteria, and add anything missed.</p></div>
          <div class="rounded-xl border p-3 text-xs" style="border-color:var(--border)"><strong>3. Approve and grade</strong><p class="mt-1" style="color:var(--muted)">Only your approved rubric is used for later script evidence scoring.</p></div>
        </div>
      </div>
      <form onsubmit={handleAddQuestion} class="mt-5 grid grid-cols-1 gap-3 rounded-xl border p-4 sm:grid-cols-12" style="background:var(--surface-raised);border-color:var(--border)">
        <label class="text-xs sm:col-span-2">Number<input bind:value={questionNumber} required class="mt-1 w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface);border-color:var(--border)" placeholder="Q1(a)" /></label>
        <label class="text-xs sm:col-span-7">Question prompt<input bind:value={questionText} required class="mt-1 w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface);border-color:var(--border)" placeholder="What should the student answer?" /></label>
        <label class="text-xs sm:col-span-1">Max<input type="number" min="0.5" step="0.5" bind:value={questionMaxMarks} required class="mt-1 w-full rounded-lg border px-3 py-2 text-sm" style="background:var(--surface);border-color:var(--border)" /></label>
        <button class="self-end rounded-lg px-4 py-2 text-sm font-semibold text-white sm:col-span-2" style="background:var(--primary)">Add missed question manually</button>
      </form>
      {#if outlineQuestions.length}
        <div class="mt-4 space-y-3">
          {#each outlineQuestions as q}
            {@const criteriaMarks = q.criteria.reduce((sum, criterion) => sum + Number(criterion.weight || 0), 0)}
            <article class="rounded-xl border p-4" style="border-color:var(--border)">
              <div class="flex flex-wrap items-start justify-between gap-2"><div><h3 class="text-sm font-semibold">{q.number} <span class="font-normal" style="color:var(--muted)">· {q.max_marks} marks</span></h3><p class="mt-1 text-sm" style="color:var(--muted)">{q.text}</p></div><span class="text-xs" style="color:{Math.abs(criteriaMarks - q.max_marks) <= 0.02 ? 'var(--success)' : 'var(--muted)'}">{q.criteria.length} criteria · {criteriaMarks} / {q.max_marks} marks allocated</span></div>
              {#if q.criteria.length}<ul class="mt-3 space-y-1">{#each q.criteria as c}<li class="text-xs" style="color:var(--text)">• {c.criterion_text} <span style="color:var(--muted)">({c.weight} pts)</span></li>{/each}</ul>{/if}
              <div class="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-[1fr_110px_auto]">
                <input aria-label="Rubric criterion for {q.number}" bind:value={criterionDrafts[q.id].text} placeholder="Add a marking criterion" class="rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)" />
                <input aria-label="Criterion marks for {q.number}" type="number" min="0.5" step="0.5" bind:value={criterionDrafts[q.id].weight} class="rounded-lg border px-3 py-2 text-sm" style="background:var(--surface-raised);border-color:var(--border)" />
                <button onclick={()=>handleAddCriterion(q.id)} class="rounded-lg border px-3 py-2 text-sm font-medium" style="border-color:var(--border)">Add criterion</button>
              </div>
            </article>
          {/each}
        </div>
      {:else}
        <div class="mt-5 rounded-xl border border-dashed p-6 text-center text-sm" style="border-color:var(--border);color:var(--muted)">No questions configured for this exam yet. Add questions above before grading uploaded scripts.</div>
      {/if}
    {/if}
  </section>

  <section class="mt-8 rounded-2xl border p-6 shadow-sm" style="background:var(--surface);border-color:var(--border)" aria-labelledby="grading-policy-heading">
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h2 id="grading-policy-heading" class="text-base font-semibold">Evidence scoring policy</h2>
        <p class="mt-1 max-w-3xl text-sm" style="color:var(--muted)">Set the evidence-to-credit mapping for this exam and adjust leniency for harder questions. Human evaluator marks stay independent.</p>
      </div>
      <span class="rounded-full px-3 py-1 text-xs font-medium" style="background:var(--primary-soft);color:var(--primary)">Version {policyVersion || 'New'}</span>
    </div>
    {#if policyNotice}<p role="status" class="mt-4 rounded-lg border p-3 text-sm" style="border-color:var(--success);color:var(--success)">{policyNotice}</p>{/if}
    <form onsubmit={savePolicy} class="mt-5 space-y-5">
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <label class="rounded-xl border p-4 text-sm sm:col-span-2 lg:col-span-1" style="border-color:var(--border)">
          <span class="block font-medium">Exam leniency</span>
          <span class="mt-1 block text-xs" style="color:var(--muted)">0.25 to 1.5 multiplier</span>
          <input aria-label="Exam-wide leniency" type="number" min="0.25" max="1.5" step="0.05" bind:value={policyLeniency} class="mt-3 w-full rounded-lg border px-3 py-2" style="background:var(--surface-raised);border-color:var(--border)" />
        </label>
        {#each [
          {key:'fully_met', label:'Fully met'},
          {key:'partially_met', label:'Partially met'},
          {key:'present_but_unexplained', label:'Present, not explained'},
          {key:'not_met', label:'Not met'}
        ] as level}
          <label class="rounded-xl border p-4 text-sm" style="border-color:var(--border)">
            <span class="block font-medium">{level.label}</span>
            <span class="mt-1 block text-xs" style="color:var(--muted)">Credit fraction, 0 to 1</span>
            <input aria-label="{level.label} evidence credit fraction" type="number" min="0" max="1" step="0.05" bind:value={policyLevels[level.key as keyof typeof policyLevels]} class="mt-3 w-full rounded-lg border px-3 py-2" style="background:var(--surface-raised);border-color:var(--border)" />
          </label>
        {/each}
      </div>
      {#if outlineQuestions.length}
        <div class="overflow-hidden rounded-xl border" style="border-color:var(--border)">
          <div class="border-b px-4 py-3 text-xs font-semibold" style="border-color:var(--border);color:var(--muted)">Question-specific difficulty adjustment <span class="font-normal">(leave empty to use exam leniency)</span></div>
          <div class="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
            {#each outlineQuestions as q}
              <label class="flex items-center justify-between gap-3 rounded-lg border p-3 text-sm" style="border-color:var(--border)">
                <span class="min-w-0"><strong>{q.number}</strong><small class="ml-2" style="color:var(--muted)">{q.max_marks} marks</small></span>
                <input aria-label="Leniency override for {q.number}" type="number" min="0.25" max="1.5" step="0.05" value={questionLeniency[q.number] ?? ''} onchange={(e) => setQuestionLeniency(q.number,e.currentTarget.value)} placeholder="Default" class="w-28 rounded-lg border px-2 py-1.5 text-sm" style="background:var(--surface-raised);border-color:var(--border)" />
              </label>
            {/each}
          </div>
        </div>
      {/if}
      <div class="flex flex-wrap items-center justify-between gap-3">
        <p class="max-w-2xl text-xs" style="color:var(--muted)">Policy is scoped to this exam/semester, versioned, and used when a booklet's background evidence is processed. Previously processed evidence is not rewritten.</p>
        <button type="submit" disabled={savingPolicy || !!exams.find((ex) => ex.id === outlineExamId)?.results_published} class="rounded-lg px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50" style="background:var(--primary)">{savingPolicy ? 'Saving policy…' : 'Save grading policy'}</button>
      </div>
    </form>
  </section>

  <!-- Existing Exams List -->
  <div class="mt-12 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
    <h2 class="text-base font-extrabold text-slate-900 mb-4">Configured Examination Portfolios</h2>
    <div class="divide-y divide-slate-100 text-xs">
      {#each exams as ex}
        <div class="py-3 flex items-center justify-between">
          <div>
            <span class="font-extrabold text-slate-900 text-sm">{ex.title}</span>
            <div class="text-slate-500 mt-0.5">
              {ex.subject} • {ex.semester} ({ex.academic_year})
            </div>
          </div>
          <div class="flex items-center gap-4">
            <span class="font-bold text-slate-700 bg-slate-100 px-2 py-1 rounded">
              Max: {ex.total_marks} Marks
            </span>
            <a href={`/professor/booklets?exam=${encodeURIComponent(ex.id)}`} class="text-exam-red font-bold hover:underline">
              View Booklets →
            </a>
          </div>
        </div>
      {/each}
    </div>
  </div>

  <!-- Student Blind Identity Mapping (Professor-Only) -->
  <div class="mt-8 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
    <div class="flex items-center justify-between mb-2">
      <div>
        <h2 class="text-base font-extrabold text-slate-900">Student Roll Number ↔ Anonymised Barcode Mapping</h2>
        <p class="text-xs text-slate-500">Strictly confidential (Professor Only). Evaluators only see the anonymised code during grading.</p>
      </div>
      <span class="text-[11px] font-bold px-2.5 py-1 rounded bg-amber-100 text-amber-900 border border-amber-300">
        🔒 Blind Evaluation Safe
      </span>
    </div>

    <div class="mt-4 flex flex-wrap items-end gap-3 rounded-xl border p-4" style="background:var(--surface-raised);border-color:var(--border)">
      <div class="min-w-64 flex-1"><label for="identity-csv" class="mb-1 block text-xs font-semibold">Import student mapping CSV</label><input id="identity-csv" type="file" accept=".csv,text/csv" bind:this={mappingFileInput} onchange={(e)=>mappingFileName=e.currentTarget.files?.[0]?.name||''} class="w-full text-xs"></div>
      <button onclick={handleImportMapping} disabled={importingMapping || !mappingFileName} class="rounded-lg px-4 py-2 text-sm font-medium text-white disabled:opacity-50" style="background:var(--primary)">{importingMapping?'Importing…':'Import mapping'}</button>
      <p class="w-full text-xs" style="color:var(--muted)">Headers: anonymised_code and student_email or student_username. UTF-8 CSV, up to 2 MB.</p>
    </div>

    {#if studentMapping.length > 0}
      <div class="mt-4 overflow-x-auto rounded-xl border border-slate-200">
        <table class="w-full text-xs text-left">
          <thead class="bg-slate-50 text-slate-700 font-bold border-b border-slate-200">
            <tr>
              <th class="py-2.5 px-3">Anonymised Barcode</th>
              <th class="py-2.5 px-3">Student Name</th>
              <th class="py-2.5 px-3">Roll / Username</th>
              <th class="py-2.5 px-3">Institute Email</th>
              <th class="py-2.5 px-3 text-center">Status</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            {#each studentMapping as m}
              <tr class="hover:bg-slate-50">
                <td class="py-2.5 px-3 font-mono font-bold text-slate-900">{m.anonymised_code}</td>
                <td class="py-2.5 px-3 font-semibold text-slate-800">{m.student_name}</td>
                <td class="py-2.5 px-3 font-mono text-slate-600">{m.student_username}</td>
                <td class="py-2.5 px-3 text-slate-500">{m.student_email}</td>
                <td class="py-2.5 px-3 text-center">
                  <span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                    {m.status}
                  </span>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {:else}
      <p class="text-xs text-slate-400 italic mt-3">Select an exam to load identity mappings.</p>
    {/if}
  </div>
</div>

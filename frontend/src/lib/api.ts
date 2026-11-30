/**
 * Typed API Client for ExamCheck FastAPI backend
 */

export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: 'student' | 'ta' | 'professor';
}

export interface Exam {
  id: string;
  title: string;
  subject: string;
  semester: string;
  academic_year: string;
  total_marks: number;
  results_published?: boolean;
}

export interface BookletItem {
  id: string;
  exam_id: string;
  anonymised_code: string;
  status: 'uploaded' | 'processing' | 'ready' | 'grading' | 'submitted' | 'locked' | 'failed';
  processing_error?: string | null;
  assigned_to?: string;
  created_at?: string;
}

export interface RubricItem {
  id: string;
  text: string;
  weight: number;
}

export interface QuestionData {
  id: string;
  number: string;
  text: string;
  max_marks: number;
  is_compulsory: boolean;
  choice_group?: string;
  attempt_rule?: string;
  criteria: RubricItem[];
}

export interface RegionData {
  id: string;
  page_id: string;
  question_id?: string;
  question_label?: string;
  bbox_x: number;
  bbox_y: number;
  bbox_w: number;
  bbox_h: number;
  status: 'active' | 'crossed_out' | 'uninterpretable';
  transcribed_text: string;
  corrected_text?: string;
  final_text: string;
  continues_from_region_id?: string;
  continues_on_region_id?: string;
  position: number;
}

export interface PageData {
  id: string;
  page_number: number;
  image_path: string;
  width: number;
  height: number;
  page_role: 'answer' | 'rough_work' | 'blank' | 'cover';
}

export interface ExistingEval {
  id: string;
  marks: number;
  comment: string;
  not_attempted: boolean;
  per_criterion_marks?: Record<string, number>;
}

export interface BookletGradingPayload {
  booklet: {
    id: string;
    exam_id: string;
    anonymised_code: string;
    status: string;
  };
  pages: PageData[];
  regions: RegionData[];
  questions: QuestionData[];
  evaluations: Record<string, ExistingEval>;
}

export interface MarksSummaryRow {
  question_number: string;
  max_marks: number;
  awarded_marks?: number;
  status: string;
}

export interface MarksSummary {
  rows: MarksSummaryRow[];
  total_marks: number;
  total_awarded: number;
  total_in_words: string;
  evaluator_name: string;
}

export interface CollectionSummary {
  exam_id: string;
  booklets: number;
  evidence_records: number;
  computed_records: number;
  human_records: number;
  status_counts: Record<string, number>;
  collection_ready: boolean;
}

export interface PairedResearchQuestion {
  question_id: string;
  question_number: string;
  max_marks: number;
  human_marks: number | null;
  human_comment: string;
  human_not_attempted: boolean;
  llm_computed_marks: number | null;
  llm_evidence_scores: Array<{
    criterion_id: string;
    level: string;
    justification: string;
    model_name: string;
    prompt_version: string;
  }>;
}

export interface PairedResearchBooklet {
  booklet_id: string;
  anonymised_code: string;
  status: string;
  questions: PairedResearchQuestion[];
}

export interface PolicyRuleItem {
  id: string;
  exam_id: string;
  version: number;
  rules_json: {
    leniency?: number;
    level_map?: Record<string, number>;
    [key: string]: unknown;
  };
  created_at?: string;
}

export interface QuestionPaperDraftQuestion {
  number: string;
  text: string;
  max_marks: number;
  criteria: Array<{text: string; marks: number; suggested: boolean}>;
  source_pages: number[];
  choice_group?: string | null;
  is_compulsory: boolean;
}

export interface QuestionPaperDraft {
  id: string;
  exam_id: string;
  uploaded_filename: string;
  page_count: number;
  extraction_source: string;
  questions: QuestionPaperDraftQuestion[];
  warnings: string[];
  extracted_text?: string;
  status: 'pending' | 'processing' | 'ready' | 'failed';
  processing_error?: string | null;
  applied_at?: string | null;
  created_at?: string | null;
}

const BASE_URL = '';

function getAuthHeader(): Record<string, string> {
  const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers = {
    'Content-Type': 'application/json',
    ...getAuthHeader(),
    ...options.headers
  };

  const res = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers
  });

  if (!res.ok) {
    let errMessage = `HTTP Error ${res.status}`;
    try {
      const err = await res.json();
      errMessage = err.detail || errMessage;
    } catch {
      // ignore
    }
    throw new Error(errMessage);
  }

  return res.json();
}

export const api = {
  // Auth
  async login(username: string, password: string) {
    const res = await request<{ access_token: string; user: User }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password })
    });
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('examcheck_token', res.access_token);
      localStorage.setItem('examcheck_user', JSON.stringify(res.user));
    }
    return res;
  },

  async getMe(): Promise<User> {
    return request<User>('/api/auth/me');
  },

  async getPageImageUrl(imagePath: string): Promise<string> {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : null;
    const res = await fetch(imagePath, {headers: token ? {Authorization: `Bearer ${token}`} : {}});
    if (!res.ok) throw new Error(res.status === 404 ? 'This scan is not available to your account.' : 'Could not load this scan.');
    return URL.createObjectURL(await res.blob());
  },

  async updateProfile(data: {full_name:string;email:string}): Promise<User> {
    const user = await request<User>('/api/auth/me', {method:'PATCH',body:JSON.stringify(data)});
    if (typeof localStorage !== 'undefined') localStorage.setItem('examcheck_user', JSON.stringify(user));
    return user;
  },

  async createEvaluatorInvitation(data:{email:string;full_name:string}) {
    return request<{invite_path:string;email:string;expires_at:string}>('/api/admin/invitations',{method:'POST',body:JSON.stringify({...data,role:'ta'})});
  },

  async createPasswordResetLink(userId:string) {
    return request<{reset_path:string;username:string;expires_at:string}>(`/api/admin/users/${userId}/password-reset-link`,{method:'POST'});
  },

  async inspectPasswordReset(token:string) {
    return request<{username:string;full_name:string;expires_at:string}>(`/api/auth/password-resets/${encodeURIComponent(token)}`);
  },

  async completePasswordReset(token:string,password:string) {
    return request<{status:string;username:string}>('/api/auth/password-resets/complete',{method:'POST',body:JSON.stringify({token,password})});
  },

  async getInvitation(token:string) {
    return request<{email:string;full_name:string;role:string;expires_at:string}>(`/api/auth/invitations/${encodeURIComponent(token)}`);
  },

  async acceptInvitation(data:{token:string;username:string;password:string}) {
    const result=await request<{access_token:string;user:User}>('/api/auth/invitations/accept',{method:'POST',body:JSON.stringify(data)});
    if(typeof localStorage!=='undefined'){localStorage.setItem('examcheck_token',result.access_token);localStorage.setItem('examcheck_user',JSON.stringify(result.user));}
    return result;
  },

  async getUsers() {
    return request<Array<{id:string;username:string;full_name:string;email:string;role:string;created_at:string}>>('/api/admin/users');
  },

  async getAuditEvents() {
    return request<Array<{id:string;actor:string;action:string;entity_type:string;entity_id:string;old_value:any;new_value:any;created_at:string}>>('/api/admin/audit');
  },

  async getNotifications() {
    return request<Array<{id:string;title:string;detail:string;created_at:string;href:string}>>('/api/admin/notifications');
  },

  logout() {
    if (typeof localStorage !== 'undefined') {
      localStorage.removeItem('examcheck_token');
      localStorage.removeItem('examcheck_user');
    }
  },

  // Exams
  async getExams(): Promise<Exam[]> {
    return request<Exam[]>('/api/exams');
  },

  async createExam(data: Partial<Exam>): Promise<Exam> {
    return request<Exam>('/api/exams', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },

  async importStudentMapping(examId:string, file:File) {
    const form=new FormData(); form.append('file',file);
    const token=typeof localStorage!=='undefined'?localStorage.getItem('examcheck_token'):null;
    const res=await fetch(`/api/exams/${examId}/student-mapping/import`,{method:'POST',headers:token?{Authorization:`Bearer ${token}`}:{},body:form});
    if(!res.ok){const detail=await res.json().catch(()=>({}));throw new Error(detail.detail||'Could not import the mapping')}
    return res.json() as Promise<{mapped_count:number}>;
  },

  async publishResults(examId: string) {
    return request<{exam_id:string;results_published:boolean}>(`/api/exams/${examId}/publish-results`, {method:'POST'});
  },

  async unpublishResults(examId: string) {
    return request<{exam_id:string;results_published:boolean}>(`/api/exams/${examId}/unpublish-results`, {method:'POST'});
  },

  async getRevaluations() {
    return request<Array<{id:string;booklet_code:string;question_number:string;reason:string;status:string;assigned_to?:string;outcome:string}>>('/api/revaluations');
  },

  async updateRevaluation(id: string, data: {status:string;assigned_to?:string;outcome?:string}) {
    return request(`/api/revaluations/${id}`, {method:'PATCH',body:JSON.stringify(data)});
  },

  async getAssignedRevaluations() {
    return request<Array<{id:string;booklet_id:string;booklet_code:string;question_number:string;reason:string}>>('/api/revaluations/assigned');
  },

  async resolveRevaluation(id: string, outcome: string) {
    return request(`/api/revaluations/assigned/${id}/resolve`, {method:'POST',body:JSON.stringify({outcome})});
  },

  async getExamQuestions(examId: string): Promise<Array<{id:string; number:string; text:string; max_marks:number; is_compulsory:boolean; choice_group?:string; attempt_rule?:string}>> {
    return request(`/api/exams/${examId}/questions`);
  },

  async createExamQuestion(examId: string, data: {number:string;text:string;max_marks:number;is_compulsory:boolean;position:number}) {
    return request(`/api/exams/${examId}/questions`, {method:'POST', body:JSON.stringify(data)});
  },

  async createRubricCriterion(questionId: string, data: {criterion_text:string;weight:number;position:number}) {
    return request(`/api/exams/questions/${questionId}/criteria`, {method:'POST', body:JSON.stringify(data)});
  },

  async getQuestionCriteria(questionId: string): Promise<Array<{id:string; criterion_text:string; weight:number}>> {
    return request(`/api/exams/questions/${questionId}/criteria`);
  },

  async getLatestQuestionPaperDraft(examId: string): Promise<QuestionPaperDraft | null> {
    return request<QuestionPaperDraft | null>(`/api/exams/${examId}/question-paper/drafts/latest`);
  },

  async uploadQuestionPaper(examId: string, file: File): Promise<QuestionPaperDraft> {
    const form = new FormData(); form.append('file', file);
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : null;
    const res = await fetch(`/api/exams/${examId}/question-paper/drafts`, {method:'POST', headers:token?{Authorization:`Bearer ${token}`}:{}, body:form});
    if (!res.ok) { const err = await res.json().catch(() => ({})); throw new Error(err.detail || 'Question paper extraction failed.'); }
    return res.json();
  },

  async applyQuestionPaperDraft(examId: string, draftId: string, questions: QuestionPaperDraftQuestion[]) {
    return request<{applied_questions:string[];protected_existing_questions:string[];message:string}>(`/api/exams/${examId}/question-paper/drafts/${draftId}/apply`, {method:'POST', body:JSON.stringify({questions})});
  },

  async openQuestionPaperSource(examId:string, draftId:string) {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : null;
    const res = await fetch(`/api/exams/${examId}/question-paper/drafts/${draftId}/source`, {headers:token?{Authorization:`Bearer ${token}`}:{}});
    if (!res.ok) { const err=await res.json().catch(()=>({})); throw new Error(err.detail || 'Could not open the uploaded question paper.'); }
    return URL.createObjectURL(await res.blob());
  },

  async getPolicyRules(examId: string): Promise<PolicyRuleItem[]> {
    return request(`/api/exams/${examId}/policy-rules`);
  },

  async savePolicyRules(examId: string, rules_json: Record<string, unknown>): Promise<PolicyRuleItem> {
    return request(`/api/exams/${examId}/policy-rules`, {
      method: 'POST', body: JSON.stringify({rules_json})
    });
  },

  // Grading
  async getBooklets(examId: string): Promise<BookletItem[]> {
    return request<BookletItem[]>(`/api/grading/exams/${examId}/booklets`);
  },

  async getEvaluators(examId: string): Promise<Array<{id: string; name: string}>> {
    return request<Array<{id: string; name: string}>>(`/api/grading/exams/${examId}/evaluators`);
  },

  async assignBooklets(examId: string, evaluatorId: string, bookletIds: string[]) {
    return request<{assigned_count: number}>(`/api/grading/exams/${examId}/assignments`, {
      method: 'POST',
      body: JSON.stringify({evaluator_id: evaluatorId, booklet_ids: bookletIds})
    });
  },

  async getBookletGradingData(bookletId: string): Promise<BookletGradingPayload> {
    return request<BookletGradingPayload>(`/api/grading/booklets/${bookletId}`);
  },

  async submitGrade(
    bookletId: string,
    questionId: string,
    data: { marks: number; comment?: string; not_attempted?: boolean }
  ) {
    return request(`/api/grading/booklets/${bookletId}/questions/${questionId}/grade`, {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },

  async deleteGrade(bookletId:string, questionId:string) {
    return request(`/api/grading/booklets/${bookletId}/questions/${questionId}/grade`,{method:'DELETE'});
  },

  async getMarksSummary(bookletId: string): Promise<MarksSummary> {
    return request<MarksSummary>(`/api/grading/booklets/${bookletId}/marks-summary`);
  },

  async lockBooklet(bookletId: string) {
    return request(`/api/grading/booklets/${bookletId}/lock`, {
      method: 'POST'
    });
  },

  async updateRegion(regionId: string, data: { corrected_text?: string; question_id?: string; status?: string }) {
    return request(`/api/grading/regions/${regionId}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  },

  async uploadBooklet(examId: string, file: File) {
    const formData = new FormData();
    formData.append('file', file);
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : null;
    const res = await fetch(`/api/grading/exams/${examId}/upload-booklet`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Upload failed');
    }
    return res.json();
  },

  async retryBookletProcessing(bookletId: string): Promise<BookletItem> {
    return request<BookletItem>(`/api/grading/booklets/${bookletId}/retry-processing`, {
      method: 'POST'
    });
  },

  async deleteBooklet(bookletId: string): Promise<{ deleted: boolean; booklet_id: string; anonymised_code: string }> {
    return request(`/api/grading/booklets/${bookletId}`, { method: 'DELETE' });
  },

  // Research (Professor-only)
  async getCollectionSummary(examId: string): Promise<CollectionSummary> {
    return request<CollectionSummary>(`/api/research/summary/${examId}`);
  },

  async getPairedResearchData(examId: string): Promise<PairedResearchBooklet[]> {
    return request<PairedResearchBooklet[]>(`/api/research/paired-data/${examId}`);
  },

  async downloadResearchExport(examId: string, format: 'csv' | 'json') {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : null;
    const res = await fetch(`/api/research/export/${examId}?format=${format}`, {headers: token ? {Authorization: `Bearer ${token}`} : {}});
    if (!res.ok) throw new Error('Could not download the collection export.');
    const url = URL.createObjectURL(await res.blob());
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `examcheck-collection-${examId}.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  },

  // Student
  async getStudentResults() {
    return request<any[]>('/api/students/my-results');
  },

  async getStudentExamStatuses() {
    return request<Array<{exam_id:string;exam_title:string;subject:string;booklet_id:string;status:string;detail:string;results_published:boolean;processing_state:string}>>('/api/students/my-exams');
  },

  async getStudentScript(bookletId: string) {
    return request<any>(`/api/students/booklets/${bookletId}`);
  },

  async downloadMarksCard(bookletId: string) {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('examcheck_token') : null;
    const res = await fetch(`/api/students/booklets/${bookletId}/marks-card.pdf`, {headers: token ? {Authorization: `Bearer ${token}`} : {}});
    if (!res.ok) throw new Error(res.status === 404 ? 'This marks card is not available.' : 'Could not download the marks card.');
    const url = URL.createObjectURL(await res.blob()); const anchor = document.createElement('a');
    anchor.href = url; anchor.download = 'ExamCheck-marks-card.pdf'; anchor.click(); URL.revokeObjectURL(url);
  },

  async submitRevaluation(bookletId: string, questionId: string, reason: string) {
    return request(`/api/students/booklets/${bookletId}/revaluations`, {
      method: 'POST', body: JSON.stringify({question_id: questionId, reason})
    });
  },

  async getMyRevaluations() {
    return request<Array<{id:string;booklet_id:string;question_number:string;reason:string;status:string;outcome:string}>>('/api/students/revaluations');
  }
};

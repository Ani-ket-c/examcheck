# ExamCheck Sitemap and Coverage

## Shipped routes

| Route | Access | Purpose |
|---|---|---|
| `/login`, `/forgot-password`, `/reset-password/[token]`, `/invite/[token]`, `/welcome`, `/profile`, `/settings`, `/notifications`, `/help`, `/403`, `/styleguide` | Shared | Sign in, administrator-issued password recovery, evaluator onboarding, account details, comfort preferences, role-scoped updates, access-denied handling, help, and design reference |
| `/` | TA | Assigned grading queue with search and status filters |
| `/grade/[bookletId]` | Assigned TA or professor | Scan viewer, rubric, transcription correction, marks, summary, and lock |
| `/ta/review`, `/ta/history`, `/ta/exams`, `/ta/revaluation` | TA | Readability review, completed work, exam reference, and independent revaluation |
| `/professor` | Professor | Exam and booklet overview |
| `/professor/exams` | Professor | Exam and rubric setup, PDF uploads, and identity mapping |
| `/professor/booklets` | Professor | Assign anonymised booklets to evaluators |
| `/professor/results` | Professor | Confirm locked work and publish results |
| `/professor/revaluation` | Professor | Assign revaluation requests and record outcomes |
| `/professor/users`, `/professor/audit` | Professor | Account roster and auditable activity |
| `/professor/research` | Professor | Paired-data review and export |
| `/student`, `/student/results/[examId]`, `/student/revaluation/[examId]` | Student | Own published results, exam result pages, annotated scans, downloadable marks cards, and revaluation requests/tracking |

## Server workflows and access

- Students can read only their own results after publication, view their own locked scripts, and submit one revaluation request per question during the open window.
- TAs can list and grade only assigned booklets, with the exception of a separately assigned independent revaluation. Grading responses never contain evidence scores.
- Professors can set up exams, assign evaluators, inspect audit history, complete review, and publish after all scripts are locked.
- Assignment, grading, locking, publication, and revaluation changes are recorded in the audit log.
- Registration is student-only; staff accounts are never granted through the public registration endpoint.

## Demo data

The additive seed provides three demo users per role, two exams, and 20 scripts on a fresh database. The active exam includes rendered scans and scripts across uploaded, processing, ready, grading, and submitted states. The separate published exam has only locked scripts and exercises student results.

## Known product follow-ups

Invitation and password reset links are generated for professors to share; automated delivery needs an email service. Push delivery, institution-wide settings, and a deployment adapter are not connected. These are not presented as working actions.

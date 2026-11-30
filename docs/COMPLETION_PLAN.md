# ExamCheck Completion Record

The implementation follows the approved sitemap and Calm Paper direction. The shared visual language uses warm paper surfaces, restrained teal accents, readable type, visible focus states, reduced-motion preferences, and light/dark themes. Grading remains the primary task: scanned answers on the left, rubric and marks on the right, with evidence scoring hidden from evaluators.

## Completed

- Shared sign-in, role-aware navigation and redirects, evaluator invitation acceptance, administrator-issued password recovery, profile editing, comfort settings, updates, help, and access-denied handling.
- Professor dashboard, exam setup, booklet assignments, moderation, result publication, revaluation assignment, user roster/invitations, audit activity, and paired-data exports.
- TA queue, scan review, grading history, exam reference, assigned revaluation review, grading autosave, unsaved-change protection, and audited undo.
- Professor CSV identity-map import validates the full file before applying changes.
- Student result selection, annotated scans, question feedback, revaluation requests and tracking, exam-specific result pages, and downloadable marks cards.
- API access checks for assigned scripts, student ownership, result publication, role-specific data, invitation expiry/one-time use, and locked records.
- Additive demo seed with three demo users per role, two exams, and 20 scripts on a fresh database. Existing demo databases are upgraded without deleting their existing records.

## Remaining work before the full product brief is complete

- Add server-enforced exam lifecycle and policy editing/preview; current setup and result publication are only partially modeled.
- Complete professor moderation with reason-required audited overrides, independent second evaluation, and discrepancy handling.
- Complete TA-to-professor review queries, deadline and progress context, and resume behavior.
- Add bulk booklet intake and full roster import/role changes/deactivation.
- Complete result statistics, CSV/XLSX/PDF exports, unpublish controls, and institution-wide settings/consent configuration.
- Finish real browser interaction checks on the grading workspace and remaining role pages, plus tablet and explicit light-theme coverage. Current screenshots cover sign-in and professor overview at desktop and phone sizes in system-dark mode; contrast and accessibility certification are still outstanding.

## Remaining operational dependency

Invitation and password reset links are generated for professors to share. Automated email delivery is not configured, so the professor provides the link directly. The public app does not reveal reset tokens.

Push delivery, institutional mail, and a deployed hosting adapter are not wired. The interface does not present these as working actions.

## Verification record

See [QA_RESULTS.md](QA_RESULTS.md) for build, seed, API access, and local preview checks, including the existing TestClient stall.

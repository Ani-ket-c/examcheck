# ExamCheck QA Results

## Verified

- Python source compiles successfully with `python -m compileall -q app`.
- SvelteKit production build completes successfully with `pnpm run build`.
- Seeded a fresh temporary database twice: 9 users, 2 exams, 20 booklets; no pending booklets exist in the published exam.
- The marks-to-words unit test passes.
- Live API checks passed for professor roster/audit access, TA assignment-scoped grading and scan access, student published results and scan access, student marks-card PDF, role-scoped updates, and research/roster denials.
- Invalid excess marks and non-half-step marks both return HTTP 400.
- A student's marks-card request for another student's booklet and another evaluator's scan request both return HTTP 404.
- Invitation lifecycle passed in an isolated database: create, inspect, accept, sign in as TA, then reject reuse of the same link.
- Password recovery passed on a demo account: professor-issued link, password update, successful sign-in, and rejection of token reuse.
- CSV mapping import returned successfully for a booklet mapped to its already-associated student.
- Local frontend routes and the `/api/health` proxy returned HTTP 200 at the time of verification.
- The collection activity page builds and responds with HTTP 200. Its CSV/JSON downloads now use the signed-in session, and its dashboard reports collection counts without a human-versus-evidence comparison table.
- The professor collection summary endpoint returned HTTP 200 with the expected aggregate counts. The student exam-status endpoint returned HTTP 200 for the signed-in student and contained no marks fields.
- `python -m compileall -q app` and the targeted marks-to-words test passed after the latest backend change.
- The responsive navigation now exposes role-specific destinations in a desktop sidebar and a small-screen menu. Theme preference supports system, dark, and light modes.
- Screenshot checks caught and fixed the signed-in header on the public sign-in page and horizontal overflow in desktop and phone navigation. Captures: [sign in desktop](qa-login.png), [sign in phone](qa-login-mobile.png), [professor overview desktop](qa-professor-dashboard.png), [professor overview phone with menu open](qa-professor-mobile.png), and [professor overview light theme](qa-professor-light.png).
- The latest frontend production build passed. Sign-in, results, collection activity, and student routes returned HTTP 200 from the restarted preview.
- Result publication can now be reversed and restored by a professor with an audit entry. A published exam rejected a new booklet upload with HTTP 409; the demo result set was restored to its published state after the check.

## Verification limits

- The existing `test_marks_validation_rules` TestClient case stalls in this Python 3.14 environment. The same invalid-mark cases were checked against the live API instead.
- A focused TestClient check for the publication lifecycle also stalled in this Python 3.14 environment. The lifecycle and closed-upload cases were verified against the running API instead.
- The visual review currently covers the sign-in and professor overview at desktop and phone widths in system-dark mode, plus the professor overview in light mode. Other pages and tablet size still need screenshot review; no automated accessibility or contrast audit has been completed.
- The new audited undo action was compiled but not exercised against the main demo database.

## Remaining service integration

- Invitations are generated as copyable links for professors to share. Email delivery and self-service password recovery need an institutional mail provider.
- Push notifications, institutional settings, and deployment adapter configuration are not connected. These are not shown as working actions.

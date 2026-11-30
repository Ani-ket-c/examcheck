"""Database seed script for ExamCheck.

Creates:
- Demo users: prof_demo, ta_demo, student_demo
- Indian university exam: CS301 Data Structures and Algorithms with sub-parts & choice groups
- Rubric criteria & policy rules
- 2 sample booklets with rendered synthetic exam page images (cover, ruled answer pages, rough work)
- Realistic bounding boxes, transcriptions, and evidence scores
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from app.api.deps import get_password_hash
from app.config import get_settings
from app.models.models import (
    Booklet,
    BookletStatus,
    ComputedMark,
    Exam,
    HumanEvaluation,
    LLMEvidenceScore,
    Page,
    PageRole,
    PolicyRule,
    Question,
    Region,
    RegionStatus,
    Role,
    RubricCriterion,
    User,
)
from app.services.storage import booklet_image_path, ensure_parent, resolve


def create_synthetic_exam_page(
    page_number: int,
    role: PageRole,
    exam_title: str,
    content_lines: list[str],
    booklet_code: str,
) -> Image.Image:
    """Generate a clean synthetic scanned page image (A4 ratio, ruled paper style)."""
    width, height = 1200, 1600
    img = Image.new("RGB", (width, height), color=(253, 252, 248))  # Warm off-white paper
    draw = ImageDraw.Draw(img)

    # Margins and lines
    margin_left = 140
    header_y = 120

    # Draw left red margin line (typical Indian exam booklet)
    draw.line([(margin_left, 0), (margin_left, height)], fill=(220, 100, 100), width=2)
    # Header horizontal line
    draw.line([(0, header_y), (width, header_y)], fill=(220, 100, 100), width=2)

    # Blue ruling lines across the page
    line_spacing = 40
    y = header_y + line_spacing
    while y < height - 60:
        draw.line([(0, y), (width, y)], fill=(210, 225, 245), width=1)
        y += line_spacing

    # Header text
    draw.text((30, 40), f"Booklet: {booklet_code}", fill=(50, 50, 50))
    draw.text((width - 180, 40), f"Page {page_number}", fill=(80, 80, 80))

    if role == PageRole.cover:
        # Cover page title box
        draw.rectangle([(200, 300), (1000, 800)], outline=(40, 40, 40), width=3)
        draw.text((250, 350), "INDIAN INSTITUTE OF TECHNOLOGY / NIT", fill=(20, 20, 20))
        draw.text((250, 400), "END SEMESTER EXAMINATION", fill=(20, 20, 20))
        draw.text((250, 470), f"Course: {exam_title}", fill=(40, 40, 40))
        draw.text((250, 530), f"Booklet Code: {booklet_code} (Blind Evaluation)", fill=(180, 40, 40))
        draw.text((250, 600), "Instructions: Write only question numbers clearly in margin.", fill=(60, 60, 60))
        draw.text((250, 650), "Rough work must be clearly marked and done on rough pages.", fill=(60, 60, 60))
        # Marks grid outline placeholder
        draw.rectangle([(250, 900), (950, 1300)], outline=(100, 100, 100), width=2)
        draw.text((300, 930), "[ FRONT COVER MARKS GRID - TO BE FILLED BY EXAMINER ]", fill=(120, 120, 120))
    elif role == PageRole.rough_work:
        # Diagonal watermark for rough work
        draw.line([(100, 100), (width - 100, height - 100)], fill=(230, 150, 150), width=4)
        draw.line([(width - 100, 100), (100, height - 100)], fill=(230, 150, 150), width=4)
        draw.text((width // 2 - 150, height // 2 - 50), "ROUGH WORK - EXCLUDED", fill=(200, 50, 50))
        cur_y = header_y + 30
        for line in content_lines:
            draw.text((margin_left + 20, cur_y), line, fill=(130, 130, 130))
            cur_y += line_spacing
    else:
        # Answer content
        cur_y = header_y + 10
        for line in content_lines:
            if line.startswith("Ans") or line.startswith("Q"):
                # Bold margin question number
                draw.text((20, cur_y), line[:7], fill=(160, 30, 30))
                draw.text((margin_left + 20, cur_y), line[7:], fill=(20, 20, 60))
            else:
                draw.text((margin_left + 20, cur_y), line, fill=(20, 20, 60))
            cur_y += line_spacing

    return img


def ensure_complete_demo_cohort(db: Session) -> None:
    """Add the broader, repeatable demo cohort to databases seeded by older builds."""
    professor = db.query(User).filter(User.username == "prof_demo").first()
    if not professor:
        return

    extra_users = [
        ("prof_demo_2", "Dr. Aditi Rao", "aditi.rao@vnit.ac.in", Role.professor, "prof123"),
        ("prof_demo_3", "Dr. Kabir Menon", "kabir.menon@vnit.ac.in", Role.professor, "prof123"),
        ("ta_demo_2", "Mira Shah", "mira.shah@vnit.ac.in", Role.ta, "ta123"),
        ("ta_demo_3", "Arjun Nair", "arjun.nair@vnit.ac.in", Role.ta, "ta123"),
        ("student_demo_2", "Ananya Desai", "bt21cse051@vnit.ac.in", Role.student, "student123"),
        ("student_demo_3", "Rohan Kulkarni", "bt21cse063@vnit.ac.in", Role.student, "student123"),
    ]
    for username, name, email, role, password in extra_users:
        if not db.query(User).filter(User.username == username).first():
            db.add(User(username=username, full_name=name, email=email, role=role,
                        hashed_password=get_password_hash(password)))
    db.commit()

    # Older seed sets have only the original two scripts. Add a second exam and
    # 18 more scripts once, giving dashboards meaningful states and workload.
    exam = db.query(Exam).filter(Exam.title == "MATH204: Probability and Statistics").first()
    if exam:
        # Normalize the first expanded demo fixture: keep an active CS301 exam
        # and a fully locked, published MATH204 result set.
        existing_dsa = db.query(Exam).filter(Exam.title == "CS301: Data Structures and Algorithms").first()
        math_booklets = db.query(Booklet).filter(Booklet.exam_id == exam.id).order_by(Booklet.anonymised_code).all()
        if existing_dsa and len(math_booklets) == 18:
            dsa_question = db.query(Question).filter(Question.exam_id == existing_dsa.id).order_by(Question.position).first()
            math_question = db.query(Question).filter(Question.exam_id == exam.id).first()
            active_statuses = [BookletStatus.uploaded, BookletStatus.processing, BookletStatus.ready,
                               BookletStatus.ready, BookletStatus.grading, BookletStatus.grading,
                               BookletStatus.submitted, BookletStatus.submitted]
            for booklet, new_status in zip(math_booklets[:8], active_statuses):
                booklet.exam_id = existing_dsa.id
                booklet.status = new_status
                for page in booklet.pages:
                    for region in page.regions:
                        region.question_id = dsa_question.id
                        region.question_label = dsa_question.number
            for booklet in math_booklets[8:]:
                booklet.status = BookletStatus.locked
                if not db.query(HumanEvaluation.id).filter(HumanEvaluation.booklet_id == booklet.id,
                                                             HumanEvaluation.question_id == math_question.id).first():
                    db.add(HumanEvaluation(booklet_id=booklet.id, question_id=math_question.id,
                                           evaluator_id=booklet.assigned_to, marks=15.0,
                                           comment="Reviewed against the published rubric.", not_attempted=False))
            exam.results_published = True
            if not exam.revaluation_deadline:
                exam.revaluation_deadline = datetime.now(timezone.utc) + timedelta(days=30)
            db.commit()
        return
    tas = [db.query(User).filter(User.username == name).first() for name in ("ta_demo", "ta_demo_2", "ta_demo_3")]
    students = [db.query(User).filter(User.username == name).first() for name in ("student_demo", "student_demo_2", "student_demo_3")]
    exam = Exam(title="MATH204: Probability and Statistics", subject="Applied Mathematics",
                semester="Semester IV (Spring 2025)", academic_year="2024-2025", total_marks=20.0,
                created_by=professor.id, results_published=True,
                revaluation_deadline=datetime.now(timezone.utc) + timedelta(days=30))
    db.add(exam)
    db.flush()
    question = Question(exam_id=exam.id, number="Q1", text="Explain Bayes' theorem and apply it to a medical test scenario.",
                        max_marks=20.0, position=1, is_compulsory=True)
    db.add(question)
    db.flush()
    criterion = RubricCriterion(question_id=question.id, criterion_text="Correct theorem, conditional probability setup, and interpretation", weight=20.0, position=1)
    db.add(criterion)
    db.flush()
    db.add(PolicyRule(exam_id=exam.id, version=1,
                      rules_json={"partial_credit_range": {"min": 0.3, "max": 0.8}, "leniency": 1.0},
                      created_by=professor.id))
    db.commit()

    dsa_exam = db.query(Exam).filter(Exam.title == "CS301: Data Structures and Algorithms").first()
    dsa_question = db.query(Question).filter(Question.exam_id == dsa_exam.id).order_by(Question.position).first()
    sample_sets = ([(dsa_exam, dsa_question, status) for status in
                    [BookletStatus.uploaded, BookletStatus.processing, BookletStatus.ready,
                     BookletStatus.ready, BookletStatus.grading, BookletStatus.grading,
                     BookletStatus.submitted, BookletStatus.submitted]] +
                   [(exam, question, BookletStatus.locked) for _ in range(10)])
    for index, (target_exam, target_question, status) in enumerate(sample_sets, start=1):
        student = students[(index - 1) % len(students)]
        ta = tas[(index - 1) % len(tas)]
        booklet = Booklet(exam_id=target_exam.id, anonymised_code=f"MC-{index:04d}-A{(index * 7) % 97:02d}",
                          student_id=student.id, assigned_to=ta.id, status=status)
        db.add(booklet)
        db.flush()
        # Every script has a cover and an answer scan so the document viewer is usable.
        for page_no, role, lines in [
            (1, PageRole.cover, []),
            (2, PageRole.answer, ["Ans 1: Bayes' theorem", "P(A|B) = P(B|A)P(A) / P(B).",
                                  "The posterior probability combines prior risk and test accuracy.",
                                  f"Worked example {index}: show prevalence, sensitivity and specificity."]),
        ]:
            image = create_synthetic_exam_page(page_no, role, target_exam.title, lines, booklet.anonymised_code)
            rel_path = booklet_image_path(booklet.id, page_no)
            ensure_parent(rel_path)
            image.save(resolve(rel_path), format="PNG")
            page = Page(booklet_id=booklet.id, page_number=page_no, image_path=rel_path,
                        width=image.width, height=image.height, page_role=role)
            db.add(page)
            db.flush()
            if role == PageRole.answer:
                db.add(Region(page_id=page.id, question_id=target_question.id, question_label=target_question.number,
                              bbox_x=0.08, bbox_y=0.08, bbox_w=0.88, bbox_h=0.42,
                              status=RegionStatus.active, transcribed_text="\n".join(lines), position=1))
        if status == BookletStatus.locked:
            db.add(HumanEvaluation(booklet_id=booklet.id, question_id=target_question.id,
                                   evaluator_id=ta.id, marks=float(11 + index % 10),
                                   comment="Reviewed against the published rubric.", not_attempted=False))
    db.commit()


def seed_database(db: Session):
    """Populate DB with full Indian university examination seed data."""
    # Keep demo role names synchronized when the database was seeded earlier.
    prof_demo = db.query(User).filter(User.username == "prof_demo").first()
    ta_demo = db.query(User).filter(User.username == "ta_demo").first()
    if prof_demo:
        prof_demo.full_name = "Hrishikesh Vichore"
    if ta_demo:
        ta_demo.full_name = "Hrishikesh Vichore"
    if prof_demo or ta_demo:
        db.commit()

    # Check if already seeded
    if prof_demo:
        ensure_complete_demo_cohort(db)
        return

    print("--- Seeding ExamCheck Database with Indian Exam Blueprint ---")

    # 1. Users
    prof = User(
        username="prof_demo",
        email="prof@vnit.ac.in",
        full_name="Hrishikesh Vichore",
        role=Role.professor,
        hashed_password=get_password_hash("prof123"),
    )
    ta = User(
        username="ta_demo",
        email="ta@vnit.ac.in",
        full_name="Hrishikesh Vichore",
        role=Role.ta,
        hashed_password=get_password_hash("ta123"),
    )
    student = User(
        username="student_demo",
        email="bt21cse042@vnit.ac.in",
        full_name="Vikram Patel",
        role=Role.student,
        hashed_password=get_password_hash("student123"),
    )
    db.add_all([prof, ta, student])
    db.commit()

    # 2. Exam
    exam = Exam(
        title="CS301: Data Structures and Algorithms",
        subject="Computer Science & Engineering",
        semester="Semester V (Autumn 2024)",
        academic_year="2024-2025",
        total_marks=70.0,
        created_by=prof.id,
    )
    db.add(exam)
    db.commit()

    # 3. Policy Rules
    policy = PolicyRule(
        exam_id=exam.id,
        version=1,
        rules_json={
            "partial_credit_range": {"min": 0.3, "max": 0.8},
            "leniency": 1.0,
            "choice_groups": {"Q3_OR_Q4": {"allowed_attempts": 1, "rule": "take_best"}},
            "level_map": {
                "fully_met": 1.0,
                "partially_met": 0.6,
                "present_but_unexplained": 0.25,
                "not_met": 0.0,
            },
        },
        created_by=prof.id,
    )
    db.add(policy)
    db.commit()

    # 4. Questions & Rubric (Indian University Pattern with subparts and choices)
    q1 = Question(
        exam_id=exam.id,
        number="Q1",
        text="Explain time and space complexity trade-offs with an example of in-place vs out-of-place sorting algorithms (e.g. QuickSort vs MergeSort).",
        max_marks=14.0,
        is_compulsory=True,
        position=1,
    )
    q2a = Question(
        exam_id=exam.id,
        number="Q2(a)",
        text="Define a Binary Search Tree (BST) and write algorithm for deleting a node with two children.",
        max_marks=7.0,
        is_compulsory=False,
        attempt_rule="best_2_of_3",
        position=2,
    )
    q2b = Question(
        exam_id=exam.id,
        number="Q2(b)",
        text="Explain AVL tree rotations (LL, RR, LR, RL) with balance factor calculation after inserting keys 10, 20, 30, 25.",
        max_marks=7.0,
        is_compulsory=False,
        attempt_rule="best_2_of_3",
        position=3,
    )
    q2c = Question(
        exam_id=exam.id,
        number="Q2(c)",
        text="Explain B-Tree order-m properties and perform node splitting on overflow.",
        max_marks=7.0,
        is_compulsory=False,
        attempt_rule="best_2_of_3",
        position=4,
    )
    q3 = Question(
        exam_id=exam.id,
        number="Q3",
        text="Trace Dijkstra's single-source shortest path algorithm on a given 6-vertex directed graph using priority queue.",
        max_marks=14.0,
        is_compulsory=False,
        choice_group="Q3_OR_Q4",
        position=5,
    )
    q4 = Question(
        exam_id=exam.id,
        number="Q4",
        text="Explain Prim's and Kruskal's Minimum Spanning Tree algorithms and compare their asymptotic running times.",
        max_marks=14.0,
        is_compulsory=False,
        choice_group="Q3_OR_Q4",
        position=6,
    )
    q5 = Question(
        exam_id=exam.id,
        number="Q5",
        text="Solve Matrix Chain Multiplication using Dynamic Programming for matrices with dimensions <10, 20, 30, 40, 30>.",
        max_marks=14.0,
        is_compulsory=True,
        position=7,
    )

    db.add_all([q1, q2a, q2b, q2c, q3, q4, q5])
    db.commit()

    # Rubric criteria for Q1
    crit1 = [
        RubricCriterion(question_id=q1.id, criterion_text="Clear definition of time & auxiliary space complexity", weight=4.0, position=1),
        RubricCriterion(question_id=q1.id, criterion_text="MergeSort space complexity O(N) explanation", weight=5.0, position=2),
        RubricCriterion(question_id=q1.id, criterion_text="QuickSort in-place partitioning & stack space O(log N)", weight=5.0, position=3),
    ]
    # Rubric criteria for Q2(a)
    crit2a = [
        RubricCriterion(question_id=q2a.id, criterion_text="BST property definition & search property", weight=2.0, position=1),
        RubricCriterion(question_id=q2a.id, criterion_text="Two-children deletion via in-order successor/predecessor", weight=5.0, position=2),
    ]
    # Rubric criteria for Q2(b)
    crit2b = [
        RubricCriterion(question_id=q2b.id, criterion_text="Balance factor formula and condition (-1, 0, +1)", weight=2.0, position=1),
        RubricCriterion(question_id=q2b.id, criterion_text="Correct rotation identification (RL double rotation) and final balanced tree", weight=5.0, position=2),
    ]
    # Rubric criteria for Q3
    crit3 = [
        RubricCriterion(question_id=q3.id, criterion_text="Initialization of distance table & priority queue", weight=4.0, position=1),
        RubricCriterion(question_id=q3.id, criterion_text="Step-by-step edge relaxation table", weight=6.0, position=2),
        RubricCriterion(question_id=q3.id, criterion_text="Correct final shortest distance array & predecessor paths", weight=4.0, position=3),
    ]
    # Rubric criteria for Q5
    crit5 = [
        RubricCriterion(question_id=q5.id, criterion_text="Optimal substructure and recursive recurrence relation", weight=4.0, position=1),
        RubricCriterion(question_id=q5.id, criterion_text="Cost matrix m[i,j] and split matrix s[i,j] computations", weight=6.0, position=2),
        RubricCriterion(question_id=q5.id, criterion_text="Correct optimal parenthesization output", weight=4.0, position=3),
    ]
    db.add_all(crit1 + crit2a + crit2b + crit3 + crit5)
    db.commit()

    # 5. Booklets
    b1 = Booklet(
        exam_id=exam.id,
        anonymised_code="BK-4A8F91",
        student_id=student.id,
        assigned_to=ta.id,
        status=BookletStatus.grading,
    )
    b2 = Booklet(
        exam_id=exam.id,
        anonymised_code="BK-9B2D14",
        student_id=None,
        assigned_to=ta.id,
        status=BookletStatus.ready,
    )
    db.add_all([b1, b2])
    db.commit()

    # 6. Generate Synthetic Page Images and Pages for Booklet 1
    # Booklet 1: 5 pages (Cover, Q1, Q2a+b, Q3, Rough work)
    pages_spec = [
        (1, PageRole.cover, []),
        (2, PageRole.answer, [
            "Ans 1: Time and Space Complexity Trade-offs",
            "Time complexity indicates execution time scaling, whereas space",
            "complexity measures extra auxiliary memory needed by the algorithm.",
            "MergeSort divides array into halves and merges in O(N log N) time.",
            "However, merge operation requires an auxiliary array of size O(N).",
            "QuickSort partitions in-place: partitioning takes O(N) without extra array.",
            "Average time complexity: O(N log N), worst-case O(N^2).",
            "Auxiliary space: O(log N) for recursion call stack in QuickSort.",
            "Hence, QuickSort is in-place, whereas MergeSort trades space for stability.",
        ]),
        (3, PageRole.answer, [
            "Ans 2(a): Binary Search Tree Deletion",
            "A BST satisfies: left_child.key < root.key < right_child.key.",
            "When deleting a node with 2 children:",
            "1. Find in-order successor (minimum node in right subtree).",
            "2. Copy successor value to the node to be deleted.",
            "3. Recursively delete the successor node (which has at most 1 child).",
            "",
            "Ans 2(b): AVL Rotations for keys [10, 20, 30, 25]",
            "Insert 10: Root, Balance Factor = 0",
            "Insert 20: Right child of 10. BF(10) = -1",
            "Insert 30: Right of 20 -> Right-Right unbalance at 10. Apply LL rotation at 10.",
            "Insert 25: Left child of 30 -> Balance factor of root violated.",
            "Apply RL rotation (Right rotation on 30, then Left on 20).",
            "Resulting tree is balanced with root 20 or 25.",
        ]),
        (4, PageRole.answer, [
            "Ans 3: Dijkstra's Shortest Path Algorithm",
            "Given graph with vertices {A, B, C, D, E, F}, source = A.",
            "Distance array dist[] = [A:0, B:inf, C:inf, D:inf, E:inf, F:inf]",
            "Iteration 1: Min vertex A. Relax neighbours B (dist 4), C (dist 2).",
            "Iteration 2: Min vertex C (dist 2). Relax neighbors D (dist 7), E (dist 10).",
            "Iteration 3: Min vertex B (dist 4). Relax neighbor D: min(7, 4+2) = 6.",
            "Iteration 4: Min vertex D (dist 6). Relax F: dist[F] = 6 + 3 = 9.",
            "Final Shortest Distances from A: A:0, B:4, C:2, D:6, E:10, F:9.",
        ]),
        (5, PageRole.rough_work, [
            "Scratch calculations:",
            "A -> B = 4, A -> C = 2",
            "2 + 5 = 7 > 6",
            "Matrix chain: d0=10, d1=20, d2=30, d3=40, d4=30",
            "m[1,2] = 10*20*30 = 6000",
        ]),
    ]

    for p_num, role, lines in pages_spec:
        rel_path = booklet_image_path(b1.id, p_num)
        abs_path = resolve(rel_path)
        ensure_parent(rel_path)

        img = create_synthetic_exam_page(p_num, role, exam.title, lines, b1.anonymised_code)
        img.save(abs_path, format="PNG")

        page_obj = Page(
            booklet_id=b1.id,
            page_number=p_num,
            image_path=rel_path,
            width=img.width,
            height=img.height,
            page_role=role,
        )
        db.add(page_obj)
        db.flush()

        # Add Regions with normalized bounding boxes
        if role == PageRole.answer:
            if p_num == 2:
                # Q1 full answer region
                r1 = Region(
                    page_id=page_obj.id,
                    question_id=q1.id,
                    question_label="Q1",
                    bbox_x=0.08,
                    bbox_y=0.08,
                    bbox_w=0.88,
                    bbox_h=0.45,
                    status=RegionStatus.active,
                    transcribed_text="\n".join(lines),
                    position=1,
                )
                db.add(r1)
            elif p_num == 3:
                # Q2(a) region
                r2a = Region(
                    page_id=page_obj.id,
                    question_id=q2a.id,
                    question_label="Q2(a)",
                    bbox_x=0.08,
                    bbox_y=0.08,
                    bbox_w=0.88,
                    bbox_h=0.28,
                    status=RegionStatus.active,
                    transcribed_text="\n".join(lines[:7]),
                    position=1,
                )
                # Q2(b) region
                r2b = Region(
                    page_id=page_obj.id,
                    question_id=q2b.id,
                    question_label="Q2(b)",
                    bbox_x=0.08,
                    bbox_y=0.38,
                    bbox_w=0.88,
                    bbox_h=0.35,
                    status=RegionStatus.active,
                    transcribed_text="\n".join(lines[7:]),
                    position=2,
                )
                db.add_all([r2a, r2b])
            elif p_num == 4:
                # Q3 region
                r3 = Region(
                    page_id=page_obj.id,
                    question_id=q3.id,
                    question_label="Q3",
                    bbox_x=0.08,
                    bbox_y=0.08,
                    bbox_w=0.88,
                    bbox_h=0.50,
                    status=RegionStatus.active,
                    transcribed_text="\n".join(lines),
                    position=1,
                )
                db.add(r3)

    db.commit()

    # 7. Seed Human Evaluations for Booklet 1 (evaluator has graded Q1 and Q2(a))
    eval1 = HumanEvaluation(
        booklet_id=b1.id,
        question_id=q1.id,
        evaluator_id=ta.id,
        marks=13.0,
        comment="Well explained trade-offs between recursion stack and auxiliary buffer.",
        not_attempted=False,
    )
    eval2a = HumanEvaluation(
        booklet_id=b1.id,
        question_id=q2a.id,
        evaluator_id=ta.id,
        marks=6.5,
        comment="Good successor replacement algorithm; diagram could be clearer.",
        not_attempted=False,
    )
    db.add_all([eval1, eval2a])

    # 8. Seed Hidden LLM Evidence Scores (silent background stage 2)
    ev_scores = [
        LLMEvidenceScore(
            question_id=q1.id,
            booklet_id=b1.id,
            criterion_id=crit1[0].id,
            level="fully_met",
            justification="Definitions of time and auxiliary space complexity are accurate.",
            model_name="mock-vision-v1",
            prompt_version="v1",
        ),
        LLMEvidenceScore(
            question_id=q1.id,
            booklet_id=b1.id,
            criterion_id=crit1[1].id,
            level="fully_met",
            justification="Correctly identifies O(N) auxiliary space needed for MergeSort merge step.",
            model_name="mock-vision-v1",
            prompt_version="v1",
        ),
        LLMEvidenceScore(
            question_id=q1.id,
            booklet_id=b1.id,
            criterion_id=crit1[2].id,
            level="partially_met",
            justification="Mentions O(log N) stack depth but lacks detailed partition step diagram.",
            model_name="mock-vision-v1",
            prompt_version="v1",
        ),
    ]
    db.add_all(ev_scores)

    # 9. Seed Policy Computed Marks (silent stage 4)
    comp_mark1 = ComputedMark(
        booklet_id=b1.id,
        question_id=q1.id,
        evidence_based_marks=12.5,
        policy_version=1,
    )
    db.add(comp_mark1)

    db.commit()
    ensure_complete_demo_cohort(db)
    print("--- Seeding Completed Successfully ---")

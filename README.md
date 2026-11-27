# Secondary School Management Portal

Django + PostgreSQL (Supabase), role-based (Super Admin / Teacher / Student / Parent).

> Deploying? See [`DEPLOY.md`](DEPLOY.md) for Supabase + Render setup.

This repo is being built **phase by phase**. This delivery covers:

> **Phase 1 — Database Design & Models** ✅
> **Phase 2 — Authentication & Roles** ✅
> **Phase 3 — Student Module** ✅
> **Phase 4 — Teacher Module** ✅
> **Phase 5 — Results System** ✅
> **Phase 6 — Fee Management** ✅
> **Phase 7 — Parent Portal** ✅
> **Phase 8 — Report Cards & Transcripts** ✅
> **Phase 9 — Final UI Polishing** ✅ — **all 9 phases complete**

---

## -7. What's new in Phase 9 (final phase)

No new models — just making the whole system usable at scale and closing
one real gap that had been sitting open since Phase 1:

- **Notifications are finally real.** The `Notification` model has
  existed since Phase 1, but nothing ever created one until now. Added:
  - `/notifications/` — a real inbox (paginated), mark-one-as-read,
    mark-all-as-read
  - A bell icon with an unread-count badge in the navbar on every page
    (using the `unread_notification_count` context processor from Phase 2)
  - Automatic notifications fired for: a new announcement (to the right
    audience), a new assignment (to everyone in that class), a result
    being approved (to that student), and a payment being recorded (to
    that student) — covering the events people actually care about
    hearing about.
- **Pagination** added to the lists most likely to grow large: the
  notification inbox, the Super Admin fee list, and the teacher's notes
  and assignments lists (15–20 per page, reusing one shared
  `partials/pagination.html` include so it's consistent everywhere).
- **Search** added to the teacher's notes list, assignments list, and
  class roster (search by title, or by student name/admission number).
  Fee list search already existed from Phase 6.
- **Responsiveness pass**: every data table across the app (fee list,
  fee detail, results entry/approval, academic history, my fees, subject
  report, class roster, assignment submissions, notes, assignments,
  child detail, student dashboard) is now wrapped in
  `<div class="table-responsive">`, so wide tables scroll horizontally
  on a phone instead of breaking the layout. The Bootstrap 5 theming and
  collapsing navbar were already in place since Phase 2.

Tested end-to-end before packaging: signal-created notifications for a
new assignment and a new announcement, the unread badge appearing and
then disappearing after mark-all-read, pagination correctly splitting
20 seeded notes across two pages, search correctly narrowing results on
notes/roster, and a payment-recorded notification landing on the right
student.

---

## -6. What's new in Phase 8

A new `reports` app generating real PDFs with ReportLab (already in
`requirements.txt` since Phase 1) — no new models, just PDF rendering on
top of what already exists:

- **Report Card PDF** (`/reports/report-card/<student_id>/<term_id>/`) —
  every field the spec asked for: school name (logo slot ready for a real
  image later), student photo, student details, subject-by-subject
  results (CA/Test/Exam/Total/Grade/Position/Remark), average score,
  overall class position, teacher's remark, principal's remark, session,
  and term.
- **Transcript PDF** (`/reports/transcript/<student_id>/`) — every
  session and term the student has *approved* results for, subject
  scores per term, and each term's average + overall class position —
  i.e. their whole academic history in one document.
- **Class Report Cards ZIP** (`/reports/class-report-cards/<class_id>/<term_id>/`) —
  the Teacher module's "Generate Class Reports" feature: bundles every
  student in a class's report card for one term into a single zip.
  Teachers can only do this for a class they're actually assigned to;
  Super Admin can do it for any class.
- **One shared permission gate** (`reports/permissions.py`) used by both
  single-PDF views: a student can only pull their own; a parent only a
  student in their own `children`; a teacher only a student currently in
  one of their assigned classes; Super Admin can pull anyone's. Verified
  with a direct cross-account test — wrong-owner requests get redirected
  with an error instead of a PDF, never a silent partial response.
- Download links are wired into the pages that already existed: Student
  Academic History now has "Download Report Card" per term and a
  "Download Full Transcript" button; the Parent child-detail page has
  the same two; the Teacher "My Classes" page has "Class Report Cards
  (ZIP)" per assignment.

Tested end-to-end before packaging: valid PDF bytes returned for
student/parent/teacher/admin each pulling an authorized report card and
transcript; a student blocked from another student's PDF; a parent
blocked from an unrelated child's PDF; a teacher not assigned to a class
blocked from its ZIP export; and the ZIP verified to contain one
correctly-named PDF per student in the class.

---

## -5. What's new in Phase 7

A new `parents` app, plus one addition to the schema the original spec's
database design list had actually missed:

- **⚠️ Added an `Attendance` model** (`academics.Attendance`) — the spec's
  Parent Portal section asks for "Child Attendance Summary" and "View
  Attendance", but no attendance table was ever in the original DB design
  list from Phase 1. Added the minimal version needed: student, class,
  session, term, date, status (Present/Absent/Late/Excused), recorded by.
  It's entered via Django admin for now — a dedicated teacher
  mark-attendance page can be added later if you want one; flagging this
  since it wasn't part of the original plan.
- **My Children** (`/parents/children/`) — every `Student` linked to the
  parent via the existing `Student.parents` M2M (set up back in Phase 1),
  shown as cards with a link into each child's detail page.
- **Child Detail** (`/parents/children/<id>/`) — one page per child with:
  - Latest term's approved results (subject, total, grade, position) plus
    the overall class average/position from `ClassAverage`
  - Fee breakdown (due/paid per category+term) and an outstanding-balance
    summary, same numbers as the Phase 6 finance module
  - Attendance rate (% present) computed from the new `Attendance` model
  - Parent-facing school announcements
  - A note that full report-card PDF download arrives in the next phase
    (Report Cards & Transcripts) — this page shows the same data in
    browser form for now
- **Strict per-family isolation**: every view resolves the child through
  `parent.children.filter(pk=child_id)` — never a bare `Student.objects.get()`
  — so a parent literally cannot load another family's child by guessing
  an ID; they're redirected with an error instead.
- **Parent dashboard** is now live: real children cards instead of the
  placeholder.

Tested end-to-end before packaging with two parents and three children:
correct dashboard/children-list scoping, full child-detail data (results,
fees, attendance rate, announcements) for an own child, a direct URL
attempt at another family's child correctly blocked and redirected, and
confirmed a student account gets a 403 on the parent portal entirely.

---

## -4. What's new in Phase 6

The `finance` app now has real admin-facing views on top of Phase 1's
`FeeCategory` / `Fee` / `Payment` models:

- **Fee Categories** (`/finance/categories/`) — add/list categories
  (Tuition, Examination, Registration, Uniform, Other Charges, etc.).
- **Fee List** (`/finance/fees/`) — every invoice across the school,
  searchable by student name/admission number and filterable by
  category, with amount due/paid/outstanding shown per row.
- **Create Invoice** (`/finance/fees/create/`) — raise a fee for a
  student/category/session/term.
- **Fee Detail & Record Payment** (`/finance/fees/<id>/`) — full payment
  history for that invoice, plus a form to record a new payment.
  Overpayment is blocked at the view level (rejected with a message if
  the amount exceeds what's still owed) — `amount_paid` and
  `outstanding_balance` are always derived from real `Payment` rows, so
  the numbers can never silently drift.
- **Student "My Fees"** (`/students/fees/`) — every fee itemized by
  category/term, with its own payment history, plus running totals for
  Total Fees / Paid Amount / Outstanding Amount as the spec asks for.
  The dashboard's fee card now links straight into this page.
- Parent access to the same child fee information is Phase 7's job (the
  Parent Portal) — the data model already supports it since `Fee` is
  per-student, not per-account.

All admin fee actions are gated to Super Admin and logged to `AuditLog`
(invoice creation, category creation, payment recorded) the same way
every other phase's admin actions are.

Tested end-to-end before packaging: category creation → invoice creation
→ payment recording → balance recalculation → an overpayment attempt
correctly rejected and balance left unchanged → search/filter on the fee
list → the student's own fee page showing the right itemized numbers →
confirmed a student account gets a 403 on the admin fee list.

---

## -3. What's new in Phase 5

Score entry, approval, and calculation — the actual Results System —
built into the existing `results` app:

- **Bulk score entry** (`/results/entry/<assignment_id>/`) — a teacher
  sees one row per student in their class for their subject, enters
  CA/Test/Exam scores in one sheet (a Django formset), and the total,
  grade, and remark recalculate automatically per the A–F scale from the
  spec. A term dropdown switches between terms in the assignment's
  session. Everything saves as **DRAFT** until explicitly submitted.
- **Submit for Approval** — flips that subject/class/term's results to
  **SUBMITTED**. They're still invisible to students/parents at this
  point — only `APPROVED` results show up there (already enforced back in
  Phase 3's student views).
- **Admin approval**, two ways:
  - a dedicated page (`/results/approve/<assignment_id>/<term_id>/`) for
    approving one subject/class/term at a time, or
  - a **bulk action in Django admin** (`Result` changelist → select rows →
    "Approve selected results and recompute positions/averages") for
    approving an arbitrary selection across subjects/classes at once.
  Either path flips status to `APPROVED`, then calls
  `Result.recompute_positions()` (per-subject class rank) and the new
  `ClassAverage.recompute_for_class()` (overall average + class-wide
  rank across all approved subjects) — so position numbers are never
  manually typed in, they're always derived from actual scores.
- Teachers still can't touch another teacher's, or even their own
  now-`SUBMITTED`, results outside this flow — everything is scoped by
  `SubjectAssignment` ownership exactly like Phase 4.

Tested end-to-end before packaging with 3 students and mixed scores:
entry page auto-creates draft rows → scores saved → totals/grades
computed correctly → submit → admin approval page → positions ranked
correctly (ties handled) → class averages/overall position computed →
confirmed the approved result actually appears on the student's academic
history and dashboard. Also verified the Django admin bulk action
produces the same result independently.

---

## -2. What's new in Phase 4

A new `teachers` app, wired the same way as `students`:

- **My Classes** (`/teachers/classes/`) — every `SubjectAssignment` for the
  logged-in teacher, with links into a class roster and a subject report.
- **Class Roster** — read-only student list per class (name, admission no.,
  gender, status). Teachers can view but not edit — record changes stay
  Super Admin-only, as per the spec.
- **Notes** (`/teachers/notes/`) — upload/list/delete learning materials.
  The subject/class dropdowns are restricted to the teacher's own
  `SubjectAssignment` rows, and it's enforced twice: the form field's
  queryset only offers valid subjects to begin with, and `clean()` double
  checks the (subject, class) pair is really theirs before saving.
- **Assignments** (`/teachers/assignments/`) — create assignments (same
  subject/class restriction), see a submission count per assignment, and
  a **Review Submissions** page per assignment to view each student's
  file and record a grade + feedback.
- **Announcements** (`/teachers/announcements/`) — post to
  Students/Parents/Everyone (teachers don't get a "teachers-only" channel
  here — that's an admin thing); a list of what they've posted.
- **Subject Report** (`/teachers/reports/<assignment_id>/`) — a quick
  read-only table of already-recorded `Result` rows for one of their own
  subject+class assignments, with a running average. This is *not* the
  full report card (Phase 8) or the results entry UI (Phase 5) — just a
  sanity-check view teachers can use right away.
- **Teacher dashboard** is now live: assigned classes/subjects, recent
  assignments posted, and the teacher's own recent announcements.

Every view here is scoped to the logged-in teacher's own data —
`get_object_or_404(..., teacher=teacher)` throughout — so one teacher can
never see or touch another teacher's classes, notes, assignments, or
announcements (verified with a two-teacher test: teacher B correctly gets
a 404 hitting teacher A's subject report URL directly).

Tested end-to-end before packaging: dashboard data, roster view, note
upload (including a rejected attempt to upload for a subject the teacher
isn't assigned to), assignment creation, announcement posting, and the
subject report table.

---

## -1. What's new in Phase 3

A new `students` app, plus a real (no longer placeholder) student dashboard:

- **Profile** (`/students/profile/`) — read-only academic record (class,
  session, admission no., status — Super Admin controlled) alongside an
  editable form for contact info, photo, and address only.
- **ID Card** (`/students/id-card/`) — auto-creates a `StudentIDCard` (with
  its QR code) the first time a student visits, displays it styled like a
  physical card, and offers a **Download as PDF** button
  (`/students/id-card/download/`) that renders a real credit-card-sized
  PDF via ReportLab, including the student's photo and QR code when
  available.
- **Academic History** (`/students/academic-history/`) — approved results
  grouped by session/term, with the term average computed live and the
  class position pulled from `ClassAverage` once it's been calculated
  (Phase 5 will populate that for real).
- **Student Dashboard** now shows live data instead of a placeholder:
  outstanding fee balance, recent approved results, upcoming assignments
  for the student's class, and unexpired announcements targeted at
  students — all pulled straight from the Phase 1 models, no new tables
  needed.

All of this sits behind the same `@role_required(User.Role.STUDENT)` RBAC
from Phase 2, so a teacher or parent account hitting `/students/profile/`
gets a 403, logged to `AuditLog` like any other blocked attempt.

Tested end-to-end before packaging: student login → dashboard data
(fees/results/assignments/announcements) → profile view and update →
ID card view and PDF download → academic history table → a
non-student account correctly blocked (403).

---

## 0. What's new in Phase 2

Fully working auth system, wired into the `accounts` app:

- **Login / logout** at `/accounts/login/` and `/accounts/logout/`, using a
  custom `LoginForm`. Successful/failed logins fire Django's built-in auth
  signals, which `accounts/signals.py` turns into `AuditLog` rows
  automatically — no manual logging needed anywhere else.
- **Forgot / reset password**: `/accounts/password/forgot/` emails a
  time-limited (1 hour), single-use reset link via `PasswordResetToken`.
  In dev, emails print to the console (`EMAIL_BACKEND` is swappable via
  env var for real SMTP later). The view never reveals whether an email
  is registered.
- **Forced password change**: new/reset accounts have
  `must_change_password=True`; login redirects them to
  `/accounts/password/change/` before they can reach a dashboard.
- **Profile management** at `/accounts/profile/` — name, email, phone,
  photo.
- **RBAC**: `accounts/rbac.py` provides `@role_required(...)` for function
  views and `RoleRequiredMixin` for class-based views (used from Phase 3
  onward). Unauthorized access raises a 403 (custom `403.html`) and is
  itself logged to `AuditLog` via `audit_logs/middleware.py`.
- **Role-based dashboard routing**: after login, `/accounts/dashboard/`
  sends each role to its own landing page (`dashboard/super-admin/`,
  `/teacher/`, `/student/`, `/parent/`). These are placeholders for now —
  they become the real Phase 3–7 modules — but the auth and RBAC around
  them are fully live.
- **Base Bootstrap 5 template** (`templates/base.html`) with a shared
  navbar; all auth/dashboard templates extend it.

Tested end-to-end before packaging: login success/failure, RBAC
block/allow across roles, forced password change, forgot→reset→re-login,
and an `AuditLog` entry written for every one of those events.

---

## 1. What's included in Phase 1

A full Django project with 9 apps, each owning one part of the schema:

| App             | Models |
|------------------|--------|
| `accounts`       | `User` (custom, role-based), `Teacher`, `Parent`, `Student`, `PasswordResetToken` |
| `academics`      | `AcademicSession`, `Term`, `SchoolClass`, `Subject`, `SubjectAssignment`, `Timetable` |
| `results`        | `Result` (auto grade/remark/position), `ClassAverage` |
| `assignments`    | `Assignment`, `AssignmentSubmission`, `Note` |
| `announcements`  | `Announcement` |
| `finance`        | `FeeCategory`, `Fee`, `Payment` |
| `studentid`      | `StudentIDCard` (auto QR code) |
| `audit_logs`     | `AuditLog` |
| `notifications`  | `Notification` |

All models are registered in Django admin already, so once migrations are run
you can manage every table from `/admin/` immediately — useful for testing
Phase 1 before the custom dashboards (later phases) exist.

Key design decisions:

- **One `User` table, four roles.** `User.role` distinguishes Super Admin /
  Teacher / Student / Parent. Role-specific fields live in `Teacher`,
  `Parent`, `Student` — each linked 1-to-1 to a `User`. This keeps
  authentication simple (one login table) while keeping role data clean.
- **`Result.save()` auto-calculates** `total_score`, `grade`, and `remark`
  from CA/Test/Exam scores using the grading scale from the spec
  (A 70–100 … F 0–39). `Result.recompute_positions()` ranks a class for a
  subject/term (ties share a rank, matching normal school conventions).
- **`StudentIDCard.save()` auto-generates a QR code** encoding the
  admission number, using the `qrcode` library.
- **`Fee` is per student/category/session/term; `Payment` rows point at a
  `Fee`.** `amount_paid` / `outstanding_balance` are computed properties,
  so numbers can never drift out of sync from the recorded payments.
- **`AuditLog`** is admin-read-only (no add/edit in `/admin/`) — entries
  should only ever be created by the app itself, in Phase 2.

## 2. Local setup

### 2.1 Prerequisites

- Python 3.11+
- A PostgreSQL database — a free Supabase project works well (see
  [`DEPLOY.md`](DEPLOY.md)). If `DATABASE_URL` is not set, the project
  falls back to SQLite for local development.

### 2.2 Database

Create a Supabase project and copy its **Session pooler** connection string
into `DATABASE_URL` — step-by-step instructions are in
[`DEPLOY.md`](DEPLOY.md). For a quick local run you can skip this and use the
SQLite fallback.

### 2.3 Python environment

```bash
python3 -m venv venv
source venv/bin/activate        # venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 2.4 Environment variables

Create a `.env` file (or export these in your shell) — **never commit real
secrets**:

```
DJANGO_SECRET_KEY=replace-with-a-long-random-string
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DATABASE_URL=postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
```

`DATABASE_URL` may be omitted to use the SQLite fallback. See
[`.env.example`](.env.example) for the optional Supabase Storage and email
variables.

`settings.py` reads all of these with safe local-dev fallbacks, so the app
also runs without a `.env` file for a quick local test — just don't use the
fallback secret key beyond your own machine.

### 2.5 Run migrations & create a superuser

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit `http://127.0.0.1:8000/admin/` and log in — every table above is
manageable there right now, ahead of the custom role dashboards.

> Models were also validated end-to-end against SQLite during development
> (migrations apply cleanly, no field/relation errors) before being handed
> to you configured for PostgreSQL, so `makemigrations` / `migrate` run
> the same way against Supabase Postgres.

## 3. Phase 2 — what was added

- **Login / logout** at `/accounts/login/` and `/accounts/logout/`
  (`accounts/views.py`), using Django's `AuthenticationForm` so failed
  attempts fire the built-in `user_login_failed` signal automatically.
- **Forgot / reset password**: `/accounts/password/forgot/` emails a
  time-limited (1 hour) reset link using `PasswordResetToken`; console
  email backend by default in dev (prints the email to your terminal —
  no real SMTP setup needed to test it). `/accounts/password/reset/<token>/`
  completes the reset.
- **Change password** (`/accounts/password/change/`) for logged-in users,
  and every new account is created with `must_change_password=True` so
  first login forces a password change before reaching any dashboard.
- **Profile management** at `/accounts/profile/` — name, email, phone,
  photo.
- **RBAC**: `accounts/rbac.py` has `@role_required("TEACHER", ...)` for
  function views and `RoleRequiredMixin` for class-based views (used in
  later phases). Superusers bypass role checks. Wrong-role access raises
  a 403 (custom `templates/403.html`).
- **Audit logging wired up for real**: `accounts/signals.py` listens to
  Django's login/logout/failed-login signals and writes `AuditLog` rows;
  `audit_logs/middleware.py` additionally logs any 403 (access-denied)
  hit. All of it goes through one helper, `audit_logs/utils.log_action()`.
- **Per-role dashboard redirect**: `/accounts/dashboard/` sends each role
  to its own landing page (`dashboard/super-admin/`, `/teacher/`,
  `/student/`, `/parent/`) — currently placeholder pages confirming the
  login → RBAC → dashboard pipeline works; each becomes a real module in
  its own phase.

All of the above was tested end-to-end with Django's test client before
delivery: bad login → audit row created; forced password change on first
teacher login; wrong-role dashboard access → 403 + audit row; superuser
bypass confirmed working.

### Trying it locally

After running migrations (`makemigrations` / `migrate`), create a
superuser (`createsuperuser`) or seed test users of each role from the
shell:

```python
from accounts.models import User, Teacher, Student, Parent
u = User.objects.create_user(username="t1", password="Passw0rd123", role=User.Role.TEACHER, email="t1@test.com")
Teacher.objects.create(user=u, staff_id="STF001")
```

Then visit `/accounts/login/`.

## 4. Roadmap (remaining phases)

1. ~~Database design & models~~ ✅
2. ~~Authentication & roles~~ ✅
3. ~~Student module~~ ✅ — profile, ID card view, academic history.
4. ~~Teacher module~~ ✅ — assigned classes/subjects, notes & assignment uploads.
5. ~~Results system~~ ✅ — score entry UI, grade/position calculation, class
   report generation.
6. ~~Fee management~~ ✅ — invoices, recording payments, balance views.
7. ~~Parent portal~~ ✅ — linked-children view, results/fees/attendance summary.
8. ~~PDF report cards & transcripts~~ ✅ (ReportLab). Student ID card
   PDF/print was already done in Phase 3; QR verification (a lookup page
   that scans the ID card's QR code and confirms the student) is still
   open if you want it.
9. ~~Final UI polishing~~ ✅ — responsiveness pass (table-responsive
   everywhere), pagination + search on the lists that need it, and a real
   notifications UI with auto-generated notifications.

**All 9 phases from the original plan are now complete.** A few optional
extras came up along the way if you want them next: a teacher
mark-attendance UI (attendance is currently entered via Django admin
only), QR-code verification for the student ID card, and a dedicated
Super Admin dashboard/module (admin currently manages everything through
Django's built-in `/admin/`, which works well but isn't a custom-branded
dashboard). Otherwise — this is a complete, working system end to end.

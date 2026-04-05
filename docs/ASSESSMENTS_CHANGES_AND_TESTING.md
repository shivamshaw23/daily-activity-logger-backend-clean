# Assessments: Current Behavior and Testing Guide

This document reflects current code in:

- `assessments/models.py`
- `assessments/serializers.py`
- `assessments/views.py`
- `assessments/urls.py`
- `assessments/signals.py`
- `assessments/tests.py`

## 1) Current Rules

### Assessment frequencies

- `daily`: lock after full completion for 1 day
- `weekly`: lock after full completion for 7 days
- `biweekly`: lock after full completion for 14 days
- `random`: no frequency lock

### Completion and cycle model

- Completion is stored in `AssessmentCompletion`.
- For non-random frequencies, lock is based on latest `completed_at`.
- A completion record is created when all questions are answered in the active cycle.
- Active cycle is inferred from response history:
  - hard boundary after latest completion
  - for non-random frequencies, inactivity gap >= frequency window starts a new cycle
  - if latest activity is older than the frequency window, the next submit opens a new cycle

### Submit behavior (`POST /api/assessments/submit/`)

- Input uses `(assessment_id, order, answer_text)`.
- For non-random frequencies:
  - one create per question in current cycle
  - duplicate post for same question in current cycle returns `400` and asks to use update endpoint
- For `random` frequency:
  - repeated posts are allowed
- For `single_choice`:
  - `answer_text` must match an existing option
  - invalid option returns `400` (not stored)

### Frequency lock error message format

- Lock message now returns exact remaining time for all `daily`, `weekly`, and `biweekly`:
  - `X day(s), Y hour(s), and Z minute(s)`
- No calendar wording like "tomorrow".

### Update behavior (`PUT/PATCH /api/assessments/responses/<response_id>/`)

- User can only update own response (`404` for other user's response).
- For `single_choice`, updated `answer_text` must be a valid option.
- For non-random frequencies, updates are limited to current frequency window:
  - daily: only responses < 1 day old
  - weekly: only responses < 7 days old
  - biweekly: only responses < 14 days old
- Random assessments are not time-restricted for updates.

### Admin delete behavior and reopen

- If an admin deletes a response from the latest completed cycle, latest completion is removed.
- This reopens submission as expected for that user/assessment.

## 2) Endpoint Summary

Base prefix: `/api/assessments/`

- `GET /` list assessments with nested questions/options
- `POST /submit/` submit answer with `{assessment_id, order, answer_text}`
- `GET /<assessment_id>/questions/<order>/` fetch one question
- `GET /responses/` list my responses (supports filters)
- `PUT /responses/<response_id>/` update my response
- `PATCH /responses/<response_id>/` partial update my response

Admin endpoints:

- `POST /admin/questions/`
- `PUT /admin/questions/<id>/`
- `DELETE /admin/questions/<id>/`
- `POST /admin/options/`
- `PUT /admin/options/<id>/`
- `DELETE /admin/options/<id>/`

Admin endpoint safety:

- `PUT/DELETE` without `<id>` now return `400` (no 500 crash).

## 3) Concurrency Safety in Submit

Submit creation is guarded against stale/concurrent duplicates:

- Validation rules are rechecked during `create()`, not only during `is_valid()`.
- `create()` runs inside `transaction.atomic()`.
- User row is locked with `select_for_update()` during submit write path.

This prevents stale parallel submissions from bypassing the duplicate/cycle checks.

## 4) Validation Details

### On submit

- Question lookup by `(assessment_id, order)` is required.
- Invalid `single_choice` answer option is rejected.
- Frequency lock and cycle rules are enforced.
- Duplicate in current non-random cycle is rejected.

### On update

- Ownership is enforced.
- Invalid `single_choice` answer option is rejected.
- Old responses outside daily/weekly/biweekly window are rejected.

## 5) Test Coverage Executed

Command used:

```bash
python manage.py test assessments --verbosity 2
```

Current result:

- `19` tests passed

Covered scenarios include:

- Frequency locking and unlocks (`daily`, `weekly`, `biweekly`, `random`)
- Partial-cycle rollover after frequency window
- Duplicate submit blocking within active cycle
- New question allowed after completion
- Admin delete reopen behavior
- Submit invalid option rejection
- Update invalid option rejection
- Update blocked for old responses outside frequency window
- User ownership enforcement on updates
- Admin no-id endpoint safety (`400` instead of `500`)
- Stale-save submit recheck to prevent duplicate writes

## 6) Quick API Examples

### Submit (create)

```http
POST /api/assessments/submit/
Content-Type: application/json
Authorization: Bearer <token>

{
  "assessment_id": 1,
  "order": 1,
  "answer_text": "Option A"
}
```

### Update response

```http
PUT /api/assessments/responses/12/
Content-Type: application/json
Authorization: Bearer <token>

{
  "answer_text": "Option B"
}
```

## 7) Notes

- For non-random assessments:
  - create with POST once per question per active cycle
  - modify existing answer with PUT/PATCH in allowed update window
- Root URL (`/`) may return `404`; health checks should target API endpoints.

# Emotion ML Model Integration: Complete Implementation + Postman Testing

Last updated: 2026-03-25

## 1. Objective

Integrate the emotion ML model into backend journal flow so that:

1. User writes journal text.
2. Backend computes top 5 emotions.
3. Results are stored with journal data.
4. System is production-safe (does not block API requests and can auto-recover from crashes/failures).

## 2. What The Model Does

The model pipeline is a hybrid approach:

1. Zero-shot classifier: `facebook/bart-large-mnli`
2. Embedding model: `sentence-transformers/all-mpnet-base-v2`
3. Scores are combined with weighted hybrid logic:
   - BART weight: `0.6`
   - Embedding weight: `0.4`
4. Emotion label set contains 27 labels:
   - gratitude, joy, contentment, hope, optimism, love, pride, relief, calm, excitement, nostalgia, reflection, curiosity, realization, contemplation, sadness, loneliness, grief, regret, guilt, fear, anxiety, stress, frustration, anger, burnout, exhaustion
5. Output is normalized and returns top `K` emotions (default `K=5`).

Implementation file:
- `journal/emotion_service.py`

## 3. Implementation Timeline (What Was Done Till Now)

### Phase A: Initial backend integration

1. Added emotion result fields on `Journal`:
   - `top_emotions`
   - `emotion_model`
   - `emotion_analyzed_at`
   - `emotion_analysis_error`
2. Added migration:
   - `journal/migrations/0004_journal_emotion_analysis_error_and_more.py`
3. Added model dependencies in `requirements.txt`:
   - `numpy`, `scikit-learn`, `sentence-transformers`, `torch`, `transformers`

### Phase B: Production reliability upgrade (async queue model)

Synchronous in-request inference was replaced with async queue processing.

1. Added `emotion_status` to `Journal`:
   - `pending`, `processing`, `succeeded`, `failed`, `disabled`
2. Added new queue table `JournalEmotionJob` with retry fields:
   - `status`, `attempts`, `max_attempts`, `run_after`, `locked_at`, `last_started_at`, `finished_at`, `last_error`
3. Added migration:
   - `journal/migrations/0005_journal_emotion_status_journalemotionjob.py`
4. Added queue logic:
   - enqueue on create/update (when `journal_entry` changes)
   - worker picks queued/retry jobs
   - retry with exponential backoff
   - stale processing lock recovery
5. Added worker command:
   - `python manage.py process_emotion_jobs`

Main files:
- `journal/models.py`
- `journal/serializers.py`
- `journal/emotion_queue.py`
- `journal/management/commands/process_emotion_jobs.py`

### Phase C: Process manager configs for production

Added restart-safe process templates for API + worker:

1. `systemd`:
   - `deploy/systemd/daily-tracker-api.service`
   - `deploy/systemd/daily-tracker-emotion-worker.service`
2. `supervisor`:
   - `deploy/supervisor/daily-tracker.conf`
3. env template:
   - `deploy/env/daily-tracker.env.example`

Setup guide:
- `docs/PRODUCTION_PROCESS_MANAGER_SETUP.md`

## 4. Current Runtime Behavior

### 4.1 Trigger behavior

1. `POST /api/journal/create/`:
   - creates journal
   - enqueues emotion job
   - returns journal with `emotion_status="pending"` (or `disabled`)
2. `PUT /api/journal/<journal_id>/`:
   - if `journal_entry` changed, re-enqueues job and clears old results
   - if only title changed, does not reprocess emotions
3. `GET` endpoints:
   - never recalculate emotions
   - only return stored fields from DB

### 4.2 Worker behavior

`process_emotion_jobs` loop:

1. picks job (`queued`/`retry`) with `run_after <= now`
2. marks job `processing`, journal `processing`
3. runs model inference
4. on success:
   - journal: `succeeded`, save top emotions/model/timestamp
   - job: `succeeded`, `finished_at`
5. on failure:
   - if attempts left: job `retry`, journal back to `pending`
   - else: job `failed`, journal `failed`

### 4.3 Empty text / feature disabled

1. If journal text is empty:
   - no queue job created
   - journal marked `succeeded` with empty emotions
2. If `JOURNAL_EMOTION_ENABLED=0`:
   - no queue job created
   - journal marked `disabled`

## 5. API Endpoints Involved

Base URL (local): `http://127.0.0.1:8000`

Auth:
1. `POST /account/login/`

Daily record:
1. `POST /api_tracker/daily-record/`

Journal:
1. `POST /api/journal/create/`
2. `GET /api/journal/all/`
3. `GET /api/journal/<journal_id>/`
4. `PUT /api/journal/<journal_id>/`
5. `GET /api/journal/by-date/`
6. `GET /api/journal/by-date-range/`

Note: `GET /api/journal/` is not a list endpoint in this project.

## 6. Data Fields Stored Per Journal

Emotion fields now available in journal responses:

1. `emotion_status`
2. `top_emotions`
3. `emotion_model`
4. `emotion_analyzed_at`
5. `emotion_analysis_error`

## 7. Configuration (Environment Variables)

Defined in `daily_tracker/base.py`:

1. `JOURNAL_EMOTION_ENABLED` (default `1`)
2. `JOURNAL_EMOTION_TOP_K` (default `5`)
3. `JOURNAL_EMOTION_THRESHOLD` (default `0.08`)
4. `JOURNAL_EMOTION_CHUNK_SIZE` (default `220`)
5. `JOURNAL_EMOTION_BART_WEIGHT` (default `0.6`)
6. `JOURNAL_EMOTION_EMBED_WEIGHT` (default `0.4`)
7. `JOURNAL_EMOTION_ZEROSHOT_MODEL` (default `facebook/bart-large-mnli`)
8. `JOURNAL_EMOTION_EMBEDDING_MODEL` (default `sentence-transformers/all-mpnet-base-v2`)
9. `JOURNAL_EMOTION_HF_CACHE` (default `<BASE_DIR>/uwu/hf_cache`)
10. `JOURNAL_EMOTION_MAX_ATTEMPTS` (default `3`)
11. `JOURNAL_EMOTION_RETRY_BASE_SECONDS` (default `60`)
12. `JOURNAL_EMOTION_WORKER_POLL_SECONDS` (default `2`)
13. `JOURNAL_EMOTION_PROCESSING_TIMEOUT_SECONDS` (default `900`)

## 8. Local Run Commands

From project root:

1. Install:
```bash
pip install -r requirements.txt
```
2. Migrate:
```bash
python manage.py migrate
```
3. Start API:
```bash
python manage.py runserver
```
4. Start worker (separate terminal):
```bash
python manage.py process_emotion_jobs
```

Optional worker modes:
```bash
python manage.py process_emotion_jobs --once
python manage.py process_emotion_jobs --max-jobs 10
python manage.py process_emotion_jobs --poll-seconds 1
```

## 9. Postman Testing (Complete)

## 9.1 Precondition

Both API and worker must be running:

1. `python manage.py runserver`
2. `python manage.py process_emotion_jobs`

If worker is down, status remains `pending`/`processing`.

## 9.2 Step-by-step success flow

### Step 1: Login

Request:
- `POST http://127.0.0.1:8000/account/login/`
- Body:
```json
{
  "username": "your_username",
  "password": "your_password"
}
```

Copy token:
- `data.access`

### Step 2: Create/Get daily record

Request:
- `POST http://127.0.0.1:8000/api_tracker/daily-record/`
- Header: `Authorization: Bearer <access_token>`
- Body (optional date):
```json
{
  "date": "2026-03-25"
}
```

Copy:
- `daily_record_id`

### Step 3: Create journal

Request:
- `POST http://127.0.0.1:8000/api/journal/create/`
- Header: `Authorization: Bearer <access_token>`
- Body:
```json
{
  "daily_record": "PASTE_DAILY_RECORD_ID",
  "title": "Emotion Test Entry",
  "journal_entry": "I felt stressed in the morning, but now I feel hopeful and calm."
}
```

Expected immediate response:

1. `emotion_status`: usually `pending`
2. `top_emotions`: `[]` initially
3. `emotion_model`: `""` initially

Save:
- `id` as `journal_id`

### Step 4: Poll journal result

Request:
- `GET http://127.0.0.1:8000/api/journal/<journal_id>/`
- Header: `Authorization: Bearer <access_token>`

Poll every 5-10 seconds.

Expected final success:

1. `emotion_status = "succeeded"`
2. `top_emotions` contains 5 entries
3. `emotion_model` contains hybrid model identifier
4. `emotion_analyzed_at` not null
5. `emotion_analysis_error` empty

### Step 5: Verify GET does not recalculate

Call `GET /api/journal/<journal_id>/` multiple times.
Expected:

1. values remain stable
2. no new queue job created

### Step 6: Update journal text and verify requeue

Request:
- `PUT http://127.0.0.1:8000/api/journal/<journal_id>/`
- Header: `Authorization: Bearer <access_token>`
- Body:
```json
{
  "journal_entry": "Today I feel guilty about my time but motivated to recover and work hard."
}
```

Expected immediate response:

1. `emotion_status = "pending"`
2. old `top_emotions` cleared to `[]`

Poll `GET` again until `succeeded`.

## 9.3 Failure and edge-case tests in Postman

### A) Invalid daily record

`POST /api/journal/create/` with:
```json
{
  "daily_record": "not-a-uuid",
  "title": "Bad Record Test",
  "journal_entry": "test"
}
```
Expected: `404` with `"Daily record not found"`.

### B) Worker down scenario

1. Stop worker.
2. Create journal.
3. Check `GET /api/journal/<id>/`.

Expected: stays `pending` (or `processing` if job started before worker stopped).

### C) Duplicate title on same daily record

Create another journal with same `title` and same `daily_record`.
Expected: `400` validation error.

## 10. Automated Test Coverage Added

Implemented in `journal/tests.py`:

1. create enqueues async job
2. invalid daily record handling
3. update with text change requeues
4. update without text change does not requeue
5. worker success path
6. worker retry then fail path
7. disabled mode behavior

Recent verification commands used:

```bash
python manage.py test journal assessments --settings=daily_tracker.settings.test
python manage.py check
```

## 11. Production Deployment Notes

For crash-safe auto-restart:

1. `systemd` templates:
   - `deploy/systemd/daily-tracker-api.service`
   - `deploy/systemd/daily-tracker-emotion-worker.service`
2. `supervisor` template:
   - `deploy/supervisor/daily-tracker.conf`
3. setup guide:
   - `docs/PRODUCTION_PROCESS_MANAGER_SETUP.md`

## 12. Important Operational Notes

1. Emotion inference can take noticeable time (first call is slow due to model load).
2. BART + embedding models are heavy; run worker on sufficient RAM/CPU.
3. Worker should run as a dedicated process in production.
4. `GET /api/journal/...` reads stored values only; it does not rerun ML.
5. If status is `failed`, check:
   - `emotion_analysis_error`
   - worker process health
   - model dependency installation
   - network/model cache permissions

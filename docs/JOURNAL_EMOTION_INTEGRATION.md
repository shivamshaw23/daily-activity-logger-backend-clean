# Journal Emotion Integration

## What Was Integrated

Journal entries are now analyzed asynchronously:

- API create/update enqueues an emotion job.
- A background worker processes queued jobs.
- Results are written back to the journal record.

The backend stores:

- `emotion_status`: `pending`, `processing`, `succeeded`, `failed`, `disabled`
- `top_emotions`: list of top detected emotions with scores
- `emotion_model`: model identifier used for inference
- `emotion_analyzed_at`: timestamp for successful analysis
- `emotion_analysis_error`: error string when analysis fails

## Affected APIs

The existing journal endpoints now return the additional fields above:

- `POST /api/journal/create/`
- `GET /api/journal/all/`
- `GET /api/journal/by-date/`
- `GET /api/journal/by-date-range/`
- `GET /api/journal/<journal_id>/`
- `PUT /api/journal/<journal_id>/`

## Local Setup

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Run migrations:
   - `python manage.py migrate`
3. Start API server:
   - `python manage.py runserver`
4. Start worker (separate terminal):
   - `python manage.py process_emotion_jobs`
5. Optional cache path (defaults to `uwu/hf_cache`):
   - `JOURNAL_EMOTION_HF_CACHE`

## Production Setup

Use the process manager templates in:

- `docs/PRODUCTION_PROCESS_MANAGER_SETUP.md`

For full implementation history plus complete Postman test flow, see:

- `docs/EMOTION_ML_IMPLEMENTATION_AND_POSTMAN_TESTING.md`

## Settings / Environment Variables

- `JOURNAL_EMOTION_ENABLED` (default: `1`)
- `JOURNAL_EMOTION_TOP_K` (default: `5`)
- `JOURNAL_EMOTION_THRESHOLD` (default: `0.08`)
- `JOURNAL_EMOTION_CHUNK_SIZE` (default: `220`)
- `JOURNAL_EMOTION_BART_WEIGHT` (default: `0.6`)
- `JOURNAL_EMOTION_EMBED_WEIGHT` (default: `0.4`)
- `JOURNAL_EMOTION_ZEROSHOT_MODEL` (default: `facebook/bart-large-mnli`)
- `JOURNAL_EMOTION_EMBEDDING_MODEL` (default: `sentence-transformers/all-mpnet-base-v2`)
- `JOURNAL_EMOTION_HF_CACHE` (default: `<BASE_DIR>/uwu/hf_cache`)
- `JOURNAL_EMOTION_MAX_ATTEMPTS` (default: `3`)
- `JOURNAL_EMOTION_RETRY_BASE_SECONDS` (default: `60`)
- `JOURNAL_EMOTION_WORKER_POLL_SECONDS` (default: `2`)
- `JOURNAL_EMOTION_PROCESSING_TIMEOUT_SECONDS` (default: `900`)

## Failure Behavior

- Journal create/update does not block on model inference.
- Worker retries failed jobs automatically with exponential backoff.
- After max retries, journal status becomes `failed` and error is stored in `emotion_analysis_error`.

# Journal By Date Range API Documentation

## Endpoint

```
GET /api/journal/by-date-range/
```

---

## Description

Fetches all journal entries for the authenticated user within a specified date range.

---

## Authentication

| Type | Required |
|------|----------|
| JWT Bearer Token | ✅ Yes |

**Header:**
```
Authorization: Bearer <access_token>
```

---

## Request

### Method
`GET`

### URL
```
http://your-domain.com/api/journal/by-date-range/?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
```

### Query Parameters

| Parameter | Type | Required | Format | Description |
|-----------|------|----------|--------|-------------|
| `start_date` | string | ✅ Yes | `YYYY-MM-DD` | Start of date range (inclusive) |
| `end_date` | string | ✅ Yes | `YYYY-MM-DD` | End of date range (inclusive) |

### Example Request
```
GET /api/journal/by-date-range/?start_date=2026-01-01&end_date=2026-02-28
```

---

## Response

### Success Response (200 OK)

```json
{
    "count": 3,
    "start_date": "2026-01-01",
    "end_date": "2026-02-28",
    "journals": [
        {
            "id": 1,
            "daily_record": "f31d42ae-a9e5-4b67-9856-9be5fcb134ae",
            "title": "My First Journal",
            "journal_entry": "Today I learned how to test APIs with Postman!",
            "emotion_status": "succeeded",
            "top_emotions": [
                {
                    "emotion": "joy",
                    "score": 0.4321
                },
                {
                    "emotion": "curiosity",
                    "score": 0.2876
                }
            ],
            "emotion_model": "hybrid(facebook/bart-large-mnli+sentence-transformers/all-mpnet-base-v2)",
            "emotion_analyzed_at": "2026-02-04T11:31:32.456895Z",
            "emotion_analysis_error": "",
            "created_at": "2026-02-04T11:31:32.116895Z",
            "updated_at": "2026-02-04T11:31:32.116895Z",
            "date": "2026-02-04"
        },
        {
            "id": 2,
            "daily_record": "c9ff1722-3596-4eeb-b0ba-588c2a050eda",
            "title": "February Goals",
            "journal_entry": "Setting goals for the month of February.",
            "created_at": "2026-02-04T11:32:31.750556Z",
            "updated_at": "2026-02-04T11:32:31.750556Z",
            "date": "2026-02-01"
        }
    ]
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `count` | integer | Total number of journals found |
| `start_date` | string | The requested start date |
| `end_date` | string | The requested end date |
| `journals` | array | Array of journal objects |

### Journal Object Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | integer | Unique journal ID |
| `daily_record` | UUID | ID of the associated daily record |
| `title` | string | Journal title |
| `journal_entry` | string | Journal content/body |
| `emotion_status` | string | Async status: `pending`, `processing`, `succeeded`, `failed`, `disabled` |
| `top_emotions` | array | Ranked emotion labels and scores (top-k) |
| `emotion_model` | string | Model identifier used for analysis |
| `emotion_analyzed_at` | datetime/null | When analysis last succeeded |
| `emotion_analysis_error` | string | Error text if analysis failed, else empty |
| `created_at` | datetime | When the journal was created |
| `updated_at` | datetime | When the journal was last updated |
| `date` | date | Date of the journal entry |

---

## Error Responses

### 400 Bad Request - Missing Parameters
```json
{
    "error": "Both start_date and end_date are required (format: YYYY-MM-DD)"
}
```

### 400 Bad Request - Invalid Date Format
```json
{
    "error": "Invalid date format. Use YYYY-MM-DD"
}
```

### 400 Bad Request - Invalid Date Range
```json
{
    "error": "start_date cannot be after end_date"
}
```

### 401 Unauthorized - Missing/Invalid Token
```json
{
    "detail": "Authentication credentials were not provided."
}
```

---

## How to Use (Step by Step)

### Step 1: Get Access Token

```
POST /account/login/
Content-Type: application/json

{
    "username": "your_username",
    "password": "your_password"
}
```

**Response:**
```json
{
    "status": true,
    "data": {
        "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "username": "your_username"
    }
}
```

### Step 2: Call the API

```
GET /api/journal/by-date-range/?start_date=2026-01-01&end_date=2026-02-28
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## cURL Example

```bash
# Login and get token
curl -X POST http://localhost:8000/account/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"SecurePass123"}'

# Use token to fetch journals
curl -X GET "http://localhost:8000/api/journal/by-date-range/?start_date=2026-01-01&end_date=2026-02-28" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## Notes

- Dates are inclusive (both start and end dates are included in the range)
- Journals are ordered by date (newest first), then by creation time
- Only returns journals belonging to the authenticated user
- Emotion analysis runs asynchronously in a background worker
- Newly created/updated journals can temporarily return `emotion_status: "pending"`
- Access token expires in **15 minutes**

# Tracker Score API Postman Testing Guide

## Overview

This guide walks through end-to-end Postman testing for the score tracking API added under:

```text
/api_tracker/
```

The guide covers:

- authentication
- score section setup
- create/update/delete score flows
- fetch by date
- fetch by section
- date-range averages
- daily summary averages
- null-only score behavior
- negative test cases

---

## Base URLs

Use these paths relative to your server:

```text
http://localhost:8000/account/login/
http://localhost:8000/api_tracker/score-sections/
http://localhost:8000/api_tracker/section-scores/
```

If you use a different host or port, replace `http://localhost:8000`.

---

## Authentication

The score API uses JWT bearer authentication.

### Login endpoint

```http
POST /account/login/
```

### Example login request

```json
{
  "username": "your_username",
  "password": "your_password"
}
```

### Example login response

```json
{
  "status": true,
  "data": {
    "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "username": "your_username",
    "is_admin": false,
    "is_active": true
  }
}
```

Use the `access` token in:

```text
Authorization: Bearer <access_token>
```

---

## Current Summary Rules

The current scoring behavior is:

- `wellness_score` is the average of non-null section scores saved for that day
- `consistency_score` is based on how many required sections have non-null scores for that day
- a day with only `null` scores does not keep a daily summary
- a day whose last non-null score is deleted is removed from summary-range results
- range summary endpoints include only days that still have at least one non-null score

---

## Before You Start

### 1. Start the server

```bash
python manage.py runserver
```

### 2. Make sure score sections exist

There is no public API to create score sections. Create them in Django admin first:

```text
http://localhost:8000/admin/
```

Go to:

```text
Tracker > Score sections
```

Create a few sections such as:

- `sleep`
- `digital`
- `hydration`

Suggested field values:

| Field | Suggested Value |
|------|------|
| `is_active` | checked |
| `required_for_consistency` | checked for required sections |
| `sort_order` | `1`, `2`, `3`, ... |

If you want to test inactive behavior, create one section with `is_active = false`.

---

## Postman Environment Setup

Create a Postman environment with these variables:

| Variable | Example Value | Purpose |
|------|------|------|
| `base_url` | `http://localhost:8000` | Server root |
| `access_token` | empty initially | JWT access token |
| `score_date` | `2026-03-26` | Reusable test date |
| `start_date` | `2026-03-24` | Range start |
| `end_date` | `2026-03-26` | Range end |
| `sleep_section_id` | empty initially | Sleep section id |
| `digital_section_id` | empty initially | Digital section id |

### Collection-level Authorization

In Postman, set the collection Authorization type to:

```text
Bearer Token
```

Value:

```text
{{access_token}}
```

---

## Recommended Postman Collection Order

1. Login
2. Get score sections
3. Create sleep score
4. Update sleep score for same day
5. Create digital score for same day
6. Get all scores for a date
7. Get one section's history
8. Get one section score for one date
9. Get section average for a date range
10. Get daily summary range
11. Delete one score
12. Run negative tests

---

## Request 1: Login

### Request

```http
POST {{base_url}}/account/login/
Content-Type: application/json
```

```json
{
  "username": "your_username",
  "password": "your_password"
}
```

### Postman Tests tab

```javascript
pm.test("Login succeeded", function () {
    pm.response.to.have.status(200);
});

const json = pm.response.json();
pm.environment.set("access_token", json.data.access);
```

### Expected result

- Status `200 OK`
- `access_token` saved to environment

---

## Request 2: Get Score Sections

### Request

```http
GET {{base_url}}/api_tracker/score-sections/
Authorization: Bearer {{access_token}}
```

### Expected response

```json
{
  "total_sections": 2,
  "sections": [
    {
      "id": 1,
      "name": "sleep",
      "is_active": true,
      "required_for_consistency": true,
      "sort_order": 1
    },
    {
      "id": 2,
      "name": "digital",
      "is_active": true,
      "required_for_consistency": true,
      "sort_order": 2
    }
  ]
}
```

### Postman Tests tab

```javascript
pm.test("Sections loaded", function () {
    pm.response.to.have.status(200);
});

const json = pm.response.json();
const sleep = json.sections.find(s => s.name.toLowerCase() === "sleep");
const digital = json.sections.find(s => s.name.toLowerCase() === "digital");

if (sleep) pm.environment.set("sleep_section_id", sleep.id);
if (digital) pm.environment.set("digital_section_id", digital.id);
```

---

## Request 3: Create Sleep Score

### Request

```http
POST {{base_url}}/api_tracker/section-scores/
Authorization: Bearer {{access_token}}
Content-Type: application/json
```

```json
{
  "section_id": {{sleep_section_id}},
  "score": 8.2,
  "date": "{{score_date}}"
}
```

### Expected response

```json
{
  "message": "Section score saved successfully",
  "created": true,
  "score": {
    "id": 1,
    "daily_record_id": "b1b5fc81-4473-4ab7-b1c5-4d7241a77f0a",
    "section_id": 1,
    "section_name": "sleep",
    "score": 8.2,
    "date": "2026-03-26",
    "created_at": "2026-03-26T10:05:12.123456Z",
    "updated_at": "2026-03-26T10:05:12.123456Z",
    "saved_at": "2026-03-26T10:05:12.123456Z"
  },
  "summary": {
    "daily_record_id": "b1b5fc81-4473-4ab7-b1c5-4d7241a77f0a",
    "date": "2026-03-26",
    "wellness_score": 8.2,
    "consistency_score": 5.0,
    "filled_sections_count": 1,
    "required_sections_count": 2,
    "created_at": "2026-03-26T10:05:12.234567Z",
    "updated_at": "2026-03-26T10:05:12.234567Z"
  }
}
```

### What to verify

- status is `201 Created`
- `section_name` is returned
- `score` is numeric
- `date` matches the request
- `saved_at` exists
- `summary` is returned

---

## Request 3A: Create a Null-Only Score

Use this only if you want to verify the edge-case fix for null-only days.

### Request

```http
POST {{base_url}}/api_tracker/section-scores/
Authorization: Bearer {{access_token}}
Content-Type: application/json
```

```json
{
  "section_id": {{sleep_section_id}},
  "score": null,
  "date": "{{score_date}}"
}
```

### Expected behavior

```json
{
  "message": "Section score saved successfully",
  "created": true,
  "score": {
    "section_id": 1,
    "section_name": "sleep",
    "score": null,
    "date": "2026-03-26"
  },
  "summary": null
}
```

### What to verify

- status is `201 Created`
- the score row is saved with `score: null`
- `summary` is `null`
- that date does not appear in `/api_tracker/section-scores/summary/` unless another non-null score exists for the same day

---

## Request 4: Update Sleep Score for the Same Day

### Request

```http
PUT {{base_url}}/api_tracker/section-scores/{{sleep_section_id}}/date/{{score_date}}/
Authorization: Bearer {{access_token}}
Content-Type: application/json
```

```json
{
  "score": 9.1
}
```

### What to verify

- status is `200 OK`
- `created` is `false`
- the same section/date now returns `9.1`
- `updated_at` and `saved_at` change

---

## Request 5: Create Digital Score for the Same Day

### Request

```http
POST {{base_url}}/api_tracker/section-scores/
Authorization: Bearer {{access_token}}
Content-Type: application/json
```

```json
{
  "section_id": {{digital_section_id}},
  "score": 6.5,
  "date": "{{score_date}}"
}
```

### What to verify

- status is `201 Created`
- `section_name` is `digital`
- summary `wellness_score` becomes the average of sleep and digital
- summary `consistency_score` becomes `10.0` if both required sections are filled

---

## Request 6: Get All Scores for One Date

### Request

```http
GET {{base_url}}/api_tracker/section-scores/date/{{score_date}}/
Authorization: Bearer {{access_token}}
```

### Expected response shape

```json
{
  "date": "2026-03-26",
  "daily_record_id": "b1b5fc81-4473-4ab7-b1c5-4d7241a77f0a",
  "total_scores": 2,
  "scores": [
    {
      "section_id": 1,
      "section_name": "sleep",
      "score": 9.1,
      "date": "2026-03-26"
    },
    {
      "section_id": 2,
      "section_name": "digital",
      "score": 6.5,
      "date": "2026-03-26"
    }
  ],
  "summary": {
    "wellness_score": 7.8,
    "consistency_score": 10.0
  }
}
```

### What to verify

- all scores for the date are present
- `summary` exists
- `total_scores` matches the array length

---

## Request 7: Get One Section's History

### Request

```http
GET {{base_url}}/api_tracker/section-scores/{{sleep_section_id}}/?start_date={{start_date}}&end_date={{end_date}}
Authorization: Bearer {{access_token}}
```

### What to verify

- response contains only one section
- each item has `section_name = sleep`
- dates are within the requested range

---

## Request 8: Get One Section Score for One Date

### Request

```http
GET {{base_url}}/api_tracker/section-scores/{{sleep_section_id}}/date/{{score_date}}/
Authorization: Bearer {{access_token}}
```

### What to verify

- status is `200 OK`
- exactly one score is returned
- the score matches the latest updated value

---

## Request 9: Get Section Average for a Date Range

### Request

```http
GET {{base_url}}/api_tracker/section-scores/{{sleep_section_id}}/date-range/avg/?start_date={{start_date}}&end_date={{end_date}}
Authorization: Bearer {{access_token}}
```

### Expected response shape

```json
{
  "section_id": 1,
  "section_name": "sleep",
  "start_date": "2026-03-24",
  "end_date": "2026-03-26",
  "average_score": 7.43,
  "valid_entries": 3,
  "total_entries": 3,
  "scored_days": 3
}
```

### What to verify

- `average_score` is correct
- `valid_entries` counts only non-null scores
- `scored_days` matches distinct dates with non-null scores only

---

## Request 10: Get Summary for a Date Range

Use this to test weekly or monthly averages.

### Request

```http
GET {{base_url}}/api_tracker/section-scores/summary/?start_date={{start_date}}&end_date={{end_date}}
Authorization: Bearer {{access_token}}
```

### Expected response shape

```json
{
  "start_date": "2026-03-24",
  "end_date": "2026-03-26",
  "total_days": 3,
  "average_wellness_score": 7.88,
  "average_consistency_score": 8.33,
  "valid_wellness_days": 3,
  "valid_consistency_days": 3,
  "summaries": [
    {
      "daily_record_id": "uuid-1",
      "date": "2026-03-24",
      "wellness_score": 7.0,
      "consistency_score": 10.0,
      "filled_sections_count": 2,
      "required_sections_count": 2
    }
  ]
}
```

### What to verify

- `total_days` matches the number of daily summaries in range
- days with only `null` scores are excluded from this response
- days whose last score was deleted are excluded from this response
- `average_wellness_score` is the average of daily wellness scores
- `average_consistency_score` is the average of daily consistency scores

---

## Request 11: Delete One Score

### Request

```http
DELETE {{base_url}}/api_tracker/section-scores/{{digital_section_id}}/date/{{score_date}}/
Authorization: Bearer {{access_token}}
```

### Expected response shape

```json
{
  "message": "Section score deleted successfully",
  "date": "2026-03-26",
  "section_id": 2,
  "section_name": "digital",
  "summary": {
    "wellness_score": 9.1,
    "consistency_score": 5.0
  }
}
```

### What to verify

- status is `200 OK`
- the deleted score no longer appears in the date endpoint
- daily summary recalculates immediately
- if that was the last non-null score for the day, `summary` is `null`
- if that was the last non-null score for the day, that date disappears from `/api_tracker/section-scores/summary/`

---

## Generic List and Filter Testing

You can also test the generic list endpoint:

```http
GET {{base_url}}/api_tracker/section-scores/?date={{score_date}}
GET {{base_url}}/api_tracker/section-scores/?section_id={{sleep_section_id}}
GET {{base_url}}/api_tracker/section-scores/?section_name=sleep
GET {{base_url}}/api_tracker/section-scores/?start_date={{start_date}}&end_date={{end_date}}
GET {{base_url}}/api_tracker/section-scores/?start_date={{start_date}}&end_date={{end_date}}&include_nulls=false
```

### What to verify

- filters work independently and together
- `include_nulls=false` removes rows where `score = null`
- invalid `section_id` should return `400`, not `500`
- reversed date ranges should return `400`, not an empty success response

---

## Negative Test Cases

### 1. Missing token

Call any score endpoint without `Authorization`.

Expected:

```json
{
  "detail": "Authentication credentials were not provided."
}
```

Status:

```text
401 Unauthorized
```

### 2. Invalid date format

```http
GET {{base_url}}/api_tracker/section-scores/date/26-03-2026/
```

Expected:

```json
{
  "error": "Invalid date format. Use YYYY-MM-DD."
}
```

### 3. Missing `section_id` on create

```json
{
  "score": 8.2,
  "date": "2026-03-26"
}
```

Expected:

```json
{
  "error": "section_id is required."
}
```

### 4. Invalid score range

```json
{
  "section_id": 1,
  "score": 12.5,
  "date": "2026-03-26"
}
```

Expected:

- status `400 Bad Request`
- serializer error for `score`

### 5. `start_date` after `end_date`

```http
GET {{base_url}}/api_tracker/section-scores/{{sleep_section_id}}/date-range/avg/?start_date=2026-03-30&end_date=2026-03-24
```

Expected:

```json
{
  "error": "start_date cannot be after end_date."
}
```

The same validation now applies to:

```http
GET {{base_url}}/api_tracker/section-scores/?start_date=2026-03-30&end_date=2026-03-24
GET {{base_url}}/api_tracker/section-scores/{{sleep_section_id}}/?start_date=2026-03-30&end_date=2026-03-24
```

### 6. Inactive section on create/update

Deactivate a section in admin, then try:

```json
{
  "section_id": 1,
  "score": 7.5,
  "date": "2026-03-26"
}
```

Expected:

- create returns `404`
- update returns `400` with inactive-section message

### 7. Row-level security

Save a score as User A, then log in as User B and try to fetch:

```http
GET {{base_url}}/api_tracker/section-scores/{{sleep_section_id}}/date/{{score_date}}/
```

Expected:

```text
404 Not Found
```

### 8. Invalid `section_id` filter

```http
GET {{base_url}}/api_tracker/section-scores/?section_id=abc
```

Expected:

```json
{
  "error": "Invalid section_id. Must be an integer."
}
```

Status:

```text
400 Bad Request
```

---

## Useful Postman Test Snippets

### Save section ids automatically after loading sections

```javascript
const json = pm.response.json();
json.sections.forEach(section => {
    pm.environment.set(`${section.name.toLowerCase()}_section_id`, section.id);
});
```

### Assert score create response

```javascript
pm.test("Score create response is valid", function () {
    pm.response.to.have.status(201);
    const json = pm.response.json();
    pm.expect(json.score.section_id).to.exist;
    pm.expect(json.score.section_name).to.exist;
    pm.expect(json.score.date).to.eql(pm.environment.get("score_date"));
    pm.expect(json.score.saved_at).to.exist;
});
```

### Assert average response

```javascript
pm.test("Average endpoint returns number or null", function () {
    pm.response.to.have.status(200);
    const json = pm.response.json();
    pm.expect(json).to.have.property("average_score");
});
```

### Assert null-only day does not create a summary

```javascript
pm.test("Null-only day does not keep summary", function () {
    pm.response.to.have.status(201);
    const json = pm.response.json();
    pm.expect(json.score.score).to.eql(null);
    pm.expect(json.summary).to.eql(null);
});
```

---

## Suggested Manual Test Dataset

Use this sequence for predictable results:

| Date | Sleep | Digital | Expected Wellness | Expected Consistency |
|------|------|------|------|------|
| `2026-03-24` | `8.0` | `6.0` | `7.0` | `10.0` |
| `2026-03-25` | `9.0` | `7.0` | `8.0` | `10.0` |
| `2026-03-26` | `null` | `5.0` | `5.0` | `5.0` |

Then verify:

- sleep average = `(8.0 + 9.0) / 2 = 8.5`
- digital average = `(6.0 + 7.0 + 5.0) / 3 = 6.0`
- summary wellness average = `(7.0 + 8.0 + 5.0) / 3 = 6.67`
- summary consistency average = `(10.0 + 10.0 + 5.0) / 3 = 8.33`
- if you test a day with only `null` scores, that day should not count toward summary averages at all

---

## Troubleshooting

### 401 Unauthorized

- token missing
- token expired
- collection Authorization not using `{{access_token}}`

### 404 Active score section not found

- section does not exist
- section is inactive
- wrong section id in environment

### 400 invalid date

- Postman variable contains a non-`YYYY-MM-DD` value

### 400 score validation error

- score is below `0`
- score is above `10`
- score is a string that cannot be parsed as a number

---

## Quick Endpoint Reference

| Method | Endpoint | Purpose |
|------|------|------|
| `GET` | `/api_tracker/score-sections/` | List score sections |
| `POST` | `/api_tracker/section-scores/` | Create score by body payload |
| `GET` | `/api_tracker/section-scores/` | Generic filtered score list |
| `GET` | `/api_tracker/section-scores/date/<date>/` | All scores for one date |
| `GET` | `/api_tracker/section-scores/<section_id>/` | One section history |
| `GET` | `/api_tracker/section-scores/<section_id>/date/<date>/` | One score row |
| `PUT` | `/api_tracker/section-scores/<section_id>/date/<date>/` | Update or create score |
| `PATCH` | `/api_tracker/section-scores/<section_id>/date/<date>/` | Partial update |
| `DELETE` | `/api_tracker/section-scores/<section_id>/date/<date>/` | Delete score |
| `GET` | `/api_tracker/section-scores/<section_id>/date-range/avg/` | Range average for section |
| `GET` | `/api_tracker/section-scores/summary/` | Daily summary range averages |

---

## Notes

- `score` accepts decimals and `null`
- `null` values are excluded from average calculations
- `scored_days` counts only dates with non-null scores
- summary-range endpoints exclude days that have no non-null scores
- the response includes `section_name` so clients can filter without a second lookup
- section management is done in Django admin, not through the public score API
- if you want refresh-token testing in Postman, use `localhost` because the refresh cookie is set for the `localhost` domain in the login view

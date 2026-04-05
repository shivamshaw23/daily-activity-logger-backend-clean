# Postman Testing Guide - Tracking Preferences API

## What the API does now

- Admin manages tracking sections and the preferences inside each section.
- Users cannot create or edit sections or preferences.
- Every preference is plain text only. There is no `input_type`.
- Users can only:
  - set a `goal_value` for a preference
  - toggle a whole section on or off for themselves

Example shape:

- Section: `sleep`
  - Preference: `hours of sleep`
- Section: `hydration`
  - Preference: `ltrs of water`
- Section: `physical health`
  - Preference: `steps`
  - Preference: `exercise time`
  - Preference: `calories burnt`
- Section: `screen time`
  - Preference: `total screen time`
  - Preference: `total social media time`

## Setup

### 1. Start the server

```bash
python manage.py runserver
```

Base URL: `http://localhost:8000`

### 2. Get an access token

| | |
|---|---|
| Method | `POST` |
| URL | `http://localhost:8000/account/login/` |
| Body (JSON) | `{"username": "YOUR_USERNAME", "password": "YOUR_PASSWORD"}` |

Example response:

```json
{
  "status": true,
  "data": {
    "access": "eyJhbGciOiJIUzI1NiIs...",
    "username": "jordan"
  }
}
```

### 3. Set auth header for all requests

In Postman:

- Authorization tab
- Type: `Bearer Token`
- Paste the `access` token

Tip: store it as a collection variable like `{{token}}`.

All tracking endpoints below require this bearer token.

### 4. Confirm admin-managed tracking data

Tracking sections and preferences are admin-managed.

Use Django admin:

- `http://127.0.0.1:8000/admin/tracker/trackingsection/`
- `http://127.0.0.1:8000/admin/tracker/trackingparameter/`

Preferences can be added inline under each section or directly in the tracking preference admin.

## Test flow

### Step 1: List tracking sections with nested preferences

| | |
|---|---|
| Method | `GET` |
| URL | `http://localhost:8000/api_tracker/tracking-sections/` |

Expected:

- `200 OK`
- only active sections with at least one active preference are returned
- each section includes nested `preferences`

Example response:

```json
{
  "total_sections": 4,
  "sections": [
    {
      "id": 1,
      "name": "sleep",
      "is_active": true,
      "preferences": [
        {
          "id": 11,
          "name": "hours of sleep",
          "is_active": true
        }
      ],
      "created_at": "2026-04-05T10:00:00.000000+05:30",
      "updated_at": "2026-04-05T10:00:00.000000+05:30"
    },
    {
      "id": 2,
      "name": "screen time",
      "is_active": true,
      "preferences": [
        {
          "id": 21,
          "name": "total screen time",
          "is_active": true
        },
        {
          "id": 22,
          "name": "total social media time",
          "is_active": true
        }
      ],
      "created_at": "2026-04-05T10:00:00.000000+05:30",
      "updated_at": "2026-04-05T10:00:00.000000+05:30"
    }
  ]
}
```

Save one `preference_id` for the next steps. Example: `11`.

---

### Step 1A: Get one tracking section

| | |
|---|---|
| Method | `GET` |
| URL | `http://localhost:8000/api_tracker/tracking-sections/1/` |

Expected:

- `200 OK` for a visible active section that has at least one active preference
- returns one section object with nested `preferences`
- `404 Not Found` for inactive sections, missing sections, or sections with no active preferences

Example response:

```json
{
  "id": 1,
  "name": "sleep",
  "is_active": true,
  "preferences": [
    {
      "id": 11,
      "name": "hours of sleep",
      "is_active": true
    }
  ],
  "created_at": "2026-04-05T10:00:00.000000+05:30",
  "updated_at": "2026-04-05T10:00:00.000000+05:30"
}
```

---

### Step 2: List all user goals

| | |
|---|---|
| Method | `GET` |
| URL | `http://localhost:8000/api_tracker/tracking-preferences/` |

Expected:

- `200 OK`
- returns one goal-shaped item for each active preference in enabled sections
- if a user has not saved a goal yet, `goal_value` is `""`
- this `GET` does not create database rows

Example response before saving anything:

```json
{
  "total_goals": 7,
  "goals": [
    {
      "preference_id": 11,
      "preference_name": "hours of sleep",
      "section_name": "sleep",
      "goal_value": "",
      "created_at": null,
      "updated_at": null
    },
    {
      "preference_id": 21,
      "preference_name": "total screen time",
      "section_name": "screen time",
      "goal_value": "",
      "created_at": null,
      "updated_at": null
    }
  ]
}
```

---

### Step 3: Set a goal for a preference

| | |
|---|---|
| Method | `POST` |
| URL | `http://localhost:8000/api_tracker/tracking-preferences/` |

Request body:

```json
{
  "preference_id": 11,
  "goal_value": "8 hours"
}
```

Expected:

- `201 Created` the first time
- `200 OK` on update

Example response:

```json
{
  "message": "User goal saved successfully",
  "created": true,
  "goal": {
    "preference_id": 11,
    "preference_name": "hours of sleep",
    "section_name": "sleep",
    "goal_value": "8 hours",
    "created_at": "2026-04-05T10:10:00.000000+05:30",
    "updated_at": "2026-04-05T10:10:00.000000+05:30"
  }
}
```

---

### Step 4: Update a single goal

Use the preference id in the URL.

| | |
|---|---|
| Method | `PATCH` |
| URL | `http://localhost:8000/api_tracker/tracking-preferences/11/` |
| Body | `{"goal_value": "9 hours"}` |

Expected:

- `200 OK`
- only `goal_value` changes
- if the user has no saved goal row yet, this creates one for that preference
- if another user already has a goal for that same preference, only the authenticated user's goal is created or updated

Example response:

```json
{
  "message": "User goal updated successfully",
  "goal": {
    "preference_id": 11,
    "preference_name": "hours of sleep",
    "section_name": "sleep",
    "goal_value": "9 hours",
    "created_at": "2026-04-05T10:10:00.000000+05:30",
    "updated_at": "2026-04-05T10:12:00.000000+05:30"
  }
}
```

---

### Step 5: Full update with PUT

| | |
|---|---|
| Method | `PUT` |
| URL | `http://localhost:8000/api_tracker/tracking-preferences/11/` |
| Body | `{}` |

Expected:

- `200 OK`
- unspecified `goal_value` resets to `""`
- if the user has no saved goal row yet, this creates one with the submitted value or `""`
- if another user already has a goal for that same preference, only the authenticated user's goal is affected

---

### Step 6: Bulk update goals

| | |
|---|---|
| Method | `PUT` |
| URL | `http://localhost:8000/api_tracker/tracking-preferences/bulk/` |

Request body:

```json
{
  "goals": [
    {
      "preference_id": 11,
      "goal_value": "8 hours"
    },
    {
      "preference_id": 21,
      "goal_value": "2 hours"
    },
    {
      "preference_id": 22,
      "goal_value": "45 min"
    }
  ]
}
```

Expected:

- `200 OK`
- `errors` contains only invalid entries

Example response:

```json
{
  "message": "User goals updated successfully",
  "total_updated": 3,
  "goals": [
    {
      "preference_id": 11,
      "preference_name": "hours of sleep",
      "section_name": "sleep",
      "goal_value": "8 hours",
      "created_at": "2026-04-05T10:10:00.000000+05:30",
      "updated_at": "2026-04-05T10:10:00.000000+05:30"
    },
    {
      "preference_id": 21,
      "preference_name": "total screen time",
      "section_name": "screen time",
      "goal_value": "2 hours",
      "created_at": "2026-04-05T10:10:00.000000+05:30",
      "updated_at": "2026-04-05T10:10:00.000000+05:30"
    }
  ],
  "errors": []
}
```

---

### Step 7: Get one goal

| | |
|---|---|
| Method | `GET` |
| URL | `http://localhost:8000/api_tracker/tracking-preferences/11/` |

Expected:

- `200 OK` for any active preference in an enabled section
- if the user has not saved a goal yet, the response still returns that preference with `goal_value: ""`
- `404 Not Found` only if the preference is inactive, missing, or the section is toggled off

Example response when the goal row does not exist yet:

```json
{
  "preference_id": 11,
  "preference_name": "hours of sleep",
  "section_name": "sleep",
  "goal_value": "",
  "created_at": null,
  "updated_at": null
}
```

---

### Step 8: Delete one goal

| | |
|---|---|
| Method | `DELETE` |
| URL | `http://localhost:8000/api_tracker/tracking-preferences/11/` |

Expected:

- `200 OK`
- next `GET /tracking-preferences/` still returns that preference with empty `goal_value`
- `GET /tracking-preferences/11/` also returns that preference with empty `goal_value`
- deleting again on the same valid preference is a no-op and still returns `200 OK`
- deleting does not remove or change another user's goal for that same preference
- the missing goal row is not silently recreated in the database

---

### Step 9: List section toggles

| | |
|---|---|
| Method | `GET` |
| URL | `http://localhost:8000/api_tracker/section-toggles/` |

Expected:

- `200 OK`
- one toggle per visible section
- default `is_enabled` is `true`
- this `GET` does not create database rows

Example response before saving anything:

```json
{
  "total_toggles": 4,
  "toggles": [
    {
      "section_id": 1,
      "section_name": "sleep",
      "is_enabled": true,
      "created_at": null,
      "updated_at": null
    },
    {
      "section_id": 2,
      "section_name": "screen time",
      "is_enabled": true,
      "created_at": null,
      "updated_at": null
    }
  ]
}
```

---

### Step 10: Toggle a section off or on

| | |
|---|---|
| Method | `POST` |
| URL | `http://localhost:8000/api_tracker/section-toggles/` |

Request body:

```json
{
  "section_id": 2,
  "is_enabled": false
}
```

Expected:

- `200 OK`
- that section disappears from `GET /api_tracker/tracking-preferences/`
- goal detail and goal updates for preferences in that section return `404 Not Found` while it stays disabled

Example response:

```json
{
  "message": "Section toggle updated successfully",
  "created": true,
  "toggle": {
    "section_id": 2,
    "section_name": "screen time",
    "is_enabled": false,
    "created_at": "2026-04-05T10:18:00.000000+05:30",
    "updated_at": "2026-04-05T10:18:00.000000+05:30"
  }
}
```

## Edge case tests

### No auth token

Remove the bearer token and call:

- `GET /api_tracker/tracking-sections/`
- `GET /api_tracker/tracking-preferences/`
- `GET /api_tracker/tracking-sections/1/`
- expected: `401 Unauthorized`

### Invalid preference id on create or update

Request:

```json
{
  "preference_id": 9999,
  "goal_value": "test"
}
```

Call:

- `POST /api_tracker/tracking-preferences/`
- expected: `404 Not Found`

### Missing preference id

Request:

```json
{
  "goal_value": "test"
}
```

Call:

- `POST /api_tracker/tracking-preferences/`
- expected: `400 Bad Request`

### Old `parameter_id` field no longer works

Request:

```json
{
  "parameter_id": 11,
  "goal_value": "8 hours"
}
```

Call:

- `POST /api_tracker/tracking-preferences/`
- expected: `400 Bad Request`
- response includes a `preference_id` validation error

### Bulk with one invalid preference

Request:

```json
{
  "goals": [
    {
      "preference_id": 11,
      "goal_value": "8 hours"
    },
    {
      "preference_id": 9999,
      "goal_value": "bad"
    }
  ]
}
```

Call:

- `PUT /api_tracker/tracking-preferences/bulk/`
- expected: `200 OK`
- `total_updated` is `1`
- `errors` contains the invalid item

### Bulk missing `goals` key

Request:

```json
{}
```

Call:

- `PUT /api_tracker/tracking-preferences/bulk/`
- expected: `400 Bad Request`

### Invalid section toggle target

Request:

```json
{
  "section_id": 9999,
  "is_enabled": true
}
```

Call:

- `POST /api_tracker/section-toggles/`
- expected: `404 Not Found`

### Invalid section detail target

Call:

- `GET /api_tracker/tracking-sections/9999/`
- expected: `404 Not Found`

### Section with no active preferences

If a section is active but all its preferences are inactive:

- it will not appear in `GET /api_tracker/tracking-sections/`
- `GET /api_tracker/tracking-sections/<section_id>/` returns `404 Not Found`
- it will not appear in `GET /api_tracker/section-toggles/`
- `POST /api_tracker/section-toggles/` for that section returns `404 Not Found`

### Plain text goal value

Request:

```json
{
  "preference_id": 21,
  "goal_value": "2 hours max"
}
```

Call:

- `POST /api_tracker/tracking-preferences/`
- expected: `201 Created` or `200 OK`
- text is preserved exactly

## Quick reference

| Endpoint | Method | URL |
|---|---|---|
| List tracking sections with nested preferences | `GET` | `/api_tracker/tracking-sections/` |
| Get one tracking section | `GET` | `/api_tracker/tracking-sections/<section_id>/` |
| List user goals | `GET` | `/api_tracker/tracking-preferences/` |
| Create or update one goal | `POST` | `/api_tracker/tracking-preferences/` |
| Bulk update goals | `PUT` | `/api_tracker/tracking-preferences/bulk/` |
| Get one goal | `GET` | `/api_tracker/tracking-preferences/<preference_id>/` |
| Update one goal | `PUT/PATCH` | `/api_tracker/tracking-preferences/<preference_id>/` |
| Delete one goal | `DELETE` | `/api_tracker/tracking-preferences/<preference_id>/` |
| List section toggles | `GET` | `/api_tracker/section-toggles/` |
| Set section toggle | `POST` | `/api_tracker/section-toggles/` |

## Default seeded catalog

Migration `0011_seed_tracking_preferences` seeds these default sections and preferences.
Your local database may also contain extra admin-created sections or preferences.

- `sleep` -> `hours of sleep`
- `hydration` -> `ltrs of water`
- `physical health` -> `steps`, `exercise time`, `calories burnt`
- `screen time` -> `total screen time`, `total social media time`

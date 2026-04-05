# Emergency Contacts API Documentation

## Overview

Manage emergency contacts for the authenticated user. This is a **post-signup, optional profile enhancement** — not part of the registration flow.

**Business Rule:** A user can have a maximum of **4** emergency contacts.

## Authentication

**Required** — All endpoints require a valid JWT Bearer token.

| Key | Value |
|-----|-------|
| `Authorization` | `Bearer <access_token>` |

---

## Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/account/emergency-contacts/` | List all emergency contacts |
| `POST` | `/account/emergency-contacts/` | Create a new emergency contact |
| `PUT` | `/account/emergency-contacts/<uuid>/` | Update an emergency contact |
| `DELETE` | `/account/emergency-contacts/<uuid>/` | Delete an emergency contact |

---

## 1. List Emergency Contacts

### Endpoint

```
GET /account/emergency-contacts/
```

### Headers

| Key | Value |
|-----|-------|
| `Authorization` | `Bearer <access_token>` |

### Request Body

None

### Response — Success (200 OK)

```json
{
    "status": true,
    "data": {
        "total_contacts": 2,
        "max_contacts": 4,
        "contacts": [
            {
                "id": "1e4eb598-ca0d-49fd-8d88-7a76bc8d4e45",
                "name": "Rahul Shaw",
                "phone_number": "+919876543210",
                "relationship": "Father",
                "created_at": "2026-02-11T11:39:30.588298Z",
                "updated_at": "2026-02-11T11:39:30.588298Z"
            },
            {
                "id": "81aa5add-0bd4-4cd9-9f49-3c0e3aee71fb",
                "name": "Priya Shaw",
                "phone_number": "+919876543211",
                "relationship": "Mother",
                "created_at": "2026-02-11T11:39:30.880327Z",
                "updated_at": "2026-02-11T11:39:30.880327Z"
            }
        ]
    }
}
```

### Response — Empty List (200 OK)

```json
{
    "status": true,
    "data": {
        "total_contacts": 0,
        "max_contacts": 4,
        "contacts": []
    }
}
```

### Response — Unauthorized (401)

```json
{
    "detail": "Authentication credentials were not provided."
}
```

### cURL Example

```bash
curl -X GET http://localhost:8000/account/emergency-contacts/ \
  -H "Authorization: Bearer <access_token>"
```

---

## 2. Create Emergency Contact

### Endpoint

```
POST /account/emergency-contacts/
```

### Headers

| Key | Value |
|-----|-------|
| `Authorization` | `Bearer <access_token>` |
| `Content-Type` | `application/json` |

### Body Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | ✅ Yes | Contact name (max 100 characters) |
| `phone_number` | string | ✅ Yes | Phone number (9-15 digits, optional `+` prefix) |
| `relationship` | string | ❌ No | Relationship to user (max 50 characters) |

### Phone Number Format

The phone number must match the pattern: `^\+?1?\d{9,15}$`

| Example | Valid |
|---------|-------|
| `+919876543210` | ✅ Yes |
| `9876543210` | ✅ Yes |
| `+14155552671` | ✅ Yes |
| `abc123` | ❌ No |
| `+91-9876-543-210` | ❌ No (dashes not allowed) |
| `12345` | ❌ No (too short, min 9 digits) |

### Example Requests

#### With All Fields

```json
{
    "name": "Rahul Shaw",
    "phone_number": "+919876543210",
    "relationship": "Father"
}
```

#### Without Relationship (Optional)

```json
{
    "name": "Amit Kumar",
    "phone_number": "+919876543212"
}
```

### Response — Success (201 Created)

```json
{
    "status": true,
    "data": {
        "id": "1e4eb598-ca0d-49fd-8d88-7a76bc8d4e45",
        "name": "Rahul Shaw",
        "phone_number": "+919876543210",
        "relationship": "Father",
        "created_at": "2026-02-11T11:39:30.588298Z",
        "updated_at": "2026-02-11T11:39:30.588298Z"
    }
}
```

### Response — Without Relationship (201 Created)

```json
{
    "status": true,
    "data": {
        "id": "f6e7c8b7-53f8-4908-9e19-24aba9ad3446",
        "name": "Amit Kumar",
        "phone_number": "+919876543212",
        "relationship": null,
        "created_at": "2026-02-11T11:39:30.904555Z",
        "updated_at": "2026-02-11T11:39:30.904555Z"
    }
}
```

### Response — Max Limit Reached (400 Bad Request)

When the user already has 4 emergency contacts:

```json
{
    "status": false,
    "message": {
        "non_field_errors": ["You can have a maximum of 4 emergency contacts."]
    }
}
```

### Response — Missing Required Fields (400 Bad Request)

```json
{
    "status": false,
    "message": {
        "name": ["This field is required."],
        "phone_number": ["This field is required."]
    }
}
```

### Response — Invalid Phone Number (400 Bad Request)

```json
{
    "status": false,
    "message": {
        "phone_number": ["Phone number must be 9-15 digits, optionally prefixed with '+'."]
    }
}
```

### cURL Example

```bash
curl -X POST http://localhost:8000/account/emergency-contacts/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Rahul Shaw",
    "phone_number": "+919876543210",
    "relationship": "Father"
  }'
```

---

## 3. Update Emergency Contact

### Endpoint

```
PUT /account/emergency-contacts/<uuid>/
```

### Headers

| Key | Value |
|-----|-------|
| `Authorization` | `Bearer <access_token>` |
| `Content-Type` | `application/json` |

### URL Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `uuid` | UUID | The `id` of the emergency contact to update |

### Body Parameters

All fields are optional (partial update supported):

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | ❌ No | Updated contact name |
| `phone_number` | string | ❌ No | Updated phone number |
| `relationship` | string | ❌ No | Updated relationship |

### Example Requests

#### Update Name Only

```json
{
    "name": "Rahul Shaw Updated"
}
```

#### Update Multiple Fields

```json
{
    "name": "Rahul Shaw Updated",
    "relationship": "Dad"
}
```

#### Update All Fields

```json
{
    "name": "New Name",
    "phone_number": "+919999999999",
    "relationship": "Uncle"
}
```

### Response — Success (200 OK)

```json
{
    "status": true,
    "data": {
        "id": "1e4eb598-ca0d-49fd-8d88-7a76bc8d4e45",
        "name": "Rahul Shaw Updated",
        "phone_number": "+919876543210",
        "relationship": "Dad",
        "created_at": "2026-02-11T11:39:30.588298Z",
        "updated_at": "2026-02-11T11:40:34.683063Z"
    }
}
```

> **Note:** `created_at` stays the same, `updated_at` changes to the current time.

### Response — Not Found (404)

When the UUID doesn't exist or belongs to another user:

```json
{
    "status": false,
    "message": "Emergency contact not found."
}
```

### Response — Invalid Phone Number (400 Bad Request)

```json
{
    "status": false,
    "message": {
        "phone_number": ["Phone number must be 9-15 digits, optionally prefixed with '+'."]
    }
}
```

### cURL Example

```bash
curl -X PUT http://localhost:8000/account/emergency-contacts/1e4eb598-ca0d-49fd-8d88-7a76bc8d4e45/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Rahul Shaw Updated",
    "relationship": "Dad"
  }'
```

---

## 4. Delete Emergency Contact

### Endpoint

```
DELETE /account/emergency-contacts/<uuid>/
```

### Headers

| Key | Value |
|-----|-------|
| `Authorization` | `Bearer <access_token>` |

### URL Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `uuid` | UUID | The `id` of the emergency contact to delete |

### Request Body

None

### Response — Success (204 No Content)

```json
{
    "status": true,
    "message": "Emergency contact deleted successfully."
}
```

### Response — Not Found (404)

When the UUID doesn't exist or belongs to another user:

```json
{
    "status": false,
    "message": "Emergency contact not found."
}
```

### cURL Example

```bash
curl -X DELETE http://localhost:8000/account/emergency-contacts/1e4eb598-ca0d-49fd-8d88-7a76bc8d4e45/ \
  -H "Authorization: Bearer <access_token>"
```

---

## Security

- **Authentication:** All endpoints require a valid JWT Bearer token (`IsAuthenticated`)
- **Row-Level Security:** Users can only access their own emergency contacts. Queries always filter by `user=request.user`
- **Cross-User Access:** If User A tries to access User B's contact UUID, the API returns **404 Not Found** (not 403 Forbidden, to avoid leaking information about existing resources)

---

## Response Fields Reference

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Unique identifier for the contact (auto-generated) |
| `name` | string | Name of the emergency contact |
| `phone_number` | string | Phone number (9-15 digits, optional `+` prefix) |
| `relationship` | string \| null | Relationship to the user (optional) |
| `created_at` | datetime | Timestamp when the contact was created (ISO 8601) |
| `updated_at` | datetime | Timestamp when the contact was last updated (ISO 8601) |

---

## Notes

- Emergency contacts are **optional** — a user can have 0 to 4 contacts
- The `relationship` field is **free-text** and optional (e.g., "Father", "Mother", "Roommate", "Neighbor")
- The `id` field is a **UUID** and is auto-generated — never sent in the request body
- The `user` is automatically set from the JWT token — never sent in the request body
- The access token expires in **15 minutes** — login again to get a fresh token if expired

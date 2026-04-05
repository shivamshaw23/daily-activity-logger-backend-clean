# Emergency Messages API Documentation (Postman Testing)

## Overview

Manage emergency messages for the authenticated user. This is a **post-signup, optional profile enhancement**.

**Business Rule:** A user can store a maximum of **5** emergency messages.

---

## Base URL (Local)

Use:

```
http://localhost:8000
```

---

## Authentication (JWT)

**Required** — All endpoints require a valid JWT Bearer token.

| Key | Value |
|-----|-------|
| `Authorization` | `Bearer <access_token>` |

### Step 0 — Get `access_token` (Login)

**POST** `/account/login/`

Body (JSON):

```json
{
  "username": "your_username",
  "password": "your_password"
}
```

Copy `data.access` from the response and use it as a Bearer token in Postman.

> [!IMPORTANT]
> Access tokens expire (15 minutes by default). If you get `401 Unauthorized`, login again to get a fresh token.

---

## Postman Setup (Recommended)

### 1) Create an environment

Create a Postman environment (e.g., `daily-tracker-local`) with:

| Variable | Example value |
|----------|---------------|
| `baseUrl` | `http://localhost:8000` |
| `accessToken` | *(leave empty; set after login)* |
| `emergencyMessageId` | *(leave empty; set after create)* |

### 2) Add Authorization once (collection-level)

On your collection:

- **Authorization Type**: Bearer Token
- **Token**: `{{accessToken}}`

Now every request inherits it automatically.

---

## Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/account/emergency-messages/` | List all emergency messages |
| `POST` | `/account/emergency-messages/` | Create a new emergency message |
| `PUT` | `/account/emergency-messages/<int>/` | Update an emergency message |
| `DELETE` | `/account/emergency-messages/<int>/` | Delete an emergency message |

---

## 1) List Emergency Messages

### Request

```
GET {{baseUrl}}/account/emergency-messages/
```

### Expected response (200 OK)

```json
{
  "status": true,
  "data": {
    "total_messages": 0,
    "max_messages": 5,
    "messages": []
  }
}
```

---

## 2) Create Emergency Message

### Request

```
POST {{baseUrl}}/account/emergency-messages/
```

Headers:

| Key | Value |
|-----|-------|
| `Content-Type` | `application/json` |

Body (JSON):

```json
{
  "message": "If I don't respond, please contact my emergency contacts."
}
```

### Expected response (201 Created)

```json
{
  "status": true,
  "data": {
    "id": 1,
    "message": "If I don't respond, please contact my emergency contacts.",
    "created_at": "2026-03-17T16:22:00.000000Z",
    "updated_at": "2026-03-17T16:22:00.000000Z"
  }
}
```

### Postman: save the created `id` for later steps

In the **Tests** tab of the create request, add:

```javascript
pm.test("Created emergency message", function () {
  pm.response.to.have.status(201);
  const json = pm.response.json();
  pm.expect(json.status).to.eql(true);
  pm.environment.set("emergencyMessageId", json.data.id);
});
```

---

## 3) Update Emergency Message

### Request

```
PUT {{baseUrl}}/account/emergency-messages/{{emergencyMessageId}}/
```

Body (JSON):

```json
{
  "message": "Updated: Please call my spouse and then call an ambulance."
}
```

### Expected response (200 OK)

```json
{
  "status": true,
  "data": {
    "id": 1,
    "message": "Updated: Please call my spouse and then call an ambulance.",
    "created_at": "2026-03-17T16:22:00.000000Z",
    "updated_at": "2026-03-17T16:25:10.000000Z"
  }
}
```

---

## 4) Delete Emergency Message

### Request

```
DELETE {{baseUrl}}/account/emergency-messages/{{emergencyMessageId}}/
```

### Expected response (204 No Content)

```json
{
  "status": true,
  "message": "Emergency message deleted successfully."
}
```

---

## Business Rule Tests (Max 5)

### Test A — Create 5 messages (should succeed)

Repeat the **Create** request 5 times (or duplicate it in Postman and run 5 times).

Then verify:

- `GET /account/emergency-messages/` returns `total_messages: 5`
- Response includes `max_messages: 5`

### Test B — Create 6th message (should fail)

Try creating one more message after you already have 5.

Expected response (400 Bad Request):

```json
{
  "status": false,
  "message": {
    "non_field_errors": [
      "You can have a maximum of 5 emergency messages."
    ]
  }
}
```

> Note: the model also enforces this as a safety net, so it applies even outside the API.

---

## Security Tests (Row-Level Security)

Emergency messages are **private**. Users can only access their own messages.

### Test — Cross-user update/delete should return 404

1. Login as **User A**, create a message, note its `id`
2. Login as **User B** (set `accessToken` to User B’s token)
3. Try:
   - `PUT /account/emergency-messages/<id-from-user-a>/`
   - `DELETE /account/emergency-messages/<id-from-user-a>/`

Expected response (404 Not Found):

```json
{
  "status": false,
  "message": "Emergency message not found."
}
```

---

## Common Errors

- **401 Unauthorized**:

```json
{
  "detail": "Authentication credentials were not provided."
}
```

Usually means you didn’t set `Authorization: Bearer {{accessToken}}`, or the token expired.

- **400 Bad Request (missing message)**:

```json
{
  "status": false,
  "message": {
    "message": ["This field is required."]
  }
}
```


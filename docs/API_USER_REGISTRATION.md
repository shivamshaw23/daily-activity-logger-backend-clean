# User Registration API Documentation

## Endpoint

```
POST /account/register/
```

## Description

Registers a new user account with optional gender field.

## Authentication

**Not Required** - This is a public endpoint.

---

## Request

### Method
`POST`

### Headers
| Key | Value |
|-----|-------|
| `Content-Type` | `application/json` |

### Body Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `username` | string | ✅ Yes | Unique username |
| `password` | string | ✅ Yes | User password |
| `email` | string | ❌ No | Email address |
| `gender` | string | ❌ No | Gender code (see options below) |

### Gender Options

| Code | Meaning |
|------|---------|
| `M` | Male |
| `F` | Female |
| `O` | Other |
| `P` | Prefer not to say |

---

## Example Requests

### Minimal (Required fields only)
```json
{
    "username": "johndoe",
    "password": "SecurePass123"
}
```

### With Email
```json
{
    "username": "johndoe",
    "password": "SecurePass123",
    "email": "john@example.com"
}
```

### With All Fields
```json
{
    "username": "johndoe",
    "password": "SecurePass123",
    "email": "john@example.com",
    "gender": "M"
}
```

---

## Response

### Success (201 Created)
```json
{
    "status": true,
    "data": {
        "id": 1,
        "username": "johndoe",
        "email": "john@example.com",
        "gender": "M"
    }
}
```

### Error - Missing Required Fields (400 Bad Request)
```json
{
    "status": false,
    "message": {
        "username": ["This field is required."],
        "password": ["This field is required."]
    }
}
```

### Error - Username Already Exists (400 Bad Request)
```json
{
    "status": false,
    "message": {
        "username": ["A user with that username already exists."]
    }
}
```

### Error - Invalid Gender Code (400 Bad Request)
```json
{
    "status": false,
    "message": {
        "gender": ["\"X\" is not a valid choice."]
    }
}
```

---

## cURL Example

```bash
curl -X POST http://localhost:8000/account/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "Test@12345",
    "email": "test@example.com",
    "gender": "F"
  }'
```

---

## Notes

- Gender field is **optional** and can be omitted
- Password is **write-only** and never returned in responses
- Email uniqueness is validated (duplicate emails rejected)

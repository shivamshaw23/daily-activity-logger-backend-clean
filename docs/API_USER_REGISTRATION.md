# User Registration API Documentation

## Endpoint

```
POST /account/register/
```

## Description

Registers a new user account with optional age, menstrual preference, gender, and custom gender fields.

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
| `username` | string | Yes | Unique username |
| `password` | string | Yes | User password |
| `email` | string | No | Email address |
| `age` | integer | No | User age |
| `menstrual_preference` | boolean | No | Whether menstrual tracking/preference is enabled |
| `gender` | string | No | Gender code (see options below) |
| `custom_gender` | string | No | Free-text gender label, allowed only when `gender = "O"` |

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

### With Age And Menstrual Preference
```json
{
    "username": "johndoe",
    "password": "SecurePass123",
    "email": "john@example.com",
    "age": 29,
    "menstrual_preference": true
}
```

### With Gender Only
```json
{
    "username": "johndoe",
    "password": "SecurePass123",
    "email": "john@example.com",
    "gender": "M"
}
```

### With All Fields
```json
{
    "username": "johndoe",
    "password": "SecurePass123",
    "email": "john@example.com",
    "age": 29,
    "menstrual_preference": false,
    "gender": "O",
    "custom_gender": "Non-binary"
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
        "age": 29,
        "menstrual_preference": false,
        "gender": "O",
        "custom_gender": "Non-binary"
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

### Error - Invalid Age (400 Bad Request)
```json
{
    "status": false,
    "message": {
        "age": ["Ensure this value is greater than or equal to 0."]
    }
}
```

### Error - Custom Gender Without "Other" (400 Bad Request)
```json
{
    "status": false,
    "message": {
        "custom_gender": ["Custom gender can only be set when gender is \"O\" (Other)."]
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
    "age": 26,
    "menstrual_preference": true,
    "gender": "O",
    "custom_gender": "Genderfluid"
  }'
```

---

## Notes

- Age is optional and can be omitted
- Menstrual preference is optional and can be omitted
- Gender field is optional and can be omitted
- If `gender` is sent as an empty string, the backend normalizes it to `null`
- `custom_gender` is optional and only valid when `gender` is `O`
- After signup, `gender` and `custom_gender` can be updated via `PUT /account/gender/`
- After signup, `age` and `menstrual_preference` can be updated via `PUT /account/profile/`
- Password is write-only and never returned in responses
- Email uniqueness is validated (duplicate emails rejected)

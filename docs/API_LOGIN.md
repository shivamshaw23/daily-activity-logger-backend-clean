# Login API Documentation

## Endpoint

```
POST /account/login/
```

## Description

Authenticates a user and returns an access token along with the current account fields used by the frontend.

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
| `username` | string | Yes | Account username |
| `password` | string | Yes | Account password |

### Example Request

```json
{
    "username": "johndoe",
    "password": "SecurePass123"
}
```

---

## Response

### Success (200 OK)

```json
{
    "status": true,
    "data": {
        "access": "<jwt-access-token>",
        "username": "johndoe",
        "gender": "O",
        "custom_gender": "Non-binary",
        "age": 29,
        "menstrual_preference": false,
        "is_admin": false,
        "is_active": true
    }
}
```

### Error - Invalid Credentials (400 Bad Request)

```json
{
    "status": false,
    "message": {
        "non_field_errors": [
            "Invalid credentials"
        ]
    }
}
```

---

## Field Notes

- `access` is the JWT access token used as `Authorization: Bearer <token>`
- `gender` can be `null`, `M`, `F`, `O`, or `P`
- `custom_gender` is only populated when `gender` is `O`
- `age` can be `null`
- `menstrual_preference` can be `true`, `false`, or `null`
- `is_admin` is derived from `is_staff or is_superuser`
- `is_active` shows whether the account is active

## Profile Synchronization

The login response reflects the latest values saved through:

- `PUT /account/gender/`
- `PUT /account/profile/`

That means if a user edits `gender`, `custom_gender`, `age`, or `menstrual_preference`, those updated values appear in the next login response.

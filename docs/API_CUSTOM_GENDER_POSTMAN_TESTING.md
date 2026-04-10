# Custom Gender API Postman Testing Guide

## Overview

This guide explains how to test the custom gender API in Postman.

The API supports:

1. Viewing the current gender details
2. Setting `gender = "O"` with a free-text `custom_gender`
3. Editing the free-text `custom_gender`
4. Deleting only the `custom_gender` text
5. Verifying validation errors when `custom_gender` is used incorrectly

---

## Base URL

For local testing:

```text
http://127.0.0.1:8000
```

---

## Authentication

This API requires a logged-in user and a Bearer token.

### Step 1: Login

**POST** `/account/login/`

Example request body:

```json
{
    "username": "superuser",
    "password": "superuser"
}
```

### Expected response

The exact field values depend on the user you log in with. The login response now includes the profile and gender fields currently stored for that user.

```json
{
    "status": true,
    "data": {
        "access": "<jwt-access-token>",
        "username": "superuser",
        "gender": "O",
        "custom_gender": "Non-binary",
        "age": 28,
        "menstrual_preference": true,
        "is_admin": false,
        "is_active": true
    }
}
```

Copy `data.access`.

### Step 2: Set Bearer Token in Postman

For all requests below:

1. Open the `Authorization` tab
2. Select `Bearer Token`
3. Paste the JWT access token

---

## Endpoint

```text
/account/gender/
```

---

## 1. Get Current Gender Details

### Request

**GET** `/account/gender/`

### Expected response when nothing is set

```json
{
    "status": true,
    "data": {
        "gender": null,
        "custom_gender": null
    }
}
```

### Expected response when custom gender exists

```json
{
    "status": true,
    "data": {
        "gender": "O",
        "custom_gender": "Non-binary"
    }
}
```

---

## 2. Set Gender as Other With Custom Text

### Request

**PUT** `/account/gender/`

Body:

```json
{
    "gender": "O",
    "custom_gender": "Non-binary"
}
```

### Expected response

```json
{
    "status": true,
    "data": {
        "gender": "O",
        "custom_gender": "Non-binary"
    }
}
```

### Verify

Call `GET /account/gender/` again and confirm the same values are returned.

---

## 3. Edit the Custom Gender Text

### Request

**PUT** `/account/gender/`

Body:

```json
{
    "custom_gender": "Genderfluid"
}
```

### Expected response

```json
{
    "status": true,
    "data": {
        "gender": "O",
        "custom_gender": "Genderfluid"
    }
}
```

### Verify

Call `GET /account/gender/` again and confirm `custom_gender` was updated.

---

## 4. Delete Only the Custom Gender Text

### Request

**DELETE** `/account/gender/`

### Expected response

```json
{
    "status": true,
    "message": "Custom gender deleted successfully.",
    "data": {
        "gender": "O",
        "custom_gender": null
    }
}
```

### Verify

This confirms:

1. `custom_gender` is removed
2. `gender` remains `O`

---

## 5. Change Gender Away From Other

### Request

**PUT** `/account/gender/`

Body:

```json
{
    "gender": "P"
}
```

### Expected response

```json
{
    "status": true,
    "data": {
        "gender": "P",
        "custom_gender": null
    }
}
```

### Verify

This confirms the backend automatically clears `custom_gender` when the user selects a non-`O` gender.

---

## 6. Validation Test: Custom Gender With Non-Other Gender

### Request

**PUT** `/account/gender/`

Body:

```json
{
    "gender": "M",
    "custom_gender": "Non-binary"
}
```

### Expected response

HTTP `400 Bad Request`

```json
{
    "status": false,
    "message": {
        "custom_gender": [
            "Custom gender can only be set when gender is \"O\" (Other)."
        ]
    }
}
```

---

## 7. Validation Test: Unauthorized Access

### Request

Send any request to `/account/gender/` without a Bearer token.

### Expected response

HTTP `401 Unauthorized`

---

## Suggested Postman Collection Flow

Run requests in this order:

1. `POST /account/login/`
2. `GET /account/gender/`
3. `PUT /account/gender/` with `gender = "O"` and `custom_gender`
4. `GET /account/gender/`
5. `PUT /account/gender/` with only updated `custom_gender`
6. `DELETE /account/gender/`
7. `PUT /account/gender/` with `gender = "P"`
8. `PUT /account/gender/` with invalid `gender = "M"` plus `custom_gender`

---

## Notes

- Valid gender codes are `M`, `F`, `O`, and `P`
- `custom_gender` is intended for cases where the user selects `O`
- Trimming is handled by the backend, so extra spaces around `custom_gender` are removed automatically
- `age` and `menstrual_preference` are edited through `/account/profile/`, but their current values are still visible in the login response

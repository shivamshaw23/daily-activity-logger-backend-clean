# Profile API Documentation

## Endpoint

```
/account/profile/
```

## Description

Allows an authenticated user to view and update profile fields that were originally optional during signup:

- `age`
- `menstrual_preference`

---

## Authentication

Required. Use the access token returned by `POST /account/login/`.

---

## Methods

| Method | Purpose |
|--------|---------|
| `GET` | View the current age and menstrual preference |
| `PUT` | Create, update, or clear age and menstrual preference |

`PUT` is partial, so you can update only one field without resending the other.

---

## Example GET Response

```json
{
    "status": true,
    "data": {
        "age": 29,
        "menstrual_preference": true
    }
}
```

## Example PUT Request

```json
{
    "age": 30,
    "menstrual_preference": false
}
```

## Example PUT Request For Updating Only Age

```json
{
    "age": 30
}
```

## Example PUT Request For Updating Only Menstrual Preference

```json
{
    "menstrual_preference": false
}
```

## Example PUT Response

```json
{
    "status": true,
    "data": {
        "age": 30,
        "menstrual_preference": false
    }
}
```

## Clear Both Values

```json
{
    "age": null,
    "menstrual_preference": null
}
```

## Validation Error Example

```json
{
    "status": false,
    "message": {
        "age": [
            "Ensure this value is greater than or equal to 0."
        ]
    }
}
```

## Notes

- `age` is optional and can be `null`
- `menstrual_preference` is optional and can be `null`
- Updated values are also returned in `POST /account/login/`

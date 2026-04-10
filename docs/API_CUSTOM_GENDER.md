# Custom Gender API Documentation

## Endpoint

```
/account/gender/
```

## Description

Allows an authenticated user to store a free-text gender label when `gender` is set to `O` (Other). This supports values like `Non-binary`, `Genderfluid`, or any other self-described text.

---

## Authentication

Required. Use the access token returned by `POST /account/login/`.

---

## Methods

| Method | Purpose |
|--------|---------|
| `GET` | View the current gender and custom gender |
| `PUT` | Create or edit the user's gender/custom gender |
| `DELETE` | Delete only the `custom_gender` text |

---

## Request Rules

- `custom_gender` is only allowed when `gender = "O"`
- `PUT` is partial, so you can update only `custom_gender` without resending `gender`
- If the user changes `gender` from `O` to another option, `custom_gender` is cleared automatically
- `DELETE` clears `custom_gender` but keeps the selected `gender`
- To clear gender entirely, use `PUT /account/gender/` with `"gender": null`

---

## Example GET Response

```json
{
    "status": true,
    "data": {
        "gender": "O",
        "custom_gender": "Non-binary"
    }
}
```

## Example PUT Request

```json
{
    "gender": "O",
    "custom_gender": "Non-binary"
}
```

## Example PUT Response

```json
{
    "status": true,
    "data": {
        "gender": "O",
        "custom_gender": "Non-binary"
    }
}
```

## Example PUT Request For Editing Only Custom Gender

```json
{
    "custom_gender": "Genderfluid"
}
```

## Example PUT Request For Clearing Gender

```json
{
    "gender": null
}
```

## Example Validation Error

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

## Example DELETE Response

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

# Emergency Contacts — Code Changes & Testing Guide

> **Feature:** Emergency Contacts (optional, post-signup profile enhancement)
> **Date:** 2026-02-11
> **App:** `accounts`

---

## Table of Contents

1. [Feature Overview](#feature-overview)
2. [Files Modified](#files-modified)
3. [Detailed Code Changes](#detailed-code-changes)
4. [Database Migration](#database-migration)
5. [Testing Guide (Postman / cURL)](#testing-guide)
6. [Edge Cases to Test](#edge-cases-to-test)
7. [Admin Panel Testing](#admin-panel-testing)

---

## Feature Overview

- Users can manage **0 to 4** emergency contacts after signing up.
- Each contact has a **name** (required), **phone_number** (required, validated), and **relationship** (optional).
- Contacts are identified by an **auto-increment integer** primary key.
- Full **CRUD** operations are supported: Create, Read, Update, Delete.
- **Row-level security** ensures users can only access their own contacts.
- All endpoints require **JWT authentication** (`Bearer <access_token>`).

---

## Files Modified

| # | File | Change Type | Purpose |
|---|------|-------------|---------|
| 1 | `accounts/models.py` | Modified | Added `EmergencyContact` model |
| 2 | `accounts/serializers.py` | Modified | Added 3 serializers (Read / Create / Update) |
| 3 | `accounts/views.py` | Modified | Added 2 API views (List+Create / Detail) |
| 4 | `accounts/urls.py` | Modified | Added 2 URL routes |
| 5 | `accounts/admin.py` | Modified | Added inline admin & standalone registration |
| 6 | `accounts/migrations/0004_emergencycontact.py` | New | Database migration to create the table |

---

## Detailed Code Changes

### 1. `accounts/models.py` — EmergencyContact Model

**What was added:** A new `EmergencyContact` model with the following fields:

```python
class EmergencyContact(models.Model):
    """
    Stores emergency contacts for a user.
    Business Rule: Max 4 contacts per user, entirely optional.
    """
    # id = auto-increment integer (Django default BigAutoField)
    user = models.ForeignKey('User', on_delete=models.CASCADE, related_name='emergency_contacts')
    name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15, validators=[RegexValidator(...)])
    relationship = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

**Key design decisions:**
- **Auto-increment integer primary key** — simple sequential IDs (1, 2, 3…). Row-level security in the views prevents cross-user access.
- **`on_delete=CASCADE`** — when a user is deleted, all their contacts are removed.
- **`related_name='emergency_contacts'`** — enables `user.emergency_contacts.all()` queries.
- **Phone validation** — regex `^\\+?1?\\d{9,15}$` accepts 9–15 digit numbers with optional `+` prefix.
- **`save()` override** — server-side safety net that enforces the max 4 contacts limit even if the serializer validation is bypassed (e.g., via Django shell or admin).

---

### 2. `accounts/serializers.py` — Three Serializers

Three separate serializers were added for different operations:

| Serializer | Purpose | Fields |
|------------|---------|--------|
| `EmergencyContactSerializer` | **Read** (GET responses) | `id`, `name`, `phone_number`, `relationship`, `created_at`, `updated_at` |
| `EmergencyContactCreateSerializer` | **Create** (POST) | `name`, `phone_number`, `relationship` |
| `EmergencyContactUpdateSerializer` | **Update** (PUT) | `name`, `phone_number`, `relationship` |

**Key design decisions:**
- **Separate serializers** — the read serializer includes timestamps and ID (read-only), while the create/update serializers only expose writable fields.
- **`EmergencyContactCreateSerializer.validate()`** — enforces the 4-contact limit at the serializer level before hitting the database.
- The `user` field is **never exposed** in the API — it's automatically assigned from `request.user` in the view.

---

### 3. `accounts/views.py` — Two API Views

#### `EmergencyContactView` (handles `/account/emergency-contacts/`)
- **GET** — Lists all emergency contacts for the authenticated user.
- **POST** — Creates a new emergency contact.

#### `EmergencyContactDetailView` (handles `/account/emergency-contacts/<id>/`)
- **PUT** — Updates an existing contact (partial update supported).
- **DELETE** — Deletes a contact.

**Key design decisions:**
- Both views use `permission_classes = [IsAuthenticated]`.
- **Row-level security** — all queries include `user=request.user` to prevent cross-user access.
- If a user tries to access another user's contact, the API returns **404** (not 403) to avoid leaking information.
- On POST, the `user` is injected via `serializer.save(user=request.user)`.

---

### 4. `accounts/urls.py` — Two URL Routes

```python
# Emergency Contacts
path('emergency-contacts/', EmergencyContactView.as_view(), name='emergency-contact-list'),
path('emergency-contacts/<int:contact_id>/', EmergencyContactDetailView.as_view(), name='emergency-contact-detail'),
```

**Key design decisions:**
- `<int:contact_id>` — Django's built-in integer path converter ensures only valid integer IDs are accepted at the URL level.
- Full URLs: `/account/emergency-contacts/` and `/account/emergency-contacts/<id>/`.

---

### 5. `accounts/admin.py` — Admin Panel

**What was added:**
- `EmergencyContactInline` — allows managing contacts inline on the User admin page (tabular layout, max 4).
- `EmergencyContact` — registered as a standalone model for direct access.
- `inlines = [EmergencyContactInline]` added to `UserAdmin`.

---

### 6. `accounts/migrations/0004_emergencycontact.py` — Database Migration

- **Depends on:** `0003_add_gender_field`
- **Creates:** `accounts_emergencycontact` table with fields: `id` (auto-increment integer PK), `name`, `phone_number`, `relationship`, `created_at`, `updated_at`, `user_id` (FK).
- **Ordering:** contacts are ordered by `created_at` (oldest first).

---

## Database Migration

To apply the migration on a new environment:

```bash
python manage.py migrate --settings=daily_tracker.settings.local
```

To verify the migration was applied:

```bash
python manage.py showmigrations accounts --settings=daily_tracker.settings.local
```

Expected output should show `[X] 0004_emergencycontact`.

---

## Testing Guide

> **Prerequisite:** The server must be running at `http://localhost:8000`.
> You need a valid JWT access token. Obtain one by logging in first.

### Step 0 — Login to Get Access Token

**POST** `http://localhost:8000/account/login/`

```json
{
    "username": "your_username",
    "password": "your_password"
}
```

Copy the `access` token from the response. Use it in the `Authorization` header for all subsequent requests:

```
Authorization: Bearer <access_token>
```

> [!IMPORTANT]
> The access token expires in **15 minutes**. If you get a `401 Unauthorized` error during testing, log in again to get a fresh token.

---

### Test 1 — List Contacts (Empty)

**Method:** `GET`
**URL:** `http://localhost:8000/account/emergency-contacts/`
**Header:** `Authorization: Bearer <access_token>`

**Expected Response (200 OK):**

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

✅ **Pass if:** `total_contacts` is `0` and `contacts` is an empty array.

---

### Test 2 — Create First Contact (All Fields)

**Method:** `POST`
**URL:** `http://localhost:8000/account/emergency-contacts/`
**Headers:**
- `Authorization: Bearer <access_token>`
- `Content-Type: application/json`

**Body:**

```json
{
    "name": "Rahul",
    "phone_number": "+919876543210",
    "relationship": "Father"
}
```

**Expected Response (201 Created):**

```json
{
    "status": true,
    "data": {
        "id": 1,
        "name": "Rahul",
        "phone_number": "+919876543210",
        "relationship": "Father",
        "created_at": "...",
        "updated_at": "..."
    }
}
```

✅ **Pass if:** Status is `201`, `id` is an integer, all fields match.
📋 **Save the `id`** — you'll need it for update and delete tests.

---

### Test 3 — Create Contact Without Relationship (Optional Field)

**Method:** `POST`
**URL:** `http://localhost:8000/account/emergency-contacts/`

**Body:**

```json
{
    "name": "Amit Kumar",
    "phone_number": "+919876543212"
}
```

**Expected Response (201 Created):**

```json
{
    "status": true,
    "data": {
        "id": 2,
        "name": "Amit Kumar",
        "phone_number": "+919876543212",
        "relationship": null,
        ...
    }
}
```

✅ **Pass if:** `relationship` is `null`.

---

### Test 4 — List Contacts (Should Have 2)

**Method:** `GET`
**URL:** `http://localhost:8000/account/emergency-contacts/`

**Expected:** `total_contacts` is `2`, and both contacts from Tests 2 & 3 are listed.

---

### Test 5 — Create Contacts Until Max Limit (4)

Create 2 more contacts (totaling 4). Then try to create a **5th contact**.

**Body for the 5th contact:**

```json
{
    "name": "Extra Contact",
    "phone_number": "+919999999999",
    "relationship": "Neighbor"
}
```

**Expected Response (400 Bad Request):**

```json
{
    "status": false,
    "message": {
        "non_field_errors": ["You can have a maximum of 4 emergency contacts."]
    }
}
```

✅ **Pass if:** Status is `400` with the limit error message.

---

### Test 6 — Update a Contact (Partial Update)

**Method:** `PUT`
**URL:** `http://localhost:8000/account/emergency-contacts/<id-from-test-2>/`

**Body:**

```json
{
    "name": "Rahul Updated",
    "relationship": "Dad"
}
```

**Expected Response (200 OK):**

```json
{
    "status": true,
    "data": {
        "id": 1,
        "name": "Rahul Updated",
        "phone_number": "+919876543210",
        "relationship": "Dad",
        "created_at": "...",
        "updated_at": "<new-timestamp>"
    }
}
```

✅ **Pass if:** `name` and `relationship` changed, `phone_number` stayed the same, `updated_at` changed.

---

### Test 7 — Update with Invalid Phone Number

**Method:** `PUT`
**URL:** `http://localhost:8000/account/emergency-contacts/<id>/`

**Body:**

```json
{
    "phone_number": "abc123"
}
```

**Expected Response (400 Bad Request):**

```json
{
    "status": false,
    "message": {
        "phone_number": ["Phone number must be 9-15 digits, optionally prefixed with '+'."]
    }
}
```

✅ **Pass if:** Validation error returned for invalid phone number.

---

### Test 8 — Delete a Contact

**Method:** `DELETE`
**URL:** `http://localhost:8000/account/emergency-contacts/<id>/`
**Header:** `Authorization: Bearer <access_token>`

**Expected Response (204 No Content):**

```json
{
    "status": true,
    "message": "Emergency contact deleted successfully."
}
```

✅ **Pass if:** Contact is deleted. Verify by running a GET — the deleted contact should no longer appear.

---

### Test 9 — Access Non-Existent Contact

**Method:** `PUT` or `DELETE`
**URL:** `http://localhost:8000/account/emergency-contacts/99999/`

**Expected Response (404 Not Found):**

```json
{
    "status": false,
    "message": "Emergency contact not found."
}
```

✅ **Pass if:** Returns 404 with appropriate message.

---

### Test 10 — Access Without Authentication

**Method:** `GET`
**URL:** `http://localhost:8000/account/emergency-contacts/`
**Header:** *(No Authorization header)*

**Expected Response (401 Unauthorized):**

```json
{
    "detail": "Authentication credentials were not provided."
}
```

✅ **Pass if:** Returns 401 when no token is provided.

---

## Edge Cases to Test

| # | Scenario | Expected Result |
|---|----------|-----------------|
| 1 | Create contact with missing `name` | `400` — `"name": ["This field is required."]` |
| 2 | Create contact with missing `phone_number` | `400` — `"phone_number": ["This field is required."]` |
| 3 | Create contact with phone `12345` (too short) | `400` — phone validation error |
| 4 | Create contact with phone `+91-9876-543-210` (dashes) | `400` — phone validation error |
| 5 | Create 5th contact | `400` — max limit error |
| 6 | Update contact belonging to another user | `404` — not found |
| 7 | Delete contact belonging to another user | `404` — not found |
| 8 | Use expired JWT token | `401` — token expired |
| 9 | Use non-integer value in URL (e.g., `abc`) | `404` — Django rejects at URL level |
| 10 | Send empty body on POST | `400` — required fields error |

---

## Admin Panel Testing

1. **Navigate to:** `http://localhost:8000/admin/`
2. **Login** with your superuser credentials.
3. **User Admin Page:**
   - Go to **Users** → click on any user.
   - Scroll down — you should see an **Emergency Contacts** inline section at the bottom.
   - You can add/edit/remove contacts from here (max 4 enforced).
4. **Standalone Emergency Contacts:**
   - Go to **Emergency contacts** in the sidebar.
   - You can view/filter/search all contacts across all users.

---

## Quick cURL Reference

```bash
# Login
curl -X POST http://localhost:8000/account/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "your_username", "password": "your_password"}'

# List contacts
curl -X GET http://localhost:8000/account/emergency-contacts/ \
  -H "Authorization: Bearer <access_token>"

# Create contact
curl -X POST http://localhost:8000/account/emergency-contacts/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Rahul Shaw", "phone_number": "+919876543210", "relationship": "Father"}'

# Update contact
curl -X PUT http://localhost:8000/account/emergency-contacts/<id>/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Updated Name", "relationship": "Dad"}'

# Delete contact
curl -X DELETE http://localhost:8000/account/emergency-contacts/<id>/ \
  -H "Authorization: Bearer <access_token>"
```

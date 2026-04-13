# Responses API Documentation

This document provides comprehensive documentation for the Responses API endpoints. These endpoints handle user responses to daily activity questions.

## Authentication

All endpoints require authentication. Include the authentication token in the request header:
```
Authorization: Token <your_auth_token>
```

## API Endpoints

### 1. Save Response
Save a new response for a question in a daily record.

**Endpoint:** `POST /api/responses/save/`

**Request Body:**
```json
{
    "daily_record_id": "uuid-string",
    "question_id": "integer",
    "answer": "varies based on question type",
    "tags": ["optional", "array", "of", "tags"]
}
```

**Answer Types:**
- Slider: `number` (e.g., 5)
- Buttons: `array` of selected options (e.g., ["option1", "option2"])
- Text: `string` (e.g., "My answer")

**Tags:**
- Optional array of strings for additional categorization or metadata
- Example: ["important", "follow-up", "urgent"]

**Response (201 Created):**
```json
{
    "message": "Response saved successfully",
    "response": {
        "id": "integer",
        "daily_record": "uuid",
        "question": {
            "id": "integer",
            "text": "string",
            "response_type": "string",
            "options": "object"
        },
        "answer": "varies",
        "tags": ["array", "of", "tags"],
        "timestamp": "datetime",
        "response_date": "iso-date-string"
    }
}
```

**Error Responses:**
- 400 Bad Request: Missing fields or invalid data
- 403 Forbidden: Not authorized to access the daily record
- 404 Not Found: Invalid daily_record_id or question_id

### 2. Fetch All Responses
Get all responses for a specific daily record.

**Endpoint:** `GET /api/responses/fetch/<daily_record_id>/`

**Response (200 OK):**
```json
{
    "daily_record_id": "uuid-string",
    "date": "iso-date-string",
    "total_responses": "integer",
    "responses": [
        {
            "id": "integer",
            "question_id": "integer",
            "question_text": "string",
            "section_name": "string",
            "answer": "varies",
            "tags": ["array", "of", "tags"],
            "timestamp": "datetime",
            "response_date": "iso-date-string"
        }
    ]
}
```

**Error Responses:**
- 400 Bad Request: Invalid daily_record_id format
- 403 Forbidden: Not authorized to access the daily record
- 404 Not Found: Daily record not found

### 3. Fetch Responses by Question
Get all responses for a specific question within a daily record.

**Endpoint:** `GET /api/responses/fetch/<daily_record_id>/question/<question_id>/`

**Response (200 OK):**
```json
{
    "daily_record_id": "uuid-string",
    "question_id": "integer",
    "question_text": "string",
    "response_count": "integer",
    "responses": [
        {
            "id": "integer",
            "question_id": "integer",
            "question_text": "string",
            "section_name": "string",
            "answer": "varies",
            "tags": ["array", "of", "tags"],
            "timestamp": "datetime",
            "response_date": "iso-date-string"
        }
    ]
}
```

**Error Responses:**
- 400 Bad Request: Invalid daily_record_id format
- 403 Forbidden: Not authorized to access the daily record
- 404 Not Found: Daily record or question not found

### 4. Fetch Responses by Section
Get all responses for a specific section within a daily record.

**Endpoint:** `GET /api/responses/fetch/<daily_record_id>/section/<section_name>/`

**Response (200 OK):**
```json
{
    "daily_record_id": "uuid-string",
    "section_name": "string",
    "response_count": "integer",
    "responses": [
        {
            "id": "integer",
            "question_id": "integer",
            "question_text": "string",
            "section_name": "string",
            "answer": "varies",
            "tags": ["array", "of", "tags"],
            "timestamp": "datetime",
            "response_date": "iso-date-string"
        }
    ]
}
```

**Error Responses:**
- 400 Bad Request: Invalid daily_record_id format
- 403 Forbidden: Not authorized to access the daily record
- 404 Not Found: Daily record not found

### 5. Delete Response
Delete a specific response.

**Endpoint:** `DELETE /api/responses/delete/<response_id>/`

**Response (204 No Content):**
- Empty response body with 204 status code

**Error Responses:**
- 403 Forbidden: Not authorized to delete the response
- 404 Not Found: Response not found

## Data Models

### UserResponse Model
```python
class UserResponse:
    daily_record: ForeignKey(DailyRecord)
    question: ForeignKey(Question)
    answer: JSONField  # Stores slider values, selected buttons, or text
    tags: JSONField    # Stores additional tags/metadata
    timestamp: DateTimeField
```

`response_date` in API responses is derived from the linked `DailyRecord.date`, so it shows the date the response belongs to, not the date the entry was created.

## Response Validation

The API validates responses based on the question type:

1. **Slider:**
   - Must be a number
   - Must be within min/max range specified in question options

2. **Buttons:**
   - Must be a list
   - All selected options must be from the predefined options list

3. **Text:**
   - Must be a string

4. **Tags:**
   - Optional array of strings
   - Used for additional categorization or metadata
   - Not tied to question type validation

## Best Practices

1. Always validate the daily_record_id format before making requests
2. Handle all possible error responses in your client code
3. Use appropriate data types for answers based on the question type
4. Use tags for additional categorization or metadata, not for the main answer
5. Implement proper error handling for network issues
6. Cache responses when appropriate to reduce server load

## Example Usage

### Saving a Response with Tags
```python
import requests

response = requests.post(
    'http://your-api/api/responses/save/',
    headers={'Authorization': 'Token your-auth-token'},
    json={
        'daily_record_id': '123e4567-e89b-12d3-a456-426614174000',
        'question_id': 1,
        'answer': 7,  # For a slider question
        'tags': ['important', 'follow-up']  # Optional tags
    }
)
```

### Fetching Responses
```python
import requests

response = requests.get(
    'http://your-api/api/responses/fetch/123e4567-e89b-12d3-a456-426614174000/',
    headers={'Authorization': 'Token your-auth-token'}
)
```

## Notes

- Multiple responses are allowed per question per day
- Responses are ordered by timestamp (newest first)
- All timestamps are in UTC
- The API enforces user ownership of daily records
- Tags are optional and can be used for additional categorization
- Answer and tags serve different purposes and should be used accordingly 

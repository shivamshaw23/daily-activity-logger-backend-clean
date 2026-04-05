# Analytics API Documentation

This document provides detailed information about the Analytics API endpoints available in the Daily Activity Logger backend.

## Table of Contents
- [Question Analytics API](#question-analytics-api)
  - [Endpoint Details](#endpoint-details)
  - [Authentication](#authentication)
  - [Request Format](#request-format)
  - [Response Format](#response-format)
  - [Example Usage](#example-usage)
  - [Error Handling](#error-handling)

## Question Analytics API

### Endpoint Details
- **URL**: `/analytics/question-analytics/`
- **Method**: POST
- **Description**: Retrieves analytics data for a specific question over a specified date range.

### Authentication
- This endpoint requires authentication
- Uses Django REST Framework's `IsAuthenticated` permission class
- Include the authentication token in the request header:
  ```
  Authorization: Token <your_auth_token>
  ```

### Request Format
```json
{
    "question_id": "integer (required)",
    "start_date": "string (optional, format: YYYY-MM-DD)",
    "end_date": "string (optional, format: YYYY-MM-DD)"
}
```

#### Parameters
- `question_id` (required): The ID of the question to analyze
- `start_date` (optional): Start date for the analysis period (inclusive)
- `end_date` (optional): End date for the analysis period (inclusive)

### Response Format
```json
{
    "question_id": "integer",
    "question_text": "string",
    "start_date": "string (YYYY-MM-DD)",
    "end_date": "string (YYYY-MM-DD)",
    "total_responses": "integer",
    "responses": [
        {
            "date": "string (YYYY-MM-DD)",
            "answer": "string",
            "timestamp": "string (ISO format)"
        }
    ]
}
```

### Example Usage

#### Request
```bash
curl -X POST \
  http://your-domain/analytics/question-analytics/ \
  -H 'Authorization: Token your_auth_token' \
  -H 'Content-Type: application/json' \
  -d '{
    "question_id": 1,
    "start_date": "2024-01-01",
    "end_date": "2024-01-31"
}'
```

#### Success Response
```json
{
    "question_id": 1,
    "question_text": "How many hours did you sleep last night?",
    "start_date": "2024-01-01",
    "end_date": "2024-01-31",
    "total_responses": 2,
    "responses": [
        {
            "date": "2024-01-01",
            "answer": "7",
            "timestamp": "2024-01-01T08:00:00Z"
        },
        {
            "date": "2024-01-02",
            "answer": "6.5",
            "timestamp": "2024-01-02T08:00:00Z"
        }
    ]
}
```

### Error Handling

The API returns appropriate HTTP status codes and error messages:

#### 400 Bad Request
```json
{
    "error": "question_id is required in request body"
}
```
or
```json
{
    "error": "Invalid date format. Use YYYY-MM-DD"
}
```

#### 401 Unauthorized
```json
{
    "detail": "Authentication credentials were not provided."
}
```

#### 403 Forbidden
```json
{
    "detail": "You do not have permission to perform this action."
}
```

## Notes
- All dates should be in YYYY-MM-DD format
- The API only returns responses for the authenticated user
- If no responses are found for the given parameters, an empty response array is returned
- The API uses Django's timezone-aware datetime handling 
# Questions Module API Documentation

This document provides detailed information about the Questions module APIs, which handle the management of questions and sections in the daily activity logger system.

## Table of Contents
1. [Models Overview](#models-overview)
2. [API Endpoints](#api-endpoints)
3. [Authentication](#authentication)
4. [Request/Response Formats](#requestresponse-formats)

## Models Overview

### Section Model
- **name**: Unique identifier for the section (max length: 100 characters)
- **tags**: JSON field for storing section-level tags (optional)

### Question Model
- **section**: Foreign key to Section model
- **text**: The question text (max length: 255 characters)
- **response_type**: Type of response expected
  - Options: 'slider', 'buttons', 'tags', 'text'
- **options**: JSON field for storing response options (for buttons/tags type)
- **tags**: JSON field for storing question-level tags (optional)

## API Endpoints

### Questions Management

#### 1. Add New Question
- **Endpoint**: `POST /questions/add/`
- **Permission**: Admin only
- **Purpose**: Create a new question in the system
- **Request Body**:
  ```json
  {
    "section": "section_name",
    "text": "Your question here?",
    "response_type": "buttons",
    "options": ["Option 1", "Option 2", "Option 3"],
    "tags": ["tag1", "tag2"]
  }
  ```
- **Response**: Created question object with ID

#### 2. Fetch All Questions
- **Endpoint**: `GET /questions/all/`
- **Permission**: Authenticated users
- **Purpose**: Retrieve all questions in the system
- **Response**: Array of question objects

#### 3. Fetch Questions by Section
- **Endpoint**: `GET /questions/section/<section_name>/`
- **Permission**: Authenticated users
- **Purpose**: Get all questions belonging to a specific section
- **Response**: Array of question objects for the specified section

#### 4. Update Question
- **Endpoint**: `PUT /questions/update/<id>/`
- **Permission**: Admin only
- **Purpose**: Modify an existing question
- **Request Body**: Partial question data
- **Response**: Updated question object

#### 5. Delete Question
- **Endpoint**: `DELETE /questions/delete/<id>/`
- **Permission**: Admin only
- **Purpose**: Remove a question from the system
- **Response**: Success message

### Section Management

#### 1. Add New Section
- **Endpoint**: `POST /questions/add-section/`
- **Permission**: Admin only
- **Purpose**: Create a new section
- **Request Body**:
  ```json
  {
    "name": "section_name",
    "tags": ["tag1", "tag2"]
  }
  ```
- **Response**: Created section object with ID

#### 2. Get All Sections
- **Endpoint**: `GET /questions/get-sections/`
- **Permission**: Authenticated users
- **Purpose**: Retrieve all sections
- **Response**: Array of section objects

#### 3. Update Section Tags
- **Endpoint**: `PUT /questions/update-section-tags/<section_name>/`
- **Permission**: Admin only
- **Purpose**: Update tags for a specific section
- **Request Body**:
  ```json
  {
    "tags": ["new_tag1", "new_tag2"]
  }
  ```
- **Response**: Updated tags

## Authentication

- Admin-only endpoints require admin user authentication
- All other endpoints require authenticated user access
- Use JWT token in Authorization header: `Authorization: Bearer <token>`

## Request/Response Formats

### Question Object Format
```json
{
  "id": 1,
  "section": "section_name",
  "text": "Question text?",
  "response_type": "buttons",
  "options": ["Option 1", "Option 2"],
  "tags": ["tag1", "tag2"]
}
```

### Section Object Format
```json
{
  "id": 1,
  "name": "section_name",
  "tags": ["tag1", "tag2"]
}
```

## Error Responses

The API returns standard HTTP status codes:
- 200: Success
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 403: Forbidden
- 404: Not Found
- 500: Internal Server Error

Error response format:
```json
{
  "error": "Error message description"
}
```

## Best Practices

1. Always validate response_type against allowed choices
2. Ensure section names are unique
3. Use appropriate tags for better organization
4. Keep question text concise and clear
5. Provide meaningful options for button/tag type questions 
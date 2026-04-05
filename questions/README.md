Questions & Sections API Documentation
This API allows management of Sections and Questions for a health-tracking app. Sections are now dynamic and can be created/updated via the API.

Base URL
bash
Copy
Edit
/api/
Sections Endpoints
1. Add a New Section
URL: /api/sections/add/

Method: POST

Access: Admin only

Description: Create a new section with an optional list of tags.

Request Example:

json
Copy
Edit
{
  "name": "Mental Wellness",
  "tags": ["mindfulness", "stress", "gratitude"]
}
Response Example:

json
Copy
Edit
{
  "id": 3,
  "name": "Mental Wellness",
  "tags": ["mindfulness", "stress", "gratitude"]
}
2. Get All Sections
URL: /api/sections/

Method: GET

Access: Authenticated users

Description: Retrieve a list of all sections.

Response Example:

json
Copy
Edit
[
  { "id": 1, "name": "Hydration", "tags": [] },
  { "id": 2, "name": "Nutrition", "tags": ["carbs", "protein"] }
]
3. Update Section Tags
URL: /api/sections/<section_name>/tags/

Method: PUT

Access: Admin only

Description: Update or add tags specific to a section.

Request Example:

json
Copy
Edit
{
  "tags": ["water", "intake", "hydration"]
}
Response Example:

json
Copy
Edit
{
  "message": "Tags updated successfully",
  "tags": ["water", "intake", "hydration"]
}
Questions Endpoints
4. Add a New Question
URL: /api/questions/add/

Method: POST

Access: Admin only

Description: Add a new question tied to a section.

Request Example:

json
Copy
Edit
{
  "section": "Hydration",
  "text": "How many glasses of water did you drink today?",
  "response_type": "slider",
  "options": [],
  "tags": ["daily", "water"]
}
Response Example:

json
Copy
Edit
{
  "id": 10,
  "section": "Hydration",
  "text": "How many glasses of water did you drink today?",
  "response_type": "slider",
  "options": [],
  "tags": ["daily", "water"]
}
5. Get All Questions
URL: /api/questions/

Method: GET

Access: Authenticated users

Description: Get all questions across all sections.

Response Example:

json
Copy
Edit
[
  {
    "id": 1,
    "section": "Nutrition",
    "text": "Did you eat breakfast?",
    "response_type": "buttons",
    "options": ["Yes", "No"],
    "tags": []
  },
  ...
]
6. Get Questions by Section
URL: /api/questions/section/<section_name>/

Method: GET

Access: Authenticated users

Description: Retrieve all questions under a specific section.

Example: /api/questions/section/Nutrition/

Response Example:

json
Copy
Edit
[
  {
    "id": 2,
    "section": "Nutrition",
    "text": "What meals did you have today?",
    "response_type": "tags",
    "options": ["Breakfast", "Lunch", "Dinner"],
    "tags": ["meals"]
  }
]
7. Update a Question
URL: /api/questions/update/<id>/

Method: PUT

Access: Admin only

Description: Edit question details (partial or full update).

Request Example:

json
Copy
Edit
{
  "text": "How much water did you drink today?",
  "tags": ["hydration", "intake"]
}
Response Example:

json
Copy
Edit
{
  "id": 10,
  "section": "Hydration",
  "text": "How much water did you drink today?",
  "response_type": "slider",
  "options": [],
  "tags": ["hydration", "intake"]
}
8. Delete a Question
URL: /api/questions/delete/<id>/

Method: DELETE

Access: Admin only

Description: Delete a question by ID.

Response Example:

json
Copy
Edit
{
  "message": "Question deleted successfully"
}
Authentication & Permissions
All GET endpoints require authenticated users.

All POST, PUT, and DELETE endpoints require admin privileges.

Make sure your requests include proper authentication tokens (JWT or session).
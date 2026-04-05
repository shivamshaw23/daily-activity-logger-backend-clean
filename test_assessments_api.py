"""
Comprehensive test script for the Assessments API.
Run with: python test_assessments_api.py
Requires: requests library, server running at http://127.0.0.1:8000
"""
import requests
import json
import sys
from datetime import date

BASE = "http://127.0.0.1:8000"
PASS = 0
FAIL = 0

def log(test_name, passed, detail=""):
    global PASS, FAIL
    icon = "✅" if passed else "❌"
    if passed:
        PASS += 1
    else:
        FAIL += 1
    print(f"  {icon} {test_name}" + (f" — {detail}" if detail else ""))

def login(username, password):
    r = requests.post(f"{BASE}/account/login/", json={"username": username, "password": password})
    if r.status_code == 200:
        return r.json()["data"]["access"]
    print(f"  ❌ Login failed for {username}: {r.text}")
    sys.exit(1)

# ===================== GET TOKENS =====================
print("\n== Setup: Getting JWT tokens ==")
admin_token = login("admin", "admin123")
print(f"  ✅ Admin token obtained")
user_token = login("testuser", "test1234")
print(f"  ✅ User token obtained")

admin_headers = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
user_headers = {"Authorization": f"Bearer {user_token}", "Content-Type": "application/json"}

# ===================== TEST 1: LIST ASSESSMENTS =====================
print("\n== Test 1: List Assessments (GET /api/assessments/) ==")
r = requests.get(f"{BASE}/api/assessments/", headers=user_headers)
log("Status 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
log("Returns a list", isinstance(data, list))
log("Has 2 assessments (PHQ-9, GAD-7)", len(data) == 2)
if len(data) >= 1:
    phq = [a for a in data if a["name"] == "PHQ-9"]
    log("PHQ-9 has frequency=weekly", len(phq) == 1 and phq[0]["frequency"] == "weekly")
    log("PHQ-9 has questions with nested options", len(phq[0]["questions"]) > 0 and len(phq[0]["questions"][0].get("options", [])) > 0)

# ===================== TEST 2: SUBMIT RESPONSE (SINGLE CHOICE) =====================
print("\n== Test 2: Submit Response — Single Choice (POST /api/assessments/submit/) ==")
r = requests.post(f"{BASE}/api/assessments/submit/", headers=user_headers,
                   json={"question_id": 1, "answer_text": "Several days"})
log("Status 201", r.status_code == 201, f"got {r.status_code}")
if r.status_code == 201:
    resp_data = r.json()
    log("answer_text is 'Several days'", resp_data["answer_text"] == "Several days")
    log("score is 1 (from option lookup)", resp_data["score"] == 1, f"got {resp_data['score']}")
    log("Has created_at timestamp", "created_at" in resp_data)
    response_id_1 = resp_data["id"]

# ===================== TEST 3: SUBMIT RESPONSE (TEXT) =====================
print("\n== Test 3: Submit Response — Text (POST /api/assessments/submit/) ==")
r = requests.post(f"{BASE}/api/assessments/submit/", headers=user_headers,
                   json={"question_id": 2, "answer_text": "I have been feeling low this week."})
log("Status 201", r.status_code == 201, f"got {r.status_code}")
if r.status_code == 201:
    resp_data = r.json()
    log("answer_text matches input", resp_data["answer_text"] == "I have been feeling low this week.")
    log("score is 0 (text default)", resp_data["score"] == 0, f"got {resp_data['score']}")

# ===================== TEST 4: GET USER RESPONSES =====================
print("\n== Test 4: List User Responses (GET /api/assessments/responses/) ==")
r = requests.get(f"{BASE}/api/assessments/responses/", headers=user_headers)
log("Status 200", r.status_code == 200, f"got {r.status_code}")
data = r.json()
log("Returns 2 responses", len(data) == 2, f"got {len(data)}")

# ===================== TEST 5: FILTER BY QUESTION_ID =====================
print("\n== Test 5: Filter by question_id (GET /api/assessments/responses/?question_id=1) ==")
r = requests.get(f"{BASE}/api/assessments/responses/?question_id=1", headers=user_headers)
log("Status 200", r.status_code == 200)
data = r.json()
log("Returns 1 response", len(data) == 1, f"got {len(data)}")
if len(data) == 1:
    log("Response is for question 1", data[0]["question"] == 1)

# ===================== TEST 6: FILTER BY DATE =====================
print("\n== Test 6: Filter by date (GET /api/assessments/responses/?date=today) ==")
today = date.today().isoformat()
r = requests.get(f"{BASE}/api/assessments/responses/?date={today}", headers=user_headers)
log("Status 200", r.status_code == 200)
data = r.json()
log(f"Returns responses for {today}", len(data) >= 1, f"got {len(data)}")

# ===================== TEST 7: COMBINED FILTER =====================
print("\n== Test 7: Combined filter (question_id + date) ==")
r = requests.get(f"{BASE}/api/assessments/responses/?question_id=1&date={today}", headers=user_headers)
log("Status 200", r.status_code == 200)
data = r.json()
log("Returns filtered results", len(data) >= 1, f"got {len(data)}")

# ===================== TEST 8: DATA IMMUTABILITY =====================
print("\n== Test 8: Data Immutability (admin edits option, user response unchanged) ==")
# Admin updates the option "Several days" (id=2) to something different
r = requests.put(f"{BASE}/api/assessments/admin/options/2/", headers=admin_headers,
                 json={"option_text": "A few days", "score": 99})
log("Admin updated option (200)", r.status_code == 200, f"got {r.status_code}")

# Now check user's response — should still show original values
r = requests.get(f"{BASE}/api/assessments/responses/?question_id=1", headers=user_headers)
data = r.json()
if len(data) >= 1:
    log("answer_text still 'Several days' (immutable)", data[0]["answer_text"] == "Several days")
    log("score still 1 (immutable)", data[0]["score"] == 1, f"got {data[0]['score']}")

# ===================== TEST 9: ADMIN CRUD — QUESTIONS =====================
print("\n== Test 9: Admin — Add Question (POST) ==")
r = requests.post(f"{BASE}/api/assessments/admin/questions/", headers=admin_headers,
                   json={"assessment": 2, "question_text": "How often do you feel nervous?", "question_type": "single_choice", "order": 1})
log("Status 201", r.status_code == 201, f"got {r.status_code}")
if r.status_code == 201:
    new_q_id = r.json()["id"]
    log(f"New question id={new_q_id}", True)

print("\n== Test 10: Admin — Update Question (PUT) ==")
r = requests.put(f"{BASE}/api/assessments/admin/questions/{new_q_id}/", headers=admin_headers,
                  json={"question_text": "How often have you felt nervous or anxious? (Updated)"})
log("Status 200", r.status_code == 200, f"got {r.status_code}")
if r.status_code == 200:
    log("Text updated", "Updated" in r.json()["question_text"])

print("\n== Test 11: Admin — Delete Question (DELETE) ==")
r = requests.delete(f"{BASE}/api/assessments/admin/questions/{new_q_id}/", headers=admin_headers)
log("Status 204", r.status_code == 204, f"got {r.status_code}")

# ===================== TEST 10: ADMIN CRUD — OPTIONS =====================
print("\n== Test 12: Admin — Add Option (POST) ==")
r = requests.post(f"{BASE}/api/assessments/admin/options/", headers=admin_headers,
                   json={"question": 1, "option_text": "Test Option", "score": 10})
log("Status 201", r.status_code == 201, f"got {r.status_code}")
if r.status_code == 201:
    new_opt_id = r.json()["id"]

print("\n== Test 13: Admin — Delete Option (DELETE) ==")
r = requests.delete(f"{BASE}/api/assessments/admin/options/{new_opt_id}/", headers=admin_headers)
log("Status 204", r.status_code == 204, f"got {r.status_code}")

# ===================== TEST 11: ERROR CASES =====================
print("\n== Test 14: Submit with non-existent question ==")
r = requests.post(f"{BASE}/api/assessments/submit/", headers=user_headers,
                   json={"question_id": 99999, "answer_text": "test"})
log("Status 400", r.status_code == 400, f"got {r.status_code}")

print("\n== Test 15: Submit with missing fields ==")
r = requests.post(f"{BASE}/api/assessments/submit/", headers=user_headers, json={})
log("Status 400", r.status_code == 400, f"got {r.status_code}")

print("\n== Test 16: Access without authentication ==")
r = requests.get(f"{BASE}/api/assessments/")
log("Status 401", r.status_code == 401, f"got {r.status_code}")

print("\n== Test 17: Non-admin accessing admin endpoints ==")
r = requests.post(f"{BASE}/api/assessments/admin/questions/", headers=user_headers,
                   json={"assessment": 1, "question_text": "Hack", "question_type": "text", "order": 99})
log("Status 403", r.status_code == 403, f"got {r.status_code}")

print("\n== Test 18: Admin — Update non-existent question ==")
r = requests.put(f"{BASE}/api/assessments/admin/questions/99999/", headers=admin_headers,
                  json={"question_text": "Does not exist"})
log("Status 404", r.status_code == 404, f"got {r.status_code}")

# ===================== USER ISOLATION TEST =====================
print("\n== Test 19: User Isolation (admin sees no testuser responses) ==")
r = requests.get(f"{BASE}/api/assessments/responses/", headers=admin_headers)
data = r.json()
log("Admin has 0 responses (user isolation)", len(data) == 0, f"got {len(data)}")

# ===================== SUMMARY =====================
print(f"\n{'='*50}")
print(f"  RESULTS: {PASS} passed, {FAIL} failed, {PASS+FAIL} total")
print(f"{'='*50}\n")

if FAIL > 0:
    sys.exit(1)

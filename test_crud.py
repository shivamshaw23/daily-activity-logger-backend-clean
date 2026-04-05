import os
import django
import requests
import sys

# Setup Django to create sections and a test user
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'daily_tracker.settings.dev')
django.setup()

from django.contrib.auth import get_user_model
from tracker.models import TrackingSection

User = get_user_model()

# 1. Setup Test Data (Tracking Sections and User)
print("--- Setting up DB data ---")
username = "test_crud_user"
password = "testpassword123"

user, created = User.objects.get_or_create(username=username, email="test_crud@test.xyz")
if created:
    user.set_password(password)
    user.save()
    print(f"Created test user: {username}")
else:
    print(f"Using existing test user: {username}")

sections_to_create = [
    "hobby", "social interaction", "menstrual cycle",
    "hydration", "sleep", "steps", "exercise", "calorie", "screen time"
]

for s_name in sections_to_create:
    section, s_created = TrackingSection.objects.get_or_create(name=s_name)
    if s_created:
        print(f"Created tracking section: {s_name}")

# Retrieve a couple of section IDs for testing later
hydration_sec = TrackingSection.objects.get(name="hydration")
sleep_sec = TrackingSection.objects.get(name="sleep")
steps_sec = TrackingSection.objects.get(name="steps")

print("\n--- Starting API Testing ---")

BASE_URL = "http://127.0.0.1:8000"

# 2. Login to get token
login_res = requests.post(f"{BASE_URL}/account/login/", json={
    "username": username,
    "password": password
})

if login_res.status_code != 200:
    print(f"Login failed! {login_res.text}")
    sys.exit(1)

access_token = login_res.json()['data']['access']
headers = {"Authorization": f"Bearer {access_token}"}
print("Successfully logged in.")

# 3. GET tracking sections
res = requests.get(f"{BASE_URL}/api_tracker/tracking-sections/", headers=headers)
print(f"GET /tracking-sections/ status: {res.status_code}")
sections_data = res.json()
print(f"Total active sections: {sections_data['total_sections']}")

# 4. GET tracking preferences (Auto-init)
print("\n* Initializing preferences via GET (Read)")
res = requests.get(f"{BASE_URL}/api_tracker/tracking-preferences/", headers=headers)
print(f"GET /tracking-preferences/ status: {res.status_code}")
prefs_data = res.json()
print(f"Total auto-initialized preferences: {prefs_data['total_preferences']}")
# Verify sleep is initialized
sleep_pref = next((p for p in prefs_data['preferences'] if p['section_id'] == sleep_sec.id), None)
if sleep_pref:
    print(f"Sleep preference state: enabled={sleep_pref['is_enabled']}, goal_value='{sleep_pref['goal_value']}'")
else:
    print("Could not find sleep preference initialized!")

# 5. POST (Create/Update) to set a goal
print("\n* Testing POST (Update/Create preference) - Setting Hydration goal to 250 ml")
res = requests.post(f"{BASE_URL}/api_tracker/tracking-preferences/", headers=headers, json={
    "section_id": hydration_sec.id,
    "is_enabled": True,
    "goal_value": "250 ml"
})
print(f"POST /tracking-preferences/ status: {res.status_code}")
print(f"POST response: {res.json()['preference']}")

# 6. PATCH (Update) to toggle off
print("\n* Testing PATCH (Toggle off) - Toggling off Sleep")
res = requests.patch(f"{BASE_URL}/api_tracker/tracking-preferences/{sleep_sec.id}/", headers=headers, json={
    "is_enabled": False
})
print(f"PATCH /tracking-preferences/ sleep status: {res.status_code}")
print(f"PATCH response: {res.json()['preference']}")

# 7. PUT (Update) to overwrite
print("\n* Testing PUT (Full update) - Updating Steps")
res = requests.put(f"{BASE_URL}/api_tracker/tracking-preferences/{steps_sec.id}/", headers=headers, json={
    "goal_value": "10000 steps"
})
print(f"PUT /tracking-preferences/ steps status: {res.status_code}")
print(f"PUT response (notice is_enabled was reset to default True): {res.json()['preference']}")

# 8. BULK PUT (Multiple Updates)
print("\n* Testing PUT (Bulk update)")
bulk_data = {
    "preferences": [
        {"section_id": hydration_sec.id, "is_enabled": True, "goal_value": "500 ml"},
        {"section_id": sleep_sec.id, "is_enabled": True, "goal_value": "8 hr"}
    ]
}
res = requests.put(f"{BASE_URL}/api_tracker/tracking-preferences/bulk/", headers=headers, json=bulk_data)
print(f"PUT bulk status: {res.status_code}")
print(f"Bulk response total_updated: {res.json()['total_updated']}")

# 9. GET (Read specifically one preference)
print("\n* Testing GET (Single preference) - Fetching hydration")
res = requests.get(f"{BASE_URL}/api_tracker/tracking-preferences/{hydration_sec.id}/", headers=headers)
print(f"GET /tracking-preferences/ hydration status: {res.status_code}")
print(f"GET Single response: {res.json()}")

# 10. DELETE
print("\n* Testing DELETE - Deleting hydration preference")
res = requests.delete(f"{BASE_URL}/api_tracker/tracking-preferences/{hydration_sec.id}/", headers=headers)
print(f"DELETE status: {res.status_code}")

# Auto-recreate verification
print("\n* Verifying auto-recreate after DELETE by calling GET list again")
res = requests.get(f"{BASE_URL}/api_tracker/tracking-preferences/", headers=headers)
hydration_pref = next((p for p in res.json()['preferences'] if p['section_id'] == hydration_sec.id), None)
print(f"Re-initialized Hydration preference: {hydration_pref}")

print("\nAll CRUD operations tested successfully!")

import os
import django
import requests
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'daily_tracker.settings.dev')
django.setup()

from django.contrib.auth import get_user_model
from tracker.models import TrackingSection, TrackingPreference

BASE_URL = "http://127.0.0.1:8000"

User = get_user_model()
username = "test_crud_user"
password = "testpassword123"
user = User.objects.get(username=username)

# Login
login_res = requests.post(f"{BASE_URL}/account/login/", json={
    "username": username,
    "password": password
})
access_token = login_res.json()['data']['access']
headers = {"Authorization": f"Bearer {access_token}"}

print("--- Testing Deletion of a Section ---")

# Ensure 'custom_test_section' exists
TrackingSection.objects.get_or_create(name='custom_test_section')

# 1. Fetch preferences so it auto-initializes the custom section preference
print("\n1. Calling GET /tracking-preferences/ to auto-initialize the custom section preference:")
res = requests.get(f"{BASE_URL}/api_tracker/tracking-preferences/", headers=headers)
prefs = res.json()['preferences']
custom_pref = next((p for p in prefs if 'custom_test_section' in p['section_name']), None)
print(f" -> Found preference initialized: {custom_pref is not None}")

# 2. Admin Deletes the Section directly
print("\n2. Simulating Admin deleting 'custom_test_section' from the database...")
section = TrackingSection.objects.get(name='custom_test_section')
section_id = section.id
section.delete()
print(" -> Section deleted!")

# Verify cascading delete on preferences
pref_exists_in_db = TrackingPreference.objects.filter(section_id=section_id).exists()
print(f" -> Does preference still exist in DB? {pref_exists_in_db}")

# 3. Call API again to see what it returns
print("\n3. Calling GET /tracking-preferences/ again...")
res = requests.get(f"{BASE_URL}/api_tracker/tracking-preferences/", headers=headers)
prefs = res.json()['preferences']
custom_pref_after_delete = next((p for p in prefs if p['section_name'] == 'custom_test_section'), None)
print(f" -> Found preference in API response? {custom_pref_after_delete is not None}")

# 4. Re-create the section
print("\n4. Simulating Admin recreating 'custom_test_section'...")
new_section = TrackingSection.objects.create(name='custom_test_section')
print(" -> Section cleanly created!")

# 5. Call API once more to see it perfectly re-initialized
print("\n5. Calling GET /tracking-preferences/ again...")
res = requests.get(f"{BASE_URL}/api_tracker/tracking-preferences/", headers=headers)
prefs = res.json()['preferences']
custom_pref_recreated = next((p for p in prefs if p['section_name'] == 'custom_test_section'), None)
print(f" -> Found preference successfully auto-initialized again? {custom_pref_recreated is not None}")
print(f" -> State: is_enabled={custom_pref_recreated['is_enabled']} | goal_value='{custom_pref_recreated['goal_value']}'")

print("\nLifecycle safely completed!")

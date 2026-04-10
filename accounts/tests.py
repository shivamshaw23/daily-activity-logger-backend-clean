from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import User, EmergencyContact, EmergencyMessage


class RegistrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = reverse("register")

    def test_register_with_custom_gender_when_other(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "customgenderuser",
                "password": "SecurePass123",
                "gender": "O",
                "custom_gender": "Non-binary",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["gender"], "O")
        self.assertEqual(response.data["data"]["custom_gender"], "Non-binary")
        self.assertEqual(
            User.objects.get(username="customgenderuser").custom_gender,
            "Non-binary",
        )

    def test_register_rejects_custom_gender_for_non_other(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "invalidcustomgender",
                "password": "SecurePass123",
                "gender": "M",
                "custom_gender": "Non-binary",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("custom_gender", response.data["message"])

    def test_register_with_optional_age_and_menstrual_preference(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "profileuser",
                "password": "SecurePass123",
                "age": 29,
                "menstrual_preference": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["age"], 29)
        self.assertTrue(response.data["data"]["menstrual_preference"])

        user = User.objects.get(username="profileuser")
        self.assertEqual(user.age, 29)
        self.assertTrue(user.menstrual_preference)

    def test_register_without_optional_age_and_menstrual_preference(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "minimalprofileuser",
                "password": "SecurePass123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data["data"]["age"])
        self.assertIsNone(response.data["data"]["menstrual_preference"])

    def test_register_rejects_negative_age(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "negativeageuser",
                "password": "SecurePass123",
                "age": -1,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("age", response.data["message"])

    def test_register_blank_gender_is_normalized_to_null(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "blankgenderuser",
                "password": "SecurePass123",
                "gender": "",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data["data"]["gender"])
        self.assertIsNone(User.objects.get(username="blankgenderuser").gender)


class LoginTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.login_url = reverse("login")

    def test_login_returns_gender_age_and_menstrual_preference(self):
        User.objects.create_user(
            username="loginprofileuser",
            password="SecurePass123",
            gender="F",
            age=27,
            menstrual_preference=True,
        )

        response = self.client.post(
            self.login_url,
            {
                "username": "loginprofileuser",
                "password": "SecurePass123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data["data"])
        self.assertEqual(response.data["data"]["gender"], "F")
        self.assertIsNone(response.data["data"]["custom_gender"])
        self.assertEqual(response.data["data"]["age"], 27)
        self.assertTrue(response.data["data"]["menstrual_preference"])

    def test_login_returns_custom_gender_when_gender_is_other(self):
        User.objects.create_user(
            username="logincustomgenderuser",
            password="SecurePass123",
            gender="O",
            custom_gender="Non-binary",
        )

        response = self.client.post(
            self.login_url,
            {
                "username": "logincustomgenderuser",
                "password": "SecurePass123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["gender"], "O")
        self.assertEqual(response.data["data"]["custom_gender"], "Non-binary")


class ProfileViewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="profileedituser",
            password="TestPass123!",
        )
        self.client.force_authenticate(user=self.user)
        self.url = reverse("profile-detail")

    def test_get_profile_details(self):
        self.user.age = 31
        self.user.menstrual_preference = True
        self.user.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["age"], 31)
        self.assertTrue(response.data["data"]["menstrual_preference"])

    def test_put_can_update_age_and_menstrual_preference(self):
        response = self.client.put(
            self.url,
            {"age": 29, "menstrual_preference": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.age, 29)
        self.assertFalse(self.user.menstrual_preference)

    def test_put_can_clear_age_and_menstrual_preference(self):
        self.user.age = 40
        self.user.menstrual_preference = True
        self.user.save()

        response = self.client.put(
            self.url,
            {"age": None, "menstrual_preference": None},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertIsNone(self.user.age)
        self.assertIsNone(self.user.menstrual_preference)

    def test_put_rejects_negative_age(self):
        response = self.client.put(
            self.url,
            {"age": -5},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("age", response.data["message"])

    def test_profile_view_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class GenderViewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="genderuser",
            password="TestPass123!",
        )
        self.client.force_authenticate(user=self.user)
        self.url = reverse("gender-detail")

    def test_get_gender_details(self):
        self.user.gender = "O"
        self.user.custom_gender = "Non-binary"
        self.user.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["gender"], "O")
        self.assertEqual(response.data["data"]["custom_gender"], "Non-binary")

    def test_put_can_set_other_and_custom_gender(self):
        response = self.client.put(
            self.url,
            {"gender": "O", "custom_gender": "Genderqueer"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.gender, "O")
        self.assertEqual(self.user.custom_gender, "Genderqueer")

    def test_put_can_edit_custom_gender(self):
        self.user.gender = "O"
        self.user.custom_gender = "Non-binary"
        self.user.save()

        response = self.client.put(
            self.url,
            {"custom_gender": "Agender"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.custom_gender, "Agender")

    def test_put_rejects_custom_gender_for_non_other(self):
        response = self.client.put(
            self.url,
            {"gender": "F", "custom_gender": "Genderfluid"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("custom_gender", response.data["message"])

    def test_put_switching_away_from_other_clears_custom_gender(self):
        self.user.gender = "O"
        self.user.custom_gender = "Non-binary"
        self.user.save()

        response = self.client.put(
            self.url,
            {"gender": "P"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.gender, "P")
        self.assertIsNone(self.user.custom_gender)

    def test_delete_clears_custom_gender_only(self):
        self.user.gender = "O"
        self.user.custom_gender = "Non-binary"
        self.user.save()

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.gender, "O")
        self.assertIsNone(self.user.custom_gender)

    def test_gender_view_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class EmergencyContactTestCase(TestCase):
    """Base test class with common setup for emergency contact tests."""

    def setUp(self):
        """Create two users and an API client for testing."""
        self.client = APIClient()

        # User 1 — primary test user
        self.user1 = User.objects.create_user(
            username='testuser1', password='TestPass123!'
        )
        # User 2 — for row-level security tests
        self.user2 = User.objects.create_user(
            username='testuser2', password='TestPass456!'
        )

        # Authenticate as user1 by default
        self.client.force_authenticate(user=self.user1)

        # URLs
        self.list_url = reverse('emergency-contact-list')

    def create_contact(self, user=None, name='Rahul', phone='+919876543210', relationship='Brother'):
        """Helper to create a contact directly via the model."""
        return EmergencyContact.objects.create(
            user=user or self.user1,
            name=name,
            phone_number=phone,
            relationship=relationship
        )

    def detail_url(self, contact_id):
        return reverse('emergency-contact-detail', kwargs={'contact_id': contact_id})


# ─────────────────────────────────────────────────────────────
# 1. Authentication Tests
# ─────────────────────────────────────────────────────────────
class AuthenticationTests(EmergencyContactTestCase):
    """Ensure unauthenticated users cannot access emergency contacts."""

    def test_list_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(self.list_url, {'name': 'Test', 'phone_number': '+919876543210'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_requires_auth(self):
        contact = self.create_contact()
        self.client.force_authenticate(user=None)
        response = self.client.put(self.detail_url(contact.id), {'name': 'Updated'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_requires_auth(self):
        contact = self.create_contact()
        self.client.force_authenticate(user=None)
        response = self.client.delete(self.detail_url(contact.id))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


# ─────────────────────────────────────────────────────────────
# 2. CREATE (POST) Tests
# ─────────────────────────────────────────────────────────────
class CreateContactTests(EmergencyContactTestCase):
    """Test creating emergency contacts via POST /account/emergency-contacts/."""

    def test_create_contact_success(self):
        data = {'name': 'Rahul', 'phone_number': '+919876543210', 'relationship': 'Brother'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['status'])
        self.assertEqual(response.data['data']['name'], 'Rahul')
        self.assertEqual(EmergencyContact.objects.filter(user=self.user1).count(), 1)

    def test_create_contact_without_relationship(self):
        """Relationship is optional."""
        data = {'name': 'Priya', 'phone_number': '+919876543210'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data['data'].get('relationship') or None)

    def test_create_contact_missing_name(self):
        data = {'phone_number': '+919876543210'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['status'])

    def test_create_contact_missing_phone(self):
        data = {'name': 'Rahul'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_contact_invalid_phone(self):
        data = {'name': 'Rahul', 'phone_number': 'not-a-phone'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_contact_phone_too_short(self):
        data = {'name': 'Rahul', 'phone_number': '12345'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_max_4_contacts(self):
        """Should allow up to 4 contacts."""
        for i in range(4):
            data = {'name': f'Contact {i+1}', 'phone_number': f'+91987654321{i}'}
            response = self.client.post(self.list_url, data)
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EmergencyContact.objects.filter(user=self.user1).count(), 4)

    def test_create_5th_contact_rejected(self):
        """5th contact should be rejected."""
        for i in range(4):
            self.create_contact(name=f'Contact {i+1}', phone=f'+91987654321{i}')

        data = {'name': 'Contact 5', 'phone_number': '+919876543215'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(EmergencyContact.objects.filter(user=self.user1).count(), 4)

    def test_contact_id_is_integer(self):
        """Verify the ID returned is an integer, not UUID."""
        data = {'name': 'Rahul', 'phone_number': '+919876543210'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsInstance(response.data['data']['id'], int)


# ─────────────────────────────────────────────────────────────
# 3. LIST (GET) Tests
# ─────────────────────────────────────────────────────────────
class ListContactTests(EmergencyContactTestCase):
    """Test listing emergency contacts via GET /account/emergency-contacts/."""

    def test_list_empty(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['status'])
        self.assertEqual(response.data['data']['total_contacts'], 0)
        self.assertEqual(response.data['data']['max_contacts'], 4)
        self.assertEqual(response.data['data']['contacts'], [])

    def test_list_with_contacts(self):
        self.create_contact(name='Contact 1', phone='+919876543210')
        self.create_contact(name='Contact 2', phone='+919876543211')
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['total_contacts'], 2)
        self.assertEqual(len(response.data['data']['contacts']), 2)

    def test_list_only_own_contacts(self):
        """User1 should NOT see user2's contacts."""
        self.create_contact(user=self.user1, name='User1 Contact')
        self.create_contact(user=self.user2, name='User2 Contact')

        response = self.client.get(self.list_url)
        self.assertEqual(response.data['data']['total_contacts'], 1)
        self.assertEqual(response.data['data']['contacts'][0]['name'], 'User1 Contact')

    def test_list_response_fields(self):
        """Verify all expected fields are in the response."""
        self.create_contact()
        response = self.client.get(self.list_url)
        contact = response.data['data']['contacts'][0]
        expected_fields = {'id', 'name', 'phone_number', 'relationship', 'created_at', 'updated_at'}
        self.assertEqual(set(contact.keys()), expected_fields)


# ─────────────────────────────────────────────────────────────
# 4. UPDATE (PUT) Tests
# ─────────────────────────────────────────────────────────────
class UpdateContactTests(EmergencyContactTestCase):
    """Test updating emergency contacts via PUT /account/emergency-contacts/<id>/."""

    def test_update_name(self):
        contact = self.create_contact(name='Old Name')
        response = self.client.put(self.detail_url(contact.id), {'name': 'New Name'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['status'])
        self.assertEqual(response.data['data']['name'], 'New Name')

    def test_update_phone(self):
        contact = self.create_contact(phone='+919876543210')
        response = self.client.put(self.detail_url(contact.id), {'phone_number': '+919876543299'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['phone_number'], '+919876543299')

    def test_update_relationship(self):
        contact = self.create_contact(relationship='Brother')
        response = self.client.put(self.detail_url(contact.id), {'relationship': 'Friend'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['relationship'], 'Friend')

    def test_partial_update(self):
        """PUT with partial data should work (partial=True in view)."""
        contact = self.create_contact(name='Rahul', phone='+919876543210')
        response = self.client.put(self.detail_url(contact.id), {'name': 'Updated Name'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Phone should remain unchanged
        self.assertEqual(response.data['data']['phone_number'], '+919876543210')

    def test_update_with_invalid_phone(self):
        contact = self.create_contact()
        response = self.client.put(self.detail_url(contact.id), {'phone_number': 'invalid'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_nonexistent_contact(self):
        response = self.client.put(self.detail_url(99999), {'name': 'Ghost'})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


# ─────────────────────────────────────────────────────────────
# 5. DELETE Tests
# ─────────────────────────────────────────────────────────────
class DeleteContactTests(EmergencyContactTestCase):
    """Test deleting emergency contacts via DELETE /account/emergency-contacts/<id>/."""

    def test_delete_contact(self):
        contact = self.create_contact()
        response = self.client.delete(self.detail_url(contact.id))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EmergencyContact.objects.filter(user=self.user1).count(), 0)

    def test_delete_nonexistent_contact(self):
        response = self.client.delete(self.detail_url(99999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_then_can_add_new(self):
        """After deleting, user should be able to add again within limit."""
        contacts = [self.create_contact(name=f'C{i}', phone=f'+91987654321{i}') for i in range(4)]
        self.client.delete(self.detail_url(contacts[0].id))

        data = {'name': 'New Contact', 'phone_number': '+919876543219'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


# ─────────────────────────────────────────────────────────────
# 6. Row-Level Security Tests
# ─────────────────────────────────────────────────────────────
class RowLevelSecurityTests(EmergencyContactTestCase):
    """Ensure users cannot access/modify other users' contacts."""

    def test_cannot_update_other_users_contact(self):
        """User1 should NOT be able to update user2's contact."""
        contact = self.create_contact(user=self.user2, name='User2 Contact')
        response = self.client.put(self.detail_url(contact.id), {'name': 'Hacked'})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        # Verify the contact was NOT changed
        contact.refresh_from_db()
        self.assertEqual(contact.name, 'User2 Contact')

    def test_cannot_delete_other_users_contact(self):
        """User1 should NOT be able to delete user2's contact."""
        contact = self.create_contact(user=self.user2)
        response = self.client.delete(self.detail_url(contact.id))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(EmergencyContact.objects.filter(id=contact.id).exists())

    def test_user2_contacts_isolated(self):
        """Each user has independent contact limits."""
        # User1 has 4 contacts
        for i in range(4):
            self.create_contact(user=self.user1, name=f'U1 C{i}', phone=f'+91987654321{i}')

        # User2 should still be able to add contacts
        self.client.force_authenticate(user=self.user2)
        data = {'name': 'U2 Contact', 'phone_number': '+919876543215'}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


# ─────────────────────────────────────────────────────────────
# 7. Model Tests
# ─────────────────────────────────────────────────────────────
class EmergencyContactModelTests(EmergencyContactTestCase):
    """Test the EmergencyContact model directly."""

    def test_str_representation(self):
        contact = self.create_contact(name='Rahul', phone='+919876543210')
        self.assertEqual(str(contact), 'Rahul (+919876543210) - testuser1')

    def test_auto_timestamps(self):
        contact = self.create_contact()
        self.assertIsNotNone(contact.created_at)
        self.assertIsNotNone(contact.updated_at)

    def test_cascade_delete(self):
        """Deleting a user should delete all their contacts."""
        self.create_contact(user=self.user1, name='C1')
        self.create_contact(user=self.user1, name='C2')
        user1_id = self.user1.id
        self.assertEqual(EmergencyContact.objects.filter(user_id=user1_id).count(), 2)

        self.user1.delete()
        self.assertEqual(EmergencyContact.objects.filter(user_id=user1_id).count(), 0)

    def test_ordering_by_created_at(self):
        c1 = self.create_contact(name='First', phone='+919876543210')
        c2 = self.create_contact(name='Second', phone='+919876543211')
        contacts = list(EmergencyContact.objects.filter(user=self.user1))
        self.assertEqual(contacts[0].name, 'First')
        self.assertEqual(contacts[1].name, 'Second')


# =====================================================================
# Emergency Messages API Tests
# =====================================================================


class EmergencyMessageTestCase(TestCase):
    """Base test class with common setup for emergency message tests."""

    def setUp(self):
        self.client = APIClient()

        self.user1 = User.objects.create_user(
            username="emmsg_user1", password="TestPass123!"
        )
        self.user2 = User.objects.create_user(
            username="emmsg_user2", password="TestPass456!"
        )

        self.client.force_authenticate(user=self.user1)
        self.list_url = reverse("emergency-message-list")

    def create_message(self, user=None, message="This is my emergency message."):
        return EmergencyMessage.objects.create(
            user=user or self.user1,
            message=message,
        )

    def detail_url(self, message_id):
        return reverse("emergency-message-detail", kwargs={"message_id": message_id})


class EmergencyMessageAuthenticationTests(EmergencyMessageTestCase):
    def test_list_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(self.list_url, {"message": "Help!"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_requires_auth(self):
        msg = self.create_message()
        self.client.force_authenticate(user=None)
        response = self.client.put(self.detail_url(msg.id), {"message": "Updated"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_requires_auth(self):
        msg = self.create_message()
        self.client.force_authenticate(user=None)
        response = self.client.delete(self.detail_url(msg.id))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class EmergencyMessageCreateTests(EmergencyMessageTestCase):
    def test_create_message_success(self):
        response = self.client.post(self.list_url, {"message": "Call my family."})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["status"])
        self.assertEqual(response.data["data"]["message"], "Call my family.")
        self.assertEqual(EmergencyMessage.objects.filter(user=self.user1).count(), 1)

    def test_create_message_missing_message(self):
        response = self.client.post(self.list_url, {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["status"])

    def test_create_max_5_messages(self):
        for i in range(5):
            response = self.client.post(self.list_url, {"message": f"Msg {i+1}"})
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EmergencyMessage.objects.filter(user=self.user1).count(), 5)

    def test_create_6th_message_rejected(self):
        for i in range(5):
            self.create_message(message=f"Existing {i+1}")

        response = self.client.post(self.list_url, {"message": "Too many"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(EmergencyMessage.objects.filter(user=self.user1).count(), 5)

    def test_message_id_is_integer(self):
        response = self.client.post(self.list_url, {"message": "Id type check"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsInstance(response.data["data"]["id"], int)


class EmergencyMessageListTests(EmergencyMessageTestCase):
    def test_list_empty(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["status"])
        self.assertEqual(response.data["data"]["total_messages"], 0)
        self.assertEqual(response.data["data"]["max_messages"], 5)
        self.assertEqual(response.data["data"]["messages"], [])

    def test_list_with_messages(self):
        self.create_message(message="Msg 1")
        self.create_message(message="Msg 2")
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["total_messages"], 2)
        self.assertEqual(len(response.data["data"]["messages"]), 2)

    def test_list_only_own_messages(self):
        self.create_message(user=self.user1, message="User1 Msg")
        self.create_message(user=self.user2, message="User2 Msg")
        response = self.client.get(self.list_url)
        self.assertEqual(response.data["data"]["total_messages"], 1)
        self.assertEqual(response.data["data"]["messages"][0]["message"], "User1 Msg")

    def test_list_response_fields(self):
        self.create_message()
        response = self.client.get(self.list_url)
        msg = response.data["data"]["messages"][0]
        expected_fields = {"id", "message", "created_at", "updated_at"}
        self.assertEqual(set(msg.keys()), expected_fields)


class EmergencyMessageUpdateTests(EmergencyMessageTestCase):
    def test_update_message(self):
        msg = self.create_message(message="Old")
        response = self.client.put(self.detail_url(msg.id), {"message": "New"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["status"])
        self.assertEqual(response.data["data"]["message"], "New")

    def test_partial_update(self):
        msg = self.create_message(message="Keep")
        response = self.client.put(self.detail_url(msg.id), {"message": "Changed"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["message"], "Changed")

    def test_update_nonexistent_message(self):
        response = self.client.put(self.detail_url(99999), {"message": "Ghost"})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class EmergencyMessageDeleteTests(EmergencyMessageTestCase):
    def test_delete_message(self):
        msg = self.create_message()
        response = self.client.delete(self.detail_url(msg.id))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(EmergencyMessage.objects.filter(user=self.user1).count(), 0)

    def test_delete_nonexistent_message(self):
        response = self.client.delete(self.detail_url(99999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_then_can_add_new(self):
        messages = [self.create_message(message=f"M{i}") for i in range(5)]
        self.client.delete(self.detail_url(messages[0].id))

        response = self.client.post(self.list_url, {"message": "New after delete"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class EmergencyMessageRowLevelSecurityTests(EmergencyMessageTestCase):
    def test_cannot_update_other_users_message(self):
        msg = self.create_message(user=self.user2, message="User2 secret")
        response = self.client.put(self.detail_url(msg.id), {"message": "Hacked"})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        msg.refresh_from_db()
        self.assertEqual(msg.message, "User2 secret")

    def test_cannot_delete_other_users_message(self):
        msg = self.create_message(user=self.user2, message="User2 msg")
        response = self.client.delete(self.detail_url(msg.id))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(EmergencyMessage.objects.filter(id=msg.id).exists())

    def test_user2_limits_isolated(self):
        for i in range(5):
            self.create_message(user=self.user1, message=f"U1 {i}")

        self.client.force_authenticate(user=self.user2)
        response = self.client.post(self.list_url, {"message": "U2 first"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class EmergencyMessageModelTests(EmergencyMessageTestCase):
    def test_str_representation(self):
        msg = self.create_message(message="Help me please")
        self.assertIn("EmergencyMessage(", str(msg))

    def test_auto_timestamps(self):
        msg = self.create_message()
        self.assertIsNotNone(msg.created_at)
        self.assertIsNotNone(msg.updated_at)

    def test_cascade_delete(self):
        self.create_message(user=self.user1, message="M1")
        self.create_message(user=self.user1, message="M2")
        user1_id = self.user1.id
        self.assertEqual(EmergencyMessage.objects.filter(user_id=user1_id).count(), 2)

        self.user1.delete()
        self.assertEqual(EmergencyMessage.objects.filter(user_id=user1_id).count(), 0)

    def test_ordering_by_created_at(self):
        self.create_message(message="First")
        self.create_message(message="Second")
        messages = list(EmergencyMessage.objects.filter(user=self.user1))
        self.assertEqual(messages[0].message, "First")
        self.assertEqual(messages[1].message, "Second")

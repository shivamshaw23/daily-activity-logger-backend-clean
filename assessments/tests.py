import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    Assessment,
    AssessmentCompletion,
    AssessmentQuestion,
    AssessmentResponse,
    AnswerOption,
)
from .serializers import SubmitResponseSerializer


class AssessmentFrequencyProgressTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username="freq_user",
            password="freq_pass_123",
        )
        self.other_user = get_user_model().objects.create_user(
            username="freq_other_user",
            password="freq_pass_456",
        )
        self.client.force_authenticate(user=self.user)

        self.assessment = Assessment.objects.create(
            name="PHQ-9 Frequency Test",
            description="Frequency test assessment",
            frequency="weekly",
        )

        self.questions = []
        for i in range(1, 4):
            question = AssessmentQuestion.objects.create(
                assessment=self.assessment,
                question_text=f"Question {i}",
                question_type="single_choice",
            )
            AnswerOption.objects.create(
                question=question,
                option_text="Option A",
                score=1,
            )
            AnswerOption.objects.create(
                question=question,
                option_text="Option B",
                score=2,
            )
            self.questions.append(question)

    def _submit(self, order, answer_text="Option A"):
        return self.client.post(
            "/api/assessments/submit/",
            {
                "assessment_id": self.assessment.id,
                "order": order,
                "answer_text": answer_text,
            },
            format="json",
        )

    def test_weekly_allows_partial_progress_before_completion(self):
        response_1 = self._submit(order=1)
        response_2 = self._submit(order=2)

        self.assertEqual(response_1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response_2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            AssessmentCompletion.objects.filter(
                user=self.user,
                assessment=self.assessment,
            ).count(),
            0,
        )

    def test_weekly_blocks_only_after_full_completion(self):
        self.assertEqual(self._submit(order=1).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self._submit(order=2).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self._submit(order=3).status_code, status.HTTP_201_CREATED)

        self.assertEqual(
            AssessmentCompletion.objects.filter(
                user=self.user,
                assessment=self.assessment,
            ).count(),
            1,
        )

        blocked = self._submit(order=1)
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("weekly assessment", str(blocked.data).lower())

    def test_weekly_unlocks_after_frequency_window(self):
        self.assertEqual(self._submit(order=1).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self._submit(order=2).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self._submit(order=3).status_code, status.HTTP_201_CREATED)

        old_time = timezone.now() - datetime.timedelta(days=8)
        AssessmentCompletion.objects.filter(
            user=self.user,
            assessment=self.assessment,
        ).update(completed_at=old_time)
        AssessmentResponse.objects.filter(
            user=self.user,
            question__assessment=self.assessment,
        ).update(created_at=old_time)

        reopened = self._submit(order=1)
        self.assertEqual(reopened.status_code, status.HTTP_201_CREATED)

    def test_partial_cycle_rolls_over_after_frequency_window(self):
        assessment = Assessment.objects.create(
            name="Daily Partial Rollover Test",
            description="Partial attempts should reopen after window",
            frequency="daily",
        )
        question_1 = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text="Q1",
            question_type="single_choice",
        )
        question_2 = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text="Q2",
            question_type="single_choice",
        )
        for q in (question_1, question_2):
            AnswerOption.objects.create(question=q, option_text="A", score=1)

        first = self.client.post(
            "/api/assessments/submit/",
            {
                "assessment_id": assessment.id,
                "order": question_1.order,
                "answer_text": "A",
            },
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            AssessmentCompletion.objects.filter(
                user=self.user,
                assessment=assessment,
            ).count(),
            0,
        )

        old_time = timezone.now() - datetime.timedelta(days=2)
        AssessmentResponse.objects.filter(
            user=self.user,
            question__assessment=assessment,
        ).update(created_at=old_time)

        reopened = self.client.post(
            "/api/assessments/submit/",
            {
                "assessment_id": assessment.id,
                "order": question_1.order,
                "answer_text": "A",
            },
            format="json",
        )
        self.assertEqual(reopened.status_code, status.HTTP_201_CREATED)

    def test_admin_deleting_latest_cycle_response_reopens_submission(self):
        assessment = Assessment.objects.create(
            name="Weekly Delete Reopen Test",
            description="Delete response should reopen submit",
            frequency="weekly",
        )
        question = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text="How are you?",
            question_type="single_choice",
        )
        AnswerOption.objects.create(question=question, option_text="Yes", score=1)

        def submit():
            return self.client.post(
                "/api/assessments/submit/",
                {
                    "assessment_id": assessment.id,
                    "order": question.order,
                    "answer_text": "Yes",
                },
                format="json",
            )

        first = submit()
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            AssessmentCompletion.objects.filter(
                user=self.user,
                assessment=assessment,
            ).count(),
            1,
        )

        old_time = timezone.now() - datetime.timedelta(days=8)
        AssessmentCompletion.objects.filter(
            user=self.user,
            assessment=assessment,
        ).update(completed_at=old_time)
        AssessmentResponse.objects.filter(
            user=self.user,
            question__assessment=assessment,
        ).update(created_at=old_time)

        second = submit()
        self.assertEqual(second.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            AssessmentCompletion.objects.filter(
                user=self.user,
                assessment=assessment,
            ).count(),
            2,
        )

        latest_response = AssessmentResponse.objects.filter(
            user=self.user,
            question__assessment=assessment,
        ).order_by("-created_at").first()
        self.assertIsNotNone(latest_response)

        # Simulate admin-side delete (queryset delete path).
        AssessmentResponse.objects.filter(id=latest_response.id).delete()

        self.assertEqual(
            AssessmentCompletion.objects.filter(
                user=self.user,
                assessment=assessment,
            ).count(),
            1,
        )

        reopened = submit()
        self.assertEqual(reopened.status_code, status.HTTP_201_CREATED)

    def test_new_question_added_after_completion_can_be_answered_in_lock_window(self):
        assessment = Assessment.objects.create(
            name="Weekly Dynamic Question Test",
            description="Admin adds question after completion",
            frequency="weekly",
        )

        q1 = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text="Initial Q1",
            question_type="single_choice",
        )
        q2 = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text="Initial Q2",
            question_type="single_choice",
        )
        for q in (q1, q2):
            AnswerOption.objects.create(question=q, option_text="Yes", score=1)

        # User completes the initial 2-question assessment.
        done_1 = self.client.post(
            "/api/assessments/submit/",
            {"assessment_id": assessment.id, "order": q1.order, "answer_text": "Yes"},
            format="json",
        )
        done_2 = self.client.post(
            "/api/assessments/submit/",
            {"assessment_id": assessment.id, "order": q2.order, "answer_text": "Yes"},
            format="json",
        )
        self.assertEqual(done_1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(done_2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            AssessmentCompletion.objects.filter(user=self.user, assessment=assessment).count(),
            1,
        )

        # Admin adds one new question after completion.
        q3 = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text="Added later Q3",
            question_type="single_choice",
        )
        AnswerOption.objects.create(question=q3, option_text="Yes", score=1)

        # User should be able to answer this newly added question immediately.
        submit_new = self.client.post(
            "/api/assessments/submit/",
            {"assessment_id": assessment.id, "order": q3.order, "answer_text": "Yes"},
            format="json",
        )
        self.assertEqual(submit_new.status_code, status.HTTP_201_CREATED)

    def test_resubmitting_same_question_requires_update_endpoint(self):
        first = self._submit(order=1, answer_text="Option A")
        second = self._submit(order=1, answer_text="Option B")

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("update response endpoint", str(second.data).lower())

        responses = AssessmentResponse.objects.filter(
            user=self.user,
            question__assessment=self.assessment,
            question__order=1,
        )
        self.assertEqual(responses.count(), 1)
        self.assertEqual(responses.first().answer_text, "Option A")
        self.assertEqual(responses.first().score, 1)

    def test_submit_rechecks_rules_during_save_to_prevent_stale_duplicate(self):
        from rest_framework.test import APIRequestFactory

        payload = {
            "assessment_id": self.assessment.id,
            "order": 1,
            "answer_text": "Option A",
        }
        req_factory = APIRequestFactory()
        request = req_factory.post("/api/assessments/submit/", payload, format="json")
        request.user = self.user

        serializer = SubmitResponseSerializer(
            data=payload,
            context={"request": request},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

        question = AssessmentQuestion.objects.get(
            assessment=self.assessment,
            order=1,
        )
        AssessmentResponse.objects.create(
            user=self.user,
            question=question,
            answer_text="Option A",
            score=1,
        )

        with self.assertRaises(drf_serializers.ValidationError):
            serializer.save()

        self.assertEqual(
            AssessmentResponse.objects.filter(
                user=self.user,
                question=question,
            ).count(),
            1,
        )

    def test_single_choice_submit_rejects_invalid_option(self):
        invalid = self._submit(order=1, answer_text="Not In Options")

        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("invalid answer option", str(invalid.data).lower())
        self.assertEqual(
            AssessmentResponse.objects.filter(
                user=self.user,
                question__assessment=self.assessment,
                question__order=1,
            ).count(),
            0,
        )

    def test_user_can_update_own_response_by_id(self):
        created = self._submit(order=1, answer_text="Option A")
        response_id = created.data["id"]

        updated = self.client.put(
            f"/api/assessments/responses/{response_id}/",
            {"answer_text": "Option B"},
            format="json",
        )

        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["id"], response_id)
        self.assertEqual(updated.data["answer_text"], "Option B")
        self.assertEqual(updated.data["score"], 2)

    def test_user_cannot_update_other_users_response(self):
        created = self._submit(order=1, answer_text="Option A")
        response_id = created.data["id"]

        self.client.force_authenticate(user=self.other_user)
        forbidden = self.client.put(
            f"/api/assessments/responses/{response_id}/",
            {"answer_text": "Option B"},
            format="json",
        )

        self.assertEqual(forbidden.status_code, status.HTTP_404_NOT_FOUND)

    def test_single_choice_update_rejects_invalid_option(self):
        created = self._submit(order=1, answer_text="Option A")
        response_id = created.data["id"]

        invalid = self.client.put(
            f"/api/assessments/responses/{response_id}/",
            {"answer_text": "Not In Options"},
            format="json",
        )

        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("invalid answer option", str(invalid.data).lower())


class AssessmentFrequencyVariantTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username="variant_user",
            password="variant_pass_123",
        )
        self.client.force_authenticate(user=self.user)

    def _create_one_question_assessment(self, name, frequency):
        assessment = Assessment.objects.create(
            name=name,
            description=f"{frequency} test",
            frequency=frequency,
        )
        question = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text=f"{name} question",
            question_type="single_choice",
        )
        AnswerOption.objects.create(question=question, option_text="A", score=1)
        AnswerOption.objects.create(question=question, option_text="B", score=2)
        return assessment, question

    def _submit(self, assessment_id, order, answer_text):
        return self.client.post(
            "/api/assessments/submit/",
            {
                "assessment_id": assessment_id,
                "order": order,
                "answer_text": answer_text,
            },
            format="json",
        )

    def _age_last_completion_and_responses(self, assessment, days):
        old_time = timezone.now() - datetime.timedelta(days=days)
        AssessmentCompletion.objects.filter(
            user=self.user,
            assessment=assessment,
        ).update(completed_at=old_time)
        AssessmentResponse.objects.filter(
            user=self.user,
            question__assessment=assessment,
        ).update(created_at=old_time)

    def test_update_blocks_old_responses_by_frequency_window(self):
        cases = [
            ("daily", 2),
            ("weekly", 8),
            ("biweekly", 15),
        ]

        for frequency, age_days in cases:
            assessment, question = self._create_one_question_assessment(
                f"Update Gate {frequency}",
                frequency,
            )
            created = self._submit(assessment.id, question.order, "A")
            self.assertEqual(created.status_code, status.HTTP_201_CREATED)

            response_id = created.data["id"]
            self._age_last_completion_and_responses(assessment, days=age_days)

            blocked = self.client.put(
                f"/api/assessments/responses/{response_id}/",
                {"answer_text": "B"},
                format="json",
            )
            self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("current", str(blocked.data).lower())

    def test_daily_frequency_blocks_then_unlocks(self):
        assessment, question = self._create_one_question_assessment(
            "Daily Check",
            "daily",
        )
        first = self._submit(assessment.id, question.order, "A")
        blocked = self._submit(assessment.id, question.order, "A")

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("daily assessment", str(blocked.data).lower())
        self.assertIn("hour(s)", str(blocked.data).lower())
        self.assertIn("minute(s)", str(blocked.data).lower())

        self._age_last_completion_and_responses(assessment, days=2)
        reopened = self._submit(assessment.id, question.order, "B")
        self.assertEqual(reopened.status_code, status.HTTP_201_CREATED)

    def test_biweekly_frequency_blocks_then_unlocks(self):
        assessment, question = self._create_one_question_assessment(
            "Biweekly Check",
            "biweekly",
        )
        first = self._submit(assessment.id, question.order, "A")
        blocked = self._submit(assessment.id, question.order, "A")

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("bi-weekly", str(blocked.data).lower())

        self._age_last_completion_and_responses(assessment, days=15)
        reopened = self._submit(assessment.id, question.order, "B")
        self.assertEqual(reopened.status_code, status.HTTP_201_CREATED)

    def test_random_frequency_allows_multiple_posts(self):
        assessment, question = self._create_one_question_assessment(
            "Random Check",
            "random",
        )
        first = self._submit(assessment.id, question.order, "A")
        second = self._submit(assessment.id, question.order, "B")

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            AssessmentResponse.objects.filter(
                user=self.user,
                question__assessment=assessment,
            ).count(),
            2,
        )
        self.assertEqual(
            AssessmentCompletion.objects.filter(
                user=self.user,
                assessment=assessment,
            ).count(),
            0,
        )

    def test_assessment_list_and_question_detail_endpoints(self):
        assessment, question = self._create_one_question_assessment(
            "Endpoint Check",
            "weekly",
        )
        listed = self.client.get("/api/assessments/")
        detail = self.client.get(
            f"/api/assessments/{assessment.id}/questions/{question.order}/"
        )

        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertIn("frequency", listed.data[0])
        self.assertIn("options", detail.data)


class AssessmentAdminEndpointSafetyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_user = get_user_model().objects.create_superuser(
            username="assessment_admin",
            password="admin_pass_123",
            email="assessment_admin@example.com",
        )
        self.client.force_authenticate(user=self.admin_user)

    def test_admin_question_put_delete_without_id_returns_400(self):
        put_response = self.client.put(
            "/api/assessments/admin/questions/",
            {"question_text": "Updated"},
            format="json",
        )
        delete_response = self.client.delete("/api/assessments/admin/questions/")

        self.assertEqual(put_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(delete_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("id is required", str(put_response.data).lower())
        self.assertIn("id is required", str(delete_response.data).lower())

    def test_admin_option_put_delete_without_id_returns_400(self):
        put_response = self.client.put(
            "/api/assessments/admin/options/",
            {"option_text": "Updated"},
            format="json",
        )
        delete_response = self.client.delete("/api/assessments/admin/options/")

        self.assertEqual(put_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(delete_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("id is required", str(put_response.data).lower())
        self.assertIn("id is required", str(delete_response.data).lower())

from datetime import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from questions.models import Question, Section
from responses.models import UserResponse
from tracker.models import DailyRecord


class UserResponseAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username='response-user',
            password='TestPass123!',
        )
        self.client.force_authenticate(user=self.user)

        self.section = Section.objects.create(name='Sleep')
        self.question = Question.objects.create(
            section=self.section,
            text='How did you sleep?',
            response_type='text',
        )

    def test_save_response_includes_daily_record_date_as_response_date(self):
        daily_record = DailyRecord.objects.create(
            user=self.user,
            date='2026-04-01',
        )

        response = self.client.put(
            reverse('save-response'),
            {
                'daily_record_id': str(daily_record.daily_record_id),
                'question_id': self.question.id,
                'answer': 'Slept well',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['response']['response_date'], '2026-04-01')
        self.assertIn('timestamp', response.data['response'])

    def test_fetch_all_responses_by_question_returns_response_date_per_item(self):
        first_record = DailyRecord.objects.create(
            user=self.user,
            date='2026-04-01',
        )
        second_record = DailyRecord.objects.create(
            user=self.user,
            date='2026-04-13',
        )

        first_response = UserResponse.objects.create(
            daily_record=first_record,
            question=self.question,
            answer='Old entry',
        )
        second_response = UserResponse.objects.create(
            daily_record=second_record,
            question=self.question,
            answer='New entry',
        )

        UserResponse.objects.filter(id=first_response.id).update(
            timestamp=timezone.make_aware(datetime(2026, 4, 13, 9, 30, 0)),
        )
        UserResponse.objects.filter(id=second_response.id).update(
            timestamp=timezone.make_aware(datetime(2026, 4, 13, 10, 30, 0)),
        )

        response = self.client.get(
            reverse(
                'fetch-all-responses-by-question',
                kwargs={'question_id': self.question.id},
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['response_count'], 2)

        responses_by_answer = {
            item['answer']: item for item in response.data['responses']
        }
        self.assertEqual(
            responses_by_answer['Old entry']['response_date'],
            '2026-04-01',
        )
        self.assertTrue(
            responses_by_answer['Old entry']['timestamp'].startswith('2026-04-13')
        )
        self.assertEqual(
            responses_by_answer['New entry']['response_date'],
            '2026-04-13',
        )

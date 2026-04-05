from datetime import timedelta

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from tracker.models import DailyRecord, ScoreSection, SectionScore
from tracker.scoring import save_section_score


class SectionScoreAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='score-user',
            password='TestPass123!',
        )
        self.other_user = User.objects.create_user(
            username='other-score-user',
            password='TestPass456!',
        )
        self.client.force_authenticate(user=self.user)

        self.sleep = ScoreSection.objects.create(
            name='sleep',
            required_for_consistency=True,
        )
        self.digital = ScoreSection.objects.create(
            name='digital',
            required_for_consistency=True,
        )
        self.notes = ScoreSection.objects.create(
            name='notes',
            required_for_consistency=False,
        )

        self.list_url = reverse('section-score-list-create')
        self.section_list_url = reverse('score-section-list')
        self.summary_url = reverse('section-score-summary')

    def detail_url(self, section_id, score_date):
        return reverse(
            'section-score-detail',
            kwargs={'section_id': section_id, 'score_date': score_date},
        )

    def by_date_url(self, score_date):
        return reverse('section-scores-by-date', kwargs={'score_date': score_date})

    def by_section_url(self, section_id):
        return reverse('section-scores-by-section', kwargs={'section_id': section_id})

    def average_url(self, section_id):
        return reverse('section-score-average', kwargs={'section_id': section_id})

    def save_score_directly(self, user, section, score, score_date):
        score_entry, _, summary = save_section_score(
            user=user,
            section=section,
            score=score,
            score_date=score_date,
        )
        return score_entry, summary


class SectionScoreAuthenticationTests(SectionScoreAPITestCase):
    def test_section_scores_require_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class SectionScoreCrudTests(SectionScoreAPITestCase):
    def test_create_section_score_success(self):
        response = self.client.post(
            self.list_url,
            {
                'section_id': self.sleep.id,
                'score': 8.2,
                'date': '2026-03-26',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['created'])
        self.assertEqual(response.data['score']['section_id'], self.sleep.id)
        self.assertEqual(response.data['score']['section_name'], 'sleep')
        self.assertEqual(response.data['score']['date'], '2026-03-26')
        self.assertAlmostEqual(response.data['score']['score'], 8.2)
        self.assertIn('saved_at', response.data['score'])
        self.assertAlmostEqual(response.data['summary']['wellness_score'], 8.2)
        self.assertAlmostEqual(response.data['summary']['consistency_score'], 5.0)

    def test_update_same_day_score_via_put(self):
        self.save_score_directly(self.user, self.sleep, 8.2, '2026-03-26')

        response = self.client.put(
            self.detail_url(self.sleep.id, '2026-03-26'),
            {'score': 9.1},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['created'])
        self.assertAlmostEqual(response.data['score']['score'], 9.1)
        self.assertEqual(
            SectionScore.objects.filter(
                daily_record__user=self.user,
                daily_record__date='2026-03-26',
                section=self.sleep,
            ).count(),
            1,
        )

    def test_delete_score_recalculates_summary(self):
        self.save_score_directly(self.user, self.sleep, 8.0, '2026-03-26')
        self.save_score_directly(self.user, self.digital, 6.0, '2026-03-26')

        response = self.client.delete(self.detail_url(self.digital.id, '2026-03-26'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            SectionScore.objects.filter(
                daily_record__user=self.user,
                daily_record__date='2026-03-26',
            ).count(),
            1,
        )
        self.assertAlmostEqual(response.data['summary']['wellness_score'], 8.0)
        self.assertAlmostEqual(response.data['summary']['consistency_score'], 5.0)

    def test_inactive_section_cannot_be_scored(self):
        self.sleep.is_active = False
        self.sleep.save(update_fields=['is_active'])

        response = self.client.post(
            self.list_url,
            {'section_id': self.sleep.id, 'score': 8.2, 'date': '2026-03-26'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_null_only_score_does_not_create_daily_summary(self):
        response = self.client.post(
            self.list_url,
            {
                'section_id': self.sleep.id,
                'score': None,
                'date': '2026-03-26',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data['summary'])

        summary_response = self.client.get(
            self.summary_url,
            {'start_date': '2026-03-26', 'end_date': '2026-03-26'},
        )
        self.assertEqual(summary_response.status_code, status.HTTP_200_OK)
        self.assertEqual(summary_response.data['total_days'], 0)
        self.assertEqual(summary_response.data['summaries'], [])

    def test_delete_last_score_removes_daily_summary(self):
        self.save_score_directly(self.user, self.sleep, 8.0, '2026-03-26')

        response = self.client.delete(self.detail_url(self.sleep.id, '2026-03-26'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data['summary'])

        summary_response = self.client.get(
            self.summary_url,
            {'start_date': '2026-03-26', 'end_date': '2026-03-26'},
        )
        self.assertEqual(summary_response.status_code, status.HTTP_200_OK)
        self.assertEqual(summary_response.data['total_days'], 0)
        self.assertEqual(summary_response.data['summaries'], [])


class SectionScoreQueryTests(SectionScoreAPITestCase):
    def test_fetch_scores_by_date_returns_all_scores_and_summary(self):
        self.save_score_directly(self.user, self.sleep, 8.2, '2026-03-26')
        self.save_score_directly(self.user, self.digital, 6.5, '2026-03-26')

        response = self.client.get(self.by_date_url('2026-03-26'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_scores'], 2)
        self.assertEqual(len(response.data['scores']), 2)
        self.assertAlmostEqual(response.data['summary']['wellness_score'], 7.35)
        self.assertAlmostEqual(response.data['summary']['consistency_score'], 10.0)

    def test_fetch_scores_by_section_with_date_range(self):
        self.save_score_directly(self.user, self.sleep, 8.0, '2026-03-24')
        self.save_score_directly(self.user, self.sleep, 7.0, '2026-03-25')
        self.save_score_directly(self.user, self.digital, 6.0, '2026-03-25')

        response = self.client.get(
            self.by_section_url(self.sleep.id),
            {'start_date': '2026-03-24', 'end_date': '2026-03-25'},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['section']['name'], 'sleep')
        self.assertEqual(response.data['total_scores'], 2)
        self.assertEqual(len(response.data['scores']), 2)

    def test_average_endpoint_ignores_null_scores(self):
        self.save_score_directly(self.user, self.sleep, 8.0, '2026-03-24')
        self.save_score_directly(self.user, self.sleep, None, '2026-03-25')
        self.save_score_directly(self.user, self.sleep, 6.0, '2026-03-26')

        response = self.client.get(
            self.average_url(self.sleep.id),
            {'start_date': '2026-03-24', 'end_date': '2026-03-26'},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertAlmostEqual(response.data['average_score'], 7.0)
        self.assertEqual(response.data['valid_entries'], 2)
        self.assertEqual(response.data['total_entries'], 3)
        self.assertEqual(response.data['scored_days'], 2)

    def test_summary_endpoint_returns_range_averages(self):
        self.save_score_directly(self.user, self.sleep, 8.0, '2026-03-24')
        self.save_score_directly(self.user, self.digital, 6.0, '2026-03-24')
        self.save_score_directly(self.user, self.sleep, 10.0, '2026-03-25')
        self.save_score_directly(self.user, self.digital, 8.0, '2026-03-25')

        response = self.client.get(
            self.summary_url,
            {'start_date': '2026-03-24', 'end_date': '2026-03-25'},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_days'], 2)
        self.assertAlmostEqual(response.data['average_wellness_score'], 8.0)
        self.assertAlmostEqual(response.data['average_consistency_score'], 10.0)
        self.assertEqual(len(response.data['summaries']), 2)

    def test_section_list_hides_inactive_sections_for_non_staff(self):
        self.notes.is_active = False
        self.notes.save(update_fields=['is_active'])

        response = self.client.get(self.section_list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        section_names = [section['name'] for section in response.data['sections']]
        self.assertEqual(section_names, ['digital', 'sleep'])

    def test_user_cannot_read_other_users_score(self):
        self.save_score_directly(self.other_user, self.sleep, 8.0, '2026-03-26')

        response = self.client.get(self.detail_url(self.sleep.id, '2026-03-26'))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_generic_list_rejects_invalid_section_id(self):
        response = self.client.get(self.list_url, {'section_id': 'abc'})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'Invalid section_id. Must be an integer.')

    def test_generic_list_rejects_reversed_date_range(self):
        response = self.client.get(
            self.list_url,
            {'start_date': '2026-03-30', 'end_date': '2026-03-24'},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'start_date cannot be after end_date.')

    def test_section_history_rejects_reversed_date_range(self):
        response = self.client.get(
            self.by_section_url(self.sleep.id),
            {'start_date': '2026-03-30', 'end_date': '2026-03-24'},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error'], 'start_date cannot be after end_date.')


class SectionScoreModelTests(SectionScoreAPITestCase):
    def test_save_score_creates_daily_record(self):
        self.save_score_directly(self.user, self.sleep, 8.0, '2026-03-26')

        self.assertTrue(
            DailyRecord.objects.filter(user=self.user, date='2026-03-26').exists()
        )


# ---------------------------------------------------------------------------
# Tracking Preference tests (Section → Parameter → UserGoal)
# ---------------------------------------------------------------------------

from tracker.models import TrackingParameter, TrackingSection, UserGoal, UserSectionToggle


class UserGoalTestBase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='pref-user', password='TestPass123!')
        self.other_user = User.objects.create_user(username='other-pref-user', password='TestPass456!')
        self.client.force_authenticate(user=self.user)

        UserSectionToggle.objects.all().delete()
        UserGoal.objects.all().delete()
        TrackingParameter.objects.all().delete()
        TrackingSection.objects.all().delete()

        self.sleep_sec = TrackingSection.objects.create(name='sleep')
        self.physical_sec = TrackingSection.objects.create(name='physical health')
        self.screen_sec = TrackingSection.objects.create(name='screen time')
        self.inactive_sec = TrackingSection.objects.create(name='inactive_section', is_active=False)

        self.hours_of_sleep = TrackingParameter.objects.create(section=self.sleep_sec, name='hours of sleep')
        self.steps = TrackingParameter.objects.create(section=self.physical_sec, name='steps')
        self.exercise_time = TrackingParameter.objects.create(section=self.physical_sec, name='exercise time')
        self.calories = TrackingParameter.objects.create(section=self.physical_sec, name='calories burnt')
        self.total_screen = TrackingParameter.objects.create(section=self.screen_sec, name='total screen time')
        self.social_media = TrackingParameter.objects.create(section=self.screen_sec, name='total social media time')
        self.inactive_param = TrackingParameter.objects.create(section=self.sleep_sec, name='inactive param', is_active=False)
        self.param_in_inactive_sec = TrackingParameter.objects.create(section=self.inactive_sec, name='hidden param')

        self.list_url = reverse('tracking-preference-list')
        self.bulk_url = reverse('tracking-preference-bulk')
        self.sections_url = reverse('tracking-section-list')

    def detail_url(self, preference_id):
        return reverse('tracking-preference-detail', kwargs={'preference_id': preference_id})


class UserGoalAuthTests(UserGoalTestBase):
    def test_list_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_post_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(self.list_url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_detail_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.detail_url(self.hours_of_sleep.id))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_bulk_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.put(self.bulk_url, {'goals': []}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class UserGoalCrudTests(UserGoalTestBase):
    def test_create_goal_success(self):
        response = self.client.post(
            self.list_url,
            {'preference_id': self.hours_of_sleep.id, 'goal_value': '8 hours'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['created'])
        self.assertEqual(response.data['goal']['preference_name'], 'hours of sleep')
        self.assertEqual(response.data['goal']['section_name'], 'sleep')
        self.assertEqual(response.data['goal']['goal_value'], '8 hours')
        self.assertNotIn('input_type', response.data['goal'])
        self.assertNotIn('parameter_id', response.data['goal'])
        self.assertNotIn('parameter_name', response.data['goal'])

    def test_upsert_updates_existing(self):
        self.client.post(self.list_url, {'preference_id': self.steps.id, 'goal_value': '5000'}, format='json')
        response = self.client.post(
            self.list_url,
            {'preference_id': self.steps.id, 'goal_value': '10000'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['created'])
        self.assertEqual(response.data['goal']['goal_value'], '10000')
        self.assertEqual(UserGoal.objects.filter(user=self.user, parameter=self.steps).count(), 1)

    def test_get_detail_success(self):
        UserGoal.objects.create(user=self.user, parameter=self.hours_of_sleep, goal_value='8 hr')
        response = self.client.get(self.detail_url(self.hours_of_sleep.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['goal_value'], '8 hr')

    def test_get_detail_returns_empty_goal_when_user_has_not_saved_one(self):
        response = self.client.get(self.detail_url(self.hours_of_sleep.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['preference_id'], self.hours_of_sleep.id)
        self.assertEqual(response.data['preference_name'], 'hours of sleep')
        self.assertEqual(response.data['goal_value'], '')
        self.assertIsNone(response.data['created_at'])
        self.assertIsNone(response.data['updated_at'])

    def test_get_detail_not_found(self):
        response = self.client.get(self.detail_url(9999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_creates_goal_when_user_has_not_saved_one(self):
        response = self.client.patch(
            self.detail_url(self.steps.id),
            {'goal_value': '15000'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['goal']['goal_value'], '15000')
        goal = UserGoal.objects.get(user=self.user, parameter=self.steps)
        self.assertEqual(goal.goal_value, '15000')

    def test_patch_updates_goal_value(self):
        UserGoal.objects.create(user=self.user, parameter=self.steps, goal_value='10000')
        response = self.client.patch(self.detail_url(self.steps.id), {'goal_value': '15000'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['goal']['goal_value'], '15000')

    def test_put_creates_goal_when_user_has_not_saved_one(self):
        response = self.client.put(
            self.detail_url(self.steps.id),
            {'goal_value': '10000'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['goal']['goal_value'], '10000')
        goal = UserGoal.objects.get(user=self.user, parameter=self.steps)
        self.assertEqual(goal.goal_value, '10000')

    def test_put_resets_unspecified_fields(self):
        UserGoal.objects.create(user=self.user, parameter=self.steps, goal_value='10000')
        response = self.client.put(self.detail_url(self.steps.id), {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['goal']['goal_value'], '')

    def test_delete_goal(self):
        UserGoal.objects.create(user=self.user, parameter=self.steps)
        response = self.client.delete(self.detail_url(self.steps.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(UserGoal.objects.filter(user=self.user, parameter=self.steps).exists())

        detail_response = self.client.get(self.detail_url(self.steps.id))
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data['preference_id'], self.steps.id)
        self.assertEqual(detail_response.data['goal_value'], '')
        self.assertIsNone(detail_response.data['created_at'])
        self.assertIsNone(detail_response.data['updated_at'])

    def test_delete_nonexistent_returns_404(self):
        response = self.client.delete(self.detail_url(9999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_without_saved_goal_is_noop(self):
        response = self.client.delete(self.detail_url(self.steps.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(UserGoal.objects.filter(user=self.user, parameter=self.steps).exists())

        detail_response = self.client.get(self.detail_url(self.steps.id))
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data['goal_value'], '')


class UserGoalListTests(UserGoalTestBase):
    def test_list_returns_all_active_preferences(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_goals'], 6)
        preference_names = {g['preference_name'] for g in response.data['goals']}
        self.assertEqual(preference_names, {'hours of sleep', 'steps', 'exercise time', 'calories burnt', 'total screen time', 'total social media time'})
        self.assertNotIn('input_type', response.data['goals'][0])
        self.assertNotIn('parameter_id', response.data['goals'][0])
        self.assertNotIn('parameter_name', response.data['goals'][0])
        self.assertEqual(UserGoal.objects.filter(user=self.user).count(), 0)

    def test_list_does_not_duplicate_existing_goals(self):
        UserGoal.objects.create(user=self.user, parameter=self.hours_of_sleep, goal_value='9 hr')
        response = self.client.get(self.list_url)
        self.assertEqual(response.data['total_goals'], 6)
        sleep_goal = next(g for g in response.data['goals'] if g['preference_name'] == 'hours of sleep')
        self.assertEqual(sleep_goal['goal_value'], '9 hr')
        self.assertEqual(UserGoal.objects.filter(user=self.user).count(), 1)

    def test_list_excludes_inactive_preferences(self):
        UserGoal.objects.create(user=self.user, parameter=self.inactive_param)
        response = self.client.get(self.list_url)
        preference_names = [g['preference_name'] for g in response.data['goals']]
        self.assertNotIn('inactive param', preference_names)

    def test_list_excludes_preferences_in_inactive_sections(self):
        UserGoal.objects.create(user=self.user, parameter=self.param_in_inactive_sec)
        response = self.client.get(self.list_url)
        preference_names = [g['preference_name'] for g in response.data['goals']]
        self.assertNotIn('hidden param', preference_names)

    def test_delete_then_list_recreates_goal(self):
        UserGoal.objects.create(user=self.user, parameter=self.hours_of_sleep, goal_value='8 hr')
        self.client.delete(self.detail_url(self.hours_of_sleep.id))
        response = self.client.get(self.list_url)
        self.assertEqual(response.data['total_goals'], 6)
        preference_names = {g['preference_name'] for g in response.data['goals']}
        self.assertIn('hours of sleep', preference_names)
        recreated_goal = next(g for g in response.data['goals'] if g['preference_name'] == 'hours of sleep')
        self.assertEqual(recreated_goal['goal_value'], '')
        self.assertFalse(UserGoal.objects.filter(user=self.user, parameter=self.hours_of_sleep).exists())


class UserGoalIsolationTests(UserGoalTestBase):
    def test_user_cannot_see_other_users_goals(self):
        UserGoal.objects.create(user=self.other_user, parameter=self.steps, goal_value='999')
        response = self.client.get(self.detail_url(self.steps.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['preference_id'], self.steps.id)
        self.assertEqual(response.data['goal_value'], '')
        self.assertIsNone(response.data['created_at'])
        self.assertIsNone(response.data['updated_at'])

    def test_user_cannot_update_other_users_goals(self):
        UserGoal.objects.create(user=self.other_user, parameter=self.steps, goal_value='999')
        response = self.client.patch(self.detail_url(self.steps.id), {'goal_value': 'hacked'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        other_goal = UserGoal.objects.get(user=self.other_user, parameter=self.steps)
        own_goal = UserGoal.objects.get(user=self.user, parameter=self.steps)
        self.assertEqual(other_goal.goal_value, '999')
        self.assertEqual(own_goal.goal_value, 'hacked')

    def test_user_cannot_delete_other_users_goals(self):
        UserGoal.objects.create(user=self.other_user, parameter=self.steps)
        response = self.client.delete(self.detail_url(self.steps.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(UserGoal.objects.filter(user=self.user, parameter=self.steps).exists())
        self.assertTrue(UserGoal.objects.filter(user=self.other_user, parameter=self.steps).exists())

    def test_list_shows_only_own_goals(self):
        UserGoal.objects.create(user=self.other_user, parameter=self.steps, goal_value='other')
        response = self.client.get(self.list_url)
        for g in response.data['goals']:
            self.assertNotEqual(g['goal_value'], 'other')


class UserGoalBulkTests(UserGoalTestBase):
    def test_bulk_update_success(self):
        response = self.client.put(
            self.bulk_url,
            {'goals': [
                {'preference_id': self.steps.id, 'goal_value': '10000'},
                {'preference_id': self.hours_of_sleep.id, 'goal_value': '8 hr'},
            ]},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_updated'], 2)
        self.assertEqual(len(response.data['errors']), 0)

    def test_bulk_with_invalid_preference_reports_error(self):
        response = self.client.put(
            self.bulk_url,
            {'goals': [
                {'preference_id': self.steps.id, 'goal_value': '10000'},
                {'preference_id': 9999, 'goal_value': 'bad'},
            ]},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_updated'], 1)
        self.assertEqual(len(response.data['errors']), 1)
        self.assertEqual(response.data['errors'][0]['preference_id'], 9999)

    def test_bulk_with_inactive_preference_reports_error(self):
        response = self.client.put(
            self.bulk_url,
            {'goals': [{'preference_id': self.inactive_param.id, 'goal_value': 'nope'}]},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_updated'], 0)
        self.assertEqual(len(response.data['errors']), 1)

    def test_bulk_empty_list(self):
        response = self.client.put(self.bulk_url, {'goals': []}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_updated'], 0)

    def test_bulk_upserts_existing(self):
        UserGoal.objects.create(user=self.user, parameter=self.steps, goal_value='old')
        response = self.client.put(
            self.bulk_url,
            {'goals': [{'preference_id': self.steps.id, 'goal_value': 'new'}]},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        goal = UserGoal.objects.get(user=self.user, parameter=self.steps)
        self.assertEqual(goal.goal_value, 'new')


class UserGoalEdgeCaseTests(UserGoalTestBase):
    def test_create_for_inactive_preference_returns_404(self):
        response = self.client.post(self.list_url, {'preference_id': self.inactive_param.id, 'goal_value': 'test'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_for_preference_in_inactive_section_returns_404(self):
        response = self.client.post(self.list_url, {'preference_id': self.param_in_inactive_sec.id, 'goal_value': 'test'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_for_nonexistent_preference_returns_404(self):
        response = self.client.post(self.list_url, {'preference_id': 9999}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_without_preference_id_returns_400(self):
        response = self.client.post(self.list_url, {'goal_value': 'no preference'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_with_parameter_id_alias_returns_400(self):
        response = self.client.post(
            self.list_url,
            {'parameter_id': self.steps.id, 'goal_value': '10000'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('preference_id', response.data)

    def test_empty_goal_value_allowed(self):
        response = self.client.post(self.list_url, {'preference_id': self.steps.id, 'goal_value': ''}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['goal']['goal_value'], '')

    def test_default_goal_value_is_empty(self):
        response = self.client.post(self.list_url, {'preference_id': self.steps.id}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['goal']['goal_value'], '')

    def test_goal_value_preserves_text_exactly(self):
        goal = '10000 steps per day'
        response = self.client.post(self.list_url, {'preference_id': self.steps.id, 'goal_value': goal}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['goal']['goal_value'], goal)

    def test_preference_deactivated_after_goal_set(self):
        self.client.post(self.list_url, {'preference_id': self.exercise_time.id, 'goal_value': '30 min'}, format='json')
        self.exercise_time.is_active = False
        self.exercise_time.save(update_fields=['is_active'])
        response = self.client.get(self.list_url)
        preference_names = [g['preference_name'] for g in response.data['goals']]
        self.assertNotIn('exercise time', preference_names)

    def test_section_deactivated_hides_all_its_preferences(self):
        self.client.post(self.list_url, {'preference_id': self.total_screen.id, 'goal_value': '2 hr'}, format='json')
        self.screen_sec.is_active = False
        self.screen_sec.save(update_fields=['is_active'])
        response = self.client.get(self.list_url)
        section_names = {g['section_name'] for g in response.data['goals']}
        self.assertNotIn('screen time', section_names)

    def test_inactive_preference_detail_routes_return_404(self):
        UserGoal.objects.create(user=self.user, parameter=self.exercise_time, goal_value='30 min')
        self.exercise_time.is_active = False
        self.exercise_time.save(update_fields=['is_active'])
        responses = [
            self.client.get(self.detail_url(self.exercise_time.id)),
            self.client.patch(self.detail_url(self.exercise_time.id), {'goal_value': '45 min'}, format='json'),
            self.client.delete(self.detail_url(self.exercise_time.id)),
        ]
        for resp in responses:
            self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)
        goal = UserGoal.objects.get(user=self.user, parameter=self.exercise_time)
        self.assertEqual(goal.goal_value, '30 min')

    def test_toggle_off_hides_section_goals_and_blocks_updates(self):
        UserGoal.objects.create(user=self.user, parameter=self.total_screen, goal_value='2 hr')
        UserGoal.objects.create(user=self.user, parameter=self.social_media, goal_value='45 min')
        UserSectionToggle.objects.create(user=self.user, section=self.screen_sec, is_enabled=False)

        list_response = self.client.get(self.list_url)
        section_names = {g['section_name'] for g in list_response.data['goals']}
        self.assertNotIn('screen time', section_names)

        detail_response = self.client.get(self.detail_url(self.total_screen.id))
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)

        post_response = self.client.post(
            self.list_url,
            {'preference_id': self.total_screen.id, 'goal_value': '1 hr'},
            format='json',
        )
        self.assertEqual(post_response.status_code, status.HTTP_404_NOT_FOUND)

        patch_response = self.client.patch(
            self.detail_url(self.total_screen.id),
            {'goal_value': '1 hr'},
            format='json',
        )
        self.assertEqual(patch_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_response_includes_timestamps(self):
        response = self.client.post(self.list_url, {'preference_id': self.steps.id, 'goal_value': '10000'}, format='json')
        self.assertIn('created_at', response.data['goal'])
        self.assertIn('updated_at', response.data['goal'])

    def test_response_does_not_include_input_type(self):
        response = self.client.post(self.list_url, {'preference_id': self.steps.id, 'goal_value': '10000'}, format='json')
        self.assertNotIn('input_type', response.data['goal'])

    def test_bulk_missing_goals_key_returns_400(self):
        response = self.client.put(self.bulk_url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TrackingSectionListTests(UserGoalTestBase):
    def detail_url(self, section_id):
        return reverse('tracking-section-detail', kwargs={'section_id': section_id})

    def test_sections_list_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.sections_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_sections_include_nested_preferences(self):
        response = self.client.get(self.sections_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_sections'], 3)
        physical = next(s for s in response.data['sections'] if s['name'] == 'physical health')
        preference_names = {p['name'] for p in physical['preferences']}
        self.assertEqual(preference_names, {'steps', 'exercise time', 'calories burnt'})
        self.assertNotIn('parameters', physical)

    def test_sections_include_screen_time_preferences(self):
        response = self.client.get(self.sections_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        screen = next(s for s in response.data['sections'] if s['name'] == 'screen time')
        preference_names = {p['name'] for p in screen['preferences']}
        self.assertEqual(preference_names, {'total screen time', 'total social media time'})

    def test_sections_exclude_inactive_preferences(self):
        response = self.client.get(self.sections_url)
        sleep = next(s for s in response.data['sections'] if s['name'] == 'sleep')
        preference_names = [p['name'] for p in sleep['preferences']]
        self.assertNotIn('inactive param', preference_names)
        self.assertEqual(len(preference_names), 1)

    def test_sections_exclude_inactive_sections(self):
        response = self.client.get(self.sections_url)
        section_names = [s['name'] for s in response.data['sections']]
        self.assertNotIn('inactive_section', section_names)

    def test_sections_without_active_preferences_are_hidden(self):
        TrackingSection.objects.create(name='empty tracking section')
        response = self.client.get(self.sections_url)
        section_names = [s['name'] for s in response.data['sections']]
        self.assertNotIn('empty tracking section', section_names)

    def test_preferences_do_not_include_input_type(self):
        response = self.client.get(self.sections_url)
        sleep = next(s for s in response.data['sections'] if s['name'] == 'sleep')
        self.assertNotIn('input_type', sleep['preferences'][0])

    def test_section_detail_returns_specific_section(self):
        response = self.client.get(self.detail_url(self.physical_sec.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.physical_sec.id)
        self.assertEqual(response.data['name'], 'physical health')
        preference_names = {p['name'] for p in response.data['preferences']}
        self.assertEqual(preference_names, {'steps', 'exercise time', 'calories burnt'})
        self.assertNotIn('parameters', response.data)

    def test_section_detail_returns_404_for_inactive_section(self):
        response = self.client.get(self.detail_url(self.inactive_sec.id))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_section_detail_returns_404_for_nonexistent_section(self):
        response = self.client.get(self.detail_url(9999))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_section_detail_returns_404_for_section_without_active_preferences(self):
        empty_section = TrackingSection.objects.create(name='empty tracking section')
        response = self.client.get(self.detail_url(empty_section.id))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_section_detail_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.detail_url(self.sleep_sec.id))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class UserSectionToggleTests(UserGoalTestBase):
    def setUp(self):
        super().setUp()
        self.toggle_url = reverse('section-toggle-list')

    def test_get_auto_initializes_toggles(self):
        response = self.client.get(self.toggle_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # 3 active sections
        self.assertEqual(response.data['total_toggles'], 3)
        section_names = {t['section_name'] for t in response.data['toggles']}
        self.assertEqual(section_names, {'sleep', 'physical health', 'screen time'})
        # All default to True
        for t in response.data['toggles']:
            self.assertTrue(t['is_enabled'])
        self.assertEqual(UserSectionToggle.objects.filter(user=self.user).count(), 0)

    def test_toggle_section_off(self):
        response = self.client.post(
            self.toggle_url,
            {'section_id': self.sleep_sec.id, 'is_enabled': False},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['toggle']['is_enabled'])
        self.assertEqual(response.data['toggle']['section_name'], 'sleep')

    def test_toggle_section_on(self):
        UserSectionToggle.objects.create(user=self.user, section=self.sleep_sec, is_enabled=False)
        response = self.client.post(
            self.toggle_url,
            {'section_id': self.sleep_sec.id, 'is_enabled': True},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['toggle']['is_enabled'])

    def test_toggle_inactive_section_returns_404(self):
        response = self.client.post(
            self.toggle_url,
            {'section_id': self.inactive_sec.id, 'is_enabled': True},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_toggle_nonexistent_section_returns_404(self):
        response = self.client.post(
            self.toggle_url,
            {'section_id': 9999, 'is_enabled': True},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_toggle_requires_is_enabled(self):
        response = self.client.post(
            self.toggle_url,
            {'section_id': self.sleep_sec.id},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_toggle_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(self.toggle_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_cannot_see_other_users_toggles(self):
        UserSectionToggle.objects.create(user=self.other_user, section=self.sleep_sec, is_enabled=False)
        response = self.client.get(self.toggle_url)
        # Should only see own toggles (auto-initialized, all True)
        sleep_toggle = next(t for t in response.data['toggles'] if t['section_name'] == 'sleep')
        self.assertTrue(sleep_toggle['is_enabled'])
        self.assertEqual(UserSectionToggle.objects.filter(user=self.user).count(), 0)

    def test_excludes_inactive_sections(self):
        UserSectionToggle.objects.create(user=self.user, section=self.inactive_sec)
        response = self.client.get(self.toggle_url)
        section_names = [t['section_name'] for t in response.data['toggles']]
        self.assertNotIn('inactive_section', section_names)

    def test_excludes_sections_without_active_preferences(self):
        empty_section = TrackingSection.objects.create(name='empty tracking section')
        response = self.client.post(
            self.toggle_url,
            {'section_id': empty_section.id, 'is_enabled': True},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_upsert_updates_existing_toggle(self):
        UserSectionToggle.objects.create(user=self.user, section=self.sleep_sec, is_enabled=True)
        response = self.client.post(
            self.toggle_url,
            {'section_id': self.sleep_sec.id, 'is_enabled': False},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['toggle']['is_enabled'])
        self.assertEqual(UserSectionToggle.objects.filter(user=self.user, section=self.sleep_sec).count(), 1)


class TrackingPreferenceMigrationToGoalsTests(TransactionTestCase):
    migrate_from = [('tracker', '0008_repair_trackingpreference_sections')]
    migrate_to = [('tracker', '0011_seed_tracking_preferences')]
    reset_sequences = True

    def setUp(self):
        super().setUp()
        self.executor = MigrationExecutor(connection)
        self.executor.migrate(self.migrate_from)

        old_apps = self.executor.loader.project_state(self.migrate_from).apps
        User = old_apps.get_model('accounts', 'User')
        TrackingSection = old_apps.get_model('tracker', 'TrackingSection')
        TrackingPreference = old_apps.get_model('tracker', 'TrackingPreference')

        TrackingPreference.objects.all().delete()
        TrackingSection.objects.all().delete()

        user = User.objects.create(username='legacy-pref-user')
        sleep = TrackingSection.objects.create(name='sleep', is_active=True)
        TrackingPreference.objects.create(
            user=user,
            section=sleep,
            is_enabled=False,
            goal_value='8 hours',
        )

        self.executor = MigrationExecutor(connection)
        self.executor.migrate(self.migrate_to)
        self.apps = self.executor.loader.project_state(self.migrate_to).apps

    def test_legacy_preferences_become_goals_and_section_toggles(self):
        TrackingParameter = self.apps.get_model('tracker', 'TrackingParameter')
        UserGoal = self.apps.get_model('tracker', 'UserGoal')
        UserSectionToggle = self.apps.get_model('tracker', 'UserSectionToggle')

        general_goal = TrackingParameter.objects.get(
            section__name='sleep',
            name='General goal',
        )
        goal = UserGoal.objects.get(parameter=general_goal)
        toggle = UserSectionToggle.objects.get(
            user_id=goal.user_id,
            section_id=general_goal.section_id,
        )

        self.assertEqual(goal.goal_value, '8 hours')
        self.assertFalse(toggle.is_enabled)


class TrackingPreferenceSeedMigrationTests(TransactionTestCase):
    migrate_from = [('tracker', '0010_remove_usergoal_is_enabled_usersectiontoggle')]
    migrate_to = [('tracker', '0011_seed_tracking_preferences')]
    reset_sequences = True

    def setUp(self):
        super().setUp()
        self.executor = MigrationExecutor(connection)
        self.executor.migrate(self.migrate_from)

        old_apps = self.executor.loader.project_state(self.migrate_from).apps
        TrackingParameter = old_apps.get_model('tracker', 'TrackingParameter')
        UserGoal = old_apps.get_model('tracker', 'UserGoal')
        UserSectionToggle = old_apps.get_model('tracker', 'UserSectionToggle')
        TrackingSection = old_apps.get_model('tracker', 'TrackingSection')
        UserSectionToggle.objects.all().delete()
        UserGoal.objects.all().delete()
        TrackingParameter.objects.all().delete()
        TrackingSection.objects.all().delete()
        TrackingSection.objects.create(name='sleep', is_active=True)
        TrackingSection.objects.create(name='hydration', is_active=True)
        TrackingSection.objects.create(name='screen time', is_active=True)

        self.executor = MigrationExecutor(connection)
        self.executor.migrate(self.migrate_to)
        self.apps = self.executor.loader.project_state(self.migrate_to).apps

    def test_seed_migration_populates_default_preferences(self):
        TrackingSection = self.apps.get_model('tracker', 'TrackingSection')
        TrackingParameter = self.apps.get_model('tracker', 'TrackingParameter')

        self.assertTrue(TrackingSection.objects.filter(name='physical health').exists())
        self.assertTrue(
            TrackingParameter.objects.filter(
                section__name='sleep',
                name='hours of sleep',
            ).exists()
        )
        self.assertTrue(
            TrackingParameter.objects.filter(
                section__name='screen time',
                name='total social media time',
            ).exists()
        )


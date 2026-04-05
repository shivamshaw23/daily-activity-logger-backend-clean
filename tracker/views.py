import logging
import uuid

from django.db import models, transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import DailyRecord, NotificationTime, ScoreSection, SectionScore, TrackingParameter, TrackingSection, UserGoal, UserSectionToggle
from .scoring import delete_section_score, save_section_score
from .serializers import (
    DailyRecordCreateSerializer,
    DailyRecordDaysSerializer,
    DailyRecordDetailSerializer,
    DailyScoreSummarySerializer,
    NotificationTimeSerializer,
    ScoreSectionSerializer,
    SectionScoreSerializer,
    SectionScoreWriteSerializer,
    TrackingSectionSerializer,
    UserGoalBulkWriteSerializer,
    UserGoalSerializer,
    UserGoalWriteSerializer,
    UserSectionToggleSerializer,
    UserSectionToggleWriteSerializer,
)

logger = logging.getLogger(__name__)


def _parse_score_date(date_value, field_name='date'):
    parsed_date = parse_date(date_value)
    if not parsed_date:
        return None, Response(
            {'error': f'Invalid {field_name} format. Use YYYY-MM-DD.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return parsed_date, None


def _decimal_to_float(value):
    if value is None:
        return None
    return float(value)


def _serialize_summary(summary):
    if summary is None:
        return None
    return DailyScoreSummarySerializer(summary).data


def _parse_int_query_param(value, field_name):
    if value in (None, ''):
        return None, None
    try:
        return int(value), None
    except (TypeError, ValueError):
        return None, Response(
            {'error': f'Invalid {field_name}. Must be an integer.'},
            status=status.HTTP_400_BAD_REQUEST,
        )


def _apply_optional_date_range(queryset, exact_date, start_date, end_date):
    if exact_date:
        parsed_date, error_response = _parse_score_date(exact_date)
        if error_response:
            return None, error_response
        return queryset.filter(daily_record__date=parsed_date), None

    parsed_start = None
    parsed_end = None
    if start_date:
        parsed_start, error_response = _parse_score_date(start_date, 'start_date')
        if error_response:
            return None, error_response
    if end_date:
        parsed_end, error_response = _parse_score_date(end_date, 'end_date')
        if error_response:
            return None, error_response

    if parsed_start and parsed_end and parsed_start > parsed_end:
        return None, Response(
            {'error': 'start_date cannot be after end_date.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if parsed_start:
        queryset = queryset.filter(daily_record__date__gte=parsed_start)
    if parsed_end:
        queryset = queryset.filter(daily_record__date__lte=parsed_end)

    return queryset, None


class DailyRecordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DailyRecordCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        record_date = serializer.validated_data.get('date') or timezone.now().date()
        logger.debug(
            "User %s requesting daily record for date %s",
            request.user.id,
            record_date,
        )

        existing_record = DailyRecord.objects.filter(
            user=request.user,
            date=record_date,
        ).first()

        if existing_record:
            return Response(
                {
                    'daily_record_id': str(existing_record.daily_record_id),
                    'date': record_date.isoformat(),
                    'created': False,
                    'message': 'Daily record already exists for this date',
                },
                status=status.HTTP_200_OK,
            )

        try:
            new_record = DailyRecord.objects.create(
                user=request.user,
                date=record_date,
            )
            logger.info(
                "Created new daily record %s for user %s",
                new_record.daily_record_id,
                request.user.id,
            )
            return Response(
                {
                    'daily_record_id': str(new_record.daily_record_id),
                    'date': record_date.isoformat(),
                    'created': True,
                    'message': 'Daily record created successfully',
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as exc:
            logger.error(
                "Error creating daily record for user %s: %s",
                request.user.id,
                exc,
            )
            return Response(
                {'error': 'Failed to create daily record'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def get(self, request):
        try:
            limit = request.query_params.get('limit')
            days = request.query_params.get('days')

            records = DailyRecord.objects.filter(user=request.user)

            if days:
                try:
                    records = DailyRecord.get_recent_records(request.user, int(days))
                except ValueError:
                    return Response(
                        {'error': 'Invalid days parameter. Must be an integer.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            if limit:
                try:
                    records = records[: int(limit)]
                except ValueError:
                    return Response(
                        {'error': 'Invalid limit parameter. Must be an integer.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            serializer = DailyRecordDetailSerializer(records, many=True)
            return Response(
                {
                    'total_records': records.count(),
                    'records': serializer.data,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            logger.error(
                "Error fetching daily records for user %s: %s",
                request.user.id,
                exc,
            )
            return Response(
                {'error': 'Failed to fetch daily records'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DailyRecordDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, daily_record_id):
        try:
            try:
                uuid.UUID(str(daily_record_id))
            except ValueError:
                return Response(
                    {'error': 'Invalid daily_record_id format'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            record = DailyRecord.objects.get(
                daily_record_id=daily_record_id,
                user=request.user,
            )
            serializer = DailyRecordDetailSerializer(record)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except DailyRecord.DoesNotExist:
            return Response(
                {'error': 'Daily record not found'},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as exc:
            logger.error(
                "Error fetching daily record %s for user %s: %s",
                daily_record_id,
                request.user.id,
                exc,
            )
            return Response(
                {'error': 'Failed to fetch daily record'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DailyRecordDaysView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            limit = request.query_params.get('limit')
            days = request.query_params.get('days')
            records = DailyRecord.objects.filter(user=request.user)

            if days:
                try:
                    records = DailyRecord.get_recent_records(request.user, int(days))
                except ValueError:
                    return Response(
                        {'error': 'Invalid days parameter. Must be an integer.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            if limit:
                try:
                    records = records[: int(limit)]
                except ValueError:
                    return Response(
                        {'error': 'Invalid limit parameter. Must be an integer.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            serializer = DailyRecordDaysSerializer(records, many=True)
            return Response(
                {
                    'total_records': records.count(),
                    'records': serializer.data,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            logger.error(
                "Error fetching daily record days for user %s: %s",
                request.user.id,
                exc,
            )
            return Response(
                {'error': 'Failed to fetch daily record days'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ScoreSectionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        include_inactive = (
            request.query_params.get('include_inactive', 'false').lower()
            in {'1', 'true', 'yes'}
        )
        sections = ScoreSection.objects.all()
        if not include_inactive or not request.user.is_staff:
            sections = sections.filter(is_active=True)
        serializer = ScoreSectionSerializer(sections, many=True)
        return Response(
            {
                'total_sections': sections.count(),
                'sections': serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class SectionScoreListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        scores = SectionScore.objects.filter(
            daily_record__user=request.user,
        ).select_related('daily_record', 'section')

        section_id = request.query_params.get('section_id')
        section_name = request.query_params.get('section_name')
        exact_date = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        include_nulls = (
            request.query_params.get('include_nulls', 'true').lower()
            not in {'0', 'false', 'no'}
        )

        if section_id:
            parsed_section_id, error_response = _parse_int_query_param(
                section_id,
                'section_id',
            )
            if error_response:
                return error_response
            scores = scores.filter(section_id=parsed_section_id)
        if section_name:
            scores = scores.filter(section_name_snapshot__iexact=section_name)

        scores, error_response = _apply_optional_date_range(
            scores,
            exact_date,
            start_date,
            end_date,
        )
        if error_response:
            return error_response

        if not include_nulls:
            scores = scores.exclude(score__isnull=True)

        serializer = SectionScoreSerializer(scores, many=True)
        return Response(
            {
                'total_scores': scores.count(),
                'scores': serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = SectionScoreWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        section_id = serializer.validated_data.get('section_id')
        if section_id is None:
            return Response(
                {'error': 'section_id is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            section = ScoreSection.objects.get(id=section_id, is_active=True)
        except ScoreSection.DoesNotExist:
            return Response(
                {'error': 'Active score section not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        score_date = serializer.validated_data.get('date') or timezone.localdate()
        score_entry, created, summary = save_section_score(
            user=request.user,
            section=section,
            score=serializer.validated_data['score'],
            score_date=score_date,
        )

        return Response(
            {
                'message': 'Section score saved successfully',
                'created': created,
                'score': SectionScoreSerializer(score_entry).data,
                'summary': _serialize_summary(summary),
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ScoresByDateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, score_date):
        parsed_date, error_response = _parse_score_date(score_date)
        if error_response:
            return error_response

        daily_record = DailyRecord.objects.filter(
            user=request.user,
            date=parsed_date,
        ).first()

        if daily_record:
            scores = daily_record.section_scores.select_related('daily_record', 'section')
            summary = getattr(daily_record, 'score_summary', None)
            daily_record_id = str(daily_record.daily_record_id)
        else:
            scores = SectionScore.objects.none()
            summary = None
            daily_record_id = None

        serializer = SectionScoreSerializer(scores, many=True)
        return Response(
            {
                'date': parsed_date.isoformat(),
                'daily_record_id': daily_record_id,
                'total_scores': scores.count(),
                'scores': serializer.data,
                'summary': _serialize_summary(summary),
            },
            status=status.HTTP_200_OK,
        )


class SectionScoreBySectionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, section_id):
        try:
            section = ScoreSection.objects.get(id=section_id)
        except ScoreSection.DoesNotExist:
            return Response(
                {'error': 'Score section not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        scores = SectionScore.objects.filter(
            daily_record__user=request.user,
            section=section,
        ).select_related('daily_record', 'section')

        exact_date = request.query_params.get('date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        include_nulls = (
            request.query_params.get('include_nulls', 'true').lower()
            not in {'0', 'false', 'no'}
        )

        scores, error_response = _apply_optional_date_range(
            scores,
            exact_date,
            start_date,
            end_date,
        )
        if error_response:
            return error_response

        if not include_nulls:
            scores = scores.exclude(score__isnull=True)

        serializer = SectionScoreSerializer(scores, many=True)
        return Response(
            {
                'section': ScoreSectionSerializer(section).data,
                'total_scores': scores.count(),
                'scores': serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class SectionScoreDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, section_id, score_date):
        parsed_date, error_response = _parse_score_date(score_date)
        if error_response:
            return error_response

        score = SectionScore.objects.filter(
            daily_record__user=request.user,
            daily_record__date=parsed_date,
            section_id=section_id,
        ).select_related('daily_record', 'section').first()

        if not score:
            return Response(
                {'error': 'Section score not found for the given date.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(SectionScoreSerializer(score).data, status=status.HTTP_200_OK)

    def put(self, request, section_id, score_date):
        return self._save(request, section_id, score_date)

    def patch(self, request, section_id, score_date):
        return self._save(request, section_id, score_date)

    def _save(self, request, section_id, score_date):
        parsed_date, error_response = _parse_score_date(score_date)
        if error_response:
            return error_response

        serializer = SectionScoreWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            section = ScoreSection.objects.get(id=section_id)
        except ScoreSection.DoesNotExist:
            return Response(
                {'error': 'Score section not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not section.is_active:
            return Response(
                {'error': 'This score section is inactive and cannot be updated.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        score_entry, created, summary = save_section_score(
            user=request.user,
            section=section,
            score=serializer.validated_data['score'],
            score_date=parsed_date,
        )
        return Response(
            {
                'message': 'Section score saved successfully',
                'created': created,
                'score': SectionScoreSerializer(score_entry).data,
                'summary': _serialize_summary(summary),
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, section_id, score_date):
        parsed_date, error_response = _parse_score_date(score_date)
        if error_response:
            return error_response

        try:
            section = ScoreSection.objects.get(id=section_id)
        except ScoreSection.DoesNotExist:
            return Response(
                {'error': 'Score section not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        daily_record = DailyRecord.objects.filter(
            user=request.user,
            date=parsed_date,
        ).first()
        if not daily_record:
            return Response(
                {'error': 'Section score not found for the given date.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        deleted_count, summary = delete_section_score(daily_record, section)
        if not deleted_count:
            return Response(
                {'error': 'Section score not found for the given date.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                'message': 'Section score deleted successfully',
                'date': parsed_date.isoformat(),
                'section_id': section.id,
                'section_name': section.name,
                'summary': _serialize_summary(summary),
            },
            status=status.HTTP_200_OK,
        )


class SectionScoreAverageView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, section_id):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        if not start_date or not end_date:
            return Response(
                {'error': 'start_date and end_date are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        parsed_start, error_response = _parse_score_date(start_date, 'start_date')
        if error_response:
            return error_response
        parsed_end, error_response = _parse_score_date(end_date, 'end_date')
        if error_response:
            return error_response
        if parsed_start > parsed_end:
            return Response(
                {'error': 'start_date cannot be after end_date.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            section = ScoreSection.objects.get(id=section_id)
        except ScoreSection.DoesNotExist:
            return Response(
                {'error': 'Score section not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        scores = SectionScore.objects.filter(
            daily_record__user=request.user,
            section=section,
            daily_record__date__range=(parsed_start, parsed_end),
        )

        aggregates = scores.aggregate(
            average_score=Avg('score'),
            total_entries=Count('id'),
            valid_entries=Count('score'),
            scored_days=Count(
                'daily_record__date',
                filter=Q(score__isnull=False),
                distinct=True,
            ),
        )

        return Response(
            {
                'section_id': section.id,
                'section_name': section.name,
                'start_date': parsed_start.isoformat(),
                'end_date': parsed_end.isoformat(),
                'average_score': _decimal_to_float(aggregates['average_score']),
                'valid_entries': aggregates['valid_entries'],
                'total_entries': aggregates['total_entries'],
                'scored_days': aggregates['scored_days'],
            },
            status=status.HTTP_200_OK,
        )


class DailyScoreSummaryRangeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        summaries = DailyRecord.objects.filter(
            user=request.user,
            score_summary__isnull=False,
        ).select_related('score_summary')

        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        if bool(start_date) ^ bool(end_date):
            return Response(
                {'error': 'Provide both start_date and end_date together.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        parsed_start = None
        parsed_end = None
        if start_date and end_date:
            parsed_start, error_response = _parse_score_date(start_date, 'start_date')
            if error_response:
                return error_response
            parsed_end, error_response = _parse_score_date(end_date, 'end_date')
            if error_response:
                return error_response
            if parsed_start > parsed_end:
                return Response(
                    {'error': 'start_date cannot be after end_date.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            summaries = summaries.filter(date__range=(parsed_start, parsed_end))

        summary_objects = [record.score_summary for record in summaries]
        serializer = DailyScoreSummarySerializer(summary_objects, many=True)

        aggregates = summaries.aggregate(
            average_wellness_score=Avg('score_summary__wellness_score'),
            average_consistency_score=Avg('score_summary__consistency_score'),
            total_days=Count('score_summary'),
            valid_wellness_days=Count('score_summary__wellness_score'),
            valid_consistency_days=Count('score_summary__consistency_score'),
        )

        return Response(
            {
                'start_date': parsed_start.isoformat() if parsed_start else None,
                'end_date': parsed_end.isoformat() if parsed_end else None,
                'total_days': aggregates['total_days'],
                'average_wellness_score': _decimal_to_float(
                    aggregates['average_wellness_score']
                ),
                'average_consistency_score': _decimal_to_float(
                    aggregates['average_consistency_score']
                ),
                'valid_wellness_days': aggregates['valid_wellness_days'],
                'valid_consistency_days': aggregates['valid_consistency_days'],
                'summaries': serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class NotificationTimeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = NotificationTime.objects.filter(user=request.user)
        serializer = NotificationTimeSerializer(notifications, many=True)
        return Response(
            {
                'total': notifications.count(),
                'notification_times': serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = NotificationTimeSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save(user=request.user)
        return Response(
            {
                'message': 'Notification time created successfully',
                'notification_time': serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


class NotificationTimeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            notification = NotificationTime.objects.get(id=pk, user=request.user)
        except NotificationTime.DoesNotExist:
            return Response(
                {'error': 'Notification time not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(NotificationTimeSerializer(notification).data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        try:
            notification = NotificationTime.objects.get(id=pk, user=request.user)
        except NotificationTime.DoesNotExist:
            return Response(
                {'error': 'Notification time not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = NotificationTimeSerializer(notification, data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save()
        return Response(
            {
                'message': 'Notification time updated successfully',
                'notification_time': serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):
        try:
            notification = NotificationTime.objects.get(id=pk, user=request.user)
        except NotificationTime.DoesNotExist:
            return Response(
                {'error': 'Notification time not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = NotificationTimeSerializer(notification, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save()
        return Response(
            {
                'message': 'Notification time updated successfully',
                'notification_time': serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        try:
            notification = NotificationTime.objects.get(id=pk, user=request.user)
        except NotificationTime.DoesNotExist:
            return Response(
                {'error': 'Notification time not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        notification.delete()
        return Response(
            {'message': 'Notification time deleted successfully'},
            status=status.HTTP_200_OK,
        )


def _get_visible_sections():
    """Return active sections that currently have at least one active preference."""
    return TrackingSection.objects.filter(
        is_active=True,
        parameters__is_active=True,
    ).distinct()


def _get_active_parameters():
    """Return all active preferences belonging to visible sections."""
    return TrackingParameter.objects.filter(
        is_active=True, section__is_active=True
    ).select_related('section')


def _get_visible_sections_with_preferences():
    return _get_visible_sections().prefetch_related(
        models.Prefetch(
            'parameters',
            queryset=TrackingParameter.objects.filter(is_active=True),
        )
    )


def _get_user_toggle_map(user, section_ids=None):
    toggles = UserSectionToggle.objects.filter(user=user)
    if section_ids is not None:
        toggles = toggles.filter(section_id__in=section_ids)
    return dict(toggles.values_list('section_id', 'is_enabled'))


def _is_section_enabled_for_user(user, section_id):
    toggle_state = (
        UserSectionToggle.objects.filter(user=user, section_id=section_id)
        .values_list('is_enabled', flat=True)
        .first()
    )
    return True if toggle_state is None else toggle_state


def _serialize_goal(parameter, goal=None):
    if goal is not None:
        return UserGoalSerializer(goal).data
    return {
        'preference_id': parameter.id,
        'preference_name': parameter.name,
        'section_name': parameter.section.name,
        'goal_value': '',
        'created_at': None,
        'updated_at': None,
    }


def _serialize_toggle(section, toggle=None):
    if toggle is not None:
        return UserSectionToggleSerializer(toggle).data
    return {
        'section_id': section.id,
        'section_name': section.name,
        'is_enabled': True,
        'created_at': None,
        'updated_at': None,
    }


def _get_enabled_parameters_for_user(user):
    parameters = list(_get_active_parameters())
    toggle_map = _get_user_toggle_map(
        user,
        section_ids={parameter.section_id for parameter in parameters},
    )
    return [
        parameter for parameter in parameters
        if toggle_map.get(parameter.section_id, True)
    ]


def _get_accessible_parameter(user, preference_id):
    try:
        parameter = TrackingParameter.objects.select_related('section').get(
            id=preference_id,
            is_active=True,
            section__is_active=True,
        )
    except TrackingParameter.DoesNotExist:
        return None

    if not _is_section_enabled_for_user(user, parameter.section_id):
        return None
    return parameter


class TrackingPreferenceListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        parameters = _get_enabled_parameters_for_user(request.user)
        existing_goals = {
            goal.parameter_id: goal
            for goal in UserGoal.objects.filter(
                user=request.user,
                parameter_id__in=[parameter.id for parameter in parameters],
            ).select_related('parameter__section')
        }
        goal_payloads = [
            _serialize_goal(parameter, existing_goals.get(parameter.id))
            for parameter in parameters
        ]
        return Response(
            {
                'total_goals': len(goal_payloads),
                'goals': goal_payloads,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = UserGoalWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        preference_id = serializer.validated_data['preference_id']
        parameter = _get_accessible_parameter(request.user, preference_id)
        if parameter is None:
            return Response(
                {'error': 'Active tracking preference not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        goal, created = UserGoal.objects.update_or_create(
            user=request.user,
            parameter=parameter,
            defaults={
                'goal_value': serializer.validated_data.get('goal_value', ''),
            },
        )
        return Response(
            {
                'message': 'User goal saved successfully',
                'created': created,
                'goal': UserGoalSerializer(goal).data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class TrackingPreferenceBulkView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def put(self, request):
        serializer = UserGoalBulkWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        results = []
        errors = []
        for goal_data in serializer.validated_data['goals']:
            preference_id = goal_data['preference_id']
            parameter = _get_accessible_parameter(request.user, preference_id)
            if parameter is None:
                errors.append({'preference_id': preference_id, 'error': 'Active tracking preference not found.'})
                continue

            goal, created = UserGoal.objects.update_or_create(
                user=request.user,
                parameter=parameter,
                defaults={
                    'goal_value': goal_data.get('goal_value', ''),
                },
            )
            results.append(UserGoalSerializer(goal).data)

        return Response(
            {
                'message': 'User goals updated successfully',
                'total_updated': len(results),
                'goals': results,
                'errors': errors,
            },
            status=status.HTTP_200_OK,
        )


class TrackingPreferenceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_parameter(self, user, preference_id):
        return _get_accessible_parameter(user, preference_id)

    def _get_goal(self, user, preference_id):
        parameter = self._get_parameter(user, preference_id)
        if parameter is None:
            return None
        try:
            return UserGoal.objects.select_related('parameter__section').get(
                user=user,
                parameter_id=parameter.id,
            )
        except UserGoal.DoesNotExist:
            return None

    def get(self, request, preference_id):
        parameter = self._get_parameter(request.user, preference_id)
        if parameter is None:
            return Response(
                {'error': 'Active tracking preference not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        goal = self._get_goal(request.user, preference_id)
        return Response(
            _serialize_goal(parameter, goal),
            status=status.HTTP_200_OK,
        )

    def put(self, request, preference_id):
        return self._update(request, preference_id, partial=False)

    def patch(self, request, preference_id):
        return self._update(request, preference_id, partial=True)

    def _update(self, request, preference_id, partial=False):
        parameter = self._get_parameter(request.user, preference_id)
        if parameter is None:
            return Response(
                {'error': 'Active tracking preference not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        write_serializer = UserGoalWriteSerializer(
            data={**request.data, 'preference_id': preference_id},
            partial=partial,
        )
        if not write_serializer.is_valid():
            return Response(write_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        goal = self._get_goal(request.user, preference_id)
        if goal is None:
            goal = UserGoal(user=request.user, parameter=parameter)

        if 'goal_value' in write_serializer.validated_data:
            goal.goal_value = write_serializer.validated_data['goal_value']
        elif not partial:
            goal.goal_value = ''

        goal.save()
        return Response(
            {
                'message': 'User goal updated successfully',
                'goal': UserGoalSerializer(goal).data,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, preference_id):
        parameter = self._get_parameter(request.user, preference_id)
        if parameter is None:
            return Response(
                {'error': 'Active tracking preference not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        goal = self._get_goal(request.user, preference_id)
        if goal is not None:
            goal.delete()
        return Response(
            {'message': 'User goal deleted successfully'},
            status=status.HTTP_200_OK,
        )


class UserSectionToggleView(APIView):
    """Handles per-section toggle (is_enabled) for users."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sections = list(_get_visible_sections())
        existing_toggles = {
            toggle.section_id: toggle
            for toggle in UserSectionToggle.objects.filter(
                user=request.user,
                section_id__in=[section.id for section in sections],
            ).select_related('section')
        }
        toggle_payloads = [
            _serialize_toggle(section, existing_toggles.get(section.id))
            for section in sections
        ]
        return Response(
            {
                'total_toggles': len(toggle_payloads),
                'toggles': toggle_payloads,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = UserSectionToggleWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        section_id = serializer.validated_data['section_id']
        try:
            section = _get_visible_sections().get(id=section_id)
        except TrackingSection.DoesNotExist:
            return Response(
                {'error': 'Active tracking section not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        toggle, created = UserSectionToggle.objects.update_or_create(
            user=request.user,
            section=section,
            defaults={'is_enabled': serializer.validated_data['is_enabled']},
        )
        return Response(
            {
                'message': 'Section toggle updated successfully',
                'created': created,
                'toggle': UserSectionToggleSerializer(toggle).data,
            },
            status=status.HTTP_200_OK,
        )


class TrackingSectionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sections = _get_visible_sections_with_preferences()
        serializer = TrackingSectionSerializer(sections, many=True)
        return Response(
            {
                'total_sections': sections.count(),
                'sections': serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class TrackingSectionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, section_id):
        try:
            section = _get_visible_sections_with_preferences().get(id=section_id)
        except TrackingSection.DoesNotExist:
            return Response(
                {'error': 'Active tracking section not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TrackingSectionSerializer(section)
        return Response(serializer.data, status=status.HTTP_200_OK)

# assessments/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .models import Assessment, AssessmentQuestion, AnswerOption, AssessmentResponse
from .serializers import (
    AssessmentSerializer,
    AssessmentQuestionSerializer,
    AssessmentResponseSerializer,
    SubmitResponseSerializer,
    UpdateAssessmentResponseSerializer,
    AdminQuestionSerializer,
    AdminOptionSerializer,
)


# ==================== User endpoints ====================

class AssessmentListView(APIView):
    """List all assessments with their questions and options."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        assessments = Assessment.objects.prefetch_related(
            'questions__options'
        ).all()
        serializer = AssessmentSerializer(assessments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class SubmitResponseView(APIView):
    """
    Submit a user's answer to a question.
    The answer_text and score are stored directly in the response row
    (snapshot), so admin edits to options won't alter past submissions.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SubmitResponseSerializer(
            data=request.data, context={'request': request}
        )
        if serializer.is_valid():
            response_obj = serializer.save()
            return Response(
                AssessmentResponseSerializer(response_obj).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class QuestionDetailView(APIView):
    """Fetch a single question by (assessment_id, order)."""
    permission_classes = [IsAuthenticated]

    def get(self, request, assessment_id, order):
        try:
            question = AssessmentQuestion.objects.prefetch_related('options').get(
                assessment_id=assessment_id, order=order
            )
        except AssessmentQuestion.DoesNotExist:
            return Response(
                {"error": "Question not found for the given assessment and order."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = AssessmentQuestionSerializer(question)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserResponsesView(APIView):
    """
    List the authenticated user's assessment responses.
    Supports filtering via query params:
      - ?assessment_id=<int>      — filter by assessment
      - ?order=<int>              — filter by question order within assessment
      - ?date=<YYYY-MM-DD>        — filter by exact date
      - ?start_date=<YYYY-MM-DD>  — filter from this date (inclusive)
      - ?end_date=<YYYY-MM-DD>    — filter until this date (inclusive)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = AssessmentResponse.objects.filter(user=request.user)

        # Filter by assessment_id
        assessment_id = request.query_params.get('assessment_id')
        if assessment_id:
            qs = qs.filter(question__assessment_id=assessment_id)

        # Filter by question order
        order = request.query_params.get('order')
        if order:
            qs = qs.filter(question__order=order)

        # Filter by exact date
        date = request.query_params.get('date')
        if date:
            qs = qs.filter(created_at__date=date)

        # Filter by date range
        start_date = request.query_params.get('start_date')
        if start_date:
            qs = qs.filter(created_at__date__gte=start_date)

        end_date = request.query_params.get('end_date')
        if end_date:
            qs = qs.filter(created_at__date__lte=end_date)

        serializer = AssessmentResponseSerializer(qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserResponseDetailView(APIView):
    """
    Update a specific response owned by the authenticated user.
    """
    permission_classes = [IsAuthenticated]

    def _get_user_response(self, user, response_id):
        try:
            return AssessmentResponse.objects.select_related(
                'question'
            ).get(id=response_id, user=user)
        except AssessmentResponse.DoesNotExist:
            return None

    def put(self, request, response_id):
        response_obj = self._get_user_response(request.user, response_id)
        if not response_obj:
            return Response(
                {"error": "Response not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = UpdateAssessmentResponseSerializer(
            response_obj,
            data=request.data,
        )
        if serializer.is_valid():
            updated = serializer.save()
            return Response(
                AssessmentResponseSerializer(updated).data,
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, response_id):
        response_obj = self._get_user_response(request.user, response_id)
        if not response_obj:
            return Response(
                {"error": "Response not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = UpdateAssessmentResponseSerializer(
            response_obj,
            data=request.data,
            partial=True,
        )
        if serializer.is_valid():
            updated = serializer.save()
            return Response(
                AssessmentResponseSerializer(updated).data,
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ==================== Admin endpoints ====================

class AdminQuestionView(APIView):
    """Admin: create, update, or delete assessment questions."""
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = AdminQuestionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, id=None):
        if id is None:
            return Response(
                {"error": "Question id is required for update."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            question = AssessmentQuestion.objects.get(id=id)
        except AssessmentQuestion.DoesNotExist:
            return Response({"error": "Question not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = AdminQuestionSerializer(question, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, id=None):
        if id is None:
            return Response(
                {"error": "Question id is required for delete."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            question = AssessmentQuestion.objects.get(id=id)
        except AssessmentQuestion.DoesNotExist:
            return Response({"error": "Question not found"}, status=status.HTTP_404_NOT_FOUND)

        question.delete()
        return Response({"message": "Question deleted"}, status=status.HTTP_200_OK)


class AdminOptionView(APIView):
    """Admin: create, update, or delete answer options."""
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = AdminOptionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, id=None):
        if id is None:
            return Response(
                {"error": "Option id is required for update."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            option = AnswerOption.objects.get(id=id)
        except AnswerOption.DoesNotExist:
            return Response({"error": "Option not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = AdminOptionSerializer(option, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, id=None):
        if id is None:
            return Response(
                {"error": "Option id is required for delete."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            option = AnswerOption.objects.get(id=id)
        except AnswerOption.DoesNotExist:
            return Response({"error": "Option not found"}, status=status.HTTP_404_NOT_FOUND)

        option.delete()
        return Response({"message": "Option deleted"}, status=status.HTTP_200_OK)

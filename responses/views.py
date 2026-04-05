# responses/views.py
from django.utils.dateparse import parse_date

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import UserResponse
from .serializers import UserResponseSerializer, ResponseListSerializer
from tracker.models import DailyRecord
from questions.models import Question
import uuid
from django.db.models import Q
from datetime import datetime

class SaveResponseView(APIView):
    permission_classes = [IsAuthenticated]
    
    def put(self, request):
        daily_record_id = request.data.get('daily_record_id')
        question_id = request.data.get('question_id')
        answer = request.data.get('answer')
        
        # Validate required fields
        if not daily_record_id or not question_id or answer is None:
            return Response({"error": "Missing required fields: daily_record_id, question_id, answer"}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        # Validate daily_record_id format as UUID
        try:
            if isinstance(daily_record_id, str):
                daily_record_id = uuid.UUID(daily_record_id)
        except ValueError:
            return Response({"error": "Invalid daily_record_id format"}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            # Fetch the daily record
            daily_record = DailyRecord.objects.get(daily_record_id=daily_record_id)
            
            # Ensure user owns this record
            if daily_record.user != request.user:
                return Response({"error": "You don't have permission to access this record"}, 
                              status=status.HTTP_403_FORBIDDEN)
                
            # Fetch the question
            question = Question.objects.get(id=question_id)
        except (DailyRecord.DoesNotExist, Question.DoesNotExist):
            return Response({"error": "Invalid daily_record_id or question_id"}, status=status.HTTP_400_BAD_REQUEST)

        # Validate the answer based on the question's response type
        validation_error = self._validate_answer(question, answer)
        if validation_error:
            return Response({"error": validation_error}, status=status.HTTP_400_BAD_REQUEST)

        # # Always create a new response (allow multiple responses per day)
        # response = UserResponse.objects.create(
        #     daily_record=daily_record,
        #     question=question,
        #     answer=answer
        # )

        response, created = UserResponse.objects.update_or_create(
        daily_record=daily_record,
        question=question,
        defaults={'answer': answer}
        )


        serializer = UserResponseSerializer(response)
        return Response({
            "message": "Response saved successfully",
            "response": serializer.data
        }, status=status.HTTP_201_CREATED)
    
    def _validate_answer(self, question, answer):
        """Validate answer based on question type"""
        if question.response_type == 'slider':
            if not isinstance(answer, (int, float)):
                return "Slider answer must be a number"
            min_val = question.options.get('min', 0) if question.options else 0
            max_val = question.options.get('max', 10) if question.options else 10
            if not (min_val <= answer <= max_val):
                return f"Answer must be between {min_val} and {max_val}"

        elif question.response_type == 'buttons':
            if not isinstance(answer, list):
                return "Buttons answer must be a list"
            if question.options and not all(option in question.options for option in answer):
                return f"All selected options must be from: {question.options}"

        elif question.response_type == 'tags':
            if not isinstance(answer, list):
                return "Tags answer must be a list"

        elif question.response_type == 'text':
            if not isinstance(answer, str):
                return "Text answer must be a string"
        
        return None

class FetchResponsesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, daily_record_id):
        # Validate and convert daily_record_id
        try:
            record_id = uuid.UUID(daily_record_id)
        except ValueError:
            return Response({"error": "Invalid daily_record_id format"}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            daily_record = DailyRecord.objects.get(daily_record_id=record_id)
            
            # Verify ownership
            if daily_record.user != request.user:
                return Response({"error": "You don't have permission to access this record"}, 
                              status=status.HTTP_403_FORBIDDEN)
                
        except DailyRecord.DoesNotExist:
            return Response({"error": "Daily record not found"}, status=status.HTTP_404_NOT_FOUND)

        responses = UserResponse.objects.filter(daily_record=daily_record)
        serializer = ResponseListSerializer(responses, many=True)
        
        return Response({
            "daily_record_id": str(daily_record.daily_record_id),
            "date": daily_record.date.isoformat(),
            "total_responses": responses.count(),
            "responses": serializer.data
        }, status=status.HTTP_200_OK)

class FetchResponsesByQuestionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, daily_record_id, question_id):
        # Validate daily_record_id
        try:
            record_id = uuid.UUID(daily_record_id)
        except ValueError:
            return Response({"error": "Invalid daily_record_id format"}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            daily_record = DailyRecord.objects.get(daily_record_id=record_id)
            
            # Verify ownership
            if daily_record.user != request.user:
                return Response({"error": "You don't have permission to access this record"}, 
                              status=status.HTTP_403_FORBIDDEN)
                
            question = Question.objects.get(id=question_id)
                
        except (DailyRecord.DoesNotExist, Question.DoesNotExist):
            return Response({"error": "Daily record or question not found"}, status=status.HTTP_404_NOT_FOUND)

        responses = UserResponse.objects.filter(
            daily_record=daily_record,
            question=question
        )
        serializer = ResponseListSerializer(responses, many=True)
        
        return Response({
            "daily_record_id": str(daily_record.daily_record_id),
            "question_id": question.id,
            "question_text": question.text,
            "response_count": responses.count(),
            "responses": serializer.data
        }, status=status.HTTP_200_OK)



class FetchAllResponsesByQuestionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, question_id):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        try:
            question = Question.objects.get(id=question_id)
        except Question.DoesNotExist:
            return Response({"error": "Question not found"}, status=404)

        responses = UserResponse.objects.filter(
            question=question,
            daily_record__user=request.user
        )

        if start_date and end_date:
            try:
                start = parse_date(start_date)
                end = parse_date(end_date)
                if not (start and end):
                    raise ValueError
                responses = responses.filter(daily_record__date__range=(start, end))
            except ValueError:
                return Response({"error": "Invalid date format. Use YYYY-MM-DD."}, status=400)

        serializer = ResponseListSerializer(responses, many=True)

        return Response({
            "question_id": question.id,
            "question_text": question.text,
            "response_count": responses.count(),
            "responses": serializer.data
        }, status=200)




class FetchResponsesBySectionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, daily_record_id, section_name):
        # Validate daily_record_id
        try:
            record_id = uuid.UUID(daily_record_id)
        except ValueError:
            return Response({"error": "Invalid daily_record_id format"}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            daily_record = DailyRecord.objects.get(daily_record_id=record_id)
            
            # Verify ownership
            if daily_record.user != request.user:
                return Response({"error": "You don't have permission to access this record"}, 
                              status=status.HTTP_403_FORBIDDEN)
                
        except DailyRecord.DoesNotExist:
            return Response({"error": "Daily record not found"}, status=status.HTTP_404_NOT_FOUND)

        responses = UserResponse.objects.filter(
            daily_record=daily_record,
            question__section__name=section_name
        )
        serializer = ResponseListSerializer(responses, many=True)
        
        return Response({
            "daily_record_id": str(daily_record.daily_record_id),
            "section_name": section_name,
            "response_count": responses.count(),
            "responses": serializer.data
        }, status=status.HTTP_200_OK)

class DeleteResponseView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, response_id):
        try:
            response = UserResponse.objects.get(id=response_id)
            
            # Verify ownership through daily_record
            if response.daily_record.user != request.user:
                return Response({"error": "You don't have permission to delete this response"}, 
                              status=status.HTTP_403_FORBIDDEN)
                
            response.delete()
            return Response({"message": "Response deleted successfully"}, status=status.HTTP_200_OK)
            
        except UserResponse.DoesNotExist:
            return Response({"error": "Response not found"}, status=status.HTTP_404_NOT_FOUND)





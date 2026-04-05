from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from tracker.models import DailyRecord
from responses.models import UserResponse
from datetime import datetime
from django.utils import timezone
from django.db.models import Q

# Create your views here.
class QuestionAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Get parameters from request body
        question_id = request.data.get('question_id')
        start_date = request.data.get('start_date')  # Format: YYYY-MM-DD
        end_date = request.data.get('end_date')  # Format: YYYY-MM-DD
        
        # Validate required parameters
        if not question_id:
            return Response({"error": "question_id is required in request body"}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        try:
            question_id = int(question_id)
        except ValueError:
            return Response({"error": "question_id must be a valid integer"}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        # Validate date format and range
        try:
            if start_date:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            if end_date:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({"error": "Invalid date format. Use YYYY-MM-DD"}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        # Build query for daily records
        daily_records_query = Q(user=request.user)
        if start_date:
            daily_records_query &= Q(date__gte=start_date)
        if end_date:
            daily_records_query &= Q(date__lte=end_date)
            
        # Get daily records within date range
        daily_records = DailyRecord.objects.filter(daily_records_query)
        
        # Get responses for the specified question
        responses = UserResponse.objects.filter(
            daily_record__in=daily_records,
            question_id=question_id
        ).select_related('question', 'daily_record')
        
        if not responses.exists():
            return Response({
                'question_id': question_id,
                'start_date': start_date.isoformat() if start_date else None,
                'end_date': end_date.isoformat() if end_date else None,
                'question_text': None,
                'responses': []
            }, status=status.HTTP_200_OK)
        
        # Get the first response to access question text
        first_response = responses.first()
        
        # Organize responses
        response_data = [{
            'date': response.daily_record.date.isoformat(),
            'answer': response.answer,
            'timestamp': response.timestamp.isoformat()
        } for response in responses]
        
        return Response({
            'question_id': question_id,
            'question_text': first_response.question.text,
            'start_date': start_date.isoformat() if start_date else None,
            'end_date': end_date.isoformat() if end_date else None,
            'total_responses': len(response_data),
            'responses': response_data
        }, status=status.HTTP_200_OK)



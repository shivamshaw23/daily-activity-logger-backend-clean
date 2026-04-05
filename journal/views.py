from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.core.exceptions import ValidationError
from .models import Journal
from .serializers import JournalSerializer
from tracker.models import DailyRecord

class CreateJournalView(APIView):
    """Create a new journal entry with a title"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        daily_record_id = request.data.get('daily_record')
        if not daily_record_id:
            return Response({"error": "daily_record is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            daily_record = DailyRecord.objects.get(daily_record_id=daily_record_id, user=request.user)
        except (DailyRecord.DoesNotExist, ValidationError, ValueError):
            return Response({"error": "Daily record not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = JournalSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(daily_record=daily_record)
            data = serializer.data
            data['date'] = daily_record.date
            return Response(data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class GetAllJournalsView(APIView):
    """Get all journal entries for a user"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        journals = Journal.objects.filter(daily_record__user=request.user).order_by('-daily_record__date', '-created_at')
        serializer = JournalSerializer(journals, many=True)
        
        # Add date information to each journal
        journal_data = []
        journals = list(journals)
        for data, journal in zip(serializer.data, journals):
            data['date'] = journal.daily_record.date
            journal_data.append(data)
        
        return Response(journal_data)

class GetJournalsByDateView(APIView):
    """Get all journal entries for a specific date"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        daily_record_id = request.query_params.get('daily_record_id')
        
        if not daily_record_id:
            return Response({"error": "daily_record_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            daily_record = DailyRecord.objects.get(daily_record_id=daily_record_id, user=request.user)
        except (DailyRecord.DoesNotExist, ValidationError, ValueError):
            return Response({"error": "Daily record not found"}, status=status.HTTP_404_NOT_FOUND)
        
        journals = Journal.objects.filter(daily_record=daily_record).order_by('created_at')
        serializer = JournalSerializer(journals, many=True)
        
        # Add date information to each journal
        journal_data = []
        journals = list(journals)
        for data, journal in zip(serializer.data, journals):
            data['date'] = daily_record.date
            journal_data.append(data)
        
        return Response(journal_data)

class GetJournalsByDateRangeView(APIView):
    """Get all journal entries within a date range"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {"error": "Both start_date and end_date are required (format: YYYY-MM-DD)"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            from datetime import datetime
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {"error": "Invalid date format. Use YYYY-MM-DD"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if start > end:
            return Response(
                {"error": "start_date cannot be after end_date"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Filter journals by date range through the daily_record relationship
        journals = Journal.objects.filter(
            daily_record__user=request.user,
            daily_record__date__gte=start,
            daily_record__date__lte=end
        ).order_by('-daily_record__date', '-created_at')
        
        serializer = JournalSerializer(journals, many=True)
        
        # Add date information to each journal
        journal_data = []
        journals_list = list(journals)
        for i, journal in enumerate(journals_list):
            data = serializer.data[i]
            data['date'] = journal.daily_record.date
            journal_data.append(data)
        
        return Response({
            "count": len(journal_data),
            "start_date": start_date,
            "end_date": end_date,
            "journals": journal_data
        })


class JournalDetailView(APIView):
    """Get, update, or delete a specific journal entry"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, journal_id):
        journal = get_object_or_404(Journal, id=journal_id, daily_record__user=request.user)
        serializer = JournalSerializer(journal)
        data = serializer.data
        data['date'] = journal.daily_record.date
        return Response(data)
    
    def put(self, request, journal_id):
        journal = get_object_or_404(Journal, id=journal_id, daily_record__user=request.user)
        serializer = JournalSerializer(journal, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, journal_id):
        journal = get_object_or_404(Journal, id=journal_id, daily_record__user=request.user)
        journal.delete()
        return Response({"message": "Journal deleted successfully"}, status=status.HTTP_200_OK) 

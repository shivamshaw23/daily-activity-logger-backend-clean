# questions/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from .models import Question, Section
from .serializers import QuestionSerializer, SectionSerializer

class AddQuestionView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = QuestionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class FetchAllQuestionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        questions = Question.objects.all()
        serializer = QuestionSerializer(questions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UpdateQuestionView(APIView):
    permission_classes = [IsAdminUser]

    def put(self, request, id):
        try:
            question = Question.objects.get(id=id)
        except Question.DoesNotExist:
            return Response({"error": "Question not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = QuestionSerializer(question, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class DeleteQuestionView(APIView):
    permission_classes = [IsAdminUser]

    def delete(self, request, id):
        try:
            question = Question.objects.get(id=id)
        except Question.DoesNotExist:
            return Response({"error": "Question not found"}, status=status.HTTP_404_NOT_FOUND)

        question.delete()
        return Response({"message": "Question deleted successfully"}, status=status.HTTP_200_OK)

class AddSectionView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = SectionSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class GetSectionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sections = Section.objects.all()
        serializer = SectionSerializer(sections, many=True)
        return Response(serializer.data)

class FetchQuestionsBySectionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, section_name):
        try:
            section = Section.objects.get(name=section_name)
        except Section.DoesNotExist:
            return Response({"error": "Section not found"}, status=status.HTTP_404_NOT_FOUND)

        questions = section.questions.all()
        serializer = QuestionSerializer(questions, many=True)
        return Response(serializer.data)

class UpdateSectionTagsView(APIView):
    permission_classes = [IsAdminUser]

    def put(self, request, section_name):
        try:
            section = Section.objects.get(name=section_name)
        except Section.DoesNotExist:
            return Response({"error": "Section not found"}, status=status.HTTP_404_NOT_FOUND)

        tags = request.data.get("tags", [])
        if not isinstance(tags, list):
            return Response({"error": "Tags must be a list"}, status=status.HTTP_400_BAD_REQUEST)

        section.tags = tags
        section.save()
        return Response({"message": "Tags updated successfully", "tags": tags}, status=status.HTTP_200_OK)
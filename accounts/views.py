from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.conf import settings
from .models import EmergencyContact, EmergencyMessage
from .serializers import (
    UserSerializer, LoginSerializer,
    UserGenderSerializer, UserProfileSerializer,
    EmergencyContactSerializer, EmergencyContactCreateSerializer,
    EmergencyContactUpdateSerializer,
    EmergencyMessageSerializer, EmergencyMessageCreateSerializer,
    EmergencyMessageUpdateSerializer,
)
from django.contrib.auth import logout as django_logout
import logging

logger = logging.getLogger(__name__)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"status": True, "data": serializer.data}, status=status.HTTP_201_CREATED)
        return Response({"status": False, "message": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data
            refresh = RefreshToken.for_user(user)

            response = Response({
                "status": True,
                "data": {
                    "access": str(refresh.access_token),
                    "username": user.username,
                    "gender": user.gender,
                    "custom_gender": user.custom_gender,
                    "age": user.age,
                    "menstrual_preference": user.menstrual_preference,
                    "is_admin": user.is_staff or user.is_superuser,
                    "is_active": user.is_active,
                }
            }, status=status.HTTP_200_OK)

            # Set HTTP-only refresh token cookie
            response.set_cookie(
                key='refresh_token',
                value=str(refresh),   
                httponly=True,
                secure=False,  # Set False for localhost dev if needed
                samesite='Lax',
                path='/',
                domain='localhost',
                max_age=settings.REFRESH_TOKEN_EXPIRE * 86400  # in seconds
            )
            return response

        return Response({"status": False, "message": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


class RefreshTokenView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            refresh_token = request.COOKIES.get('refresh_token')
            if not refresh_token:
                raise Exception("No refresh token found.")

            refresh = RefreshToken(refresh_token)
            access_token = str(refresh.access_token)

            return Response({
                "status": True,
                "data": {
                    "access": access_token
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "status": False,
                "message": "Invalid or expired token. Please log in again.",
                "error": str(e)
            }, status=status.HTTP_401_UNAUTHORIZED)


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            refresh_token = request.COOKIES.get("refresh_token")

            if refresh_token:
                RefreshToken(refresh_token).blacklist()

            response = Response({
                "status": True,
                "message": "Logged out successfully."
            }, status=status.HTTP_200_OK)

            # Clear the refresh token cookie
            response.delete_cookie('refresh_token')
            django_logout(request)
            return response

        except Exception as e:
            return Response({
                "status": False,
                "message": "Invalid token or already blacklisted"
            }, status=status.HTTP_400_BAD_REQUEST)


class GenderView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserGenderSerializer(request.user)
        return Response({
            "status": True,
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request):
        serializer = UserGenderSerializer(
            request.user, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response({
                "status": True,
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response({
            "status": False,
            "message": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        request.user.custom_gender = None
        request.user.save()
        serializer = UserGenderSerializer(request.user)
        return Response({
            "status": True,
            "message": "Custom gender deleted successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response({
            "status": True,
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def put(self, request):
        serializer = UserProfileSerializer(
            request.user, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response({
                "status": True,
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        return Response({
            "status": False,
            "message": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class EmergencyContactView(APIView):
    """List all emergency contacts (GET) or create a new one (POST)"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List all emergency contacts for the authenticated user"""
        contacts = EmergencyContact.objects.filter(user=request.user)
        serializer = EmergencyContactSerializer(contacts, many=True)
        return Response({
            "status": True,
            "data": {
                "total_contacts": contacts.count(),
                "max_contacts": 4,
                "contacts": serializer.data
            }
        }, status=status.HTTP_200_OK)

    def post(self, request):
        """Create a new emergency contact"""
        serializer = EmergencyContactCreateSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response({
                "status": True,
                "data": EmergencyContactSerializer(serializer.instance).data
            }, status=status.HTTP_201_CREATED)
        return Response({
            "status": False,
            "message": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class EmergencyContactDetailView(APIView):
    """Update (PUT) or delete (DELETE) a specific emergency contact"""
    permission_classes = [IsAuthenticated]

    def put(self, request, contact_id):
        """Update an emergency contact (Row-Level Security enforced)"""
        try:
            contact = EmergencyContact.objects.get(
                id=contact_id,
                user=request.user
            )
        except EmergencyContact.DoesNotExist:
            return Response({
                "status": False,
                "message": "Emergency contact not found."
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = EmergencyContactUpdateSerializer(
            contact, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response({
                "status": True,
                "data": EmergencyContactSerializer(contact).data
            }, status=status.HTTP_200_OK)
        return Response({
            "status": False,
            "message": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, contact_id):
        """Delete an emergency contact (Row-Level Security enforced)"""
        try:
            contact = EmergencyContact.objects.get(
                id=contact_id,
                user=request.user
            )
        except EmergencyContact.DoesNotExist:
            return Response({
                "status": False,
                "message": "Emergency contact not found."
            }, status=status.HTTP_404_NOT_FOUND)

        contact.delete()
        return Response({
            "status": True,
            "message": "Emergency contact deleted successfully."
        }, status=status.HTTP_200_OK)


class EmergencyMessageView(APIView):
    """List all emergency messages (GET) or create a new one (POST)"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List all emergency messages for the authenticated user"""
        messages = EmergencyMessage.objects.filter(user=request.user)
        serializer = EmergencyMessageSerializer(messages, many=True)
        return Response(
            {
                "status": True,
                "data": {
                    "total_messages": messages.count(),
                    "max_messages": 5,
                    "messages": serializer.data,
                },
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        """Create a new emergency message"""
        serializer = EmergencyMessageCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(
                {"status": True, "data": EmergencyMessageSerializer(serializer.instance).data},
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {"status": False, "message": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )


class EmergencyMessageDetailView(APIView):
    """Update (PUT) or delete (DELETE) a specific emergency message"""
    permission_classes = [IsAuthenticated]

    def put(self, request, message_id):
        """Update an emergency message (Row-Level Security enforced)"""
        try:
            message = EmergencyMessage.objects.get(id=message_id, user=request.user)
        except EmergencyMessage.DoesNotExist:
            return Response(
                {"status": False, "message": "Emergency message not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = EmergencyMessageUpdateSerializer(message, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"status": True, "data": EmergencyMessageSerializer(message).data},
                status=status.HTTP_200_OK,
            )
        return Response(
            {"status": False, "message": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, message_id):
        """Delete an emergency message (Row-Level Security enforced)"""
        try:
            message = EmergencyMessage.objects.get(id=message_id, user=request.user)
        except EmergencyMessage.DoesNotExist:
            return Response(
                {"status": False, "message": "Emergency message not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        message.delete()
        return Response(
            {"status": True, "message": "Emergency message deleted successfully."},
            status=status.HTTP_204_NO_CONTENT,
        )

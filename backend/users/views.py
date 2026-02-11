from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django.shortcuts import render

# Create your views here.

from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
)

User = get_user_model()


class RegisterView(APIView):
    """
    POST /auth/register

    Request body:
      {"email": "...", "password": "...", "password_confirmation": "...", "first_name": "..."}

    Response (201):
      { "user": {...}, "access_token": "...", "refresh_token": "..." }

    Notes:
    - Uses RegisterSerializer for validation and user creation
    - Generates JWT tokens via RefreshToken.for_user(user)
    - Does NOT expose password or password_confirmation
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate tokens for immediate authentication
        refresh = RefreshToken.for_user(user)

        data = {
            'user': UserSerializer(user).data,
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
        }

        return Response(data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """
    POST /auth/login

    Request body:
      {"email": "...", "password": "..."}

    Response (200):
      { "user": {...}, "access_token": "...", "refresh_token": "..." }

    Notes:
    - Delegates authentication logic to LoginSerializer.validate()
    - LoginSerializer will attach 'user', 'access_token', 'refresh_token' to validated_data
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        user = validated['user']
        data = {
            'user': UserSerializer(user).data,
            'access_token': validated['access_token'],
            'refresh_token': validated['refresh_token'],
        }

        return Response(data, status=status.HTTP_200_OK)


class MeView(APIView):
    """
    GET /auth/me

    Protected endpoint that returns the currently authenticated user's info.
    - Requires JWT Authorization header: `Authorization: Bearer <access_token>`
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """
    POST /auth/logout

    Optional endpoint. In this simple implementation we do not maintain a
    server-side token blacklist. Logout is primarily a client-side concern
    (remove tokens from local storage). This endpoint exists to provide a
    clear response and can be extended later to blacklist refresh tokens.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # If token blacklist is implemented, accept refresh token and blacklist it here.
        return Response({"message": "Logged out successfully"}, status=status.HTTP_200_OK)


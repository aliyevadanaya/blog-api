from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.auths.constants import (
    ACCESS_TOKEN_HEADER,
    REFRESH_TOKEN_HEADER,
)
from apps.auths.serializers import (
    LoginSerializer,
    RegisterSerializer,
    UserProfileSerializer,
)


class UserViewSet(viewsets.ViewSet):
    """Handle user registration, login and profile operations."""
    
    serializer_class = UserProfileSerializer

    def get_permissions(self):
        if self.action in {"register", "login"}:
            return [AllowAny()]
        return super().get_permissions()

    @action(
        detail=False,
        methods=["post"],
        url_path="register",
        permission_classes=[AllowAny],
    )
    def register(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        response_serializer = UserProfileSerializer(user)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="login",
        permission_classes=[AllowAny],
    )
    def login(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        response_serializer = UserProfileSerializer(user)
        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
            headers={
                ACCESS_TOKEN_HEADER: str(access),
                REFRESH_TOKEN_HEADER: str(refresh),
            },
        )

    @action(
        detail=False,
        methods=["get", "patch"],
        url_path="me",
    )
    def me(self, request):
        if request.method == "GET":
            serializer = UserProfileSerializer(request.user)
            return Response(serializer.data)

        serializer = UserProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class TokenRefreshHeaderView(TokenRefreshView):
    """Refresh JWT access tokens and return them in response headers."""
    
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        if response.status_code == status.HTTP_200_OK:
            access_token = response.data.pop("access")
            response.headers[ACCESS_TOKEN_HEADER] = access_token

        return response

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.utils import extend_schema
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from materials.views import CourseViewSet

router = DefaultRouter()
router.register("courses", CourseViewSet, basename="course")


@extend_schema(tags=["Авторизация"], summary="Получить JWT-токены по email и паролю")
class EmailTokenObtainPairView(TokenObtainPairView):
    """Вернуть пару access и refresh для зарегистрированного email."""


@extend_schema(tags=["Авторизация"], summary="Обновить access-токен")
class EmailTokenRefreshView(TokenRefreshView):
    """Обновить access-токен с помощью refresh."""

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/", include("materials.urls")),
    path("api/", include("users.urls")),
    path("api/token/", EmailTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", EmailTokenRefreshView.as_view(), name="token_refresh"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

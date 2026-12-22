from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from materials.views import CourseViewSet

router = DefaultRouter()
router.register("courses", CourseViewSet, basename="course")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/", include("materials.urls")),
    path("api/", include("users.urls")),
]

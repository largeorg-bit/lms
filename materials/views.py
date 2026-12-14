from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Course, Lesson
from .permissions import IsModerator, IsModeratorOrOwner, IsNotModerator, IsOwner
from .serializers import CourseSerializer, LessonSerializer


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all().order_by("id").prefetch_related("lessons")
    serializer_class = CourseSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.groups.filter(name="Модераторы").exists():
            return queryset
        return queryset.filter(owner=self.request.user)

    def get_permissions(self):
        if self.action == "create":
            permission_classes = [IsAuthenticated & ~IsModerator]
        elif self.action == "list":
            permission_classes = [IsAuthenticated]
        elif self.action in ("update", "partial_update"):
            permission_classes = [IsAuthenticated & (IsModerator | IsOwner)]
        elif self.action == "destroy":
            permission_classes = [IsAuthenticated & IsNotModerator & IsOwner]
        else:
            permission_classes = [IsAuthenticated & (IsModerator | IsOwner)]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class LessonListCreateAPIView(generics.ListCreateAPIView):
    queryset = Lesson.objects.all().order_by("id")
    serializer_class = LessonSerializer

    def get_queryset(self):
        if self.request.user.groups.filter(name="Модераторы").exists():
            return super().get_queryset()
        return super().get_queryset().filter(owner=self.request.user)

    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated & ~IsModerator]
        elif self.request.method == "GET":
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = [IsAuthenticated & (IsModerator | IsOwner)]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_queryset(self):
        if self.request.user.groups.filter(name="Модераторы").exists():
            return super().get_queryset()
        return super().get_queryset().filter(owner=self.request.user)

    def get_permissions(self):
        if self.request.method == "DELETE":
            permission_classes = [IsAuthenticated & IsNotModerator & IsOwner]
        else:
            permission_classes = [IsAuthenticated & (IsModerator | IsOwner)]
        return [permission() for permission in permission_classes]

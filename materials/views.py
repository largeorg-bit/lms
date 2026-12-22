from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Course, Lesson, Subscription
from .paginators import MaterialPagination
from .permissions import IsModerator, IsModeratorOrOwner, IsNotModerator, IsOwner
from .serializers import CourseSerializer, LessonSerializer


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all().order_by("id").prefetch_related("lessons")
    serializer_class = CourseSerializer
    pagination_class = MaterialPagination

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
    pagination_class = MaterialPagination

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


class SubscriptionRequestSerializer(serializers.Serializer):
    course = serializers.IntegerField(min_value=1)


class SubscriptionAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SubscriptionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        course = get_object_or_404(Course, pk=serializer.validated_data["course"])
        with transaction.atomic():
            # Блокируем пользователя, чтобы два одновременных запроса не создали дубликат.
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            subscription, created = Subscription.objects.get_or_create(user=request.user, course=course)
            if not created:
                subscription.delete()
        message = "Подписка добавлена" if created else "Подписка удалена"
        return Response({"message": message, "is_subscribed": created})

from datetime import timedelta

from django.utils import timezone
from .tasks import notify_course_subscribers
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)
from rest_framework import generics, serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Course, Lesson, Subscription
from .paginators import MaterialPagination
from .permissions import IsModerator, IsModeratorOrOwner, IsNotModerator, IsOwner
from .serializers import CourseSerializer, LessonSerializer


@extend_schema_view(
    list=extend_schema(
        tags=["Курсы"],
        summary="Получить список курсов",
        parameters=[
            OpenApiParameter(
                "page_size",
                OpenApiTypes.INT,
                OpenApiParameter.QUERY,
                description="Количество курсов на странице. По умолчанию 5, максимум 50.",
            ),
        ],
    ),
    create=extend_schema(tags=["Курсы"], summary="Создать курс"),
    retrieve=extend_schema(tags=["Курсы"], summary="Получить курс"),
    update=extend_schema(tags=["Курсы"], summary="Изменить курс"),
    partial_update=extend_schema(tags=["Курсы"], summary="Частично изменить курс"),
    destroy=extend_schema(tags=["Курсы"], summary="Удалить курс"),
)
class CourseViewSet(viewsets.ModelViewSet):
    """CRUD курсов. Списки постраничные, обычный пользователь видит свои курсы."""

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

    @transaction.atomic
    def perform_update(self, serializer):
        course = Course.objects.select_for_update().get(pk=serializer.instance.pk)
        serializer.instance = course
        now = timezone.now()
        recent = course.updated_at and now - course.updated_at < timedelta(hours=4)
        serializer.save(updated_at=now)
        if not recent:
            transaction.on_commit(lambda: notify_course_subscribers.delay(course.pk), robust=True)


@extend_schema_view(
    get=extend_schema(
        tags=["Уроки"],
        summary="Получить список уроков",
        parameters=[
            OpenApiParameter(
                "page_size",
                OpenApiTypes.INT,
                OpenApiParameter.QUERY,
                description="Количество уроков на странице. По умолчанию 5, максимум 50.",
            ),
        ],
    ),
    post=extend_schema(tags=["Уроки"], summary="Создать урок"),
)
class LessonListCreateAPIView(generics.ListCreateAPIView):
    """Получить страницу уроков или создать урок своего курса."""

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


@extend_schema_view(
    get=extend_schema(tags=["Уроки"], summary="Получить урок"),
    put=extend_schema(tags=["Уроки"], summary="Изменить урок"),
    patch=extend_schema(tags=["Уроки"], summary="Частично изменить урок"),
    delete=extend_schema(tags=["Уроки"], summary="Удалить урок"),
)
class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Просмотр и изменение своего урока; модератор может менять любые уроки."""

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


class SubscriptionResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    is_subscribed = serializers.BooleanField()


class SubscriptionAPIView(APIView):
    """Переключить подписку текущего пользователя на указанный курс."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Подписки"],
        summary="Переключить подписку на курс",
        description=(
            "Принимает ID курса. Создаёт подписку, если её ещё нет, либо удаляет "
            "существующую подписку этого пользователя."
        ),
        request=SubscriptionRequestSerializer,
        responses={
            200: SubscriptionResponseSerializer,
            400: OpenApiResponse(description="Некорректный ID курса."),
            404: OpenApiResponse(description="Курс не найден."),
        },
    )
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

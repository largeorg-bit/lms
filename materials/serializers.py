from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from .models import Course, Lesson
from .validators import validate_material_text, validate_youtube_url


class LessonSerializer(serializers.ModelSerializer):
    video_url = serializers.URLField(required=False, allow_blank=True, validators=[validate_youtube_url])

    class Meta:
        model = Lesson
        fields = "__all__"
        read_only_fields = ("owner",)

    def validate(self, attrs):
        for field in ("title", "description"):
            if field in attrs:
                try:
                    validate_material_text(attrs[field])
                except serializers.ValidationError as exc:
                    raise serializers.ValidationError({field: exc.detail})
        return attrs

    def validate_course(self, course):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            is_moderator = request.user.groups.filter(name="Модераторы").exists()
            if not is_moderator and course.owner_id != request.user.id:
                raise serializers.ValidationError("Можно добавлять уроки только в свой курс.")
        return course


class CourseSerializer(serializers.ModelSerializer):
    lesson_count = serializers.SerializerMethodField()
    lessons = LessonSerializer(many=True, read_only=True)
    is_subscribed = serializers.SerializerMethodField()

    @extend_schema_field(OpenApiTypes.BOOL)
    def get_is_subscribed(self, obj) -> bool:
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.subscriptions.filter(user=request.user).exists()

    def validate(self, attrs):
        for field in ("title", "description"):
            if field in attrs:
                try:
                    validate_material_text(attrs[field])
                except serializers.ValidationError as exc:
                    raise serializers.ValidationError({field: exc.detail})
        return attrs

    @extend_schema_field(OpenApiTypes.INT)
    def get_lesson_count(self, obj) -> int:
        return obj.lessons.count()

    class Meta:
        model = Course
        fields = "__all__"
        read_only_fields = ("owner",)

from rest_framework import serializers

from .models import Course, Lesson


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = "__all__"
        read_only_fields = ("owner",)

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

    def get_lesson_count(self, obj):
        return obj.lessons.count()

    class Meta:
        model = Course
        fields = "__all__"
        read_only_fields = ("owner",)

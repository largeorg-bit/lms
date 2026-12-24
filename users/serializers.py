from decimal import Decimal

from rest_framework import serializers

from materials.models import Course, Lesson

from .models import Payment, User


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ("id", "email", "password", "first_name", "last_name", "phone", "city", "avatar")
        read_only_fields = ("id",)

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError({"password": "Укажите пароль."})
        return User.objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class UserRegistrationSerializer(UserSerializer):
    password = serializers.CharField(write_only=True)


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = "__all__"
        read_only_fields = ("stripe_product_id", "stripe_price_id", "stripe_session_id", "payment_url")


class StripePaymentRequestSerializer(serializers.Serializer):
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all(), required=False)
    lesson = serializers.PrimaryKeyRelatedField(queryset=Lesson.objects.all(), required=False)

    def validate(self, attrs):
        course = attrs.get("course")
        lesson = attrs.get("lesson")
        if bool(course) == bool(lesson):
            raise serializers.ValidationError("Укажите курс или урок.")
        item = course or lesson
        if item.price < Decimal("0.50"):
            raise serializers.ValidationError("Цена должна быть не меньше 0,50 рубля.")
        return attrs


class StripeErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()

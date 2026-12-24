from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)
from rest_framework import filters, generics, status
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Payment, User
from .serializers import (
    PaymentSerializer,
    StripeErrorSerializer,
    StripePaymentRequestSerializer,
    UserRegistrationSerializer,
    UserSerializer,
)
from .services import (
    StripeConfigurationError,
    StripeServiceError,
    create_checkout_for_item,
)


@extend_schema_view(
    get=extend_schema(tags=["Пользователи"], summary="Получить список пользователей"),
    post=extend_schema(tags=["Пользователи"], summary="Зарегистрировать пользователя"),
)
class UserListCreateAPIView(generics.ListCreateAPIView):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserSerializer

    def get_serializer_class(self):
        if self.request.method == "POST":
            return UserRegistrationSerializer
        return UserSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]


@extend_schema_view(
    get=extend_schema(tags=["Пользователи"], summary="Получить пользователя"),
    put=extend_schema(tags=["Пользователи"], summary="Изменить пользователя"),
    patch=extend_schema(tags=["Пользователи"], summary="Частично изменить пользователя"),
    delete=extend_schema(tags=["Пользователи"], summary="Удалить пользователя"),
)
class UserRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]


@extend_schema_view(
    get=extend_schema(
        tags=["Платежи"],
        summary="Получить список платежей",
        parameters=[
            OpenApiParameter(
                name="ordering",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                enum=["payment_date", "-payment_date"],
                description="Сортировка по дате оплаты. Минус задаёт обратный порядок.",
            ),
        ],
    )
)
class PaymentListAPIView(generics.ListAPIView):
    """Список платежей с фильтрами course, lesson, payment_method и ordering."""

    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["course", "lesson", "payment_method"]
    ordering_fields = ["payment_date"]
    ordering = ["-payment_date"]


class StripeCheckoutAPIView(APIView):
    """Создать Stripe Checkout Session для платного курса или урока."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Платежи"],
        summary="Создать оплату через Stripe",
        description=(
            "Принимает ID курса или урока с заданной ценой. Создаёт продукт, цену и "
            "Checkout Session в Stripe, затем сохраняет их ID и ссылку на оплату."
        ),
        request=StripePaymentRequestSerializer,
        responses={
            201: PaymentSerializer,
            400: OpenApiResponse(description="Нужно указать один материал с положительной ценой."),
            401: OpenApiResponse(description="Передайте действующий JWT."),
            502: StripeErrorSerializer,
            503: StripeErrorSerializer,
        },
        examples=[
            OpenApiExample("Оплата курса", value={"course": 1}, request_only=True),
            OpenApiExample("Оплата урока", value={"lesson": 1}, request_only=True),
        ],
    )
    def post(self, request):
        request_serializer = StripePaymentRequestSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        course = request_serializer.validated_data.get("course")
        lesson = request_serializer.validated_data.get("lesson")
        item = course or lesson
        item_type = "course" if course else "lesson"

        try:
            stripe_data = create_checkout_for_item(request.user, item, item_type)
        except StripeServiceError as error:
            api_error = APIException({"detail": str(error)})
            api_error.status_code = (
                status.HTTP_503_SERVICE_UNAVAILABLE
                if isinstance(error, StripeConfigurationError)
                else status.HTTP_502_BAD_GATEWAY
            )
            raise api_error from error

        payment = Payment.objects.create(
            user=request.user,
            course=course,
            lesson=lesson,
            amount=item.price,
            payment_method="stripe",
            stripe_product_id=stripe_data["product_id"],
            stripe_price_id=stripe_data["price_id"],
            stripe_session_id=stripe_data["session_id"],
            payment_url=stripe_data["payment_url"],
        )
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

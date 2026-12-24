from django.urls import path

from .views import (
    PaymentListAPIView,
    StripeCheckoutAPIView,
    UserListCreateAPIView,
    UserRetrieveUpdateDestroyAPIView,
)

urlpatterns = [
    path("users/", UserListCreateAPIView.as_view(), name="user-list-create"),
    path("users/<int:pk>/", UserRetrieveUpdateDestroyAPIView.as_view(), name="user-detail"),
    path("payments/", PaymentListAPIView.as_view(), name="payment-list"),
    path("payments/stripe/checkout/", StripeCheckoutAPIView.as_view(), name="stripe-checkout"),
]

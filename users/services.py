from decimal import Decimal
import stripe
from django.conf import settings
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError


class StripeServiceError(Exception):
    pass


class StripeConfigurationError(StripeServiceError):
    pass


def get_stripe_client():
    if not settings.STRIPE_SECRET_KEY:
        raise StripeConfigurationError("Не задан STRIPE_SECRET_KEY.")
    if not settings.STRIPE_SUCCESS_URL or not settings.STRIPE_CANCEL_URL:
        raise StripeConfigurationError("Укажите STRIPE_SUCCESS_URL и STRIPE_CANCEL_URL.")
    if "{CHECKOUT_SESSION_ID}" not in settings.STRIPE_SUCCESS_URL:
        raise StripeConfigurationError("В STRIPE_SUCCESS_URL добавьте параметр session_id={CHECKOUT_SESSION_ID}.")
    validator = URLValidator(schemes=["http", "https"])
    for url in (settings.STRIPE_SUCCESS_URL, settings.STRIPE_CANCEL_URL):
        try:
            validator(url.replace("{CHECKOUT_SESSION_ID}", "checkout_session_id"))
        except ValidationError as error:
            raise StripeConfigurationError("Ссылки возврата Stripe должны быть полными HTTP-адресами.") from error
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY)


def create_stripe_product(client, name, description, metadata):
    data = {"name": name, "metadata": metadata}
    if description:
        data["description"] = description
    return client.v1.products.create(data)


def create_stripe_price(client, product_id, amount):
    amount_in_minor_units = int(Decimal(amount) * 100)
    if amount_in_minor_units < 50:
        raise StripeServiceError("Цена должна быть не меньше 50 копеек.")
    return client.v1.prices.create({
        "product": product_id,
        "unit_amount": amount_in_minor_units,
        "currency": "rub",
    })


def create_stripe_checkout_session(client, price_id, user, reference):
    return client.v1.checkout.sessions.create({
        "mode": "payment",
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": settings.STRIPE_SUCCESS_URL,
        "cancel_url": settings.STRIPE_CANCEL_URL,
        "customer_email": user.email,
        "client_reference_id": reference,
        "metadata": {"user_id": str(user.pk)},
    })


def create_checkout_for_item(user, item, item_type):
    try:
        client = get_stripe_client()
        metadata = {f"{item_type}_id": str(item.pk), "user_id": str(user.pk)}
        product = create_stripe_product(client, item.title, item.description, metadata)
        price = create_stripe_price(client, product.id, item.price)
        session = create_stripe_checkout_session(
            client,
            price.id,
            user,
            f"{item_type}:{item.pk}:user:{user.pk}",
        )
    except stripe.StripeError as error:
        detail = getattr(error, "user_message", None) or str(error)
        raise StripeServiceError(f"Stripe не создал платёж. {detail[:300]}") from error
    if not session.url:
        raise StripeServiceError("Stripe создал сессию без ссылки на оплату.")
    return {
        "product_id": product.id,
        "price_id": price.id,
        "session_id": session.id,
        "payment_url": session.url,
    }

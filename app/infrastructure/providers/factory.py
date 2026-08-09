from app.core.config import settings
from app.infrastructure.providers.base import PaymentProvider
from app.infrastructure.providers.mock import MockPaymentProvider
from app.infrastructure.stripe.provider import StripePaymentProvider


def get_payment_provider(mode: str = None) -> PaymentProvider:
    provider_mode = mode or settings.PAYMENT_PROVIDER_MODE
    if provider_mode.lower() == "stripe":
        return StripePaymentProvider()
    return MockPaymentProvider()

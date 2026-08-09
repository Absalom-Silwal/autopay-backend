from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ProviderCustomerResult:
    provider_customer_id: str
    raw_response: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProviderPaymentMethodResult:
    provider_payment_method_id: str
    type: str = "card"
    raw_response: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProviderPaymentResult:
    provider_payment_id: str
    status: str  # "succeeded", "failed", "processing"
    failure_code: Optional[str] = None
    failure_message: Optional[str] = None
    is_transient_failure: bool = False
    raw_response: Dict[str, Any] = field(default_factory=dict)


class PaymentProvider(ABC):
    """Abstract interface for external payment providers (Stripe, Mock, etc.)."""

    @abstractmethod
    async def create_customer(
        self, name: str, email: str, phone: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None
    ) -> ProviderCustomerResult:
        pass

    @abstractmethod
    async def attach_payment_method(
        self, provider_customer_id: str, payment_method_token: str
    ) -> ProviderPaymentMethodResult:
        pass

    @abstractmethod
    async def process_payment(
        self,
        amount_cents: int,
        currency: str,
        provider_customer_id: str,
        provider_payment_method_id: str,
        idempotency_key: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ProviderPaymentResult:
        pass

    @abstractmethod
    async def refund_payment(
        self, provider_payment_id: str, amount_cents: Optional[int] = None
    ) -> ProviderPaymentResult:
        pass

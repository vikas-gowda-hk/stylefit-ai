"""Payment gateway interface and the mock used in development. No real money ever moves here."""

from __future__ import annotations

import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from app.core.exceptions import PaymentDeclinedError
from app.models.commerce import PaymentMethod, PaymentStatus

DECLINE_TOKEN = "mock_decline"


@dataclass(frozen=True, slots=True)
class PaymentResult:
    status: PaymentStatus
    reference: str | None


class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount: Decimal, method: PaymentMethod, token: str | None) -> PaymentResult:
        """Charge the customer, or raise PaymentDeclinedError."""

    @abstractmethod
    def refund(self, reference: str | None) -> None: ...


class MockPaymentGateway(PaymentGateway):
    """Approves everything except the token `mock_decline`, so both outcomes can be tested."""

    def charge(self, amount: Decimal, method: PaymentMethod, token: str | None) -> PaymentResult:
        if method is PaymentMethod.CASH_ON_DELIVERY:
            return PaymentResult(PaymentStatus.PENDING, None)
        if token == DECLINE_TOKEN:
            raise PaymentDeclinedError("The test card was declined. No order was placed.")
        return PaymentResult(PaymentStatus.PAID, f"MOCK-{secrets.token_hex(6).upper()}")

    def refund(self, reference: str | None) -> None:
        return None


def get_payment_gateway() -> PaymentGateway:
    return MockPaymentGateway()

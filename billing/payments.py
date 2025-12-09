"""
Payment Processing
Owner: Dev (Coder Agent)

Payment integration and processing.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from .models import (
    Invoice,
    InvoiceStatus,
    PaymentMethod,
    PaymentStatus,
    Credit,
)

logger = logging.getLogger(__name__)


@dataclass
class PaymentResult:
    """Result of payment attempt."""
    success: bool = False
    payment_id: str = ""
    status: PaymentStatus = PaymentStatus.PENDING

    # Transaction details
    amount: float = 0.0
    currency: str = "USD"
    method_type: str = ""

    # External references
    external_id: Optional[str] = None  # Stripe charge ID
    receipt_url: Optional[str] = None

    # Error info
    error: Optional[str] = None
    error_code: Optional[str] = None
    is_retryable: bool = False

    # Metadata
    processed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "payment_id": self.payment_id,
            "status": self.status.value,
            "amount": self.amount,
            "currency": self.currency,
            "error": self.error,
            "processed_at": self.processed_at.isoformat(),
        }


class PaymentProcessor(ABC):
    """Abstract payment processor."""

    @abstractmethod
    async def charge(
        self,
        amount: float,
        currency: str,
        payment_method_id: str,
        description: str = "",
        metadata: Dict[str, Any] = None,
    ) -> PaymentResult:
        """Charge a payment method."""
        pass

    @abstractmethod
    async def refund(
        self,
        payment_id: str,
        amount: float = None,
        reason: str = "",
    ) -> PaymentResult:
        """Refund a payment."""
        pass

    @abstractmethod
    async def create_payment_method(
        self,
        organization_id: str,
        token: str,
    ) -> PaymentMethod:
        """Create a payment method from token."""
        pass


class StripeIntegration(PaymentProcessor):
    """
    Stripe payment integration.

    Placeholder for Stripe API integration.
    """

    def __init__(
        self,
        api_key: str = "",
        webhook_secret: str = "",
    ):
        self.api_key = api_key
        self.webhook_secret = webhook_secret
        self._client = None

        self._payment_methods: Dict[str, PaymentMethod] = {}
        self._payments: Dict[str, PaymentResult] = {}

    async def _ensure_client(self):
        """Initialize Stripe client."""
        if self._client is None:
            # Would initialize stripe here
            logger.info("Would initialize Stripe client")

    async def charge(
        self,
        amount: float,
        currency: str,
        payment_method_id: str,
        description: str = "",
        metadata: Dict[str, Any] = None,
    ) -> PaymentResult:
        """Charge a payment method."""
        await self._ensure_client()

        import uuid
        payment_id = str(uuid.uuid4())

        try:
            # Would call Stripe API here
            logger.info(
                f"Would charge ${amount} {currency} on payment method {payment_method_id}"
            )

            result = PaymentResult(
                success=True,
                payment_id=payment_id,
                status=PaymentStatus.SUCCEEDED,
                amount=amount,
                currency=currency,
                method_type="card",
                external_id=f"ch_{payment_id[:24]}",
            )

            self._payments[payment_id] = result
            return result

        except Exception as e:
            return PaymentResult(
                success=False,
                payment_id=payment_id,
                status=PaymentStatus.FAILED,
                amount=amount,
                currency=currency,
                error=str(e),
                is_retryable=True,
            )

    async def refund(
        self,
        payment_id: str,
        amount: float = None,
        reason: str = "",
    ) -> PaymentResult:
        """Refund a payment."""
        await self._ensure_client()

        original = self._payments.get(payment_id)
        if not original:
            return PaymentResult(
                success=False,
                error="Original payment not found",
            )

        refund_amount = amount or original.amount

        try:
            # Would call Stripe API here
            logger.info(f"Would refund ${refund_amount} for payment {payment_id}")

            return PaymentResult(
                success=True,
                payment_id=f"refund_{payment_id}",
                status=PaymentStatus.REFUNDED,
                amount=refund_amount,
                currency=original.currency,
            )

        except Exception as e:
            return PaymentResult(
                success=False,
                error=str(e),
            )

    async def create_payment_method(
        self,
        organization_id: str,
        token: str,
    ) -> PaymentMethod:
        """Create payment method from token."""
        await self._ensure_client()

        import uuid

        # Would call Stripe API here
        logger.info(f"Would create payment method from token for {organization_id}")

        method = PaymentMethod(
            id=str(uuid.uuid4()),
            organization_id=organization_id,
            type="card",
            is_default=len(self._payment_methods) == 0,
            card_brand="visa",
            card_last4="4242",
            card_exp_month=12,
            card_exp_year=2025,
            external_id=f"pm_{uuid.uuid4().hex[:24]}",
        )

        self._payment_methods[method.id] = method
        return method

    async def create_customer(
        self,
        organization_id: str,
        email: str,
        name: str = "",
    ) -> str:
        """Create Stripe customer."""
        await self._ensure_client()

        import uuid
        customer_id = f"cus_{uuid.uuid4().hex[:24]}"

        # Would call Stripe API here
        logger.info(f"Would create Stripe customer for {organization_id}")

        return customer_id

    async def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        payment_method_id: str = None,
    ) -> Dict[str, Any]:
        """Create Stripe subscription."""
        await self._ensure_client()

        import uuid
        subscription_id = f"sub_{uuid.uuid4().hex[:24]}"

        # Would call Stripe API here
        logger.info(f"Would create Stripe subscription for customer {customer_id}")

        return {
            "id": subscription_id,
            "status": "active",
            "customer": customer_id,
            "current_period_start": datetime.utcnow().timestamp(),
            "current_period_end": (datetime.utcnow().timestamp()) + (30 * 24 * 60 * 60),
        }

    async def cancel_subscription(
        self,
        subscription_id: str,
        immediate: bool = False,
    ) -> Dict[str, Any]:
        """Cancel Stripe subscription."""
        await self._ensure_client()

        # Would call Stripe API here
        logger.info(f"Would cancel Stripe subscription {subscription_id}")

        return {
            "id": subscription_id,
            "status": "cancelled" if immediate else "active",
            "cancel_at_period_end": not immediate,
        }

    def handle_webhook(self, payload: str, signature: str) -> Dict[str, Any]:
        """Handle Stripe webhook."""
        # Would verify and parse webhook here
        logger.info("Would handle Stripe webhook")

        return {"received": True}


class PaymentService:
    """
    High-level payment service.
    """

    def __init__(
        self,
        processor: PaymentProcessor = None,
    ):
        self.processor = processor or StripeIntegration()
        self._credits: Dict[str, List[Credit]] = {}  # org_id -> credits

    async def pay_invoice(
        self,
        invoice: Invoice,
        payment_method_id: str,
    ) -> PaymentResult:
        """Pay an invoice."""
        if invoice.status == InvoiceStatus.PAID:
            return PaymentResult(
                success=False,
                error="Invoice already paid",
            )

        # Apply any credits first
        remaining = invoice.amount_due
        credits_applied = []

        if invoice.organization_id in self._credits:
            for credit in self._credits[invoice.organization_id]:
                if credit.is_valid():
                    applied = credit.apply(remaining)
                    if applied > 0:
                        remaining -= applied
                        credits_applied.append({
                            "credit_id": credit.id,
                            "amount": applied,
                        })

        # Charge remaining amount
        if remaining > 0:
            result = await self.processor.charge(
                amount=remaining,
                currency=invoice.currency,
                payment_method_id=payment_method_id,
                description=f"Invoice {invoice.invoice_number}",
                metadata={"invoice_id": invoice.id},
            )

            if not result.success:
                return result

            result.amount = invoice.amount_due  # Include credits
        else:
            # Fully covered by credits
            result = PaymentResult(
                success=True,
                status=PaymentStatus.SUCCEEDED,
                amount=invoice.amount_due,
                currency=invoice.currency,
            )

        result.metadata = {"credits_applied": credits_applied}
        return result

    async def add_payment_method(
        self,
        organization_id: str,
        token: str,
        set_default: bool = True,
    ) -> PaymentMethod:
        """Add a payment method."""
        method = await self.processor.create_payment_method(
            organization_id=organization_id,
            token=token,
        )

        if set_default:
            method.is_default = True

        return method

    def add_credit(
        self,
        organization_id: str,
        amount: float,
        credit_type: str = "promotional",
        description: str = "",
        expires_days: int = None,
    ) -> Credit:
        """Add credit to organization account."""
        import uuid
        from datetime import timedelta

        credit = Credit(
            id=str(uuid.uuid4()),
            organization_id=organization_id,
            amount=amount,
            remaining=amount,
            credit_type=credit_type,
            description=description,
        )

        if expires_days:
            credit.expires_at = datetime.utcnow() + timedelta(days=expires_days)

        if organization_id not in self._credits:
            self._credits[organization_id] = []

        self._credits[organization_id].append(credit)
        logger.info(f"Added ${amount} credit to {organization_id}")

        return credit

    def get_credits(self, organization_id: str) -> List[Credit]:
        """Get credits for organization."""
        credits = self._credits.get(organization_id, [])
        return [c for c in credits if c.is_valid()]

    def get_credit_balance(self, organization_id: str) -> float:
        """Get total credit balance."""
        credits = self.get_credits(organization_id)
        return sum(c.remaining for c in credits)

    async def refund_invoice(
        self,
        invoice: Invoice,
        amount: float = None,
        reason: str = "",
    ) -> PaymentResult:
        """Refund an invoice payment."""
        if invoice.status != InvoiceStatus.PAID:
            return PaymentResult(
                success=False,
                error="Invoice not paid",
            )

        if not invoice.payment_intent_id:
            return PaymentResult(
                success=False,
                error="No payment to refund",
            )

        return await self.processor.refund(
            payment_id=invoice.payment_intent_id,
            amount=amount or invoice.amount_paid,
            reason=reason,
        )

    def get_payment_history(
        self,
        organization_id: str,
        limit: int = 50,
    ) -> List[PaymentResult]:
        """Get payment history for organization."""
        # Would query from processor/database
        return []

"""
Invoice Generation
Owner: Dev (Coder Agent)

Invoice creation and management.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from .models import (
    Invoice,
    InvoiceItem,
    InvoiceStatus,
    Subscription,
    BillingPlan,
    UsageType,
)
from .metering import UsageMeter, UsageAggregator
from .plans import PlanManager, OverageHandler

logger = logging.getLogger(__name__)


class BillingCycle(str, Enum):
    """Billing cycle options."""
    MONTHLY = "monthly"
    ANNUAL = "annual"
    QUARTERLY = "quarterly"


@dataclass
class InvoiceConfig:
    """Configuration for invoice generation."""
    tax_rate: float = 0.0  # Percentage
    due_days: int = 30
    currency: str = "USD"
    company_name: str = "AI Agent Suite"
    company_address: str = ""
    invoice_prefix: str = "INV"
    auto_send: bool = True


class InvoiceCalculator:
    """
    Calculates invoice amounts.
    """

    def __init__(
        self,
        plan_manager: PlanManager,
        meter: UsageMeter,
        config: InvoiceConfig = None,
    ):
        self.plan_manager = plan_manager
        self.meter = meter
        self.config = config or InvoiceConfig()
        self.overage_handler = OverageHandler(plan_manager, meter)

    def calculate(
        self,
        organization_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> Dict[str, Any]:
        """Calculate invoice amounts for period."""
        subscription = self.plan_manager.get_subscription(organization_id)
        plan = self.plan_manager.get_current_plan(organization_id)

        if not subscription or not plan:
            return {"error": "No active subscription"}

        items = []
        subtotal = 0.0

        # Base subscription fee
        if plan.base_price > 0:
            items.append({
                "description": f"{plan.name} Plan - {plan.billing_period}",
                "quantity": 1,
                "unit_price": plan.base_price,
                "total": plan.base_price,
            })
            subtotal += plan.base_price

        # Calculate overages
        overages = self.overage_handler.calculate_overage(
            organization_id,
            period_start,
            period_end,
        )

        for usage_type, overage_data in overages.get("by_type", {}).items():
            if overage_data["overage_cost"] > 0:
                items.append({
                    "description": f"Overage: {usage_type}",
                    "quantity": overage_data["overage_quantity"],
                    "unit_price": overage_data["overage_rate"],
                    "total": overage_data["overage_cost"],
                    "usage_type": usage_type,
                })
                subtotal += overage_data["overage_cost"]

        # Calculate tax
        tax = subtotal * (self.config.tax_rate / 100)
        total = subtotal + tax

        return {
            "items": items,
            "subtotal": round(subtotal, 2),
            "tax": round(tax, 2),
            "tax_rate": self.config.tax_rate,
            "total": round(total, 2),
            "currency": self.config.currency,
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
        }


class InvoiceGenerator:
    """
    Generates invoices.
    """

    def __init__(
        self,
        plan_manager: PlanManager,
        meter: UsageMeter,
        config: InvoiceConfig = None,
    ):
        self.plan_manager = plan_manager
        self.meter = meter
        self.config = config or InvoiceConfig()
        self.calculator = InvoiceCalculator(plan_manager, meter, config)

        self._invoices: Dict[str, Invoice] = {}
        self._invoice_counter = 0

    def _generate_invoice_number(self) -> str:
        """Generate unique invoice number."""
        self._invoice_counter += 1
        date_str = datetime.utcnow().strftime("%Y%m")
        return f"{self.config.invoice_prefix}-{date_str}-{self._invoice_counter:05d}"

    def generate(
        self,
        organization_id: str,
        period_start: datetime = None,
        period_end: datetime = None,
    ) -> Invoice:
        """Generate invoice for organization."""
        subscription = self.plan_manager.get_subscription(organization_id)

        if not subscription:
            raise ValueError(f"No subscription for organization: {organization_id}")

        # Default to current billing period
        if not period_start:
            period_start = subscription.current_period_start
        if not period_end:
            period_end = subscription.current_period_end or datetime.utcnow()

        # Calculate amounts
        calculation = self.calculator.calculate(
            organization_id,
            period_start,
            period_end,
        )

        if "error" in calculation:
            raise ValueError(calculation["error"])

        # Create invoice
        invoice = Invoice(
            organization_id=organization_id,
            subscription_id=subscription.id,
            invoice_number=self._generate_invoice_number(),
            status=InvoiceStatus.DRAFT,
            due_date=datetime.utcnow() + timedelta(days=self.config.due_days),
            subtotal=calculation["subtotal"],
            tax=calculation["tax"],
            total=calculation["total"],
            amount_due=calculation["total"],
            currency=calculation["currency"],
            period_start=period_start,
            period_end=period_end,
        )

        # Add items
        for item_data in calculation["items"]:
            item = InvoiceItem(
                description=item_data["description"],
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"],
                total=item_data["total"],
                usage_type=UsageType(item_data["usage_type"]) if "usage_type" in item_data else None,
                usage_period_start=period_start,
                usage_period_end=period_end,
            )
            invoice.items.append(item)

        self._invoices[invoice.id] = invoice
        logger.info(f"Generated invoice {invoice.invoice_number} for {organization_id}")

        return invoice

    def finalize(self, invoice_id: str) -> Invoice:
        """Finalize draft invoice."""
        invoice = self._invoices.get(invoice_id)
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")

        if invoice.status != InvoiceStatus.DRAFT:
            raise ValueError(f"Invoice is not in draft status: {invoice.status}")

        invoice.status = InvoiceStatus.PENDING
        logger.info(f"Finalized invoice {invoice.invoice_number}")

        return invoice

    def mark_paid(
        self,
        invoice_id: str,
        amount: float = None,
        payment_intent_id: str = None,
    ) -> Invoice:
        """Mark invoice as paid."""
        invoice = self._invoices.get(invoice_id)
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")

        invoice.status = InvoiceStatus.PAID
        invoice.amount_paid = amount or invoice.total
        invoice.amount_due = max(0, invoice.total - invoice.amount_paid)
        invoice.paid_at = datetime.utcnow()

        if payment_intent_id:
            invoice.payment_intent_id = payment_intent_id

        logger.info(f"Marked invoice {invoice.invoice_number} as paid")
        return invoice

    def void(self, invoice_id: str) -> Invoice:
        """Void an invoice."""
        invoice = self._invoices.get(invoice_id)
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")

        if invoice.status == InvoiceStatus.PAID:
            raise ValueError("Cannot void a paid invoice")

        invoice.status = InvoiceStatus.CANCELLED
        logger.info(f"Voided invoice {invoice.invoice_number}")

        return invoice

    def get_invoice(self, invoice_id: str) -> Optional[Invoice]:
        """Get invoice by ID."""
        return self._invoices.get(invoice_id)

    def get_invoices(
        self,
        organization_id: str = None,
        status: InvoiceStatus = None,
        limit: int = 100,
    ) -> List[Invoice]:
        """Get invoices with filtering."""
        invoices = list(self._invoices.values())

        if organization_id:
            invoices = [i for i in invoices if i.organization_id == organization_id]

        if status:
            invoices = [i for i in invoices if i.status == status]

        return sorted(invoices, key=lambda i: i.created_at, reverse=True)[:limit]

    def get_overdue_invoices(self) -> List[Invoice]:
        """Get overdue invoices."""
        now = datetime.utcnow()
        overdue = []

        for invoice in self._invoices.values():
            if invoice.status == InvoiceStatus.PENDING:
                if invoice.due_date and invoice.due_date < now:
                    invoice.status = InvoiceStatus.OVERDUE
                    overdue.append(invoice)

        return overdue

    def apply_credit(
        self,
        invoice_id: str,
        credit_amount: float,
    ) -> Invoice:
        """Apply credit to invoice."""
        invoice = self._invoices.get(invoice_id)
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")

        applied = min(credit_amount, invoice.amount_due)
        invoice.amount_paid += applied
        invoice.amount_due -= applied

        if invoice.amount_due <= 0:
            invoice.status = InvoiceStatus.PAID
            invoice.paid_at = datetime.utcnow()

        # Add credit item
        credit_item = InvoiceItem(
            description="Credit Applied",
            quantity=1,
            unit_price=-applied,
            total=-applied,
        )
        invoice.items.append(credit_item)

        logger.info(f"Applied ${applied} credit to invoice {invoice.invoice_number}")
        return invoice

    def generate_statement(
        self,
        organization_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> Dict[str, Any]:
        """Generate account statement."""
        invoices = [
            i for i in self._invoices.values()
            if i.organization_id == organization_id
            and start_date <= i.created_at <= end_date
        ]

        total_billed = sum(i.total for i in invoices)
        total_paid = sum(i.amount_paid for i in invoices)
        total_outstanding = sum(
            i.amount_due for i in invoices
            if i.status in [InvoiceStatus.PENDING, InvoiceStatus.OVERDUE]
        )

        return {
            "organization_id": organization_id,
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
            "invoice_count": len(invoices),
            "total_billed": total_billed,
            "total_paid": total_paid,
            "total_outstanding": total_outstanding,
            "invoices": [i.to_dict() for i in sorted(invoices, key=lambda i: i.created_at)],
        }


class BillingScheduler:
    """
    Schedules recurring billing.
    """

    def __init__(
        self,
        generator: InvoiceGenerator,
        plan_manager: PlanManager,
    ):
        self.generator = generator
        self.plan_manager = plan_manager
        self._last_run: Dict[str, datetime] = {}

    def run_billing_cycle(self) -> List[Invoice]:
        """Run billing for all due subscriptions."""
        invoices = []
        now = datetime.utcnow()

        for org_id, subscription in list(self.plan_manager._subscriptions.items()):
            if not subscription.is_active():
                continue

            # Check if period ended
            if subscription.current_period_end and subscription.current_period_end <= now:
                try:
                    # Generate invoice for ended period
                    invoice = self.generator.generate(org_id)
                    invoice = self.generator.finalize(invoice.id)
                    invoices.append(invoice)

                    # Start new period
                    subscription.current_period_start = subscription.current_period_end
                    plan = self.plan_manager.get_plan(subscription.plan_id)

                    if plan and plan.billing_period == "month":
                        subscription.current_period_end = subscription.current_period_start + timedelta(days=30)
                    else:
                        subscription.current_period_end = subscription.current_period_start + timedelta(days=365)

                    logger.info(f"Renewed subscription for {org_id}")

                except Exception as e:
                    logger.error(f"Failed to bill {org_id}: {e}")

        return invoices

    def preview_upcoming(
        self,
        organization_id: str,
    ) -> Dict[str, Any]:
        """Preview upcoming invoice."""
        subscription = self.plan_manager.get_subscription(organization_id)
        if not subscription:
            return {"error": "No subscription"}

        return self.generator.calculator.calculate(
            organization_id,
            subscription.current_period_start,
            subscription.current_period_end or datetime.utcnow(),
        )

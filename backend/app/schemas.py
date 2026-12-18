import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, model_validator


class MagicLinkRequest(BaseModel):
    email: EmailStr


class MagicLinkResponse(BaseModel):
    ok: bool
    dev_token: str | None = None


class ConsumeRequest(BaseModel):
    token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    display_name: str | None
    features: list[str]
    ai_enabled: bool = True
    onboarding_completed_at: datetime | None = None
    tenant_id: uuid.UUID | None = None
    role: str = "student"


class CategoryOut(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    icon: str
    color: str
    is_default: bool
    model_config = {"from_attributes": True}


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    icon: str = "circle"
    color: str = "#6B6862"


class TransactionCreate(BaseModel):
    amount: float = Field(gt=0)
    currency: str = "RUB"
    category_id: uuid.UUID | None = None
    spent_on: date
    merchant: str | None = None
    note: str | None = None


class TransactionOut(BaseModel):
    id: uuid.UUID
    amount: float
    currency: str
    category_id: uuid.UUID | None
    spent_on: date
    merchant: str | None
    note: str | None
    source: str
    created_at: datetime
    model_config = {"from_attributes": True}


class BudgetOut(BaseModel):
    id: uuid.UUID
    period: str
    amount: float
    currency: str
    updated_at: datetime
    model_config = {"from_attributes": True}


class BudgetUpsert(BaseModel):
    amount: float = Field(gt=0)
    currency: str = "RUB"
    period: str = "month"


class GoalOut(BaseModel):
    id: uuid.UUID
    title: str
    target_amount: float
    current_amount: float
    currency: str
    deadline: date | None
    created_at: datetime
    model_config = {"from_attributes": True}


class GoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    target_amount: float = Field(gt=0)
    currency: str = "RUB"
    deadline: date | None = None


class OnboardingCompleteOut(BaseModel):
    ok: bool
    completed_at: datetime


class InsightOut(BaseModel):
    id: str
    type: str
    title: str
    description: str
    severity: str
    meta: dict = {}


class GoalContribute(BaseModel):
    amount: float = Field(gt=0)


class StreakOut(BaseModel):
    days: int
    last_date: date | None


class ReminderSettingsOut(BaseModel):
    enabled: bool
    hour: int
    model_config = {"from_attributes": True}


class ReminderSettingsUpsert(BaseModel):
    enabled: bool
    hour: int = Field(ge=0, le=23)


class ReminderDueOut(BaseModel):
    due: bool
    reason: str | None = None


class TransactionListOut(BaseModel):
    items: list[TransactionOut]
    total: int
    limit: int
    offset: int


class UserUpdate(BaseModel):
    ai_enabled: bool | None = None
    display_name: str | None = Field(None, max_length=120)


class UserStatsOut(BaseModel):
    member_since: datetime
    transactions_count: int
    avg_check: float
    top_category_name: str | None
    top_category_amount: float | None


class ImportJobOut(BaseModel):
    id: uuid.UUID
    status: str
    original_filename: str
    mime: str
    rows_total: int
    columns: list[str]
    rows_preview: list[dict[str, str]]
    auto_mapping: dict[str, str | None]
    error: str | None = None


class ImportMapping(BaseModel):
    date: str
    amount: str | None = None
    debit: str | None = None
    credit: str | None = None
    merchant: str | None = None
    note: str | None = None


# ============================================================================
# Analysis / statements schemas
# ============================================================================


class SubscriptionOut(BaseModel):
    id: uuid.UUID
    merchant_normalized: str
    merchant_display: str
    amount: Decimal
    currency: str
    interval: str
    interval_days: int
    occurrences: int
    first_charge_on: date
    last_charge_on: date
    next_charge_eta: date | None
    annual_cost: Decimal
    confidence: Decimal
    is_known_service: bool
    cancel_url: str | None
    cancellation_hint: str | None

    model_config = {"from_attributes": True}


class AnalysisInsightOut(BaseModel):
    id: uuid.UUID
    pattern_type: str
    severity: int
    score: Decimal
    title: str
    description: str
    amount: Decimal
    potential_savings: Decimal
    evidence: dict

    model_config = {"from_attributes": True}


class AnalysisRunOut(BaseModel):
    id: uuid.UUID
    period_start: date | None
    period_end: date | None
    txns_count: int
    total_spend: Decimal
    subscriptions_monthly_cost: Decimal
    subscriptions_annual_cost: Decimal
    emotional_total: Decimal
    potential_monthly_savings: Decimal
    potential_annual_savings: Decimal
    health_score: int | None
    summary: dict
    created_at: datetime
    subscriptions: list[SubscriptionOut] = []
    insights: list[AnalysisInsightOut] = []

    model_config = {"from_attributes": True}


class RunAnalysisRequest(BaseModel):
    period_start: date | None = None
    period_end: date | None = None


class StatementOut(BaseModel):
    id: uuid.UUID
    filename: str
    file_format: str
    bank: str | None
    period_start: date | None
    period_end: date | None
    status: str
    error: str | None
    transactions_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class StatementUploadResponse(BaseModel):
    statement: StatementOut
    imported_count: int
    skipped_count: int
    warnings: list[str] = []


class AdminAnalysisStats(BaseModel):
    total_runs: int
    avg_health_score: float | None
    top_subscriptions: list[dict]



# ============================================================================
# Дополнения: category_budgets, events, import_jobs, push
# ============================================================================


class CategoryBudgetOut(BaseModel):
    id: uuid.UUID
    category_id: uuid.UUID
    amount: float
    period: str

    model_config = {"from_attributes": True}


class CategoryBudgetUpsert(BaseModel):
    amount: float = Field(gt=0)
    period: str = "month"


class EventProps(BaseModel):
    model_config = {"extra": "allow"}

    source: str | None = None
    page: str | None = None
    referrer: str | None = None


class TrackEventRequest(BaseModel):
    event: str = Field(min_length=1, max_length=128)
    props: EventProps = Field(default_factory=EventProps)


class ImportCommitRequest(BaseModel):
    mapping: ImportMapping
    default_category_id: uuid.UUID | None = None
    auto_categorize: bool = True


class ImportCommitResult(BaseModel):
    imported: int
    skipped: int
    errors: list[str] = []
    auto_categorized: int = 0


class PushKeys(BaseModel):
    p256dh: str
    auth: str


class PushSubscriptionIn(BaseModel):
    endpoint: str
    keys: PushKeys


class PushEndpoint(BaseModel):
    endpoint: str
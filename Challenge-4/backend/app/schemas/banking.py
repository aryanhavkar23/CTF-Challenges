from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class AccountOut(BaseModel):
    id: int
    user_id: int
    account_number: str
    account_name: str
    account_type: str
    currency: str
    balance: Decimal
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AccountIdorOut(AccountOut):
    internal_memo: str | None = None


class TransactionIdorOut(BaseModel):
    id: int
    reference_id: str
    source_account_id: int
    destination_account_id: int
    amount: Decimal
    currency: str
    transaction_type: str
    status: str
    description: str | None = None
    audit_metadata: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LedgerEntryOut(BaseModel):
    id: int
    transaction_id: int
    account_id: int
    entry_type: str
    amount: Decimal
    balance_after: Decimal
    note: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AccountSummaryOut(BaseModel):
    account: AccountOut
    ledger_entries: list[LedgerEntryOut]


class TransactionOut(BaseModel):
    id: int
    reference_id: str
    source_account_id: int
    destination_account_id: int
    source_account_number: str | None = None
    destination_account_number: str | None = None
    amount: Decimal
    currency: str
    transaction_type: str
    status: str
    description: str | None = None
    settlement_info: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TransactionDetailOut(BaseModel):
    transaction: TransactionOut
    ledger_entries: list[LedgerEntryOut]


class TransferCreateRequest(BaseModel):
    source_account_id: int
    destination_account_id: int | None = None
    destination_account_number: str | None = None
    amount: Decimal
    description: str | None = Field(default=None, max_length=500)
    reference_id: str | None = Field(default=None, max_length=64)
    execution_mode: Literal["immediate", "pending"] = "immediate"


class ProcessTransferRequest(BaseModel):
    transaction_id: int


class TransactionStatusUpdateRequest(BaseModel):
    status: Literal["pending", "processing", "completed", "failed", "reversed"]
    reason: str | None = Field(default=None, max_length=300)


class TransactionStatusOverrideOut(BaseModel):
    transaction_id: int
    reference_id: str
    previous_status: str
    status: str
    reconciliation_status: str
    ghost_ref: str | None = None
    ledger_endpoint: str | None = None
    ledger_entries_preserved: int


class GhostRecordOut(BaseModel):
    account_number: str
    account_name: str
    transaction_id: int
    reference_id: str
    amount: Decimal
    currency: str
    status: str
    description: str | None = None
    flag: str
    created_at: datetime


class FlagSubmitRequest(BaseModel):
    flag: str = Field(..., min_length=5, max_length=255)


class FlagSubmitOut(BaseModel):
    status: str
    stage_5_completed: bool
    challenge_completed: bool
    completed_at: datetime


class BeneficiaryCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    account_number: str = Field(..., min_length=4, max_length=32)
    bank_label: str = Field(default="Black Ledger Internal", max_length=120)
    nickname: str | None = Field(default=None, max_length=80)


class BeneficiaryOut(BaseModel):
    id: int
    user_id: int
    name: str
    account_number: str
    bank_label: str
    nickname: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReconciliationOut(BaseModel):
    id: int
    account_id: int
    account_number: str | None = None
    transaction_id: int | None = None
    expected_balance: Decimal
    ledger_computed_balance: Decimal
    discrepancy_amount: Decimal
    status: str
    notes: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogOut(BaseModel):
    id: int
    action: str
    resource_type: str
    resource_id: str | None = None
    details: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardStatsOut(BaseModel):
    total_transactions: int
    completed_count: int
    pending_count: int
    total_volume: Decimal


class DashboardOut(BaseModel):
    total_balance: Decimal
    currency: str
    accounts: list[AccountOut]
    recent_transactions: list[TransactionOut]
    recent_activity: list[AuditLogOut]
    stats: DashboardStatsOut


class UserProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    department: str | None = Field(default=None, max_length=100)

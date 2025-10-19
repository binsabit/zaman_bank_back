from __future__ import annotations
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from pydantic import BaseModel, Field, validator

class ProductType(BaseModel):
    id: int
    name: str
    description: str

class Product(BaseModel):
    id: int
    name: str
    product_type_id: int
    description: str
    attributes: dict

class Account(BaseModel):
    id: int
    product_id: int
    user_id: int
    balance: float
    currency: str
    status: str

class Category(BaseModel):
    id : int 
    name: str
    description: str

class Transaction(BaseModel):
    transaction_id: str
    date: str
    description: str
    amount: float
    category_id: int
    account_from_id :int
    account_to_id: int  = None

class User(BaseModel):
    id: int
    first_name: str
    last_name: str
    phone_number: str
    email: str 

class AccountSettings(BaseModel):
    low_balance_alert_kzt: Optional[float] = None
    large_tx_alert_kzt: Optional[float] = None
    daily_transfer_limit_kzt: Optional[float] = None
    notifications: Dict[str, bool] = Field(default_factory=dict)  # {"email": True, "push": False}

class AccountDetails(BaseModel):
    account: Account
    product: Optional[Product] = None
    product_type: Optional[ProductType] = None
    settings: Optional[AccountSettings] = None

class TransactionResult(BaseModel):
    success: bool
    tx_id: Optional[str] = None
    message: str
    new_balance_from: Optional[float] = None
    new_balance_to: Optional[float] = None

class PaymentResult(BaseModel):
    success: bool
    tx_id: Optional[str] = None
    message: str

class BudgetCategoryLimit(BaseModel):
    category_id: int
    limit_kzt: float

class Budget(BaseModel):
    account_id: int
    period: str            # "YYYY-MM"
    categories: List[BudgetCategoryLimit]
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Goal(BaseModel):
    goal_id: str
    account_id: int
    title: str
    target_kzt: float
    start_kzt: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    progress_kzt: float = 0.0

class SpendingInsight(BaseModel):
    type: str
    message: str
    delta_pct: Optional[float] = None
    category_name: Optional[str] = None

class SpendingAnalysis(BaseModel):
    account_id: int
    period: str
    income_kzt: float
    expenses_kzt: float
    savings_kzt: float
    by_category: List[Tuple[str, float]]
    insights: List[SpendingInsight] = Field(default_factory=list)

class CreditScore(BaseModel):
    bureau: str
    score: float
    updated_at: datetime

class Investment(BaseModel):
    product_id: str
    name: str
    profit_rate_pa: Optional[float] = None
    min_amount_kzt: Optional[float] = None
    notes: List[str] = Field(default_factory=list)

class AccountHealth(BaseModel):
    impulse_purchase_index: float           # 0–100
    savings_consistency_index: float        # 0–1
    essential_lifestyle_ratio: float        # >1 healthy
    financial_wellness_index: float         # 0–100
    insights: List[str] = Field(default_factory=list)

class RecurringPayment(BaseModel):
    id: str
    account_id: int
    payee: str
    amount: float
    frequency: str           # "daily" | "weekly" | "biweekly" | "monthly" | "quarterly"
    next_run: datetime

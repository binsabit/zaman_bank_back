# account_manager.py
from __future__ import annotations
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta, timezone
from pydantic import BaseModel, Field, validator
from .models_template import *
from random import randint
import json
import os
# ──────────────────────────────────────────────────────────────────────────────
# Your domain models (as given)


# ──────────────────────────────────────────────────────────────────────────────
# Minimal in-memory repository (swap with DB/ORM later)

class Repo:
    def __init__(self):
        self.data_file = os.path.join(os.path.dirname(__file__), 'synthetic_bank_data.json')
        self._load_data()

    def _load_data(self):
        """Load data from JSON file"""
        try:
            with open(self.data_file, 'r') as f:
                data = json.load(f)

            # Load accounts
            self.accounts: Dict[int, Account] = {}
            for acc_id, acc_data in data.get('accounts', {}).items():
                self.accounts[int(acc_id)] = Account(**acc_data)

            # Load users
            self.users: Dict[int, User] = {}
            for user_id, user_data in data.get('users', {}).items():
                self.users[int(user_id)] = User(**user_data)

            # Load categories
            self.categories: Dict[int, Category] = {}
            for cat_id, cat_data in data.get('categories', {}).items():
                self.categories[int(cat_id)] = Category(**cat_data)

            # Load transactions
            self.transactions: List[Transaction] = []
            for tx_data in data.get('transactions', []):
                self.transactions.append(Transaction(**tx_data))

            # Load budgets
            self.budgets: List[Budget] = []
            for budget_data in data.get('budgets', []):
                categories = [BudgetCategoryLimit(**cat) for cat in budget_data.get('categories', [])]
                budget = Budget(
                    account_id=budget_data['account_id'],
                    period=budget_data['period'],
                    categories=categories
                )
                self.budgets.append(budget)

            # Load goals
            self.goals: List[Goal] = []
            for goal_data in data.get('goals', []):
                target_date = datetime.fromisoformat(goal_data['target_date'].replace('Z', '+00:00'))
                goal = Goal(
                    account_id=goal_data['account_id'],
                    name=goal_data['name'],
                    target_amount_kzt=goal_data['target_amount_kzt'],
                    current_progress_kzt=goal_data['current_progress_kzt'],
                    target_date=target_date
                )
                self.goals.append(goal)

            # Load recurring payments
            self.recurring: List[RecurringPayment] = []
            for rp_data in data.get('recurring_payments', []):
                next_run = datetime.fromisoformat(rp_data['next_run'].replace('Z', '+00:00'))
                rp = RecurringPayment(
                    id=rp_data['id'],
                    account_id=rp_data['account_id'],
                    payee=rp_data['payee'],
                    amount=rp_data['amount'],
                    frequency=rp_data['frequency'],
                    next_run=next_run
                )
                self.recurring.append(rp)

            # Load account settings
            self.settings: Dict[int, AccountSettings] = {}
            for acc_id, settings_data in data.get('account_settings', {}).items():
                self.settings[int(acc_id)] = AccountSettings(**settings_data)

            # Load financial health data
            health_data = data.get('financial_health', {})
            self.debts: Dict[int, int] = {}
            self.savings: Dict[int, int] = {}
            self.monthly_savings: Dict[int, int] = {}

            for acc_id, health in health_data.items():
                acc_id = int(acc_id)
                self.debts[acc_id] = health.get('debt', 0)
                self.savings[acc_id] = health.get('savings', 0)
                self.monthly_savings[acc_id] = health.get('monthly_savings', 0)

            # Initialize empty collections if not provided
            self.products: Dict[int, Product] = {}
            self.product_types: Dict[int, ProductType] = {}
            self.credit_scores: Dict[int, CreditScore] = {}

        except FileNotFoundError:
            print(f"Data file {self.data_file} not found. Using default data.")
            self._load_default_data()
        except Exception as e:
            print(f"Error loading data: {e}. Using default data.")
            self._load_default_data()

    def _load_default_data(self):
        """Fallback to original hardcoded data"""
        self.users: Dict[int, User] = {}
        self.products: Dict[int, Product] = {}
        self.product_types: Dict[int, ProductType] = {}
        self.accounts: Dict[int, Account] = {1: Account(id=1, product_id=1, user_id=1, balance=500, currency='kzt', status='active'), 2: Account(id=2, product_id=1, user_id=2, balance=500, currency='kzt', status='active')}
        self.categories: Dict[int, Category] = {
            1: Category(id=1, name="Salary", description="Monthly salary and income"),
            2: Category(id=2, name="Rent", description="Housing and rent payments"),
            3: Category(id=3, name="Groceries", description="Food and grocery expenses"),
            4: Category(id=4, name="Entertainment", description="Movies, dining, leisure activities"),
            5: Category(id=5, name="Shopping", description="Clothing, electronics, general shopping"),
            6: Category(id=6, name="Utilities", description="Electricity, water, gas, internet"),
            7: Category(id=7, name="Transport", description="Fuel, public transport, vehicle expenses"),
            8: Category(id=8, name="Health", description="Medical expenses and healthcare"),
            9: Category(id=9, name="Transfers", description="Money transfers between accounts"),
            10: Category(id=10, name="Deposits", description="Cash deposits"),
            11: Category(id=11, name="Withdrawals", description="Cash withdrawals")
        }
        self.transactions: List[Transaction] = []
        self.settings: Dict[int, AccountSettings] = {}
        self.budgets: List[Budget] = []
        self.goals: List[Goal] = []
        self.recurring: List[RecurringPayment] = []
        self.credit_scores: Dict[int, CreditScore] = {}
        self.debts: Dict[int, int] = {1: -5050}
        self.savings: Dict[int, int] = {1: 10000}
        self.monthly_savings: Dict[int, int] = {1: 5000}

    def save_data(self):
        """Save current data back to JSON file"""
        data = {
            'accounts': {str(k): {
                'id': v.id,
                'product_id': v.product_id,
                'user_id': v.user_id,
                'balance': v.balance,
                'currency': v.currency,
                'status': v.status
            } for k, v in self.accounts.items()},
            'users': {str(k): {
                'id': v.id,
                'first_name': v.first_name,
                'last_name': v.last_name,
                'email': v.email,
                'phone': v.phone,
                'created_at': v.created_at
            } for k, v in self.users.items()},
            'categories': {str(k): {
                'id': v.id,
                'name': v.name,
                'description': v.description
            } for k, v in self.categories.items()},
            'transactions': [{
                'transaction_id': t.transaction_id,
                'date': t.date,
                'description': t.description,
                'amount': t.amount,
                'category_id': t.category_id,
                'account_from_id': t.account_from_id,
                'account_to_id': t.account_to_id
            } for t in self.transactions],
            'budgets': [{
                'account_id': b.account_id,
                'period': b.period,
                'categories': [{
                    'category_id': c.category_id,
                    'limit_kzt': c.limit_kzt
                } for c in b.categories]
            } for b in self.budgets],
            'goals': [{
                'account_id': g.account_id,
                'name': g.name,
                'target_amount_kzt': g.target_amount_kzt,
                'current_progress_kzt': g.current_progress_kzt,
                'target_date': g.target_date.isoformat()
            } for g in self.goals],
            'recurring_payments': [{
                'id': r.id,
                'account_id': r.account_id,
                'payee': r.payee,
                'amount': r.amount,
                'frequency': r.frequency,
                'next_run': r.next_run.isoformat()
            } for r in self.recurring],
            'account_settings': {str(k): {
                'overdraft_protection': v.overdraft_protection,
                'monthly_savings_target': v.monthly_savings_target,
                'spending_alerts': v.spending_alerts,
                'alert_threshold': v.alert_threshold
            } for k, v in self.settings.items()},
            'financial_health': {str(k): {
                'debt': self.debts.get(k, 0),
                'savings': self.savings.get(k, 0),
                'monthly_savings': self.monthly_savings.get(k, 0)
            } for k in self.accounts.keys()}
        }

        try:
            with open(self.data_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving data: {e}")
    # Helpers
    def get_account(self, account_id: int) -> Account:
        acc = self.accounts.get(account_id)
        if not acc:
            raise ValueError("Account not found")
        return acc

    def list_transactions(self, account_id: int, days_ago: int = 30) -> List[Transaction]:
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_ago)
        
        out = []
        for t in self.transactions:
            try:
                if "Z" in t.date:
                    t_dt = datetime.fromisoformat(t.date.replace("Z", "+00:00"))
                elif "T" in t.date:
                    t_dt = datetime.fromisoformat(t.date).replace(tzinfo=timezone.utc) # Assume UTC if not specified
                else:
                    # Fallback: treat as a simple date (YYYY-MM-DD) and make it timezone-aware (start of day UTC)
                    t_dt = datetime.strptime(t.date[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)

            except Exception as e:
                print(f"Could not parse date '{t.date}': {e}")
                continue # Skip this transaction if the date is unparseable

            # Check if the transaction belongs to the account and is within the time window.
            if t.account_from_id == account_id or t.account_to_id == account_id:
                if t_dt >= cutoff_date:
                    out.append(t)
                    
        # Return the results sorted with the most recent transaction first.
        return sorted(out, key=lambda x: x.date, reverse=True)

# ──────────────────────────────────────────────────────────────────────────────
def get_financial_status(account_id: int, repo:Repo): 
    debt = repo.debts.get(account_id)
    savings = repo.savings.get(account_id)
    transactions = repo.list_transactions(account_id=account_id)
    
    sum_impulse = 0
    for t in transactions:
        if t.amount >= - 1000 and t.amount < 0: 
            sum_impulse+= t.amount
    # return sum_impulse/repo.monthly_savings.get(account_id)
    print(debt, savings)
    return {"debt": debt, "savings": savings, "impulse_index": sum_impulse/repo.monthly_savings.get(account_id)}
# ──────────────────────────────────────────────────────────────────────────────
# Unified Account Manager functions

def get_account_balance(account_id: int, repo:Repo) -> float:
    """
    Return the current balance of the account.
    """
    acc = repo.get_account(account_id)
    print("here is the account")
    if acc.status != "active":
        # still return the balance, but a real system might block actions on non-active
        pass
    return acc.balance

def get_transaction_history(repo: Repo, account_id: int, days: int = 30) -> List[Transaction]:
    """
    Return transactions for the last `days` days for account_id.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    return repo.list_transactions(account_id, since)

def get_account_details(repo: Repo, account_id: int) -> AccountDetails:
    """
    Return account, product, product_type, and current settings.
    Includes space to attach computed indexes if you want to extend.
    """
    acc = repo.get_account(account_id)
    prod = repo.products.get(acc.product_id)
    ptype = repo.product_types.get(prod.product_type_id) if prod else None
    settings = repo.settings.get(account_id)
    return AccountDetails(account=acc, product=prod, product_type=ptype, settings=settings)

def update_account_settings(repo: Repo, account_id: int, settings: Dict) -> bool:
    """
    Upsert account settings. Ignores unknown keys.
    """
    current = repo.settings.get(account_id, AccountSettings())
    updated = current.copy(update=settings, deep=True)
    repo.settings[account_id] = updated
    return True

# ── Health indexes (impulse, savings consistency, essential:lifestyle, wellness)

_NEEDS = {"Utilities", "Rent", "Transport", "Groceries", "Health"}
_WANTS = {"Entertainment", "Shopping", "Food", "Cafes", "Travel"}

def check_account_health(repo: Repo, account_id: int, days: int = 90) -> AccountHealth:
    """
    Compute simple behavioral/financial indexes over the last `days`.
    Assumptions:
      - Impulse tx = small (abs(amount)<=10000 KZT) & in WANTS categories.
      - Savings consistency = 1 - (std(monthly_savings)/mean(monthly_savings)) clipped to [0,1].
      - Essential:Lifestyle uses NEEDS/WANTS bucket sums (abs on debits).
      - Financial Wellness = 0.25*L + 0.25*S + 0.25*(1-D) + 0.25*(1-I)
        Where:
          L ~ liquidity proxy via average monthly net inflow vs avg monthly expenses (bounded 0..1)
          D ~ simple debt service proxy via average monthly outgoing transfers to loan categories (0..1)
          I ~ impulse index normalized 0..1
    """
    txs = get_transaction_history(repo, account_id, days=days)
    # Map category_id -> name
    cat_name = {c.id: c.name for c in repo.categories.values()}

    # Separate debits (expenses) vs credits (income)
    expenses = []
    income = []
    for t in txs:
        if t.account_from_id == account_id and t.amount < 0:
            expenses.append(t)
        elif (t.account_to_id == account_id and t.amount > 0) or (t.account_from_id == account_id and t.amount > 0):
            income.append(t)

    # Impulse Purchase Index
    impulse_tx = [t for t in expenses if abs(t.amount) <= 10000 and cat_name.get(t.category_id, "") in _WANTS]
    ipi = 0.0 if not expenses else (len(impulse_tx) / max(1, len(expenses))) * 100.0

    # Monthly buckets for savings consistency (credits - debits if positive)
    def ym(dtstr: str) -> str:
        d = datetime.fromisoformat(dtstr.replace("Z", "+00:00")) if "T" in dtstr else datetime.fromisoformat(dtstr)
        return f"{d.year:04d}-{d.month:02d}"

    by_month_net: Dict[str, float] = {}
    for t in txs:
        k = ym(t.date)
        by_month_net.setdefault(k, 0.0)
        by_month_net[k] += t.amount  # credits positive, debits negative
    monthly_savings = [max(0.0, v) for v in by_month_net.values()] or [0.0]
    mean_sv = sum(monthly_savings) / len(monthly_savings)
    std_sv = (sum((x - mean_sv) ** 2 for x in monthly_savings) / max(1, len(monthly_savings) - 1)) ** 0.5 if len(monthly_savings) > 1 else 0.0
    sci = 0.0 if mean_sv == 0 else max(0.0, min(1.0, 1 - (std_sv / mean_sv)))

    # Essential vs Lifestyle
    def sum_abs(items: List[Transaction], names: set[str]) -> float:
        s = 0.0
        for t in items:
            if cat_name.get(t.category_id, "") in names:
                s += abs(t.amount)
        return s

    essential = sum_abs(expenses, _NEEDS)
    lifestyle = sum_abs(expenses, _WANTS)
    elr = float('inf') if lifestyle == 0 else essential / lifestyle

    # Simple proxies for L, D, I (0..1 scales)
    # Liquidity proxy L: clamp(avg net inflow / avg expenses, 0..1)
    avg_exp = (sum(abs(t.amount) for t in expenses) / max(1, len(by_month_net))) if by_month_net else 0.0
    avg_net_in = (sum(monthly_savings) / max(1, len(monthly_savings)))
    L = 0.0 if avg_exp == 0 else max(0.0, min(1.0, avg_net_in / avg_exp))
    # Debt service proxy D: treat category "Loans" or "Credit Payment" as debt service
    debt_like = sum_abs(expenses, {"Loans", "Credit Payment"})
    total_exp = sum(abs(t.amount) for t in expenses) or 1.0
    D = max(0.0, min(1.0, debt_like / total_exp))
    # Impulse normalized I (0..1)
    I = max(0.0, min(1.0, ipi / 100.0))
    fwi = 100.0 * (0.25 * L + 0.25 * sci + 0.25 * (1 - D) + 0.25 * (1 - I))

    insights = []
    if ipi > 25: insights.append("High impulse purchases; consider café/online caps.")
    if sci < 0.5: insights.append("Irregular savings; enable monthly auto-save.")
    if elr < 1.0: insights.append("Lifestyle spending exceeds essentials; rebalance budget.")
    if fwi < 60: insights.append("Overall wellness below target; start with 10% auto-save + reduce subscriptions.")

    return AccountHealth(
        impulse_purchase_index=round(ipi, 1),
        savings_consistency_index=round(sci, 2),
        essential_lifestyle_ratio=round(elr, 2) if elr != float('inf') else 9_999.0,
        financial_wellness_index=round(fwi, 1),
        insights=insights
    )

# ── Transactions / payments

def transfer_funds(repo: Repo, amount: float, memo: str = "", from_account_id: int=1, to_account_id: int = None) -> TransactionResult:
    """
    Move funds between accounts (same currency expected).
    Amount is in KZT. Debits 'from', credits 'to'.
    Source account is always 1, destination is random between 2-10 if not specified.
    """
    if amount <= 0:
        return TransactionResult(success=False, message="Amount must be positive.")

    # Always use account 1 as source
    from_account_id = 1

    # If destination not specified, pick random between 2-10
    if to_account_id is None:
        to_account_id = randint(2, 10)

    # Ensure destination accounts exist, create if needed
    for acc_id in range(2, 11):
        if acc_id not in repo.accounts:
            repo.accounts[acc_id] = Account(
                id=acc_id,
                product_id=1,
                user_id=acc_id,
                balance=1000,
                currency='kzt',
                status='active'
            )

    src = repo.accounts.get(from_account_id)
    dst = repo.accounts.get(to_account_id)

    if not src:
        return TransactionResult(success=False, message="Source account not found.")
    if not dst:
        return TransactionResult(success=False, message="Destination account not found.")
    if src.status != "active":
        return TransactionResult(success=False, message="Source account not active.")
    if dst.status != "active":
        return TransactionResult(success=False, message="Destination account not active.")
    if src.currency != dst.currency:
        return TransactionResult(success=False, message="Currency mismatch.")
    if src.balance < amount:
        return TransactionResult(success=False, message="Insufficient funds.")

    # Apply transfer
    src.balance -= amount
    dst.balance += amount
    tx_id = f"tx_{datetime.now(timezone.utc).timestamp():.0f}"
    now_iso = datetime.now(timezone.utc).isoformat()

    repo.transactions.append(Transaction(
        transaction_id=tx_id,
        date=now_iso,
        description=memo or "Transfer",
        amount=-amount,
        category_id=next((c.id for c in repo.categories.values() if c.name == "Transfers"), 0),
        account_from_id=from_account_id,
        account_to_id=to_account_id
    ))
    repo.transactions.append(Transaction(
        transaction_id=tx_id + "_rcv",
        date=now_iso,
        description=memo or "Transfer (incoming)",
        amount=amount,
        category_id=next((c.id for c in repo.categories.values() if c.name == "Transfers"), 0),
        account_from_id=to_account_id,
        account_to_id=from_account_id
    ))

    # Save updated data
    repo.save_data()

    return TransactionResult(
        success=True,
        tx_id=tx_id,
        message="Transfer completed.",
        new_balance_from=src.balance,
        new_balance_to=dst.balance
    )

def pay_bill(repo: Repo, account_id: int, payee: str, amount: float, due_date: str) -> PaymentResult:
    """
    Record a bill payment as an outgoing transaction.
    """
    acc = repo.get_account(account_id)
    if acc.status != "active":
        return PaymentResult(success=False, message="Account not active.")
    if amount <= 0:
        return PaymentResult(success=False, message="Amount must be positive.")
    if acc.balance < amount:
        return PaymentResult(success=False, message="Insufficient funds.")

    acc.balance -= amount
    tx_id = f"bill_{datetime.now(timezone.utc).timestamp():.0f}"
    now_iso = datetime.now(timezone.utc).isoformat()
    repo.transactions.append(Transaction(
        transaction_id=tx_id,
        date=now_iso,
        description=f"Bill payment to {payee} (due {due_date})",
        amount=-amount,
        category_id=next((c.id for c in repo.categories.values() if c.name == "Utilities"), 0),
        account_from_id=account_id
    ))

    # Save updated data
    repo.save_data()

    return PaymentResult(success=True, tx_id=tx_id, message="Bill paid.")

def setup_recurring_payment(repo: Repo, account_id: int, payee: str, amount: float, frequency: str) -> bool:
    """
    Create a recurring payment schedule (next_run = now + 1 period).
    """
    if frequency not in {"daily","weekly","biweekly","monthly","quarterly"}:
        raise ValueError("Unsupported frequency")
    delta = {
        "daily": timedelta(days=1),
        "weekly": timedelta(weeks=1),
        "biweekly": timedelta(weeks=2),
        "monthly": timedelta(days=30),
        "quarterly": timedelta(days=90)
    }[frequency]
    rp = RecurringPayment(
        id=f"rp_{datetime.now(timezone.utc).timestamp():.0f}",
        account_id=account_id,
        payee=payee,
        amount=amount,
        frequency=frequency,
        next_run=datetime.now(timezone.utc) + delta
    )
    repo.recurring.append(rp)
    repo.save_data()
    return True

# ── Spending analysis / categorization

def analyze_spending(repo: Repo, account_id: int, period: str = "30d") -> SpendingAnalysis:
    """
    Period values: "7d", "30d", "90d" or "YYYY-MM".
    """
    if period.endswith("d"):
        days = int(period[:-1])
        since = datetime.now(timezone.utc) - timedelta(days=days)
        label = period
    else:
        # treat as month "YYYY-MM"
        since = datetime.strptime(period + "-01", "%Y-%m-%d")
        # naive month end
        label = period

    txs = repo.list_transactions(account_id, since)
    cat_by_id = {c.id: c.name for c in repo.categories.values()}

    income = sum(t.amount for t in txs if (t.account_to_id == account_id and t.amount > 0))
    expenses = sum(abs(t.amount) for t in txs if (t.account_from_id == account_id and t.amount < 0))
    savings = max(0.0, income - expenses)

    buckets: Dict[str, float] = {}
    for t in txs:
        if t.account_from_id == account_id and t.amount < 0:
            name = cat_by_id.get(t.category_id, "Other")
            buckets[name] = buckets.get(name, 0.0) + abs(t.amount)

    # Simple insights
    insights: List[SpendingInsight] = []
    top = sorted(buckets.items(), key=lambda x: x[1], reverse=True)[:3]
    for name, amt in top:
        insights.append(SpendingInsight(type="spike", message=f"High spend in {name}: {amt:,.0f} KZT", category_name=name))

    return SpendingAnalysis(
        account_id=account_id,
        period=label,
        income_kzt=round(income, 2),
        expenses_kzt=round(expenses, 2),
        savings_kzt=round(savings, 2),
        by_category=[(k, round(v, 2)) for k, v in sorted(buckets.items(), key=lambda x: x[0])],
        insights=insights
    )

def categorize_transactions(transactions: List[Transaction]) -> Dict[str, float]:
    """
    Group a provided list of transactions by their category_id, total KZT spent (debits only).
    """
    totals: Dict[str, float] = {}
    for t in transactions:
        if t.amount < 0:
            k = str(t.category_id)
            totals[k] = totals.get(k, 0.0) + abs(t.amount)
    return totals

# ── Budget & goals (simple stubs you can extend with business rules)

def create_budget(repo: Repo, account_id: int, categories: Dict[int, float]) -> Budget:
    """
    Create/update a monthly budget for the current month.
    """
    period = datetime.now(timezone.utc).strftime("%Y-%m")
    model = Budget(
        account_id=account_id,
        period=period,
        categories=[BudgetCategoryLimit(category_id=k, limit_kzt=v) for k, v in categories.items()]
    )
    # replace existing for same period
    repo.budgets = [b for b in repo.budgets if not (b.account_id == account_id and b.period == period)]
    repo.budgets.append(model)
    repo.save_data()
    return model

def track_financial_goals(repo: Repo, account_id: int) -> List[Goal]:
    """
    Return goals for an account (progress value is stored; in a real system compute from dedicated goal/savings account).
    """
    return [g for g in repo.goals if g.account_id == account_id]

# ── Investment suggestions / Credit score (placeholders to integrate your logic)

def get_investment_recommendations(risk_profile: str, amount: float) -> List[Investment]:
    """
    Placeholder recommender; swap with real product catalog logic (Islamic-compliant).
    """
    picks: List[Investment] = []
    if amount < 100000:
        picks.append(Investment(product_id="DEP-FLEX", name="Halal Flexible Deposit", profit_rate_pa=0.08, min_amount_kzt=10000, notes=["High liquidity"]))

    if risk_profile in {"moderate", "aggressive"} and amount >= 200000:
        picks.append(Investment(product_id="PART-MURAB", name="Murabaha Participation Note", profit_rate_pa=0.12, min_amount_kzt=200000, notes=["Capital at risk"]))
    return picks

def check_credit_score(repo: Repo, customer_id: int) -> Optional[CreditScore]:
    """
    Return cached credit score; integrate with bureau later.
    """
    return repo.credit_scores.get(customer_id)

# ── Additional Bank Management Tools ──

def deposit_money(repo: Repo, account_id: int = 1, amount: float = 0.0, description: str = "Deposit") -> TransactionResult:
    """
    Deposit money into an account. Always deposits to account 1.
    """
    if amount <= 0:
        return TransactionResult(success=False, message="Deposit amount must be positive.")

    account_id = 1  # Always deposit to account 1
    acc = repo.accounts.get(account_id)

    if not acc:
        return TransactionResult(success=False, message="Account not found.")
    if acc.status != "active":
        return TransactionResult(success=False, message="Account not active.")

    # Apply deposit
    acc.balance += amount
    tx_id = f"dep_{datetime.now(timezone.utc).timestamp():.0f}"
    now_iso = datetime.now(timezone.utc).isoformat()

    repo.transactions.append(Transaction(
        transaction_id=tx_id,
        date=now_iso,
        description=description,
        amount=amount,
        category_id=next((c.id for c in repo.categories.values() if c.name == "Deposits"), 0),
        account_from_id=0,  # External deposit source
        account_to_id=account_id
    ))

    # Save updated data
    repo.save_data()

    return TransactionResult(
        success=True,
        tx_id=tx_id,
        message="Deposit completed.",
        new_balance_from=acc.balance
    )

def withdraw_money(repo: Repo, account_id: int = 1, amount: float = 0.0, description: str = "Withdrawal") -> TransactionResult:
    """
    Withdraw money from an account. Always withdraws from account 1.
    """
    if amount <= 0:
        return TransactionResult(success=False, message="Withdrawal amount must be positive.")

    account_id = 1  # Always withdraw from account 1
    acc = repo.accounts.get(account_id)

    if not acc:
        return TransactionResult(success=False, message="Account not found.")
    if acc.status != "active":
        return TransactionResult(success=False, message="Account not active.")
    if acc.balance < amount:
        return TransactionResult(success=False, message="Insufficient funds.")

    # Apply withdrawal
    acc.balance -= amount
    tx_id = f"wd_{datetime.now(timezone.utc).timestamp():.0f}"
    now_iso = datetime.now(timezone.utc).isoformat()

    repo.transactions.append(Transaction(
        transaction_id=tx_id,
        date=now_iso,
        description=description,
        amount=-amount,
        category_id=next((c.id for c in repo.categories.values() if c.name == "Withdrawals"), 0),
        account_from_id=account_id,
        account_to_id=0  # External withdrawal destination
    ))

    # Save updated data
    repo.save_data()

    return TransactionResult(
        success=True,
        tx_id=tx_id,
        message="Withdrawal completed.",
        new_balance_from=acc.balance
    )

def get_account_statement(repo: Repo, account_id: int = 1, days: int = 30) -> Dict:
    """
    Get account statement with transaction history. Always for account 1.
    """
    account_id = 1  # Always get statement for account 1
    acc = Account(
        id=1,
        product_id=1,
        user_id=1,
        balance=5000,
        currency='kzt',
        status='active'
    )

    if not acc:
        return {"error": "Account not found"}

    transactions = get_transaction_history(repo, account_id, days)

    # Calculate totals
    total_income = sum(t.amount for t in transactions if t.amount > 0)
    total_expenses = sum(abs(t.amount) for t in transactions if t.amount < 0)

    return {
        "account_id": account_id,
        "current_balance": acc.balance,
        "currency": acc.currency,
        "period_days": days,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_change": total_income - total_expenses,
        "transaction_count": len(transactions),
        "transactions": [
            {
                "id": t.transaction_id,
                "date": t.date,
                "description": t.description,
                "amount": t.amount,
                "category_id": t.category_id
            } for t in transactions
        ]
    }

def set_spending_limit(repo: Repo, account_id: int = 1, category_id: int = 0, limit_amount: float = 0.0, period: str = "monthly") -> bool:
    """
    Set spending limit for a category. Always for account 1.
    """
    account_id = 1  # Always set limit for account 1

    if limit_amount <= 0:
        return False

    # Find existing budget or create new one
    # Note: period parameter could be used for different time periods in future
    current_period = datetime.now(timezone.utc).strftime("%Y-%m")
    existing_budget = next((b for b in repo.budgets if b.account_id == account_id and b.period == current_period), None)

    if existing_budget:
        # Update existing category limit or add new one
        category_limits = existing_budget.categories
        existing_category = next((c for c in category_limits if c.category_id == category_id), None)

        if existing_category:
            existing_category.limit_kzt = limit_amount
        else:
            category_limits.append(BudgetCategoryLimit(category_id=category_id, limit_kzt=limit_amount))
    else:
        # Create new budget
        new_budget = Budget(
            account_id=account_id,
            period=current_period,
            categories=[BudgetCategoryLimit(category_id=category_id, limit_kzt=limit_amount)]
        )
        repo.budgets.append(new_budget)

    repo.save_data()
    return True

def check_spending_against_budget(repo: Repo, account_id: int = 1, category_id: int = 0) -> Dict:
    """
    Check current spending against budget limits. Always for account 1.
    """
    account_id = 1  # Always check for account 1
    current_period = datetime.now(timezone.utc).strftime("%Y-%m")

    # Find budget for current period
    budget = next((b for b in repo.budgets if b.account_id == account_id and b.period == current_period), None)

    if not budget:
        return {"error": "No budget found for current period"}

    # Find category limit
    category_limit = next((c for c in budget.categories if c.category_id == category_id), None)

    if not category_limit:
        return {"error": "No limit set for this category"}

    # Calculate current spending for this category this month
    start_of_month = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    current_spending = 0.0

    for t in repo.transactions:
        if t.category_id == category_id and t.account_from_id == account_id and t.amount < 0:
            try:
                t_dt = datetime.fromisoformat(t.date.replace("Z", "+00:00")) if "Z" in t.date else datetime.fromisoformat(t.date)
                if t_dt >= start_of_month:
                    current_spending += abs(t.amount)
            except:
                continue

    remaining_budget = category_limit.limit_kzt - current_spending
    percentage_used = (current_spending / category_limit.limit_kzt) * 100

    return {
        "category_id": category_id,
        "limit_amount": category_limit.limit_kzt,
        "current_spending": current_spending,
        "remaining_budget": remaining_budget,
        "percentage_used": round(percentage_used, 2),
        "over_budget": current_spending > category_limit.limit_kzt
    }

def create_savings_goal(repo: Repo, account_id: int = 1, goal_name: str = "", target_amount: float = 0.0, target_date: str = "") -> bool:
    """
    Create a new savings goal. Always for account 1.
    """
    account_id = 1  # Always create goal for account 1

    if target_amount <= 0:
        return False

    try:
        target_dt = datetime.fromisoformat(target_date) if target_date else datetime.now(timezone.utc) + timedelta(days=365)
    except:
        target_dt = datetime.now(timezone.utc) + timedelta(days=365)

    goal = Goal(
        account_id=account_id,
        name=goal_name or "Savings Goal",
        target_amount_kzt=target_amount,
        current_progress_kzt=0.0,
        target_date=target_dt
    )

    repo.goals.append(goal)
    repo.save_data()
    return True

def update_savings_goal_progress(repo: Repo, account_id: int = 1, goal_name: str = "", progress_amount: float = 0.0) -> bool:
    """
    Update progress on a savings goal. Always for account 1.
    """
    account_id = 1  # Always update goal for account 1

    goal = next((g for g in repo.goals if g.account_id == account_id and g.name == goal_name), None)

    if not goal:
        return False

    goal.current_progress_kzt = max(0.0, progress_amount)
    repo.save_data()
    return True

def get_available_categories(repo: Repo) -> Dict[int, str]:
    """
    Return available spending categories for user reference.
    """
    return {cat.id: f"{cat.name} - {cat.description}" for cat in repo.categories.values()}

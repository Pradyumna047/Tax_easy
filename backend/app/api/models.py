"""Request models shared between the chat and analytics routers."""

from pydantic import BaseModel, Field

SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"


class TaxProfile(BaseModel):
    """Self-reported facts used to tailor which retrieved rules are relevant.

    Also recorded for later analysis when analytics collection is enabled - see
    app/analytics/store.py, and keep its flattened columns in sync with these fields.
    """

    marital_status: str | None = None
    tax_class: str | None = Field(default=None, pattern="^[1-6]$")
    state: str | None = None
    church_tax: bool | None = None
    employment_status: str | None = None
    annual_gross_income: float | None = Field(default=None, ge=0, le=100_000_000)
    has_capital_income: bool | None = None
    has_rental_income: bool | None = None
    has_side_income: bool | None = None
    number_of_children: int | None = Field(default=None, ge=0, le=30)
    commute_distance_km: float | None = Field(default=None, ge=0, le=2000)
    home_office_days: int | None = Field(default=None, ge=0, le=366)
    further_education_expenses: float | None = Field(default=None, ge=0, le=100_000_000)
    retirement_contributions: float | None = Field(default=None, ge=0, le=100_000_000)
    donation_amount: float | None = Field(default=None, ge=0, le=100_000_000)
    medical_expenses: float | None = Field(default=None, ge=0, le=100_000_000)
    owns_real_estate: bool | None = None
    rents_out_property: bool | None = None
    additional_notes: str | None = Field(default=None, max_length=1000)

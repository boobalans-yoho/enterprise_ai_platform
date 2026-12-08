from pydantic import BaseModel, Field
from typing import Optional


class CustomerProfile(BaseModel):
    customer_id: Optional[str] = None
    customer_name: Optional[str] = None
    age: Optional[int] = None
    location: Optional[str] = None
    account_status: Optional[str] = None
    customer_segment: Optional[str] = None


class SupportTicket(BaseModel):
    ticket_id: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    issue_summary: Optional[str] = None
    resolution: Optional[str] = None


class DocumentAnalysis(BaseModel):
    customer: CustomerProfile
    ticket: SupportTicket
    total_purchase_value: Optional[float] = None
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    suitability_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100
    )
    reasoning: Optional[str] = None
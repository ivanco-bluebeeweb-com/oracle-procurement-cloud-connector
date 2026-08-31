"""Pydantic input contracts and SDL result entities for Oracle Procurement Cloud Connector."""
from __future__ import annotations

from imperal_sdk import sdl
from pydantic import BaseModel, Field, field_validator


class NoParams(BaseModel):
    pass


class ConnectionRefParams(BaseModel):
    connection_id: str = Field("", description="Optional saved Oracle Procurement Cloud connection ID. Omit to use the first connected pod.")


class ConnectOracleProcurementParams(BaseModel):
    label: str = Field("", description="Friendly pod label, e.g. 'Acme Production'.")
    auth_mode: str = Field("oauth2", description="Auth mode: 'oauth2' (IDCS/OCI IAM client credentials) or 'basic' (Fusion REST Basic Auth).")
    base_url: str = Field(..., description="HTTPS base URL of the Fusion REST API pod, e.g. https://my-pod.fa.us2.oraclecloud.com.")
    token_url: str = Field("", description="OAuth2 token endpoint URL (oauth2 mode).")
    client_id: str = Field("", description="OAuth2 client ID (oauth2 mode).")
    client_secret: str = Field("", description="OAuth2 client secret (oauth2 mode).")
    username: str = Field("", description="Fusion applications username (basic mode).")
    password: str = Field("", description="Fusion applications password (basic mode).")

    @field_validator("base_url", "token_url")
    @classmethod
    def strip_urls(cls, value: str) -> str:
        return value.strip()


class DisconnectOracleProcurementParams(ConnectionRefParams):
    connection_id: str = Field(..., description="Saved Oracle Procurement Cloud connection ID to remove from Imperal.")


class ListRequisitionsParams(ConnectionRefParams):
    status: str = Field("", description="Optional requisition status filter.")
    top: int = Field(50, ge=1, le=200, description="Maximum records to return (1-200).")


class GetRequisitionParams(ConnectionRefParams):
    requisition_id: str = Field(..., description="Requisition header ID (RequisitionHeaderId).")


class CreateRequisitionParams(ConnectionRefParams):
    requester_id: str = Field(..., description="Requester's person/party ID this requisition is created for.")
    description: str = Field("", description="Requisition description.")
    lines: list[dict] = Field(default_factory=list, description="List of {ItemDescription, Quantity, UnitPrice, Category} line dicts.")


class ListPurchaseOrdersParams(ConnectionRefParams):
    supplier: str = Field("", description="Optional supplier name filter.")
    top: int = Field(50, ge=1, le=200)


class GetPurchaseOrderParams(ConnectionRefParams):
    order_id: str = Field(..., description="Purchase order header ID (POHeaderId).")


class CreatePurchaseOrderParams(ConnectionRefParams):
    supplier_id: str = Field(..., description="Supplier ID this PO is issued to.")
    currency_code: str = Field("USD", description="ISO currency code for the order.")
    lines: list[dict] = Field(default_factory=list, description="List of {ItemDescription, Quantity, UnitPrice} line dicts.")


class ListSuppliersParams(ConnectionRefParams):
    query: str = Field("", description="Optional supplier name search filter.")
    top: int = Field(50, ge=1, le=200)


class GetSupplierParams(ConnectionRefParams):
    supplier_id: str = Field(..., description="Oracle Fusion Supplier ID (SupplierId).")


class ListPurchaseAgreementsParams(ConnectionRefParams):
    supplier: str = Field("", description="Optional supplier name filter.")
    top: int = Field(50, ge=1, le=200)


class GetPurchaseAgreementParams(ConnectionRefParams):
    agreement_id: str = Field(..., description="Purchase agreement header ID.")


class ListNegotiationsParams(ConnectionRefParams):
    status: str = Field("", description="Optional negotiation status filter (e.g. 'Active', 'Closed').")
    top: int = Field(50, ge=1, le=200)


class GetNegotiationParams(ConnectionRefParams):
    negotiation_id: str = Field(..., description="Sourcing negotiation header ID.")


class ListNegotiationResponsesParams(ConnectionRefParams):
    negotiation_id: str = Field(..., description="Sourcing negotiation header ID to list supplier responses for.")
    top: int = Field(50, ge=1, le=200)


class ListSupplierRegistrationsParams(ConnectionRefParams):
    status: str = Field("", description="Optional registration status filter.")
    top: int = Field(50, ge=1, le=200)


class GetSupplierRegistrationParams(ConnectionRefParams):
    registration_id: str = Field(..., description="Supplier registration request ID.")


class AuditAccessParams(ConnectionRefParams):
    pass


# --- SDL result entities -----------------------------------------------------

class OracleProcurementConnection(sdl.Entity):
    id: str
    title: str
    label: str
    auth_mode: str
    base_url: str
    connected: bool = True


class ConnectionList(sdl.Entity):
    id: str = ""
    title: str = ""
    connections: list[OracleProcurementConnection] = Field(default_factory=list)


class ProcurementRecord(sdl.Entity):
    id: str
    title: str
    raw: dict = Field(default_factory=dict)


class ProcurementRecordList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[ProcurementRecord] = Field(default_factory=list)
    count: int = 0


class DeleteResult(sdl.Entity):
    title: str = ""
    id: str
    deleted: bool


class Capability(sdl.Entity):
    id: str = ""
    title: str = ""
    resource: str
    available: bool


class AccessAudit(sdl.Entity):
    id: str = ""
    title: str = ""
    checks: list[Capability] = Field(default_factory=list)
    available_count: int = 0
    unavailable_count: int = 0

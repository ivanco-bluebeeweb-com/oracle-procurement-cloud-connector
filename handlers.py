"""Chat functions for the capability-aware Oracle Procurement Cloud Connector.

Every handler resolves the target connection explicitly (by connection_id, or
the sole connection if only one exists) and never assumes a REST resource
exists before a real call confirms it.
"""
from __future__ import annotations

import json
import uuid

from imperal_sdk import ActionResult

import oracle_procurement_client as pc
from app import chat
from schemas import (
    AccessAudit, AuditAccessParams, Capability, ConnectionList,
    ConnectionRefParams, ConnectOracleProcurementParams,
    CreatePurchaseOrderParams, CreateRequisitionParams, DeleteResult,
    DisconnectOracleProcurementParams, GetNegotiationParams,
    GetPurchaseAgreementParams, GetPurchaseOrderParams, GetRequisitionParams,
    GetSupplierParams, GetSupplierRegistrationParams,
    ListNegotiationResponsesParams, ListNegotiationsParams,
    ListPurchaseAgreementsParams, ListPurchaseOrdersParams,
    ListRequisitionsParams, ListSupplierRegistrationsParams,
    ListSuppliersParams, NoParams, OracleProcurementConnection,
    ProcurementRecord, ProcurementRecordList,
)

_SECRET_NAME = "oracle_procurement_connections"
_RES = "/fscmRestApi/resources/11.13.18.05"


async def _load_connections(ctx) -> list[dict]:
    raw = await ctx.secrets.get(_SECRET_NAME)
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


async def _save_connections(ctx, connections: list[dict]) -> None:
    await ctx.secrets.set(_SECRET_NAME, json.dumps(connections))


def _connection_entity(connection: dict) -> OracleProcurementConnection:
    label = connection.get("label") or connection.get("base_url", "")
    return OracleProcurementConnection(
        id=connection.get("id", ""),
        title=label,
        label=label,
        auth_mode=connection.get("auth_mode", ""),
        base_url=connection.get("base_url", ""),
        connected=True,
    )


async def _resolve_connection(ctx, connection_id: str = "") -> dict | None:
    connections = await _load_connections(ctx)
    if not connections:
        return None
    if connection_id:
        for c in connections:
            if c.get("id") == connection_id:
                return c
        return None
    return connections[0]


def _client_for(connection: dict) -> pc.OracleProcurementClient:
    return pc.OracleProcurementClient(
        auth_mode=connection.get("auth_mode", "oauth2"),
        base_url=connection.get("base_url", ""),
        client_id=connection.get("client_id"),
        client_secret=connection.get("client_secret"),
        token_url=connection.get("token_url"),
        username=connection.get("username"),
        password=connection.get("password"),
    )


async def _no_connection_error() -> ActionResult:
    return ActionResult.error("No Oracle Procurement Cloud pod connected yet. Use connect_oracle_procurement first.", code="ORACLE_PROCUREMENT_NOT_CONNECTED")


@chat.function("connect_oracle_procurement", "Connect an Oracle Fusion Cloud Procurement pod (OAuth2 client credentials or Basic Auth), after validating connectivity.", action_type="write", chain_callable=True, data_model=OracleProcurementConnection, event="oracle-procurement-cloud-connector.connect_oracle_procurement", effects=["oracle_procurement.provider.connected"])
async def connect_oracle_procurement(ctx, params: ConnectOracleProcurementParams) -> ActionResult:
    """Imperal action: connect_oracle_procurement."""
    if params.auth_mode == "oauth2":
        if not all((params.token_url, params.client_id, params.client_secret)):
            return ActionResult.error("OAuth2 mode requires token URL, client ID, and client secret.", code="ORACLE_PROCUREMENT_MISSING_OAUTH_FIELDS")
    else:
        if not all((params.username, params.password)):
            return ActionResult.error("Basic Auth mode requires username and password.", code="ORACLE_PROCUREMENT_MISSING_BASIC_FIELDS")

    record = {
        "id": str(uuid.uuid4()),
        "label": params.label,
        "auth_mode": params.auth_mode,
        "base_url": params.base_url,
        "token_url": params.token_url,
        "client_id": params.client_id,
        "client_secret": params.client_secret,
        "username": params.username,
        "password": params.password,
    }
    client = _client_for(record)
    try:
        await client.request("get", f"{_RES}/suppliers", params={"limit": 1})
    except pc.OracleProcurementError as exc:
        return ActionResult.error(str(exc), code="ORACLE_PROCUREMENT_CONNECT_FAILED", retryable=exc.retryable)

    connections = await _load_connections(ctx)
    connections.append(record)
    await _save_connections(ctx, connections)
    return ActionResult.success(_connection_entity(record), summary="Oracle procurement connected.")


@chat.function("disconnect_procurement", "Disconnect one Oracle Fusion Cloud Procurement pod: deletes only the credentials saved in Imperal. Nothing is changed in Oracle.", action_type="write", chain_callable=True, data_model=DeleteResult, event="oracle-procurement-cloud-connector.disconnect_procurement", effects=["oracle_procurement.provider.disconnected"])
async def disconnect_procurement(ctx, params: DisconnectOracleProcurementParams) -> ActionResult:
    """Imperal action: disconnect_procurement."""
    connections = await _load_connections(ctx)
    remaining = [c for c in connections if c.get("id") != params.connection_id]
    if len(remaining) == len(connections):
        return ActionResult.error(f"No connection found with id '{params.connection_id}'.", code="ORACLE_PROCUREMENT_CONNECTION_NOT_FOUND")
    await _save_connections(ctx, remaining)
    return ActionResult.success(DeleteResult(id=params.connection_id, deleted=True), summary="Procurement disconnected.")


@chat.function("list_connections", "List saved Oracle Fusion Cloud Procurement pod connections without exposing credentials.", action_type="read", chain_callable=True, data_model=ConnectionList, event="oracle-procurement-cloud-connector.list_connections")
async def list_connections(ctx, params: NoParams) -> ActionResult:
    """Imperal action: list_connections."""
    connections = await _load_connections(ctx)
    return ActionResult.success(ConnectionList(connections=[_connection_entity(c) for c in connections]), summary="Connections listed.")


def _record(item: dict, id_key: str, title_keys: list[str]) -> ProcurementRecord:
    rec_id = str(item.get(id_key, ""))
    title = " ".join(str(item.get(k, "")) for k in title_keys if item.get(k)) or rec_id
    return ProcurementRecord(id=rec_id, title=title, raw=item)


async def _list_resource(ctx, params, path: str, id_key: str, title_keys: list[str], extra_params: dict | None = None) -> ActionResult:
    connection = await _resolve_connection(ctx, params.connection_id)
    if not connection:
        return await _no_connection_error()
    client = _client_for(connection)
    query = {"limit": params.top}
    if extra_params:
        query.update({k: v for k, v in extra_params.items() if v})
    try:
        body = await client.request("get", path, params=query)
    except pc.OracleProcurementError as exc:
        return ActionResult.error(str(exc), code="ORACLE_PROCUREMENT_REQUEST_FAILED", retryable=exc.retryable)
    items = pc.rest_items(body)
    return ActionResult.success(ProcurementRecordList(items=[_record(i, id_key, title_keys) for i in items], count=len(items)), summary=" list resource done.")


async def _get_resource(ctx, params, path: str, id_key: str, title_keys: list[str]) -> ActionResult:
    connection = await _resolve_connection(ctx, params.connection_id)
    if not connection:
        return await _no_connection_error()
    client = _client_for(connection)
    try:
        body = await client.request("get", path)
    except pc.OracleProcurementError as exc:
        return ActionResult.error(str(exc), code="ORACLE_PROCUREMENT_REQUEST_FAILED", retryable=exc.retryable)
    return ActionResult.success(_record(body, id_key, title_keys), summary=" get resource done.")


@chat.function("list_requisitions", "List Purchase Requisitions, optionally filtered by status.", action_type="read", chain_callable=True, data_model=ProcurementRecordList, event="oracle-procurement-cloud-connector.list_requisitions")
async def list_requisitions(ctx, params: ListRequisitionsParams) -> ActionResult:
    """Imperal action: list_requisitions."""
    extra = {"q": f"RequisitionStatus='{params.status}'"} if params.status else None
    return await _list_resource(ctx, params, f"{_RES}/purchaseRequisitions", "RequisitionHeaderId", ["Requisition", "RequisitionStatus"], extra)


@chat.function("get_requisition", "Read one Purchase Requisition in full by its header ID.", action_type="read", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.get_requisition")
async def get_requisition(ctx, params: GetRequisitionParams) -> ActionResult:
    """Imperal action: get_requisition."""
    return await _get_resource(ctx, params, f"{_RES}/purchaseRequisitions/{params.requisition_id}", "RequisitionHeaderId", ["Requisition"])


@chat.function("create_requisition", "Create a new Purchase Requisition with line items.", action_type="write", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.create_requisition", effects=["oracle_procurement.requisition.created"])
async def create_requisition(ctx, params: CreateRequisitionParams) -> ActionResult:
    """Imperal action: create_requisition."""
    connection = await _resolve_connection(ctx, params.connection_id)
    if not connection:
        return await _no_connection_error()
    client = _client_for(connection)
    body = {
        "PreparerId": params.requester_id,
        "Description": params.description,
        "lines": params.lines,
    }
    try:
        result = await client.request("post", f"{_RES}/purchaseRequisitions", json_body=body)
    except pc.OracleProcurementError as exc:
        return ActionResult.error(str(exc), code="ORACLE_PROCUREMENT_REQUEST_FAILED", retryable=exc.retryable)
    return ActionResult.success(_record(result, "RequisitionHeaderId", ["Requisition"]), summary="Requisition created.")


@chat.function("list_purchase_orders", "List Purchase Orders, optionally filtered by supplier.", action_type="read", chain_callable=True, data_model=ProcurementRecordList, event="oracle-procurement-cloud-connector.list_purchase_orders")
async def list_purchase_orders(ctx, params: ListPurchaseOrdersParams) -> ActionResult:
    """Imperal action: list_purchase_orders."""
    extra = {"q": f"Supplier LIKE '%{params.supplier}%'"} if params.supplier else None
    return await _list_resource(ctx, params, f"{_RES}/purchaseOrders", "POHeaderId", ["OrderNumber", "Supplier"], extra)


@chat.function("get_purchase_order", "Read one Purchase Order in full by its header ID.", action_type="read", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.get_purchase_order")
async def get_purchase_order(ctx, params: GetPurchaseOrderParams) -> ActionResult:
    """Imperal action: get_purchase_order."""
    return await _get_resource(ctx, params, f"{_RES}/purchaseOrders/{params.order_id}", "POHeaderId", ["OrderNumber"])


@chat.function("create_purchase_order", "Create a new Purchase Order with line items.", action_type="write", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.create_purchase_order", effects=["oracle_procurement.purchase_order.created"])
async def create_purchase_order(ctx, params: CreatePurchaseOrderParams) -> ActionResult:
    """Imperal action: create_purchase_order."""
    connection = await _resolve_connection(ctx, params.connection_id)
    if not connection:
        return await _no_connection_error()
    client = _client_for(connection)
    body = {
        "SupplierId": params.supplier_id,
        "CurrencyCode": params.currency_code,
        "lines": params.lines,
    }
    try:
        result = await client.request("post", f"{_RES}/purchaseOrders", json_body=body)
    except pc.OracleProcurementError as exc:
        return ActionResult.error(str(exc), code="ORACLE_PROCUREMENT_REQUEST_FAILED", retryable=exc.retryable)
    return ActionResult.success(_record(result, "POHeaderId", ["OrderNumber"]), summary="Purchase order created.")


@chat.function("list_suppliers", "List Suppliers registered on this Oracle Fusion Cloud Procurement pod.", action_type="read", chain_callable=True, data_model=ProcurementRecordList, event="oracle-procurement-cloud-connector.list_suppliers")
async def list_suppliers(ctx, params: ListSuppliersParams) -> ActionResult:
    """Imperal action: list_suppliers."""
    extra = {"q": f"Supplier LIKE '%{params.query}%'"} if params.query else None
    return await _list_resource(ctx, params, f"{_RES}/suppliers", "SupplierId", ["Supplier"], extra)


@chat.function("get_supplier", "Read one Supplier in full by its Supplier ID.", action_type="read", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.get_supplier")
async def get_supplier(ctx, params: GetSupplierParams) -> ActionResult:
    """Imperal action: get_supplier."""
    return await _get_resource(ctx, params, f"{_RES}/suppliers/{params.supplier_id}", "SupplierId", ["Supplier"])


@chat.function("list_purchase_agreements", "List Purchase Agreements (blanket/contract agreements), optionally filtered by supplier.", action_type="read", chain_callable=True, data_model=ProcurementRecordList, event="oracle-procurement-cloud-connector.list_purchase_agreements")
async def list_purchase_agreements(ctx, params: ListPurchaseAgreementsParams) -> ActionResult:
    """Imperal action: list_purchase_agreements."""
    extra = {"q": f"Supplier LIKE '%{params.supplier}%'"} if params.supplier else None
    return await _list_resource(ctx, params, f"{_RES}/purchaseAgreements", "POHeaderId", ["AgreementNumber", "Supplier"], extra)


@chat.function("get_purchase_agreement", "Read one Purchase Agreement in full by its header ID.", action_type="read", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.get_purchase_agreement")
async def get_purchase_agreement(ctx, params: GetPurchaseAgreementParams) -> ActionResult:
    """Imperal action: get_purchase_agreement."""
    return await _get_resource(ctx, params, f"{_RES}/purchaseAgreements/{params.agreement_id}", "POHeaderId", ["AgreementNumber"])


@chat.function("list_negotiations", "List Sourcing Negotiations (RFQ/RFP/auction events), optionally filtered by status.", action_type="read", chain_callable=True, data_model=ProcurementRecordList, event="oracle-procurement-cloud-connector.list_negotiations")
async def list_negotiations(ctx, params: ListNegotiationsParams) -> ActionResult:
    """Imperal action: list_negotiations."""
    extra = {"q": f"Status='{params.status}'"} if params.status else None
    return await _list_resource(ctx, params, f"{_RES}/negotiations", "NegotiationHeaderId", ["Negotiation", "Status"], extra)


@chat.function("get_negotiation", "Read one Sourcing Negotiation in full by its header ID.", action_type="read", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.get_negotiation")
async def get_negotiation(ctx, params: GetNegotiationParams) -> ActionResult:
    """Imperal action: get_negotiation."""
    return await _get_resource(ctx, params, f"{_RES}/negotiations/{params.negotiation_id}", "NegotiationHeaderId", ["Negotiation"])


@chat.function("list_negotiation_responses", "List supplier responses (bids) submitted to one Sourcing Negotiation.", action_type="read", chain_callable=True, data_model=ProcurementRecordList, event="oracle-procurement-cloud-connector.list_negotiation_responses")
async def list_negotiation_responses(ctx, params: ListNegotiationResponsesParams) -> ActionResult:
    """Imperal action: list_negotiation_responses."""
    return await _list_resource(ctx, params, f"{_RES}/negotiations/{params.negotiation_id}/child/responses", "ResponseHeaderId", ["Supplier", "ResponseStatus"])


@chat.function("list_supplier_registrations", "List Supplier Registration requests (vendor onboarding), optionally filtered by status.", action_type="read", chain_callable=True, data_model=ProcurementRecordList, event="oracle-procurement-cloud-connector.list_supplier_registrations")
async def list_supplier_registrations(ctx, params: ListSupplierRegistrationsParams) -> ActionResult:
    """Imperal action: list_supplier_registrations."""
    extra = {"q": f"RegistrationStatus='{params.status}'"} if params.status else None
    return await _list_resource(ctx, params, f"{_RES}/supplierRegistrations", "RegistrationId", ["SupplierName", "RegistrationStatus"], extra)


@chat.function("get_supplier_registration", "Read one Supplier Registration request in full by its ID.", action_type="read", chain_callable=True, data_model=ProcurementRecord, event="oracle-procurement-cloud-connector.get_supplier_registration")
async def get_supplier_registration(ctx, params: GetSupplierRegistrationParams) -> ActionResult:
    """Imperal action: get_supplier_registration."""
    return await _get_resource(ctx, params, f"{_RES}/supplierRegistrations/{params.registration_id}", "RegistrationId", ["SupplierName"])


_AUDIT_RESOURCES = [
    ("Purchase Requisitions", f"{_RES}/purchaseRequisitions"),
    ("Purchase Orders", f"{_RES}/purchaseOrders"),
    ("Suppliers", f"{_RES}/suppliers"),
    ("Purchase Agreements", f"{_RES}/purchaseAgreements"),
    ("Sourcing Negotiations", f"{_RES}/negotiations"),
    ("Supplier Registrations", f"{_RES}/supplierRegistrations"),
]


@chat.function("audit_procurement_access", "Probe every core Oracle Procurement Cloud resource (Requisitions, POs, Suppliers, Agreements, Negotiations, Supplier Registrations) and report which are actually enabled for this pod, without changing anything.", action_type="read", chain_callable=True, data_model=AccessAudit, event="oracle-procurement-cloud-connector.audit_procurement_access")
async def audit_procurement_access(ctx, params: AuditAccessParams) -> ActionResult:
    """Imperal action: audit_procurement_access."""
    connection = await _resolve_connection(ctx, params.connection_id)
    if not connection:
        return await _no_connection_error()
    client = _client_for(connection)
    checks: list[Capability] = []
    for label, path in _AUDIT_RESOURCES:
        available = await client.probe(path)
        checks.append(Capability(resource=label, available=available))
    available_count = sum(1 for c in checks if c.available)
    return ActionResult.success(AccessAudit(checks=checks, available_count=available_count, unavailable_count=len(checks) - available_count), summary="Procurement access audit ready.")

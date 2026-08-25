"""Oracle Procurement Cloud Connector extension declaration and tenant-scoped credential storage.

Oracle Fusion Cloud Procurement REST resource availability is pod-, offering-, and
role-dependent (Purchasing, Sourcing, Supplier Qualification Management are activated
independently in Functional Setup Manager). The connector stores one or more
explicitly configured pod connections and handlers must treat any REST resource as
potentially unavailable until a real response confirms it.
"""
from __future__ import annotations

from imperal_sdk import ChatExtension, Extension

ext = Extension(
    "oracle-procurement-cloud-connector",
    version="0.1.0",
    display_name="Oracle Procurement Cloud",
    description=(
        "Connect your own Oracle Fusion Cloud Procurement pod through OAuth2 client "
        "credentials or Basic Auth. Read and safely manage Purchase Requisitions, "
        "Purchase Orders, Suppliers, Purchase Agreements, Supplier Negotiations "
        "(sourcing/RFQ), and Supplier Registrations through the pod's enabled REST "
        "offerings."
    ),
    icon="icon.svg",
    capabilities=["oracle_procurement:read", "oracle_procurement:write"],
    actions_explicit=True,
    system=False,
)

chat = ChatExtension(
    ext,
    tool_name="oracle_procurement",
    description=(
        "Oracle Procurement Cloud Connector — capability-aware, pod-scoped REST "
        "operations for Requisitions, Purchase Orders, Suppliers, Purchase "
        "Agreements, Supplier Negotiations, and Supplier Registrations, restricted "
        "to offerings the pod has actually enabled."
    ),
)

ext.secret(
    "oracle_procurement_connections",
    "JSON list of connected Oracle Procurement Cloud pods and encrypted credentials. Managed only through connect_oracle_procurement and disconnect_oracle_procurement.",
    required=True,
    write_mode="both",
    max_bytes=65536,
    rotation_hint_days=90,
)(lambda: None)


@ext.health_check
async def health_check(ctx) -> dict:
    """Report whether at least one Oracle Procurement Cloud pod is connected."""
    import json
    raw = await ctx.secrets.get("oracle_procurement_connections")
    connections = []
    if raw:
        try:
            connections = json.loads(raw)
        except (TypeError, ValueError):
            connections = []
    return {
        "healthy": bool(connections),
        "detail": f"{len(connections)} Oracle Procurement Cloud pod(s) connected" if connections else "No Oracle Procurement Cloud pod connected yet",
    }

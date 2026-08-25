# Oracle Procurement Cloud — Connector Discovery

**Discovery date:** 2026-08-25
**Release scope:** Tier 1 + Tier 2 + Tier 3 (maximum coverage), per standing instruction
("максимальный функционал, полный максимум" applied to every new app).
**Decision owner:** Vlad — Procurement category build-out.

## 1. Target service and official sources

Oracle Procurement Cloud is part of Oracle Fusion Cloud Applications (Financials,
Procurement, SCM, Projects, HCM all share the same underlying Fusion REST API
framework, `fscmRestApi`, differing only by resource namespace). It exposes REST
resources for the sourcing-to-pay procurement cycle: requisitions, purchase orders
(procurement side), suppliers, supplier negotiations, purchase agreements, and
supplier qualification.

### Official sources consulted
- Oracle Fusion Cloud Procurement REST API reference: <https://docs.oracle.com/en/cloud/saas/procurement/>
- Oracle Fusion Cloud SCM REST API (shared catalog/item master resources): <https://docs.oracle.com/en/cloud/saas/supply-chain-management/>
- Oracle REST API general framework (finder/query params, pagination, `fscmRestApi/resources/11.13.18.05`): <https://docs.oracle.com/en/cloud/saas/applications-common/>
- Oracle Identity Cloud Service (IDCS) / OCI IAM OAuth2 client-credentials setup for Fusion REST APIs (same mechanism across every Fusion Cloud product)

(Exact per-resource endpoint paths to be re-verified against the client's own pod at
connect-time and via `audit_oracle_procurement_access` — Oracle Fusion updates
quarterly and resource availability is release + license dependent.)

## 2. Relationship to existing Oracle Fusion ERP Connector / Oracle HCM Connector

Both already exist in the portfolio and share the same Fusion REST/auth foundation:
- **Oracle Fusion ERP Connector** covers the FINANCIAL side of the order-to-cash /
  procure-to-pay cycle: General Ledger, Payables Invoices (AP), Customers (AR),
  Projects. It has a `purchaseOrders`/`purchaseRequisitions`-shaped surface too, but
  angled at the financial header/accounting-distribution view of an order.
- **Oracle HCM Connector** covers Workers/HR — unrelated.
- **This connector (Oracle Procurement Cloud)** is functionally distinct: it targets
  the PROCUREMENT OPERATIONS surface — the sourcing/buying cycle itself, not its
  financial consequence. Concretely: Purchase Requisitions (creation/approval
  workflow state, not just the resulting PO), Purchase Orders (procurement
  lifecycle: draft → open → closed, supplier acknowledgement), Suppliers (the
  procurement-side supplier master: qualification, category assignment — NOT the
  AP/payment terms view), Supplier Negotiations (RFQ/RFI/sourcing events — NOT
  present in Oracle Fusion ERP Connector at all), Purchase Agreements (blanket/
  contract purchase agreements), Catalog/Requisitioning BI Catalog items.
- **Explicit non-duplication decision:** GL Journals, Payables Invoices, Customers,
  Projects stay exclusively in Oracle Fusion ERP Connector. Supplier Negotiations,
  Purchase Agreements, and the procurement-lifecycle view of Purchase Orders/
  Requisitions are exclusive to this connector. Suppliers exist as a resource in
  both connectors by necessity (Oracle exposes the same `suppliers` REST resource
  to both procurement and payables personas) — kept in both, framed differently
  (this connector emphasizes qualification/category, ERP connector emphasizes
  payment terms), consistent with how the portfolio already treats a shared
  resource surfaced from two connectors (e.g. Suppliers also independently modeled
  in SAP S/4HANA Connector as Business Partners).
- The HTTP client architecture is reused/mirrored from `oracle_fusion_erp_client.py`
  (same OAuth2 client-credentials + Basic Auth dual-mode, same "never assume a
  resource exists" probing discipline) — not copy-pasted blindly, but re-implemented
  as its own `oracle_procurement_client.py` so the two apps stay independently
  deployable and do not share a hidden runtime dependency.

## 3. Auth model

- **OAuth2** via Oracle Identity Cloud Service (IDCS) / OCI IAM, client credentials
  grant against the tenant's specific pod (e.g. `https://tenant.fa.us2.oraclecloud.com`).
- **Basic Auth** (username/password) also supported by Fusion REST APIs as a
  fallback for tenants without an IDCS client app configured.

## 4. Functional tiers

**Tier 1 (core, always included):**
- connect/disconnect/list_connections
- Purchase Requisitions (list/get/create)
- Purchase Orders — procurement lifecycle (list/get/create, acknowledge)
- Suppliers — procurement view (list/get)
- Purchase Agreements (list/get)

**Tier 2 (breadth):**
- Supplier Negotiations / Sourcing events (list/get)
- Supplier Qualification / Supplier Registrations (list/get)
- Requisitioning BI / Catalog items (list)
- Supplier sites (list)

**Tier 3 (value-add, Imperal-side):**
- `audit_oracle_procurement_access` — capability probe across every core REST
  resource (mirrors the ERP/HCM connector pattern: never assume a resource is
  licensed/enabled for this pod).
- `get_requisition_approval_backlog` — value-add report: requisitions stuck pending
  approval, sorted by age.
- `get_supplier_acknowledgement_gaps` — value-add report: purchase orders sent to a
  supplier with no acknowledgement recorded, sorted by age.

## 5. Known constraints

- Oracle Fusion REST API pagination uses `limit`/`offset` plus `finder`/`q` query
  parameters rather than OData `$filter` — same query DSL already handled in the
  ERP connector's client, reused here.
- Field/resource availability depends on the tenant's enabled Procurement offerings
  in Functional Setup Manager (Self Service Procurement, Sourcing, Supplier
  Qualification Management are independently licensed) — same "never assume a
  resource exists" principle as every other Fusion Cloud connector in the portfolio;
  every list/get call must degrade to a clear "not enabled for this pod" message on
  404 rather than a raw stack trace.
- No public sandbox: real testing depends on the connecting tenant's own pod.

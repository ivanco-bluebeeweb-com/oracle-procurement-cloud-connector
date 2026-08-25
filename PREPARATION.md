# Oracle Procurement Cloud Connector — Preparation

**Version:** 0.1.0 (planning)
**Date:** 2026-08-25
**Product owner:** Vlad / Bluebeeweb
**Related delivery task:** BBW Imperal Apps #2584 — `[App Development] Oracle Procurement Cloud Connector`
**Scope decision:** maximum feasible capability through the tenant's enabled Fusion
Procurement REST API offerings and authorizations (per standing "максимальный
функционал" instruction).

## 1. App passport

**Name:** Oracle Procurement Cloud Connector
**One-line purpose:** Connect an organization's own Oracle Fusion Cloud Procurement
tenant to read, analyse, and safely manage the source-to-pay procurement cycle —
Requisitions, Purchase Orders, Suppliers, Supplier Negotiations (sourcing/RFQ),
Purchase Agreements, Supplier Qualifications — through its official Fusion REST API
surface.

**Why now:** Oracle Procurement Cloud is a top-5 Source-to-Pay platform (2025) and the
default choice for organizations already on the Oracle Fusion stack. Procurement
analysts need plain-language access to requisition/PO/supplier status without
navigating Oracle's dense Fusion UI.

**What it is not:**
- Not the same as the existing **Oracle Fusion ERP Connector** — that connector owns
  the financial side (GL, AP invoices, AR customers, Projects). This connector owns
  the procurement/sourcing side. Where a resource name legitimately overlaps
  (`purchaseOrders` exists in both product families' REST catalogs), Discovery has
  assigned it here since PO lifecycle/approval is fundamentally a procurement
  operation; the ERP connector's own PO functions stay as-is for backward
  compatibility and are not removed.
- Not the same as the existing **Oracle HCM Connector** (workers/HR).
- Does not bypass Oracle's data security policies, role-based access control, or
  approval hierarchies (PO/requisition approval chains, sourcing award approvals).
- Does not assume any REST resource is enabled — every tenant activates a different
  subset of Procurement offerings via Functional Setup Manager.

## 2. Human problem

> A procurement analyst, category manager, or sourcing specialist needs to check a
> requisition's approval status, look up a supplier's active purchase agreements,
> review bids on an open sourcing negotiation, or create a new requisition — without
> navigating Oracle's Fusion Applications UI or waiting on a custom OTBI report.

### Personas and high-value moments
| Persona | Trigger | Value |
|---|---|---|
| Procurement analyst | Needs requisition/PO status | List/create requisitions and POs in plain language |
| Category manager | Tracking supplier agreements | Read purchase agreements, blanket POs, pricing |
| Sourcing specialist | Running an RFQ/auction | Read supplier negotiations, responses, awards |
| Supplier qualification owner | Onboarding a new vendor | Read supplier qualification/registration status |

## 3. Release scope

Tier 1 (core): connect/disconnect/list_connections, Purchase Requisitions, Purchase
Orders (procurement side), Suppliers, Purchase Agreements.
Tier 2: Supplier Negotiations (sourcing/RFQ), Supplier Negotiation Responses, Supplier
Qualifications/Registrations.
Tier 3: `audit_oracle_procurement_access` capability probe, requisitions-pending-approval
report, contract-agreement-expiration report.

## 4. Security and auth

Dual `auth_mode`: `oauth2` (IDCS/OCI IAM client credentials against the tenant pod) or
`basic` (Fusion REST Basic Auth fallback) — identical mechanism to Oracle Fusion ERP
Connector and Oracle HCM Connector, for consistency across the Oracle Fusion Cloud
family. Credentials stored as an Imperal secret, never logged, never echoed back in
tool outputs.

## 5. UX map (see IDEAL_ONBOARDING.md + UI_COMPONENT_PLAN.md)

First-open flow, connect form, post-connect capability audit, and per-module list/detail
screens are specified in the two onboarding documents accompanying this file, produced
BEFORE `panels.py` per `ONBOARDING_FIRST_LAUNCH_STANDARD.md`.

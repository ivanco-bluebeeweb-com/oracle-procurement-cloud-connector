"""Oracle Procurement Cloud Connector panel UI, aligned with UI_INTERFACE_STANDARD.md.

The left sidebar contains plain stacked content only: no card containers, all
form controls have visible labels with contextual placeholders, and App
settings is the last element. Setup instructions live solely in the help
dialog and are not duplicated in the form/sidebar. The connect form stretches
to the full width of the sidebar and its fields stretch to the form's width.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers as h


def _settings_button() -> ui.UINode:
    return ui.Button(
        "App settings", variant="secondary", size="sm", full_width=True,
        icon="settings", on_click=ui.Call("__panel__oracle_procurement_settings"),
    )


def _field(label: str, node: ui.UINode) -> ui.UINode:
    return ui.Stack(direction="v", gap=1, align="stretch", children=[
        ui.Text(label, variant="caption"), node,
    ])


def _connection_rows(connections: list[dict]) -> ui.UINode:
    if not connections:
        return ui.Text("No Oracle Procurement Cloud pods connected yet.", variant="caption")
    children: list[ui.UINode] = []
    for index, connection in enumerate(connections):
        if index:
            children.append(ui.Divider())
        label = connection.get("label") or connection.get("base_url", "")
        children.append(ui.Stack(direction="v", gap=1, align="start", children=[
            ui.Text(label, variant="body"),
            ui.Text(f"Auth: {connection.get('auth_mode', '')}", variant="caption"),
        ]))
    return ui.Stack(direction="v", gap=2, align="stretch", children=children)


def _connect_form() -> ui.UINode:
    return ui.Stack(direction="v", gap=3, align="stretch", children=[
        ui.Button("How do I set this up?", variant="ghost", size="sm", icon="HelpCircle",
                  on_click=ui.Call("__panel__oracle_procurement_connect_help")),
        ui.Form(action="connect_oracle_procurement", submit_label="Verify and connect", children=[
            _field("Pod label (optional)", ui.Input(param_name="label", placeholder="e.g. Acme production pod")),
            _field("Auth mode", ui.Select(param_name="auth_mode", options=[
                {"label": "OAuth2 client credentials", "value": "oauth2"},
                {"label": "Basic Auth", "value": "basic"},
            ], value="oauth2")),
            _field("Pod base URL", ui.Input(param_name="base_url", placeholder="https://my-pod.fa.us2.oraclecloud.com")),
            _field("OAuth token URL", ui.Input(param_name="token_url", placeholder="https://idcs-tenant.identity.oraclecloud.com/oauth2/v1/token")),
            _field("OAuth client ID", ui.Input(param_name="client_id", placeholder="Client ID created by your Oracle IDCS administrator")),
            _field("OAuth client secret", ui.Password(param_name="client_secret", placeholder="Secret for that tenant-authorized OAuth client")),
            _field("Username (Basic Auth)", ui.Input(param_name="username", placeholder="Fusion applications username")),
            _field("Password (Basic Auth)", ui.Password(param_name="password", placeholder="Fusion applications password")),
        ]),
    ])


@ext.panel("oracle_procurement_connect_help", slot="center", title="Connect Oracle Procurement Cloud", center_overlay=True)
async def oracle_procurement_connect_help(ctx, **kwargs) -> ui.UINode:
    return ui.Stack(direction="v", gap=3, align="stretch", children=[
        ui.Text("OAuth2 mode: ask your Oracle IDCS/OCI IAM administrator to create a confidential OAuth client with access to the Fusion Procurement REST APIs, then paste its client ID, secret, and token URL here.", variant="body"),
        ui.Text("Basic Auth mode: use a Fusion applications username/password that has the relevant duty roles (Procurement, Purchasing, Sourcing, Supplier Management as needed).", variant="body"),
        ui.Alert(title="Pod-specific availability", message="Oracle Procurement Cloud offerings (Purchasing, Sourcing, Supplier Qualification Management) are activated independently per pod in Functional Setup Manager. After connecting, run the access audit to see exactly which resources are enabled.", type="warning"),
    ])


@ext.panel("oracle_procurement_sidebar", slot="left", title="Oracle Procurement Cloud", default_width=340, min_width=280, max_width=460)
async def oracle_procurement_sidebar(ctx, **kwargs) -> ui.UINode:
    connections = await h._load_connections(ctx)
    body: list[ui.UINode] = [_connection_rows(connections)]
    if connections:
        body.append(ui.Divider())
        body.append(ui.Button("Open Procurement overview", variant="primary", size="sm", full_width=True,
                               on_click=ui.Call("__panel__oracle_procurement_center")))
    else:
        body.append(ui.Divider())
        body.append(_connect_form())
    body.append(ui.Divider())
    body.append(_settings_button())
    return ui.Stack(direction="v", gap=3, align="stretch", children=body)

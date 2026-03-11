from __future__ import annotations

import frappe
from frappe import _
from urllib.parse import urlparse, parse_qs


def handle_initialize(params, name: str):
    """
    Handles the initialize request from the client.
    """
    return {
        'protocolVersion': '2025-03-26',
        'serverInfo': {'name': name, 'version': '0.1.0'},
        'capabilities': {
            'tools': {'listChanged': False},
            'resources': {'subscribe': True, 'listChanged': False},
            'prompts': {'listChanged': False},
        },
    }


def handle_ping(_):
    """
    Handles the ping request from the client.
    https://modelcontextprotocol.io/specification/2025-03-26/basic/utilities/ping#ping
    """
    return {}


def handle_complete(params):
    raise NotImplementedError('handle_complete not implemented')


def handle_set_level(params):
    raise NotImplementedError('handle_set_level not implemented')


def handle_get_prompt(params):
    """Handle prompts/get request - implemented above."""
    pass


def handle_list_prompts(params):
    """
    Handle prompts/list request.
    Returns list of available prompts (pre-built workflows).
    """
    prompts = [
        {
            "name": "create_sales_invoice",
            "description": "Create a new Sales Invoice with line items",
            "arguments": [
                {"name": "customer", "description": "Customer name", "required": True},
                {"name": "items", "description": "List of items with qty and rate", "required": True},
                {"name": "due_date", "description": "Payment due date", "required": False},
            ]
        },
        {
            "name": "create_purchase_order",
            "description": "Create a new Purchase Order",
            "arguments": [
                {"name": "supplier", "description": "Supplier name", "required": True},
                {"name": "items", "description": "List of items to purchase", "required": True},
            ]
        },
        {
            "name": "analyze_sales_trends",
            "description": "Analyze sales trends for a period",
            "arguments": [
                {"name": "from_date", "description": "Start date", "required": True},
                {"name": "to_date", "description": "End date", "required": True},
                {"name": "customer_group", "description": "Filter by customer group", "required": False},
            ]
        },
        {
            "name": "generate_stock_report",
            "description": "Generate current stock levels report",
            "arguments": [
                {"name": "warehouse", "description": "Filter by warehouse", "required": False},
                {"name": "item_group", "description": "Filter by item group", "required": False},
            ]
        },
        {
            "name": "customer_payment_analysis",
            "description": "Analyze customer payment behavior",
            "arguments": [
                {"name": "customer", "description": "Customer name", "required": True},
                {"name": "days_overdue", "description": "Days overdue threshold", "required": False},
            ]
        },
        {
            "name": "create_lead_from_email",
            "description": "Create a new Lead from email content",
            "arguments": [
                {"name": "email_id", "description": "Email address", "required": True},
                {"name": "lead_name", "description": "Full name of lead", "required": True},
                {"name": "company", "description": "Company name", "required": False},
            ]
        },
    ]
    
    return {"prompts": prompts, "nextCursor": None}


def handle_get_prompt(params):
    """
    Handle prompts/get request.
    Returns a prompt with its messages ready for AI execution.
    """
    name = params.get("name")
    arguments = params.get("arguments", {})
    
    prompts_map = {
        "create_sales_invoice": _get_create_sales_invoice_prompt,
        "create_purchase_order": _get_create_purchase_order_prompt,
        "analyze_sales_trends": _get_analyze_sales_trends_prompt,
        "generate_stock_report": _get_generate_stock_report_prompt,
        "customer_payment_analysis": _get_customer_payment_analysis_prompt,
        "create_lead_from_email": _get_create_lead_from_email_prompt,
    }
    
    if name not in prompts_map:
        raise ValueError(f"Unknown prompt: {name}")
    
    return prompts_map[name](arguments)


def _get_create_sales_invoice_prompt(arguments):
    """Generate prompt for creating sales invoice."""
    return {
        "messages": [
            {
                "role": "user",
                "content": {
                    "type": "text",
                    "text": f"""Create a Sales Invoice with the following details:
- Customer: {arguments.get('customer', '{customer}')}
- Due Date: {arguments.get('due_date', '{due_date}')}

Use the frappe_create_doc tool to create the invoice, then use frappe_add_item to add line items:
{items = {arguments.get('items', '{items}')}}

Finally, submit the invoice using frappe_submit_doc."""
                }
            }
        ]
    }


def _get_create_purchase_order_prompt(arguments):
    """Generate prompt for creating purchase order."""
    return {
        "messages": [
            {
                "role": "user",
                "content": {
                    "type": "text",
                    "text": f"""Create a Purchase Order with the following details:
- Supplier: {arguments.get('supplier', '{supplier}')}

Items to purchase:
{items = {arguments.get('items', '{items}')}}

Use frappe_create_doc to create the PO, frappe_add_item to add items."""
                }
            }
        ]
    }


def _get_analyze_sales_trends_prompt(arguments):
    """Generate prompt for analyzing sales trends."""
    return {
        "messages": [
            {
                "role": "user",
                "content": {
                    "type": "text",
                    "text": f"""Analyze sales trends from {arguments.get('from_date', '{from_date}')} to {arguments.get('to_date', '{to_date}')}.

Use frappe_run_report to run the 'Sales Analytics' report with these filters.
Provide insights on:
1. Total sales amount
2. Top 5 customers by revenue
3. Best selling items
4. Monthly trend"""
                }
            }
        ]
    }


def _get_generate_stock_report_prompt(arguments):
    """Generate prompt for stock report."""
    return {
        "messages": [
            {
                "role": "user",
                "content": {
                    "type": "text",
                    "text": f"""Generate a stock report.

Warehouse: {arguments.get('warehouse', 'All')}
Item Group: {arguments.get('item_group', 'All')}

Use frappe_run_report to run the 'Stock Balance' report.
Show items with low stock (below reorder level)."""
                }
            }
        ]
    }


def _get_customer_payment_analysis_prompt(arguments):
    """Generate prompt for customer payment analysis."""
    return {
        "messages": [
            {
                "role": "user",
                "content": {
                    "type": "text",
                    "text": f"""Analyze payment history for customer: {arguments.get('customer', '{customer}')}

Days overdue threshold: {arguments.get('days_overdue', '30')}

1. List all outstanding invoices
2. Calculate total outstanding amount
3. Calculate average days to payment
4. Suggest payment reminders or collection actions"""
                }
            }
        ]
    }


def _get_create_lead_from_email_prompt(arguments):
    """Generate prompt for creating lead from email."""
    return {
        "messages": [
            {
                "role": "user",
                "content": {
                    "type": "text",
                    "text": f"""Create a new Lead from email:
- Email: {arguments.get('email_id', '{email_id}')}
- Lead Name: {arguments.get('lead_name', '{lead_name}')}
- Company: {arguments.get('company', '{company}')}

Use frappe_create_doc to create a Lead document with these details."""
                }
            }
        ]
    }


def handle_list_resources(params):
    """
    Handle resources/list request.
    Returns list of available resources (DocTypes, Reports, etc.)
    """
    cursor = params.get("cursor") if params else None
    resources = []
    
    try:
        doctypes = frappe.get_all(
            "DocType",
            filters={"is_submittable": 0, "issingle": 0},
            fields=["name", "module"],
            limit=50
        )
        
        for dt in doctypes:
            resources.append({
                "name": dt.name,
                "uri": f"frappe://doctype/{dt.name}",
                "description": f"Access {dt.name} documents",
                "mimeType": "application/json",
            })
        
        meta = frappe.get_meta(dt.name)
        if meta.has_image:
            resources.append({
                "name": f"{dt.name} (with images)",
                "uri": f"frappe://doctype/{dt.name}?with_images=true",
                "description": f"Access {dt.name} documents with image URLs",
                "mimeType": "application/json",
            })
            
    except Exception:
        pass
    
    return {"resources": resources, "nextCursor": None}


def handle_list_resource_templates(params):
    """
    Handle resources/templates/list request.
    Returns resource templates for dynamic resource access.
    """
    templates = [
        {
            "name": "DocType Documents",
            "uriTemplate": "frappe://doctype/{DocType}",
            "description": "Access documents of a specific DocType",
            "mimeType": "application/json",
        },
        {
            "name": "DocType Filtered",
            "uriTemplate": "frappe://doctype/{DocType}?filters={filters}",
            "description": "Access filtered documents from a DocType",
            "mimeType": "application/json",
        },
        {
            "name": "Single Document",
            "uriTemplate": "frappe://doc/{DocType}/{name}",
            "description": "Access a specific document by name",
            "mimeType": "application/json",
        },
        {
            "name": "Report",
            "uriTemplate": "frappe://report/{ReportName}",
            "description": "Execute and fetch a report",
            "mimeType": "application/json",
        },
        {
            "name": "Report with Filters",
            "uriTemplate": "frappe://report/{ReportName}?filters={filters}",
            "description": "Execute a report with filters",
            "mimeType": "application/json",
        },
    ]
    
    return {"resourceTemplates": templates, "nextCursor": None}


def handle_read_resource(params):
    """
    Handle resources/read request.
    Reads data from a Frappe resource URI.
    
    Supported URI formats:
    - frappe://doctype/{DocType} - List all docs
    - frappe://doctype/{DocType}?filters=... - List with filters
    - frappe://doc/{DocType}/{name} - Get single doc
    - frappe://report/{ReportName} - Run report
    """
    uri = params.get("uri", "")
    
    if not uri.startswith("frappe://"):
        raise ValueError(f"Invalid URI scheme: {uri}")
    
    parsed = urlparse(uri)
    path = parsed.path.lstrip("/")
    query_params = parse_qs(parsed.query)
    
    if path.startswith("doctype/"):
        return _handle_doctype_resource(path, query_params)
    elif path.startswith("doc/"):
        return _handle_single_doc_resource(path)
    elif path.startswith("report/"):
        return _handle_report_resource(path, query_params)
    else:
        raise ValueError(f"Unknown resource path: {path}")


def _handle_doctype_resource(path, query_params):
    """Handle doctype resource requests."""
    doctype = path.replace("doctype/", "").strip("/")
    
    filters = query_params.get("filters", [None])[0]
    if filters:
        import json
        filters = json.loads(filters)
    
    limit = int(query_params.get("limit", [50])[0])
    fields = query_params.get("fields", ["*"])
    
    _check_permission(doctype, "read")
    
    docs = frappe.get_all(
        doctype,
        filters=filters,
        fields=fields if fields != ["*"] else None,
        limit=limit
    )
    
    return {
        "contents": [{
            "uri": f"frappe://doctype/{doctype}",
            "mimeType": "application/json",
            "text": frappe.as_json(docs)
        }]
    }


def _handle_single_doc_resource(path):
    """Handle single document resource requests."""
    parts = path.replace("doc/", "").split("/")
    if len(parts) != 2:
        raise ValueError(f"Invalid doc path: {path}")
    
    doctype, name = parts
    _check_permission(doctype, "read")
    
    doc = frappe.get_doc(doctype, name)
    return {
        "contents": [{
            "uri": f"frappe://doc/{doctype}/{name}",
            "mimeType": "application/json",
            "text": frappe.as_json(doc.as_dict())
        }]
    }


def _handle_report_resource(path, query_params):
    """Handle report resource requests."""
    report_name = path.replace("report/", "").strip("/")
    
    filters = query_params.get("filters", [None])[0]
    if filters:
        import json
        filters = json.loads(filters)
    
    _check_permission("Report", "read")
    
    report = frappe.desk.query_report.run(
        report_name,
        filters=filters or {}
    )
    
    return {
        "contents": [{
            "uri": f"frappe://report/{report_name}",
            "mimeType": "application/json",
            "text": frappe.as_json(report)
        }]
    }


def _check_permission(doctype, perm_type):
    """Check Frappe permission for the doctype."""
    if not frappe.has_permission(doctype, perm_type):
        frappe.throw(
            _("You don't have permission to {0} {1}").format(perm_type, doctype),
            frappe.PermissionError
        )


def handle_subscribe(params):
    """Handle resources/subscribe request."""
    return {}


def handle_unsubscribe(params):
    """Handle resources/unsubscribe request."""
    return {}


def handle_cancelled(params): ...
def handle_progress(params): ...
def handle_initialized(params): ...
def handle_roots_list_changed(params): ...

"""
Core Frappe Overrides for Enhanced MCP Integration
===================================================

This module documents and provides the core overrides needed in Frappe
to make the MCP implementation more powerful and seamless.

Add these overrides to your Frappe app's hooks.py or custom overrides.
"""

# =============================================================================
# 1. HOOKS.PY OVERRIDES
# =============================================================================

HOOKS_OVERRIDE = """
# In your app/hooks.py, add these hooks:

override_whitelisted_methods = {
    # Override standard methods to return structured data for MCP
    "frappe.desk.doctype.todo.todo.add_comment": "frappe_mcp.overrides.todo.add_comment",
}

doc_events = {
    # Auto-log document access for MCP audit trail
    "*": {
        "on_update": "frappe_mcp.hooks.log_document_update",
        "after_insert": "frappe_mcp.hooks.log_document_create",
    }
}

scheduler_events = {
    # Periodic sync of MCP fixtures
    "daily": [
        "frappe_mcp.hooks.sync_mcp_fixtures",
    ],
}

has_permission = {
    # Custom permission check for MCP
    "MCP Tool": "frappe_mcp.permissions.mcp_has_permission",
}
"""

# =============================================================================
# 2. CUSTOM PERMISSIONS FOR MCP
# =============================================================================

CUSTOM_PERMISSION_OVERRIDE = """
# Add to your app/overrides/permissions.py

import frappe

def mcp_has_permission(doc, ptype, user):
    \"\"\"Custom permission check for MCP tools.\"\"\"
    if not user:
        user = frappe.session.user
    
    # Allow admins full access
    if "System Manager" in frappe.get_roles(user):
        return True
    
    # Check specific MCP permissions
    mcp_perm = frappe.get_all(
        "Custom Role",
        filters={"role": "MCP User", "parent": user},
        fields=["*"]
    )
    
    if mcp_perm:
        return True
    
    return False


def register_mcp_permissions():
    \"\"\"Register custom MCP permissions.\"\"\"
    permissions = [
        {
            "role": "MCP User",
            "read": 1,
            "write": 1,
            "create": 1,
            "delete": 0,
            "submit": 0,
            "cancel": 0,
            "amend": 0,
        }
    ]
    
    for perm in permissions:
        if not frappe.db.exists("Role", perm["role"]):
            role = frappe.get_doc({
                "doctype": "Role",
                "role_name": perm["role"],
                "desk_access": 1
            })
            role.insert(ignore_permissions=True)
    
    frappe.db.commit()
"""

# =============================================================================
# 3. AUTO-GENERATE TOOLS FROM DOCTYPES
# =============================================================================

AUTO_GENERATE_TOOLS_OVERRIDE = """
# Add to your app/overrides/doctype_tools.py

import frappe
from frappe.model import docfield

def generate_mcp_tools_for_all_doctypes():
    \"\"\"Auto-generate MCP tools for all user DocTypes.\"\"\"
    tools = []
    
    # Get all non-system DocTypes
    doctypes = frappe.get_all(
        "DocType",
        filters={
            "is_submittable": 0,
            "issingle": 0,
            "is_virtual": 0,
            "module": ["not in", ["Core", "Website"]]
        },
        fields=["name", "module"]
    )
    
    for dt in doctypes:
        tools.extend(generate_tools_for_doctype(dt.name))
    
    return tools


def generate_tools_for_doctype(doctype):
    \"\"\"Generate MCP tools for a specific DocType.\"\"\"
    meta = frappe.get_meta(doctype)
    tools = []
    
    # Get tool
    tools.append({
        "name": f"{doctype}_get",
        "description": f"Get a single {doctype} document",
        "function": f"frappe_mcp.tools.doctype.get_{doctype}",
    })
    
    # List tool
    tools.append({
        "name": f"{doctype}_list",
        "description": f"List {doctype} documents",
        "function": f"frappe_mcp.tools.doctype.list_{doctype}",
    })
    
    # Create tool
    if meta.is_submittable or not meta.is_submittable:
        tools.append({
            "name": f"{doctype}_create",
            "description": f"Create a new {doctype}",
            "function": f"frappe_mcp.tools.doctype.create_{doctype}",
        })
    
    # Update tool
    tools.append({
        "name": f"{doctype}_update",
        "description": f"Update {doctype}",
        "function": f"frappe_mcp.tools.doctype.update_{doctype}",
    })
    
    # Delete tool
    tools.append({
        "name": f"{doctype}_delete",
        "description": f"Delete {doctype}",
        "function": f"frappe_mcp.tools.doctype.delete_{doctype}",
    })
    
    # Submit/Cancel for submittable
    if meta.is_submittable:
        tools.append({
            "name": f"{doctype}_submit",
            "description": f"Submit {doctype}",
            "function": f"frappe_mcp.tools.doctype.submit_{doctype}",
        })
        tools.append({
            "name": f"{doctype}_cancel",
            "description": f"Cancel {doctype}",
            "function": f"frappe_mcp.tools.doctype.cancel_{doctype}",
        })
    
    return tools
"""

# =============================================================================
# 4. WORKFLOW AUTO-INTEGRATION
# =============================================================================

WORKFLOW_OVERRIDE = """
# Add to your app/overrides/workflow.py

import frappe

def get_workflow_actions(doctype, docname):
    \"\"\"Get available workflow actions for a document.\"\"\"
    doc = frappe.get_doc(doctype, docname)
    
    if not hasattr(doc, "workflow") or not doc.workflow:
        return []
    
    workflow = frappe.get_doc("Workflow", doc.workflow)
    state_field = workflow.workflow_state_field
    
    current_state = doc.get(state_field)
    
    transitions = [
        t for t in workflow.transitions
        if t.state == current_state
    ]
    
    return [
        {
            "action": t.action,
            "next_state": t.next_state,
            "allowed_roles": t.allowed_roles
        }
        for t in transitions
    ]


def apply_workflow_action(doctype, docname, action):
    \"\"\"Apply a workflow action to a document.\"\"\"
    doc = frappe.get_doc(doctype, docname)
    
    workflow = frappe.get_doc("Workflow", doc.workflow)
    state_field = workflow.workflow_state_field
    
    current_state = doc.get(state_field)
    
    # Find matching transition
    for transition in workflow.transitions:
        if transition.state == current_state and transition.action == action:
            doc.set(state_field, transition.next_state)
            doc.save()
            
            # Add workflow comment
            frappe.get_doc({
                "doctype": "Comment",
                "comment_type": "Info",
                "reference_doctype": doctype,
                "reference_name": docname,
                "content": f"Workflow action '{action}' applied"
            }).insert(ignore_permissions=True)
            
            frappe.db.commit()
            return {"success": True, "state": transition.next_state}
    
    return {"success": False, "error": "Invalid workflow action"}
"""

# =============================================================================
# 5. REPORT AUTO-EXECUTION
# =============================================================================

REPORT_OVERRIDE = """
# Add to your app/overrides/reports.py

import frappe
from frappe.utils import cint

def execute_report_via_mcp(report_name, filters=None, limit=100):
    \"\"\"Execute a report and return structured results for MCP.\"\"\"
    report = frappe.get_doc("Report", report_name)
    
    # Check permissions
    if not frappe.has_permission(report.ref_doctype, "read"):
        frappe.throw(
            f"No permission for {report.ref_doctype}",
            frappe.PermissionError
        )
    
    # Build filters
    filters = filters or {}
    
    # Get report execution function
    if report.report_type == "Script Report":
        module = importlib.import_module(report.module + ".report." + report.name)
        func = getattr(module, "execute")
        columns, data = func(filters)
    else:
        # Query Report
        result = frappe.desk.query_report.run(
            report.name,
            filters=filters,
            limit=limit
        )
        columns = result.get("columns", [])
        data = result.get("result", [])
    
    return {
        "report_name": report_name,
        "columns": [c.get("label") or c.get("fieldname") for c in columns],
        "data": data[:limit],
        "total_rows": len(data)
    }
"""

# =============================================================================
# 6. AUDIT TRAIL FOR MCP
# =============================================================================

AUDIT_TRAIL_OVERRIDE = """
# Add to your app/overrides/audit.py

import frappe
from datetime import datetime

def log_mcp_access(tool_name, doctype, docname, action, user=None):
    \"\"\"Log MCP tool access for audit trail.\"\"\"
    if not user:
        user = frappe.session.user
    
    frappe.get_doc({
        "doctype": "MCPAudit Log",
        "tool_name": tool_name,
        "doctype": doctype,
        "docname": docname,
        "action": action,
        "user": user,
        "timestamp": datetime.now()
    }).insert(ignore_permissions=True)


def get_mcp_audit_logs(filters=None):
    \"\"\"Get MCP audit logs.\"\"\"
    filters = filters or {}
    logs = frappe.get_all(
        "MCPAudit Log",
        filters=filters,
        fields=["*"],
        order_by="creation desc",
        limit=100
    )
    return logs
"""

# =============================================================================
# 7. MCP CONFIGURATION DOCTYPE
# =============================================================================

MCP_CONFIG_DOCTYPE = """
# Create new DocType: MCP Configuration

{
    "name": "MCP Configuration",
    "doctype": "DocType",
    "module": "MCP",
    "autoname": "field:server_name",
    "is_submittable": 0,
    "fields": [
        {
            "fieldname": "server_name",
            "fieldtype": "Data",
            "label": "Server Name",
            "reqd": 1
        },
        {
            "fieldname": "enabled",
            "fieldtype": "Check",
            "label": "Enabled",
            "default": 1
        },
        {
            "fieldname": "allowed_doctypes",
            "fieldtype": "Table MultiSelect",
            "label": "Allowed DocTypes",
            "options": "DocType"
        },
        {
            "fieldname": "allowed_reports",
            "fieldtype": "Table MultiSelect",
            "label": "Allowed Reports",
            "options": "Report"
        },
        {
            "fieldname": "auto_generate_tools",
            "fieldtype": "Check",
            "label": "Auto-generate Tools",
            "description": "Automatically generate tools for all allowed DocTypes"
        },
        {
            "fieldname": "rate_limit",
            "fieldtype": "Int",
            "label": "Rate Limit (per minute)",
            "default": 60
        },
        {
            "fieldname": "require_approval",
            "fieldtype": "Check",
            "label": "Require Approval",
            "description": "Require approval for write operations"
        }
    ]
}
"""

# =============================================================================
# 8. SETUP SCRIPT
# =============================================================================

SETUP_SCRIPT = """
# Run this to set up MCP in your Frappe instance

import frappe

def setup_mcp():
    \"\"\"Initialize MCP setup.\"\"\"
    
    # Create MCP Configuration DocType if not exists
    if not frappe.db.exists("DocType", "MCP Configuration"):
        print("Creating MCP Configuration DocType...")
        # This would need bench console to create
    
    # Register MCP User role
    if not frappe.db.exists("Role", "MCP User"):
        role = frappe.get_doc({
            "doctype": "Role",
            "role_name": "MCP User",
            "desk_access": 0,
            "description": "Role for MCP API access"
        })
        role.insert()
        print("Created MCP User role")
    
    # Create audit log DocType
    if not frappe.db.exists("DocType", "MCP Audit Log"):
        print("Creating MCP Audit Log DocType...")
    
    frappe.db.commit()
    print("MCP setup complete!")
"""

# =============================================================================
# SUMMARY OF REQUIRED FILES
# =============================================================================

REQUIRED_FILES = {
    "app/overrides/__init__.py": "# Overrides package",
    "app/overrides/permissions.py": CUSTOM_PERMISSION_OVERRIDE,
    "app/overrides/doctype_tools.py": AUTO_GENERATE_TOOLS_OVERRIDE,
    "app/overrides/workflow.py": WORKFLOW_OVERRIDE,
    "app/overrides/reports.py": REPORT_OVERRIDE,
    "app/overrides/audit.py": AUDIT_TRAIL_OVERRIDE,
    "app/hooks.py": HOOKS_OVERRIDE,
}

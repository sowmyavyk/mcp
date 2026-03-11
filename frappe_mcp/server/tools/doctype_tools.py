from __future__ import annotations

import frappe
from frappe import _
from typing import Any


def generate_tools_for_doctype(doctype: str) -> list[dict]:
    """Generate MCP tools for a specific DocType.
    
    Creates tools like:
    - {doctype}_get - Get single document
    - {doctype}_list - List documents
    - {doctype}_create - Create document
    - {doctype}_update - Update document
    - {doctype}_delete - Delete document
    
    Args:
        doctype: The DocType name
        
    Returns:
        List of tool definitions
    """
    meta = frappe.get_meta(doctype)
    tools = []
    
    tools.append({
        "name": f"{doctype}_get",
        "description": f"Get a single {doctype} document by name.",
        "function": f"_generate_{doctype}_get"
    })
    
    tools.append({
        "name": f"{doctype}_list",
        "description": f"List {doctype} documents with optional filters.",
        "function": f"_generate_{doctype}_list"
    })
    
    if meta.is_submittable:
        tools.append({
            "name": f"{doctype}_submit",
            "description": f"Submit a {doctype} document.",
        })
        tools.append({
            "name": f"{doctype}_cancel",
            "description": f"Cancel a submitted {doctype} document.",
        })
    
    return tools


def generate_all_doctype_tools(limit: int = 50) -> list[dict]:
    """Generate MCP tools for all accessible DocTypes.
    
    Args:
        limit: Maximum number of DocTypes to generate tools for
        
    Returns:
        List of all generated tools
    """
    all_tools = []
    
    try:
        doctypes = frappe.get_all(
            "DocType",
            filters={
                "is_submittable": 0,
                "issingle": 0,
                "is_virtual": 0,
                "module": ["!=", "Core"]
            },
            fields=["name"],
            limit=limit
        )
        
        for dt in doctypes:
            try:
                if frappe.has_permission(dt.name, "read"):
                    tools = generate_tools_for_doctype(dt.name)
                    all_tools.extend(tools)
            except Exception:
                continue
                
    except Exception:
        pass
    
    return all_tools


def get_doctype_fields_schema(doctype: str) -> dict[str, Any]:
    """Generate JSON schema from DocType fields.
    
    Args:
        doctype: The DocType name
        
    Returns:
        JSON schema for the DocType fields
    """
    meta = frappe.get_meta(doctype)
    properties = {}
    required = []
    
    for field in meta.fields:
        field_type = field.fieldtype
        
        json_type = _map_frappe_to_json_type(field_type)
        
        if json_type:
            field_schema = {"type": json_type}
            
            if field.label:
                field_schema["description"] = field.label
            
            if field.default:
                field_schema["default"] = field.default
            
            properties[field.fieldname] = field_schema
            
            if field.reqd:
                required.append(field.fieldname)
    
    schema = {
        "type": "object",
        "properties": properties
    }
    
    if required:
        schema["required"] = required
    
    return schema


def _map_frappe_to_json_type(fieldtype: str) -> str | None:
    """Map Frappe field types to JSON schema types.
    
    Args:
        fieldtype: Frappe field type
        
    Returns:
        JSON schema type or None
    """
    type_map = {
        "Data": "string",
        "Small Text": "string",
        "Text": "string",
        "Long Text": "string",
        "Code": "string",
        "Link": "string",
        "Dynamic Link": "string",
        "Password": "string",
        "Email": "string",
        "URL": "string",
        "Phone": "string",
        "Int": "integer",
        "Float": "number",
        "Currency": "number",
        "Percent": "number",
        "Check": "boolean",
        "Date": "string",
        "Datetime": "string",
        "Time": "string",
        "Select": "string",
        "Table": "array",
        "Table Multiselect": "array",
        "Color": "string",
        "Geolocation": "object",
        "JSON": "object",
    }
    
    return type_map.get(fieldtype)


def get_doctype_permissions(doctype: str) -> dict[str, bool]:
    """Get permissions available for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        Dictionary of permission types
    """
    perms = {
        "can_read": False,
        "can_create": False,
        "can_write": False,
        "can_delete": False,
        "can_submit": False,
        "can_cancel": False,
        "can_export": False,
        "can_import": False,
    }
    
    try:
        perm = frappe.permissions.get_doc_permissions(
            frappe.get_meta(doctype)
        )
        
        for p in ["read", "create", "write", "delete", "submit", "cancel", "export", "import"]:
            key = f"can_{p}"
            if perm.get(key):
                perms[key] = True
    except Exception:
        pass
    
    return perms


def generate_tool_for_report(report_name: str) -> dict[str, Any]:
    """Generate an MCP tool for a specific report.
    
    Args:
        report_name: The report name
        
    Returns:
        Tool definition
    """
    return {
        "name": f"report_{report_name.lower().replace(' ', '_')}",
        "description": f"Run the '{report_name}' report.",
        "type": "report"
    }


def generate_all_report_tools(limit: int = 30) -> list[dict]:
    """Generate MCP tools for all accessible reports.
    
    Args:
        limit: Maximum number of reports
        
    Returns:
        List of report tools
    """
    tools = []
    
    try:
        reports = frappe.get_all(
            "Report",
            filters={"is_standard": 0},
            fields=["name", "report_type"],
            limit=limit
        )
        
        for report in reports:
            try:
                if frappe.has_permission("Report", "read"):
                    tools.append(generate_tool_for_report(report.name))
            except Exception:
                continue
                
    except Exception:
        pass
    
    return tools

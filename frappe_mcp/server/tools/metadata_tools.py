from __future__ import annotations

import frappe
from frappe import _
from typing import Any
import json


def frappe_discover_all_doctypes(
    include_system: bool = False,
    module: str | None = None,
    limit: int = 100
) -> list[dict]:
    filters = {
        "issingle": 0,
        "is_virtual": 0
    }
    
    if not include_system:
        filters["module"] = ["not in", ["Core"]]
    
    if module:
        filters["module"] = module
    
    doctypes = frappe.get_all(
        "DocType",
        filters=filters,
        fields=["name", "module", "is_submittable", "is_tree", "autoname"],
        limit=limit
    )
    
    result = []
    for dt in doctypes:
        meta = frappe.get_meta(dt.name)
        result.append({
            "name": dt.name,
            "module": dt.module,
            "is_submittable": dt.is_submittable,
            "is_tree": dt.is_tree,
            "autoname": dt.autoname,
            "field_count": len(meta.fields),
            "permissions": {
                "read": frappe.has_permission(dt.name, "read"),
                "create": frappe.has_permission(dt.name, "create"),
                "write": frappe.has_permission(dt.name, "write"),
            }
        })
    
    return result


def frappe_discover_all_reports(
    report_type: str | None = None,
    module: str | None = None
) -> list[dict]:
    filters = {}
    
    if report_type:
        filters["report_type"] = report_type
    if module:
        filters["module"] = module
    
    reports = frappe.get_all(
        "Report",
        filters=filters,
        fields=["name", "report_type", "module", "ref_doctype", "is_standard"]
    )
    
    return reports


def frappe_discover_workflows(doctype: str | None = None) -> list[dict]:
    filters = {"is_active": 1}
    if doctype:
        filters["document_type"] = doctype
    
    workflows = frappe.get_all(
        "Workflow",
        filters=filters,
        fields=["name", "document_type", "workflow_state_field"]
    )
    
    result = []
    for wf in workflows:
        workflow = frappe.get_doc("Workflow", wf.name)
        result.append({
            "name": wf.name,
            "document_type": wf.document_type,
            "state_field": wf.workflow_state_field,
            "states": [{"state": s.state, "doc_status": s.doc_status} for s in workflow.states],
            "transitions": [
                {
                    "state": t.state,
                    "action": t.action,
                    "next_state": t.next_state
                }
                for t in workflow.transitions
            ]
        })
    
    return result


def frappe_discover_roles() -> list[dict]:
    roles = frappe.get_all(
        "Role",
        fields=["name", "desk_access", "description"]
    )
    
    result = []
    for role in roles:
        perms = frappe.get_all(
            "Role Permission",
            filters={"parent": role.name},
            fields=["*"]
        )
        result.append({
            "name": role.name,
            "desk_access": role.desk_access,
            "description": role.description,
            "permissions": perms
        })
    
    return result


def frappe_discover_print_formats(doctype: str | None = None) -> list[dict]:
    filters = {}
    if doctype:
        filters["doc_type"] = doctype
    
    formats = frappe.get_all(
        "Print Format",
        filters=filters,
        fields=["name", "doc_type", "custom_format", "print_format_type"]
    )
    
    return formats


def frappe_discover_web_pages() -> list[dict]:
    pages = frappe.get_all(
        "Web Page",
        fields=["name", "title", "route", "published", "page_type"]
    )
    
    return pages


def frappe_discover_modules() -> list[dict]:
    modules = frappe.get_all(
        "Module Def",
        fields=["name", "app_name", "icon"],
        order_by="name"
    )
    
    return modules


def frappe_get_doctype_relationships(doctype: str) -> dict[str, Any]:
    meta = frappe.get_meta(doctype)
    
    links = []
    children = []
    
    for field in meta.fields:
        if field.fieldtype == "Link":
            links.append({
                "fieldname": field.fieldname,
                "target": field.options,
                "label": field.label
            })
        elif field.fieldtype in ["Table", "Table Multiselect"]:
            children.append({
                "fieldname": field.fieldname,
                "child_doctype": field.options,
                "label": field.label
            })
    
    return {
        "doctype": doctype,
        "links": links,
        "children": children,
        "workflows": frappe_discover_workflows(doctype),
    }


def frappe_get_field_dependencies(doctype: str, fieldname: str) -> list[str]:
    meta = frappe.get_meta(doctype)
    
    dependencies = []
    
    for field in meta.fields:
        if field.depends_on and fieldname in field.depends_on:
            dependencies.append(field.fieldname)
    
    return dependencies


def frappe_suggest_list_columns(doctype: str, limit: int = 8) -> list[dict]:
    meta = frappe.get_meta(doctype)
    
    suggestions = []
    skip_types = ["Table", "Long Text", "Code", "JSON", "Button", "Attach"]
    
    for field in meta.fields:
        if field.fieldtype in skip_types:
            continue
        
        if field.fieldname in ["name", "owner", "creation", "modified", "idx"]:
            suggestions.append({
                "fieldname": field.fieldname,
                "label": field.label,
                "type": field.fieldtype,
                "priority": "high"
            })
            continue
        
        if field.reqd:
            suggestions.append({
                "fieldname": field.fieldname,
                "label": field.label,
                "type": field.fieldtype,
                "priority": "medium"
            })
            continue
        
        if len(suggestions) < limit:
            suggestions.append({
                "fieldname": field.fieldname,
                "label": field.label,
                "type": field.fieldtype,
                "priority": "low"
            })
    
    return suggestions[:limit]


def frappe_discover_mcp_tools() -> dict[str, Any]:
    return {
        "categories": {
            "document": {
                "name": "Document Operations",
                "tools": [
                    "frappe_get_doc", "frappe_list_docs", "frappe_create_doc",
                    "frappe_update_doc", "frappe_delete_doc", "frappe_bulk_update"
                ]
            },
            "workflow": {
                "name": "Workflow & State",
                "tools": [
                    "frappe_submit_doc", "frappe_cancel_doc", "frappe_workflow_action"
                ]
            },
            "report": {
                "name": "Reports",
                "tools": [
                    "frappe_run_report", "frappe_export_report"
                ]
            },
            "search": {
                "name": "Search & Discovery",
                "tools": [
                    "frappe_search", "frappe_search_many",
                    "frappe_discover_all_doctypes", "frappe_discover_all_reports"
                ]
            },
            "rename": {
                "name": "Naming & Rename",
                "tools": [
                    "frappe_get_autoname_config", "frappe_set_autoname",
                    "frappe_set_naming_series", "frappe_get_tree_structure"
                ]
            },
            "ui": {
                "name": "UI Generation (React/ShadCN)",
                "tools": [
                    "frappe_get_doctype_for_react", "frappe_generate_react_form",
                    "frappe_generate_react_list_view", "frappe_generate_shadcn_crud"
                ]
            },
            "customize": {
                "name": "List/View Customization",
                "tools": [
                    "frappe_get_list_view_config", "frappe_set_list_view_config",
                    "frappe_add_list_view_column", "frappe_add_list_view_badge",
                    "frappe_suggest_list_columns"
                ]
            },
            "fixtures": {
                "name": "Fixtures & Customization",
                "tools": [
                    "frappe_add_custom_field", "frappe_add_custom_script",
                    "frappe_add_fixture", "frappe_sync_custom_field"
                ]
            },
            "system": {
                "name": "System & Maintenance",
                "tools": [
                    "frappe_get_site_status", "frappe_clear_cache",
                    "frappe_list_patches", "frappe_run_patch"
                ]
            }
        },
        "examples": {
            "create_form": "Use frappe_generate_react_form to generate React code for a DocType",
            "customize_list": "Use frappe_set_list_view_config to customize list columns",
            "find_data": "Use frappe_search to search across DocTypes",
            "manage_workflow": "Use frappe_workflow_action to move documents through workflow"
        }
    }


def frappe_get_field_suggestions(doctype: str, context: str) -> list[str]:
    meta = frappe.get_meta(doctype)
    
    if context == "form":
        return [f.fieldname for f in meta.fields if f.fieldtype not in ["Table", "Button"]]
    elif context == "list":
        return frappe_suggest_list_columns(doctype)
    elif context == "filter":
        return [f.fieldname for f in meta.fields if f.fieldtype not in ["Table", "Long Text", "Code", "JSON"]]
    
    return []


def frappe_export_schema(doctype: str, format: str = "json") -> dict[str, Any]:
    meta = frappe.get_meta(doctype)
    
    schema = {
        "name": doctype,
        "module": meta.module,
        "fields": [],
        "permissions": _get_all_permissions(doctype)
    }
    
    for field in meta.fields:
        schema["fields"].append({
            "name": field.fieldname,
            "type": field.fieldtype,
            "label": field.label,
            "required": field.reqd,
            "read_only": field.read_only,
            "options": field.options,
            "default": field.default
        })
    
    if format == "typescript":
        return {"typescript": _convert_to_typescript(schema)}
    elif format == "openapi":
        return {"openapi": _convert_to_openapi(schema)}
    
    return {"json": schema}


def _get_all_permissions(doctype: str) -> dict[str, bool]:
    return {
        "read": frappe.has_permission(doctype, "read"),
        "create": frappe.has_permission(doctype, "create"),
        "write": frappe.has_permission(doctype, "write"),
        "delete": frappe.has_permission(doctype, "delete"),
        "submit": frappe.has_permission(doctype, "submit"),
        "amend": frappe.has_permission(doctype, "amend"),
    }


def _convert_to_typescript(schema: dict) -> str:
    lines = [f"interface {schema['name']} {{"]
    
    for field in schema["fields"]:
        ts_type = _get_ts_type(field["type"])
        optional = "" if field.get("required") else "?"
        lines.append(f"  {field['name']}{optional}: {ts_type};")
    
    lines.append("}")
    return "\n".join(lines)


def _get_ts_type(fieldtype: str) -> str:
    mapping = {
        "Data": "string",
        "Int": "number",
        "Float": "number",
        "Check": "boolean",
        "Date": "string",
        "Datetime": "string",
        "Text": "string",
        "Code": "string",
        "Link": "string",
        "Select": "string",
    }
    return mapping.get(fieldtype, "any")


def _convert_to_openapi(schema: dict) -> dict:
    properties = {}
    required = []
    
    for field in schema["fields"]:
        properties[field["name"]] = {
            "type": _get_openapi_type(field["type"]),
            "description": field.get("label", "")
        }
        if field.get("required"):
            required.append(field["name"])
    
    return {
        "type": "object",
        "properties": properties,
        "required": required
    }


def _get_openapi_type(fieldtype: str) -> str:
    mapping = {
        "Data": "string",
        "Int": "integer",
        "Float": "number",
        "Check": "boolean",
        "Date": "string",
        "Datetime": "string",
        "Text": "string",
    }
    return mapping.get(fieldtype, "string")

from __future__ import annotations

import frappe
from frappe import _
from typing import Any
import json


def frappe_get_list_view_config(doctype: str) -> dict[str, Any]:
    """Get the current list view configuration for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        Current list view settings
    """
    meta = frappe.get_meta(doctype)
    
    list_settings = frappe.get_all(
        "List View Settings",
        filters={"doctype": doctype},
        fields=["*"]
    )
    
    if list_settings:
        settings = list_settings[0]
        return {
            "doctype": doctype,
            "title_field": settings.title_field,
            "show_image": settings.show_image,
            "disable_count": settings.disable_count,
            "disable_sidebar": settings.disable_sidebar,
            "disable_autofilter": settings.disable_autofilter,
            "fields": json.loads(settings.fields) if settings.fields else []
        }
    
    return {
        "doctype": doctype,
        "title_field": meta.title_field or "name",
        "show_image": False,
        "fields": []
    }


def frappe_set_list_view_config(
    doctype: str,
    title_field: str | None = None,
    show_image: bool = False,
    fields: list[dict] | None = None
) -> dict[str, str]:
    """Set list view configuration for a DocType.
    
    Args:
        doctype: The DocType name
        title_field: Field to use as title
        show_image: Whether to show image
        fields: List of fields to show with their configurations
        
    Returns:
        Confirmation message
    """
    if not frappe.has_permission("List View Settings", "write"):
        frappe.throw(
            _("You don't have permission to modify List View Settings"),
            frappe.PermissionError
        )
    
    existing = frappe.db.exists("List View Settings", doctype)
    
    if existing:
        doc = frappe.get_doc("List View Settings", doctype)
    else:
        doc = frappe.get_doc({
            "doctype": "List View Settings",
            "doctype": doctype,
        })
    
    if title_field:
        doc.title_field = title_field
    doc.show_image = show_image
    if fields:
        doc.fields = json.dumps(fields)
    
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"List view settings updated for {doctype}"}


def frappe_add_list_view_column(
    doctype: str,
    fieldname: str,
    label: str | None = None,
    width: int = 100,
    align: str = "left"
) -> dict[str, str]:
    """Add a column to the list view.
    
    Args:
        doctype: The DocType name
        fieldname: Field to add
        label: Column label
        width: Column width
        align: Text alignment (left, center, right)
        
    Returns:
        Confirmation message
    """
    config = frappe_get_list_view_config(doctype)
    
    fields = config.get("fields", [])
    
    fields.append({
        "fieldname": fieldname,
        "label": label or fieldname,
        "width": width,
        "align": align
    })
    
    frappe_set_list_view_config(doctype, fields=fields)
    
    return {"message": f"Column {fieldname} added to list view"}


def frappe_remove_list_view_column(doctype: str, fieldname: str) -> dict[str, str]:
    """Remove a column from the list view.
    
    Args:
        doctype: The DocType name
        fieldname: Field to remove
        
    Returns:
        Confirmation message
    """
    config = frappe_get_list_view_config(doctype)
    
    fields = [f for f in config.get("fields", []) if f.get("fieldname") != fieldname]
    
    frappe_set_list_view_config(doctype, fields=fields)
    
    return {"message": f"Column {fieldname} removed from list view"}


def frappe_set_list_view_filters(
    doctype: str,
    filters: list[list] | None = None,
    default_filters: dict | None = None
) -> dict[str, str]:
    """Set default filters for list view.
    
    Args:
        doctype: The DocType name
        filters: Standard filters [[field, operator, value], ...]
        default_filters: Default filter values
        
    Returns:
        Confirmation message
    """
    if not frappe.has_permission("List View Settings", "write"):
        frappe.throw(
            _("You don't have permission to modify List View Settings"),
            frappe.PermissionError
        )
    
    list_settings_name = frappe.db.get_value(
        "List View Settings",
        doctype,
        "name"
    )
    
    if list_settings_name:
        doc = frappe.get_doc("List View Settings", list_settings_name)
    else:
        doc = frappe.get_doc({
            "doctype": "List View Settings",
            "doctype": doctype,
        })
    
    if filters:
        doc.filters = json.dumps(filters)
    if default_filters:
        doc.default_filters = json.dumps(default_filters)
    
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Filters updated for {doctype} list view"}


def frappe_add_standard_filter(
    doctype: str,
    fieldname: str,
    filter_label: str | None = None
) -> dict[str, str]:
    """Add a standard filter to DocType.
    
    Args:
        doctype: The DocType name
        fieldname: Field to use as filter
        filter_label: Label for the filter
        
    Returns:
        Confirmation message
    """
    meta = frappe.get_meta(doctype)
    field = meta.get_field(fieldname)
    
    if not field:
        return {"error": f"Field {fieldname} not found in {doctype}"}
    
    meta = frappe.get_doc("DocType", doctype)
    
    standard_filters = json.loads(meta.standard_filters or "[]")
    
    for sf in standard_filters:
        if sf.get("fieldname") == fieldname:
            return {"message": f"Filter for {fieldname} already exists"}
    
    standard_filters.append({
        "fieldname": fieldname,
        "label": filter_label or field.label,
        "fieldtype": field.fieldtype,
        "options": field.options
    })
    
    meta.standard_filters = json.dumps(standard_filters)
    meta.save(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Standard filter added for {fieldname}"}


def frappe_list_view_badges(doctype: str) -> dict[str, Any]:
    """Get badge configurations for list view.
    
    Args:
        doctype: The DocType name
        
    Returns:
        Badge configurations
    """
    badges = frappe.get_all(
        "Badge",
        filters={"document_type": doctype},
        fields=["name", "label", "filter_value", "color", "icon"]
    )
    
    return {"doctype": doctype, "badges": badges}


def frappe_add_list_view_badge(
    doctype: str,
    label: str,
    filter_field: str,
    filter_value: str,
    color: str = "green"
) -> dict[str, Any]:
    """Add a badge to list view.
    
    Args:
        doctype: The DocType name
        label: Badge label
        filter_field: Field to filter on
        filter_value: Value that triggers badge
        color: Badge color (green, red, blue, etc.)
        
    Returns:
        The created badge
    """
    if not frappe.has_permission("Badge", "create"):
        frappe.throw(
            _("You don't have permission to create badges"),
            frappe.PermissionError
        )
    
    badge = frappe.get_doc({
        "doctype": "Badge",
        "document_type": doctype,
        "label": label,
        "filter_field": filter_field,
        "filter_value": filter_value,
        "color": color
    })
    badge.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Badge '{label}' added", "name": badge.name}


def frappe_remove_list_view_badge(badge_name: str) -> dict[str, str]:
    """Remove a badge from list view.
    
    Args:
        badge_name: Name of the badge
        
    Returns:
        Confirmation message
    """
    if not frappe.has_permission("Badge", "delete"):
        frappe.throw(
            _("You don't have permission to delete badges"),
            frappe.PermissionError
        )
    
    frappe.delete_doc("Badge", badge_name)
    frappe.db.commit()
    
    return {"message": f"Badge {badge_name} removed"}


def frappe_get_dashboard_config(doctype: str) -> dict[str, Any]:
    """Get dashboard configuration for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        Dashboard settings
    """
    dashboard = frappe.get_all(
        "Dashboard",
        filters={"is_default": 1, "module": frappe.get_meta(doctype).module},
        fields=["name", "chart_options"]
    )
    
    cards = frappe.get_all(
        "Dashboard Card",
        filters={"doctype": doctype},
        fields=["name", "card_name", "type", "filters"]
    )
    
    return {
        "doctype": doctype,
        "dashboards": dashboard,
        "cards": cards
    }


def frappe_add_dashboard_card(
    doctype: str,
    card_name: str,
    card_type: str = "Link",
    source: str | None = None,
    filters: dict | None = None
) -> dict[str, Any]:
    """Add a card to the dashboard.
    
    Args:
        doctype: The DocType name
        card_name: Name of the card
        card_type: Type (Link, Query, Chart)
        source: Source report or DocType
        filters: Card filters
        
    Returns:
        The created card
    """
    if not frappe.has_permission("Dashboard Card", "create"):
        frappe.throw(
            _("You don't have permission to create dashboard cards"),
            frappe.PermissionError
        )
    
    card = frappe.get_doc({
        "doctype": "Dashboard Card",
        "doctype": doctype,
        "card_name": card_name,
        "type": card_type,
        "source": source,
        "filters": json.dumps(filters) if filters else None
    })
    card.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Dashboard card '{card_name}' added", "name": card.name}


def frappe_set_default_list_view(doctype: str, view_name: str) -> dict[str, str]:
    """Set the default list view for a DocType.
    
    Args:
        doctype: The DocType name
        view_name: View to set as default
        
    Returns:
        Confirmation message
    """
    frappe.db.set_value(
        "DocType",
        doctype,
        "default_list_view",
        view_name
    )
    frappe.db.commit()
    
    return {"message": f"Default list view set to '{view_name}' for {doctype}"}


def frappe_set_quick_search(doctype: str, search_fields: list[str]) -> dict[str, str]:
    """Set quick search fields for list view.
    
    Args:
        doctype: The DocType name
        search_fields: List of fieldnames to search
        
    Returns:
        Confirmation message
    """
    meta = frappe.get_doc("DocType", doctype)
    meta.quick_search = json.dumps(search_fields)
    meta.save(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Quick search fields updated for {doctype}"}


def frappe_get_view_permissions(doctype: str) -> dict[str, Any]:
    """Get view-level permissions for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        View permissions
    """
    roles = frappe.get_all(
        "DocType",
        filters={"name": doctype},
        fields=["read", "write", "create", "delete", "submit", "amend"]
    )
    
    custom_fields = frappe.get_all(
        "Custom Field",
        filters={"parent": doctype},
        fields=["fieldname", "label", "fieldtype"]
    )
    
    return {
        "doctype": doctype,
        "permissions": roles[0] if roles else {},
        "custom_fields": custom_fields
    }


def frappe_create_list_view_config(doctype: str, config: dict) -> dict[str, Any]:
    """Create or update a ListView Configuration DocType.
    
    This creates a reusable configuration that can be queried via MCP.
    
    Args:
        doctype: The DocType name
        config: Configuration dictionary with columns, filters, badges, etc.
        
    Returns:
        The created configuration
    """
    if not frappe.has_permission("List View Configuration", "write"):
        frappe.throw(
            _("You don't have permission to create List View Configuration"),
            frappe.PermissionError
        )
    
    existing = frappe.db.exists("List View Configuration", doctype)
    
    if existing:
        doc = frappe.get_doc("List View Configuration", doctype)
    else:
        doc = frappe.get_doc({
            "doctype": "List View Configuration",
            "name": doctype,
        })
    
    doc.title_field = config.get("title_field")
    doc.show_image = config.get("show_image", False)
    doc.columns = json.dumps(config.get("columns", []))
    doc.filters = json.dumps(config.get("filters", []))
    doc.badges = json.dumps(config.get("badges", {}))
    doc.sort_by = config.get("sort_by", "modified")
    doc.sort_order = config.get("sort_order", "desc")
    doc.limit = config.get("limit", 20)
    
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"List view config created for {doctype}", "name": doc.name}


def frappe_get_list_view_mcp_config(doctype: str) -> dict[str, Any]:
    """Get list view configuration formatted for MCP discovery.
    
    This is the main endpoint AI uses to discover list view settings.
    
    Args:
        doctype: The DocType name
        
    Returns:
        Complete list view configuration
    """
    config = frappe_get_list_view_config(doctype)
    
    custom_config = frappe.db.get_value(
        "List View Configuration",
        doctype,
        ["columns", "filters", "badges", "sort_by", "sort_order", "limit"],
        as_dict=True
    )
    
    if custom_config:
        config["custom_config"] = {
            "columns": json.loads(custom_config.columns) if custom_config.columns else [],
            "filters": json.loads(custom_config.filters) if custom_config.filters else [],
            "badges": json.loads(custom_config.badges) if custom_config.badges else {},
            "sort_by": custom_config.sort_by,
            "sort_order": custom_config.sort_order,
            "limit": custom_config.limit,
        }
    
    config["suggested_columns"] = frappe_suggest_list_columns(doctype)
    
    return config


def frappe_export_list_view_as_json(doctype: str) -> dict[str, Any]:
    """Export list view configuration as JSON.
    
    Useful for sharing configurations between environments.
    
    Args:
        doctype: The DocType name
        
    Returns:
        JSON-serializable configuration
    """
    config = frappe_get_list_view_mcp_config(doctype)
    
    return {
        "doctype": "ListViewConfiguration",
        "version": "1.0",
        "exported_for": doctype,
        "config": config
    }


def frappe_import_list_view_from_json(json_config: str) -> dict[str, str]:
    """Import list view configuration from JSON.
    
    Args:
        json_config: JSON string with configuration
        
    Returns:
        Confirmation message
    """
    import json
    
    try:
        data = json.loads(json_config)
    except json.JSONDecodeError:
        return {"error": "Invalid JSON"}
    
    if "config" in data:
        config = data["config"]
    else:
        config = data
    
    doctype = config.get("doctype")
    if not doctype:
        return {"error": "Missing doctype in configuration"}
    
    frappe_create_list_view_config(doctype, config)
    
    return {"message": f"List view configuration imported for {doctype}"}


LIST_VIEW_CONFIG_DOCTYPE = """
# List View Configuration DocType
# Create this in your Frappe app to store reusable list view configs

{
  "name": "List View Configuration",
  "doctype": "DocType",
  "module": "Core",
  "autoname": "field:doctype",
  "is_submittable": 0,
  "fields": [
    {
      "fieldname": "doctype",
      "fieldtype": "Data",
      "label": "DocType",
      "reqd": 1,
      "unique": 1
    },
    {
      "fieldname": "title_field",
      "fieldtype": "Data",
      "label": "Title Field"
    },
    {
      "fieldname": "show_image",
      "fieldtype": "Check",
      "label": "Show Image"
    },
    {
      "fieldname": "columns",
      "fieldtype": "Code",
      "label": "Columns (JSON)",
      "options": "JSON"
    },
    {
      "fieldname": "filters",
      "fieldtype": "Code",
      "label": "Default Filters (JSON)",
      "options": "JSON"
    },
    {
      "fieldname": "badges",
      "fieldtype": "Code",
      "label": "Badges (JSON)",
      "options": "JSON"
    },
    {
      "fieldname": "sort_by",
      "fieldtype": "Data",
      "label": "Sort By",
      "default": "modified"
    },
    {
      "fieldname": "sort_order",
      "fieldtype": "Select",
      "label": "Sort Order",
      "options": "asc\\ndesc",
      "default": "desc"
    },
    {
      "fieldname": "limit",
      "fieldtype": "Int",
      "label": "Default Limit",
      "default": 20
    }
  ]
}
"""

WORKFLOW_RENAME_RULE_DOCTYPE = """
# Workflow Rename Rule DocType
# Store rules for workflow-based naming

{
  "name": "Workflow Rename Rule",
  "doctype": "DocType",
  "module": "Core",
  "autoname": "hash",
  "is_submittable": 0,
  "fields": [
    {
      "fieldname": "document_type",
      "fieldtype": "Link",
      "label": "Document Type",
      "options": "DocType",
      "reqd": 1
    },
    {
      "fieldname": "workflow_state",
      "fieldtype": "Data",
      "label": "Workflow State",
      "reqd": 1
    },
    {
      "fieldname": "naming_series",
      "fieldtype": "Data",
      "label": "Naming Series"
    },
    {
      "fieldname": "name_pattern",
      "fieldtype": "Data",
      "label": "Name Pattern",
      "description": "Pattern like SO-{YYYY}-{#####}"
    },
    {
      "fieldname": "script",
      "fieldtype": "Code",
      "label": "Custom Script",
      "options": "Python"
    },
    {
      "fieldname": "disabled",
      "fieldtype": "Check",
      "label": "Disabled",
      "default": 0
    }
  ]
}
"""

from __future__ import annotations

import frappe
from frappe import _
from typing import Any
import json


def frappe_list_fixtures(
    doctype: str | None = None,
    app: str | None = None
) -> list[dict]:
    fixtures = []
    
    all_fixtures = frappe.get_all(
        "Property Setter",
        filters={"doc_type": ["!=", ""]},
        fields=["name", "doc_type", "property", "value", "modified"]
    )
    
    for f in all_fixtures:
        if doctype and f.doc_type != doctype:
            continue
        fixtures.append({
            "doctype": f.doc_type,
            "property": f.property,
            "value": f.value,
            "name": f.name,
            "modified": str(f.modified)
        })
    
    return fixtures


def frappe_export_fixtures(app: str | None = None) -> dict[str, Any]:
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can export fixtures"),
            frappe.PermissionError
        )
    
    from frappe.utils.fixtures import export_fixtures
    
    try:
        export_fixtures()
        return {"message": "Fixtures exported successfully"}
    except Exception as e:
        return {"error": str(e)}


def frappe_import_fixtures(
    file_path: str,
    overwrite: bool = True
) -> dict[str, Any]:
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can import fixtures"),
            frappe.PermissionError
        )
    
    from frappe.utils.fixtures import import_fixtures
    
    try:
        result = import_fixtures(file_path, overwrite=overwrite)
        return {"message": f"Imported {result} fixtures", "count": result}
    except Exception as e:
        return {"error": str(e)}


def frappe_add_fixture(
    doctype: str,
    property: str,
    value: Any,
    property_type: str = "Data"
) -> dict[str, Any]:
    """Add a new fixture (Property Setter).
    
    Args:
        doctype: DocType to add fixture for
        property: Property name
        value: Property value
        property_type: Type of property (Data, Text, Check, etc.)
        
    Returns:
        The created fixture
    """
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can add fixtures"),
            frappe.PermissionError
        )
    
    fixture = frappe.get_doc({
        "doctype": "Property Setter",
        "doctype_or_field": "DocType",
        "doc_type": doctype,
        "property": property,
        "value": value,
        "property_type": property_type
    })
    fixture.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Fixture added for {doctype}.{property}", "name": fixture.name}


def frappe_remove_fixture(
    fixture_name: str
) -> dict[str, str]:
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can remove fixtures"),
            frappe.PermissionError
        )
    
    frappe.delete_doc("Property Setter", fixture_name)
    frappe.db.commit()
    
    return {"message": f"Fixture {fixture_name} removed"}


def frappe_sync_custom_field(field: str | None = None) -> dict[str, Any]:
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can sync custom fields"),
            frappe.PermissionError
        )
    
    from frappe.model.meta import sync_custom_fields
    
    try:
        if field:
            meta = frappe.get_meta(field)
            meta.sync_custom_fields()
            return {"message": f"Custom fields synced for {field}"}
        else:
            doctypes = frappe.get_all("DocType", filters={"is_custom": 1})
            synced = []
            for dt in doctypes:
                try:
                    meta = frappe.get_meta(dt.name)
                    meta.sync_custom_fields()
                    synced.append(dt.name)
                except Exception:
                    continue
            return {"synced_count": len(synced), "doctypes": synced}
    except Exception as e:
        return {"error": str(e)}


def frappe_list_custom_fields(doctype: str | None = None) -> list[dict]:
    filters = {"is_custom_field": 1}
    if doctype:
        filters["parent"] = doctype
    
    fields = frappe.get_all(
        "Custom Field",
        filters=filters,
        fields=["name", "fieldname", "label", "fieldtype", "options", "reqd"]
    )
    
    return fields


def frappe_add_custom_field(
    doctype: str,
    fieldname: str,
    label: str,
    fieldtype: str = "Data",
    options: str | None = None,
    reqd: bool = False
) -> dict[str, Any]:
    if not frappe.has_permission("Custom Field", "create"):
        frappe.throw(
            _("You don't have permission to create Custom Fields"),
            frappe.PermissionError
        )
    
    existing = frappe.get_all(
        "Custom Field",
        filters={"parent": doctype, "fieldname": fieldname}
    )
    if existing:
        return {"error": f"Field {fieldname} already exists in {doctype}"}
    
    custom_field = frappe.get_doc({
        "doctype": "Custom Field",
        "dt": doctype,
        "fieldname": fieldname,
        "label": label,
        "fieldtype": fieldtype,
        "options": options,
        "reqd": reqd
    })
    custom_field.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Custom field {fieldname} added to {doctype}", "name": custom_field.name}


def frappe_remove_custom_field(custom_field: str) -> dict[str, str]:
    if not frappe.has_permission("Custom Field", "delete"):
        frappe.throw(
            _("You don't have permission to delete Custom Fields"),
            frappe.PermissionError
        )
    
    frappe.delete_doc("Custom Field", custom_field)
    frappe.db.commit()
    
    return {"message": f"Custom field {custom_field} removed"}


def frappe_list_custom_scripts(doctype: str | None = None) -> list[dict]:
    filters = {"is_custom": 1}
    if doctype:
        filters["dt"] = doctype
    
    scripts = frappe.get_all(
        "Client Script",
        filters=filters,
        fields=["name", "dt", "script", "enabled"]
    )
    
    return scripts


def frappe_add_custom_script(
    doctype: str,
    script_type: str = "DocType",
    script: str = "",
    enabled: bool = True
) -> dict[str, Any]:
    if not frappe.has_permission("Client Script", "create"):
        frappe.throw(
            _("You don't have permission to create Client Scripts"),
            frappe.PermissionError
        )
    
    existing = frappe.get_all(
        "Client Script",
        filters={"dt": doctype, "script_type": script_type}
    )
    if existing:
        doc = frappe.get_doc("Client Script", existing[0].name)
        doc.script = script
        doc.enabled = enabled
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        return {"message": f"Client script updated for {doctype}", "name": doc.name}
    
    client_script = frappe.get_doc({
        "doctype": "Client Script",
        "dt": doctype,
        "script_type": script_type,
        "script": script,
        "enabled": enabled
    })
    client_script.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Client script added for {doctype}", "name": client_script.name}


def frappe_remove_custom_script(script_name: str) -> dict[str, str]:
    if not frappe.has_permission("Client Script", "delete"):
        frappe.throw(
            _("You don't have permission to delete Client Scripts"),
            frappe.PermissionError
        )
    
    frappe.delete_doc("Client Script", script_name)
    frappe.db.commit()
    
    return {"message": f"Client script {script_name} removed"}


def frappe_list_print_formats(doctype: str | None = None) -> list[dict]:
    filters = {}
    if doctype:
        filters["doc_type"] = doctype
    
    formats = frappe.get_all(
        "Print Format",
        filters=filters,
        fields=["name", "doc_type", "format_data"]
    )
    
    return formats


def frappe_create_print_format(
    name: str,
    doc_type: str,
    template: str | None = None,
    custom_format: bool = True
) -> dict[str, Any]:
    if not frappe.has_permission("Print Format", "create"):
        frappe.throw(
            _("You don't have permission to create Print Formats"),
            frappe.PermissionError
        )
    
    pf = frappe.get_doc({
        "doctype": "Print Format",
        "name": name,
        "doc_type": doc_type,
        "custom_format": custom_format,
        "html": template or ""
    })
    pf.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Print format {name} created", "name": pf.name}


def frappe_list_workflows(doctype: str | None = None) -> list[dict]:
    """List all workflows.
    
    Args:
        doctype: Optional specific DocType to filter
        
    Returns:
        List of workflows
    """
    filters = {}
    if doctype:
        filters["document_type"] = doctype
    
    workflows = frappe.get_all(
        "Workflow",
        filters=filters,
        fields=["name", "document_type", "is_active", "states", "transitions"]
    )
    
    return workflows


def frappe_add_workflow_state(
    workflow: str,
    state: str,
    doc_status: int = 0
) -> dict[str, Any]:
    """Add a state to an existing workflow.
    
    Args:
        workflow: Workflow name
        state: New state name
        doc_status: Document status (0=Draft, 1=Submitted, 2=Cancelled)
        
    Returns:
        The updated workflow
    """
    if not frappe.has_permission("Workflow", "write"):
        frappe.throw(
            _("You don't have permission to modify Workflows"),
            frappe.PermissionError
        )
    
    wf = frappe.get_doc("Workflow", workflow)
    wf.append("states", {
        "state": state,
        "doc_status": doc_status
    })
    wf.save(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"State {state} added to workflow {workflow}"}

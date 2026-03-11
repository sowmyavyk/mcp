from __future__ import annotations

from typing import Any


def frappe_get_doc(doctype: str, name: str) -> dict[str, Any]:
    """Get a single document by its name.
    
    Args:
        doctype: The DocType name (e.g., 'Customer', 'Sales Invoice')
        name: The document name or ID
        
    Returns:
        The document as a dictionary
    """
    import frappe
    
    if not frappe.has_permission(doctype, "read"):
        frappe.throw(
            _("You don't have permission to read {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc(doctype, name)
    return doc.as_dict()


def frappe_list_docs(
    doctype: str,
    filters: dict | None = None,
    fields: list[str] | None = None,
    limit: int = 20,
    order_by: str = "modified desc"
) -> list[dict]:
    """List documents of a DocType with optional filters.
    
    Args:
        doctype: The DocType name
        filters: Dictionary of filters (e.g., {"status": "Open"})
        fields: List of fields to return (default: ["*"])
        limit: Maximum number of documents to return
        order_by: Sort order (default: "modified desc")
        
    Returns:
        List of documents matching the criteria
    """
    import frappe
    
    if not frappe.has_permission(doctype, "read"):
        frappe.throw(
            _("You don't have permission to read {0}").format(doctype),
            frappe.PermissionError
        )
    
    docs = frappe.get_all(
        doctype,
        filters=filters,
        fields=fields or ["*"],
        limit=limit,
        order_by=order_by
    )
    return docs


def frappe_create_doc(doctype: str, **kwargs) -> dict[str, Any]:
    """Create a new document.
    
    Args:
        doctype: The DocType name
        **kwargs: Document fields
        
    Returns:
        The created document
    """
    import frappe
    
    if not frappe.has_permission(doctype, "create"):
        frappe.throw(
            _("You don't have permission to create {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc({
        "doctype": doctype,
        **kwargs
    })
    doc.insert()
    frappe.db.commit()
    return doc.as_dict()


def frappe_update_doc(doctype: str, name: str, **kwargs) -> dict[str, Any]:
    """Update an existing document.
    
    Args:
        doctype: The DocType name
        name: The document name
        **kwargs: Fields to update
        
    Returns:
        The updated document
    """
    import frappe
    
    if not frappe.has_permission(doctype, "write"):
        frappe.throw(
            _("You don't have permission to write {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc(doctype, name)
    for key, value in kwargs.items():
        doc.set(key, value)
    doc.save()
    frappe.db.commit()
    return doc.as_dict()


def frappe_delete_doc(doctype: str, name: str) -> dict[str, str]:
    """Delete a document.
    
    Args:
        doctype: The DocType name
        name: The document name to delete
        
    Returns:
        Confirmation message
    """
    import frappe
    
    if not frappe.has_permission(doctype, "delete"):
        frappe.throw(
            _("You don't have permission to delete {0}").format(doctype),
            frappe.PermissionError
        )
    
    frappe.delete_doc(doctype, name)
    frappe.db.commit()
    return {"message": f"Deleted {doctype} {name}"}


def frappe_submit_doc(doctype: str, name: str) -> dict[str, Any]:
    """Submit a submittable document.
    
    Args:
        doctype: The DocType name
        name: The document name to submit
        
    Returns:
        The submitted document
    """
    import frappe
    
    if not frappe.has_permission(doctype, "submit"):
        frappe.throw(
            _("You don't have permission to submit {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc(doctype, name)
    doc.submit()
    frappe.db.commit()
    return doc.as_dict()


def frappe_cancel_doc(doctype: str, name: str) -> dict[str, Any]:
    """Cancel a submitted document.
    
    Args:
        doctype: The DocType name
        name: The document name to cancel
        
    Returns:
        The cancelled document
    """
    import frappe
    
    if not frappe.has_permission(doctype, "cancel"):
        frappe.throw(
            _("You don't have permission to cancel {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc(doctype, name)
    doc.cancel()
    frappe.db.commit()
    return doc.as_dict()


def frappe_workflow_action(doctype: str, name: str, action: str) -> dict[str, Any]:
    """Apply a workflow action to a document.
    
    Args:
        doctype: The DocType name
        name: The document name
        action: The workflow action (e.g., 'Approve', 'Reject')
        
    Returns:
        The document after workflow action
    """
    import frappe
    
    if not frappe.has_permission(doctype, "write"):
        frappe.throw(
            _("You don't have permission to workflow {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc(doctype, name)
    
    workflow = frappe.get_doc("Workflow", doc.workflow)
    workflow_state_field = workflow.workflow_state_field
    
    current_state = doc.get(workflow_state_field)
    states = workflow.states
    
    next_state = None
    for state in states:
        if state.state == current_state:
            for transition in workflow.transitions:
                if transition.state == current_state and transition.action == action:
                    next_state = transition.next_state
                    break
    
    if next_state:
        doc.set(workflow_state_field, next_state)
        doc.save()
        frappe.db.commit()
    
    return doc.as_dict()


def frappe_run_report(
    report_name: str,
    filters: dict | None = None,
    limit: int = 100
) -> dict[str, Any]:
    """Run a Frappe report and return the results.
    
    Args:
        report_name: The report name
        filters: Report filters as dictionary
        limit: Maximum rows to return
        
    Returns:
        Report data including columns and result
    """
    import frappe
    
    if not frappe.has_permission("Report", "read"):
        frappe.throw(
            _("You don't have permission to run reports"),
            frappe.PermissionError
        )
    
    result = frappe.desk.query_report.run(
        report_name,
        filters=filters or {},
        limit=limit
    )
    return result


def frappe_export_report(
    report_name: str,
    filters: dict | None = None,
    export_format: str = "CSV"
) -> dict[str, str]:
    """Export a Frappe report to a file.
    
    Args:
        report_name: The report name
        filters: Report filters
        export_format: Export format (CSV, Excel, PDF)
        
    Returns:
        File URL or content
    """
    import frappe
    
    if not frappe.has_permission("Report", "read"):
        frappe.throw(
            _("You don't have permission to run reports"),
            frappe.PermissionError
        )
    
    result = frappe.desk.query_report.run(
        report_name,
        filters=filters or {}
    )
    
    if export_format == "CSV":
        from frappe.utils.csvutils import to_csv
        data = to_csv(result.get("columns", []), result.get("result", []))
        return {"format": "csv", "data": data}
    
    return {"message": f"Export format {export_format} not implemented"}


def frappe_search(
    query: str,
    doctype: str | None = None,
    limit: int = 20
) -> list[dict]:
    """Search across DocTypes using Frappe's search.
    
    Args:
        query: Search query string
        doctype: Optional specific DocType to search in
        limit: Maximum results
        
    Returns:
        List of matching documents
    """
    import frappe
    
    results = frappe.desk.search.search_link(
        doctype=doctype,
        txt=query,
        limit=limit
    )
    return results


def frappe_search_many(
    query: str,
    target_types: list[str] | None = None,
    limit_per_type: int = 10
) -> dict[str, list[dict]]:
    """Search across multiple DocTypes at once.
    
    Args:
        query: Search query
        target_types: List of DocTypes to search in
        limit_per_type: Max results per DocType
        
    Returns:
        Dictionary mapping DocType to results
    """
    import frappe
    
    if target_types is None:
        target_types = ["Customer", "Supplier", "Item", "Sales Invoice", "Purchase Order"]
    
    results = {}
    for doctype in target_types:
        try:
            if frappe.has_permission(doctype, "read"):
                docs = frappe.get_all(
                    doctype,
                    filters={"name": ["like", f"%{query}%"]},
                    limit=limit_per_type
                )
                results[doctype] = docs
        except Exception:
            continue
    
    return results


def frappe_add_child_doc(
    parent_doctype: str,
    parent_name: str,
    child_doctype: str,
    **kwargs
) -> dict[str, Any]:
    """Add a child document to a parent document.
    
    Args:
        parent_doctype: Parent DocType name
        parent_name: Parent document name
        child_doctype: Child table DocType name
        **kwargs: Child document fields
        
    Returns:
        The updated parent document
    """
    import frappe
    
    if not frappe.has_permission(parent_doctype, "write"):
        frappe.throw(
            _("You don't have permission to write {0}").format(parent_doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc(parent_doctype, parent_name)
    child = doc.append(child_doctype, kwargs)
    doc.save()
    frappe.db.commit()
    return doc.as_dict()


def frappe_get_doc_history(doctype: str, name: str, limit: int = 10) -> list[dict]:
    """Get the version history of a document.
    
    Args:
        doctype: The DocType name
        name: The document name
        limit: Number of history entries to return
        
    Returns:
        List of version history
    """
    import frappe
    
    if not frappe.has_permission(doctype, "read"):
        frappe.throw(
            _("You don't have permission to read {0}").format(doctype),
            frappe.PermissionError
        )
    
    versions = frappe.get_all(
        "Version",
        filters={
            "ref_doctype": doctype,
            "docname": name
        },
        fields=["*"],
        order_by="creation desc",
        limit=limit
    )
    return versions


def frappe_bulk_update(
    doctype: str,
    filters: dict,
    update_values: dict
) -> dict[str, Any]:
    """Bulk update multiple documents at once.
    
    Args:
        doctype: The DocType name
        filters: Filters to select documents
        update_values: Dictionary of field:value to update
        
    Returns:
        Count of updated documents
    """
    import frappe
    
    if not frappe.has_permission(doctype, "write"):
        frappe.throw(
            _("You don't have permission to write {0}").format(doctype),
            frappe.PermissionError
        )
    
    docs = frappe.get_all(doctype, filters=filters)
    updated_count = 0
    
    for doc in docs:
        try:
            d = frappe.get_doc(doctype, doc.name)
            for key, value in update_values.items():
                d.set(key, value)
            d.save()
            updated_count += 1
        except Exception:
            continue
    
    frappe.db.commit()
    return {"updated_count": updated_count}

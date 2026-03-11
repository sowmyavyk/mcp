from __future__ import annotations

import frappe
from frappe import _
from typing import Any


def frappe_list_rename_rules(doctype: str | None = None) -> list[dict]:
    filters = {}
    if doctype:
        filters["document_type"] = doctype
    
    rules = frappe.get_all(
        "Rename",
        filters=filters,
        fields=["name", "document_type", "from_old_name", "to_new_name", "merge"]
    )
    
    return rules


def frappe_add_rename_rule(
    doctype: str,
    from_old_name: str,
    to_new_name: str,
    merge: bool = False
) -> dict[str, Any]:
    """Add a rename rule for a document.
    
    Args:
        doctype: The DocType
        from_old_name: Current name
        to_new_name: New name
        merge: Whether to merge if exists
        
    Returns:
        The created rename rule
    """
    if not frappe.has_permission("Rename", "create"):
        frappe.throw(
            _("You don't have permission to create rename rules"),
            frappe.PermissionError
        )
    
    rule = frappe.get_doc({
        "doctype": "Rename",
        "document_type": doctype,
        "from_old_name": from_old_name,
        "to_new_name": to_new_name,
        "merge": merge
    })
    rule.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Rename rule added: {from_old_name} → {to_new_name}", "name": rule.name}


def frappe_bulk_rename(
    doctype: str,
    rename_map: dict[str, str],
    merge: bool = False
) -> dict[str, Any]:
    """Bulk rename documents using a mapping.
    
    Args:
        doctype: The DocType
        rename_map: Dictionary mapping old_name -> new_name
        merge: Whether to merge duplicates
        
    Returns:
        Results of bulk rename operation
    """
    if not frappe.has_permission(doctype, "write"):
        frappe.throw(
            _("You don't have permission to rename {0}").format(doctype),
            frappe.PermissionError
        )
    
    results = {"success": [], "failed": []}
    
    for old_name, new_name in rename_map.items():
        try:
            frappe.rename_doc(doctype, old_name, new_name, merge=merge)
            results["success"].append({"old": old_name, "new": new_name})
        except Exception as e:
            results["failed"].append({"old": old_name, "new": new_name, "error": str(e)})
    
    frappe.db.commit()
    return results


def frappe_get_autoname_config(doctype: str) -> dict[str, Any]:
    """Get the autoname configuration for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        Autoname configuration
    """
    meta = frappe.get_meta(doctype)
    
    return {
        "autoname": meta.autoname,
        "name_case": meta.name_case,
        "allow_rename": meta.allow_rename,
        "is_submittable": meta.is_submittable,
        "is_tree": meta.is_tree,
    }


def frappe_set_autoname(
    doctype: str,
    autoname: str,
    allow_rename: bool = True,
    name_case: str | None = None
) -> dict[str, str]:
    """Set the autoname configuration for a DocType.
    
    Args:
        doctype: The DocType name
        autoname: Autoname method (field:xxx, prompt, hash, etc.)
        allow_rename: Whether to allow renaming
        name_case: Name case (lower case, UPPER CASE, Title Case)
        
    Returns:
        Confirmation message
    """
    if not frappe.has_permission("DocType", "write"):
        frappe.throw(
            _("You don't have permission to modify DocType"),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc("DocType", doctype)
    doc.autoname = autoname
    doc.allow_rename = allow_rename
    if name_case:
        doc.name_case = name_case
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Autoname updated for {doctype}"}


def frappe_set_naming_series(
    doctype: str,
    prefix: str,
    start: int = 1,
    current: int | None = None
) -> dict[str, Any]:
    """Set or update naming series for a DocType.
    
    Args:
        doctype: The DocType name
        prefix: The naming series prefix (e.g., "INV-")
        start: Starting number
        current: Current value (optional)
        
    Returns:
        Confirmation message
    """
    if not frappe.has_permission("Naming Series", "write"):
        frappe.throw(
            _("You don't have permission to set naming series"),
            frappe.PermissionError
        )
    
    if not frappe.db.exists("Naming Series", prefix):
        ns = frappe.get_doc({
            "doctype": "Naming Series",
            "name": prefix,
            "prefix": prefix
        })
        ns.insert(ignore_permissions=True)
    
    frappe.db.set_value("Naming Series", prefix, "prefix", prefix)
    frappe.db.set_value("Naming Series", prefix, "start", start)
    if current:
        frappe.db.set_value("Naming Series", prefix, "current", current)
    
    frappe.db.commit()
    
    return {"message": f"Naming series '{prefix}' updated for {doctype}"}


def frappe_get_naming_series(doctype: str) -> list[dict]:
    """Get naming series options for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        List of naming series
    """
    options = frappe.get_meta(doctype).autoname
    if not options or "prompt" not in options:
        return []
    
    if "field:" in options:
        field_name = options.split("field:")[1].strip()
        doc = frappe.get_meta(doctype)
        field = doc.get_field(field_name)
        if field and field.options:
            series_list = field.options.split("\n")
            return [{"prefix": s.strip()} for s in series_list if s.strip()]
    
    return []


def frappe_create_tree_node(
    doctype: str,
    parent_node: str | None,
    node_name: str,
    values: dict | None = None
) -> dict[str, Any]:
    """Create a node in a tree structure.
    
    Args:
        doctype: The tree DocType name
        parent_node: Parent node name (None for root)
        node_name: Name of the new node
        values: Additional values for the node
        
    Returns:
        The created node
    """
    if not frappe.has_permission(doctype, "create"):
        frappe.throw(
            _("You don't have permission to create in {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc_dict = {
        "doctype": doctype,
        doctype: node_name,
    }
    
    if parent_node:
        doc_dict["parent_" + doctype] = parent_node
    
    if values:
        doc_dict.update(values)
    
    doc = frappe.get_doc(doc_dict)
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return doc.as_dict()


def frappe_update_tree_node(
    doctype: str,
    node_name: str,
    allow_rename: bool = True,
    is_group: bool = False
) -> dict[str, Any]:
    """Update tree node properties (like allow_rename, is_group).
    
    Args:
        doctype: The tree DocType name
        node_name: The node name
        allow_rename: Whether this node can be renamed
        is_group: Whether this is a group node
        
    Returns:
        The updated node
    """
    if not frappe.has_permission(doctype, "write"):
        frappe.throw(
            _("You don't have permission to write {0}").format(doctype),
            frappe.PermissionError
        )
    
    doc = frappe.get_doc(doctype, node_name)
    
    if hasattr(doc, "allow_rename"):
        doc.allow_rename = allow_rename
    if hasattr(doc, "is_group"):
        doc.is_group = is_group
    
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    
    return doc.as_dict()


def frappe_get_tree_structure(doctype: str, parent: str | None = None) -> list[dict]:
    """Get the tree structure for a DocType.
    
    Args:
        doctype: The tree DocType name
        parent: Parent node to start from (None for root)
        
    Returns:
        Tree structure as nested list
    """
    if not frappe.has_permission(doctype, "read"):
        frappe.throw(
            _("You don't have permission to read {0}").format(doctype),
            frappe.PermissionError
        )
    
    parent_field = "parent_" + doctype
    
    filters = {parent_field: parent} if parent else {parent_field: ["is", "not set"]}
    
    nodes = frappe.get_all(
        doctype,
        filters=filters,
        fields=["name", "is_group", "allow_rename"]
    )
    
    tree = []
    for node in nodes:
        tree.append({
            "name": node.name,
            "is_group": node.is_group,
            "allow_rename": node.allow_rename,
            "children": frappe_get_tree_structure(doctype, node.name) if node.is_group else []
        })
    
    return tree


def frappe_list_workflow_rename_rules(doctype: str | None = None) -> list[dict]:
    """List workflow-aware rename rules.
    
    These rules define naming patterns based on workflow state.
    
    Args:
        doctype: Optional filter by DocType
        
    Returns:
        List of workflow rename rules
    """
    filters = {"disabled": 0}
    if doctype:
        filters["document_type"] = doctype
    
    rules = frappe.get_all(
        "Workflow Rename Rule",
        filters=filters,
        fields=["name", "document_type", "workflow_state", "naming_series", "name_pattern"]
    )
    
    return rules


def frappe_add_workflow_rename_rule(
    doctype: str,
    workflow_state: str,
    naming_series: str | None = None,
    name_pattern: str | None = None,
    script: str | None = None
) -> dict[str, Any]:
    """Add a workflow-aware rename rule.
    
    When a document enters this workflow state, the naming pattern
    will be applied automatically.
    
    Args:
        doctype: The DocType
        workflow_state: The workflow state that triggers this rule
        naming_series: Naming series prefix (e.g., "SO-APP-")
        name_pattern: Custom pattern (e.g., "SO-{YYYY}-{#####}")
        script: Custom Python script for naming
        
    Returns:
        The created rule
    """
    if not frappe.has_permission("Workflow Rename Rule", "create"):
        frappe.throw(
            _("You don't have permission to create workflow rename rules"),
            frappe.PermissionError
        )
    
    rule = frappe.get_doc({
        "doctype": "Workflow Rename Rule",
        "document_type": doctype,
        "workflow_state": workflow_state,
        "naming_series": naming_series,
        "name_pattern": name_pattern,
        "script": script,
        "disabled": 0
    })
    rule.insert(ignore_permissions=True)
    frappe.db.commit()
    
    return {"message": f"Workflow rename rule added for state '{workflow_state}'", "name": rule.name}


def frappe_apply_workflow_rename(doctype: str, docname: str, target_state: str) -> dict[str, Any]:
    """Apply rename rules when document transitions to a new state.
    
    This is called automatically when workflow state changes.
    
    Args:
        doctype: The DocType
        docname: The document name
        target_state: The target workflow state
        
    Returns:
        Result with new name if renamed
    """
    rule = frappe.db.get_value(
        "Workflow Rename Rule",
        {"document_type": doctype, "workflow_state": target_state, "disabled": 0},
        ["naming_series", "name_pattern", "script"],
        as_dict=True
    )
    
    if not rule:
        return {"message": "No rename rule for this state"}
    
    doc = frappe.get_doc(doctype, docname)
    
    if rule.naming_series:
        new_name = frappe.rename_doc(doctype, docname, rule.naming_series, merge=False)
        return {"message": f"Document renamed to {new_name}", "new_name": new_name}
    
    if rule.name_pattern:
        new_name = _apply_name_pattern(doc, rule.name_pattern)
        if new_name and new_name != docname:
            frappe.rename_doc(doctype, docname, new_name, merge=False)
            return {"message": f"Document renamed to {new_name}", "new_name": new_name}
    
    if rule.script:
        new_name = _execute_naming_script(doc, rule.script)
        if new_name and new_name != docname:
            frappe.rename_doc(doctype, docname, new_name, merge=False)
            return {"message": f"Document renamed to {new_name}", "new_name": new_name}
    
    return {"message": "No rename applied"}


def _apply_name_pattern(doc, pattern: str) -> str:
    """Apply a name pattern with placeholders."""
    from frappe.utils import nowdate, now_datetime
    from datetime import datetime
    
    result = pattern
    today = nowdate()
    dt = now_datetime()
    
    result = result.replace("{YYYY}", str(dt.year))
    result = result.replace("{MM}", f"{dt.month:02d}")
    result = result.replace("{DD}", f"{dt.day:02d}")
    result = result.replace("{#####}", "")  # Series part
    
    series = frappe.get_meta(doc.doctype).autoname
    if series and "field:" in series:
        field_name = series.split("field:")[1].strip()
        value = doc.get(field_name)
        if value:
            result = f"{result}-{value}"
    
    return result


def _execute_naming_script(doc, script: str) -> str | None:
    """Execute custom naming script."""
    try:
        local_vars = {"doc": doc}
        exec(script, {"frappe": frappe}, local_vars)
        return local_vars.get("new_name")
    except Exception:
        return None


def frappe_remove_workflow_rename_rule(rule_name: str) -> dict[str, str]:
    """Remove a workflow rename rule.
    
    Args:
        rule_name: Name of the rule to remove
        
    Returns:
        Confirmation message
    """
    if not frappe.has_permission("Workflow Rename Rule", "delete"):
        frappe.throw(
            _("You don't have permission to delete workflow rename rules"),
            frappe.PermissionError
        )
    
    frappe.delete_doc("Workflow Rename Rule", rule_name)
    frappe.db.commit()
    
    return {"message": f"Rule {rule_name} removed"}


def frappe_get_naming_series_options(doctype: str) -> list[dict]:
    """Get all naming series options available for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        List of naming series with their current values
    """
    meta = frappe.get_meta(doctype)
    options = []
    
    if "naming_series" in [f.fieldname for f in meta.fields]:
        series_field = meta.get_field("naming_series")
        if series_field and series_field.options:
            series_list = series_field.options.split("\n")
            for prefix in series_list:
                if prefix.strip():
                    current = frappe.db.get_value(
                        "Naming Series",
                        prefix.strip(),
                        "current"
                    ) or 0
                    options.append({
                        "prefix": prefix.strip(),
                        "current": int(current) + 1
                    })
    
    return options


def frappe_set_next_naming_number(doctype: str, naming_series: str, number: int) -> dict[str, str]:
    """Set the next number for a naming series.
    
    Args:
        doctype: The DocType
        naming_series: The naming series prefix
        number: The next number to use
        
    Returns:
        Confirmation message
    """
    frappe.db.set_value("Naming Series", naming_series, "current", number)
    frappe.db.commit()
    
    return {"message": f"Naming series {naming_series} next number set to {number}"}

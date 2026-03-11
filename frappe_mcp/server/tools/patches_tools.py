from __future__ import annotations

import frappe
from frappe import _
from typing import Any
from pathlib import Path
import importlib.util
import os


def frappe_list_patches(app: str | None = None) -> list[dict]:
    """List all available patches from all apps or a specific app.
    
    Args:
        app: Optional app name to filter patches
        
    Returns:
        List of available patches with their status
    """
    from frappe.utils.fixtures import get_patches
    
    patches = []
    apps = [app] if app else frappe.get_installed_apps()
    
    for app_name in apps:
        try:
            app_patches = get_patches(app_name)
            for patch in app_patches:
                patches.append({
                    "app": app_name,
                    "patch": patch,
                    "module": _get_patch_module(app_name, patch)
                })
        except Exception:
            continue
    
    return patches


def _get_patch_module(app: str, patch_path: str) -> str:
    """Get the module path for a patch."""
    return f"{app}.patches.{patch_path}"


def frappe_run_patch(patch_module: str) -> dict[str, Any]:
    """Execute a specific patch by module path.
    
    Args:
        patch_module: Full module path (e.g., 'erpnext.patches.v14_0.update_item_master')
        
    Returns:
        Result of patch execution
    """
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can run patches"),
            frappe.PermissionError
        )
    
    try:
        spec = importlib.util.find_spec(patch_module)
        if not spec:
            return {"success": False, "error": f"Patch module {patch_module} not found"}
        
        module = importlib.import_module(patch_module)
        
        if hasattr(module, "execute"):
            module.execute()
        else:
            return {"success": False, "error": "Patch has no execute() function"}
        
        frappe.db.commit()
        
        return {
            "success": True,
            "message": f"Patch {patch_module} executed successfully"
        }
        
    except Exception as e:
        frappe.db.rollback()
        return {
            "success": False,
            "error": str(e),
            "patch": patch_module
        }


def frappe_list_pending_patches() -> list[dict]:
    """List patches that haven't been applied yet.
    
    Returns:
        List of pending patches with app info
    """
    from frappe.utils.fixtures import get_patches
    
    applied = frappe.get_all(
        "Patch Log",
        fields=["patch"]
    )
    applied_patches = {p.patch for p in applied}
    
    pending = []
    apps = frappe.get_installed_apps()
    
    for app in apps:
        try:
            app_patches = get_patches(app)
            for patch in app_patches:
                full_patch = f"{app}.patches.{patch}"
                if full_patch not in applied_patches:
                    pending.append({
                        "app": app,
                        "patch": patch,
                        "module": full_patch
                    })
        except Exception:
            continue
    
    return pending


def frappe_mark_patch_applied(patch_module: str) -> dict[str, str]:
    """Manually mark a patch as applied in Patch Log.
    
    Args:
        patch_module: Full module path of the patch
        
    Returns:
        Confirmation message
    """
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can manage patches"),
            frappe.PermissionError
        )
    
    frappe.get_doc({
        "doctype": "Patch Log",
        "patch": patch_module
    }).insert(ignore_permissions=True)
    
    frappe.db.commit()
    
    return {"message": f"Patch {patch_module} marked as applied"}


def frappe_get_site_status() -> dict[str, Any]:
    """Get overall site status including pending patches, migrations, etc.
    
    Returns:
        Site status information
    """
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can view site status"),
            frappe.PermissionError
        )
    
    pending_patches = frappe_list_pending_patches()
    
    return {
        "site": frappe.local.site,
        "frappe_version": frappe.__version__,
        "pending_patches_count": len(pending_patches),
        "pending_patches": pending_patches[:10],
        "database_type": frappe.conf.db_type or "mariadb",
    }


def frappe_rebuild_fts_indexes(doctype: str | None = None) -> dict[str, Any]:
    """Rebuild Full-Text Search indexes.
    
    Args:
        doctype: Optional specific DocType to rebuild, or all if None
        
    Returns:
        Rebuild status
    """
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can rebuild FTS"),
            frappe.PermissionError
        )
    
    from frappe.utils.change_log import get_app_changes
    
    if doctype:
        frappe.fts.build_index(doctype)
        return {"message": f"FTS index rebuilt for {doctype}"}
    else:
        doctypes = frappe.get_all(
            "DocType",
            filters={"is_submittable": 0, "issingle": 0},
            fields=["name"]
        )
        rebuilt = []
        for dt in doctypes:
            try:
                frappe.fts.build_index(dt.name)
                rebuilt.append(dt.name)
            except Exception:
                continue
        
        return {"rebuilt_count": len(rebuilt), "doctypes": rebuilt}


def frappe_clear_cache(doctype: str | None = None) -> dict[str, str]:
    """Clear Frappe cache.
    
    Args:
        doctype: Optional specific DocType cache, or all if None
        
    Returns:
        Confirmation message
    """
    if doctype:
        frappe.clear_cache(doctype=doctype)
        return {"message": f"Cache cleared for {doctype}"}
    else:
        frappe.clear_cache()
        return {"message": "Global cache cleared"}


def frappe_restart_background_workers() -> dict[str, str]:
    """Restart background workers (triggers queue pause/resume).
    
    Returns:
        Status message
    """
    if not frappe.has_permission("System Manager"):
        frappe.throw(
            _("Only System Managers can restart workers"),
            frappe.PermissionError
        )
    
    from frappe.utils.background_jobs import restart_workers
    
    try:
        restart_workers()
        return {"message": "Background workers restarted"}
    except Exception as e:
        return {"error": str(e)}

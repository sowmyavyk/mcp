#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test script to generate React/ShadCN UI for MCP Test Doc

Usage:
1. Install the MCP Test Doc DocType in your Frappe bench:
   bench get-app mcp_test_app
   bench --site [site-name] install-app mcp_test_app
   
2. Create some test records in "MCP Test Doc"
   
3. Run this script:
   bench console < test_mcp_ui.py
   
   Or in Python:
   from test_mcp_ui import generate_test_ui
   generate_test_ui()
"""

import frappe
from frappe_mcp.server.tools.react_tools import (
    frappe_generate_shadcn_crud,
    frappe_generate_react_form,
    frappe_generate_react_list_view,
    frappe_get_doctype_for_react
)
from frappe_mcp.server.tools.view_tools import (
    frappe_suggest_list_columns,
    frappe_get_list_view_mcp_config
)


def generate_test_ui():
    """Generate React UI for MCP Test Doc."""
    
    doctype = "MCP Test Doc"
    
    print("=" * 60)
    print(f"Generating React UI for: {doctype}")
    print("=" * 60)
    
    # 1. Get DocType schema
    print("\n### 1. DocType Schema ###")
    schema = frappe_get_doctype_for_react(doctype)
    print(f"Fields: {len(schema['fields'])}")
    print(f"Required: {schema['required_fields']}")
    print(f"Permissions: {schema['permissions']}")
    
    # 2. Suggest list columns
    print("\n### 2. Suggested List Columns ###")
    columns = frappe_suggest_list_columns(doctype)
    for col in columns:
        print(f"  - {col['fieldname']}: {col['label']} ({col['type']})")
    
    # 3. Get list view config
    print("\n### 3. List View Config ###")
    config = frappe_get_list_view_mcp_config(doctype)
    print(f"Title field: {config.get('title_field')}")
    
    # 4. Generate complete CRUD
    print("\n### 4. Generating Complete CRUD ###")
    result = frappe_generate_shadcn_crud(doctype)
    
    print("\n" + "=" * 60)
    print("FORM COMPONENT:")
    print("=" * 60)
    print(result['components']['form_page'])
    
    print("\n" + "=" * 60)
    print("LIST PAGE COMPONENT:")
    print("=" * 60)
    print(result['components']['list_page'])
    
    print("\n" + "=" * 60)
    print("API HOOKS:")
    print("=" * 60)
    print(result['components']['api_hooks'])
    
    return result


if __name__ == "__main__":
    # This will only work within Frappe context
    try:
        generate_test_ui()
    except ImportError:
        print("Run this inside Frappe bench console:")
        print("  bench console < test_mcp_ui.py")
        print("\nOr import and call in your code:")
        print("  from test_mcp_ui import generate_test_ui")
        print("  generate_test_ui()")

# Testing Frappe MCP ShadCN/React Tools

This guide shows how to test the React/ShadCN UI generation tools.

## 1. Test React Form Generation (Fixed Imports)

```python
from frappe_mcp.server.tools.react_tools import frappe_generate_react_form

# Generate form with proper shadcn imports
result = frappe_generate_react_form("Customer")
print(result['react_code']['imports'])
print(result['react_code']['fields'])
```

Output now includes proper imports:
```tsx
import { z } from "zod"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { Input, Textarea, Select, Checkbox, DatePicker, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui"
```

## 2. Test with Proper shadcn FormField Pattern

```python
from frappe_mcp.server.tools.react_tools import frappe_generate_shadcn_crud

result = frappe_generate_shadcn_crud("Sales Invoice")
print(result['components']['form_page'])
```

The form now uses the proper pattern:
```tsx
<FormField control={control} name="customer" render={({ field }) => (
  <FormItem>
    <FormLabel>Customer</FormLabel>
    <FormControl>
      <Input {...field} placeholder="Customer" />
    </FormControl>
    <FormMessage />
  </FormItem>
)}/>
```

## 3. Test API Hooks (Fixed to use Frappe REST API)

```python
from frappe_mcp.server.tools.react_tools import frappe_generate_shadcn_crud

result = frappe_generate_shadcn_crud("Customer")
print(result['components']['api_hooks'])
```

Now uses proper Frappe REST endpoints:
```tsx
// Uses /api/resource/{doctype} instead of /api/method/{doctype}.list
const list = (filters?: Record<string, any>, fields?: string[]) => useQuery({
  queryKey: ["Customer", filters],
  queryFn: () => api.get("/api/resource/Customer?filters=...").then(res => res.data.data)
})
```

## 4. Test Workflow-Aware Rename Rules

```python
from frappe_mcp.server.tools.rename_tools import (
    frappe_add_workflow_rename_rule,
    frappe_apply_workflow_rename,
    frappe_list_workflow_rename_rules
)

# Add a rule: when Sales Order enters "Approved" state, rename with series
rule = frappe_add_workflow_rename_rule(
    doctype="Sales Order",
    workflow_state="Approved",
    naming_series="SO-APP-"
)
print(rule)

# Apply rename when state changes
result = frappe_apply_workflow_rename("Sales Order", "SO-00001", "Approved")
print(result)

# List all rules
rules = frappe_list_workflow_rename_rules()
print(rules)
```

## 5. Test ListView Configuration

```python
from frappe_mcp.server.tools.view_tools import (
    frappe_create_list_view_config,
    frappe_get_list_view_mcp_config,
    frappe_export_list_view_as_json,
    frappe_import_list_view_from_json
)

# Create custom list view config
config = {
    "doctype": "Sales Invoice",
    "title_field": "customer",
    "columns": [
        {"fieldname": "name", "label": "Invoice #", "width": 120},
        {"fieldname": "customer", "label": "Customer", "width": 200},
        {"fieldname": "total", "label": "Total", "width": 100}
    ],
    "filters": [["status", "=", "Paid"]],
    "badges": {"Paid": "green", "Unpaid": "red"}
}
frappe_create_list_view_config("Sales Invoice", config)

# Get config formatted for MCP
mcp_config = frappe_get_list_view_mcp_config("Sales Invoice")
print(mcp_config)

# Export/Import for sharing between environments
json_config = frappe_export_list_view_as_json("Sales Invoice")
frappe_import_list_view_from_json(json.dumps(json_config))
```

## 6. DocTypes to Create

Create these DocTypes in your Frappe instance:

### List View Configuration
```bash
# Create from JSON
bench create-doctype --app your_app list_view_config.json
```

### Workflow Rename Rule
```bash
bench create-doctype --app your_app workflow_rename_rule.json
```

## 7. Verify All Fixes

```python
from frappe_mcp.server.server import MCP

mcp = MCP("test")

# Check total tools
print(f"Total tools: {len(mcp._tool_registry)}")

# Verify React tools exist
react_tools = [t for t in mcp._tool_registry.keys() if 'react' in t.lower()]
print(f"React tools: {react_tools}")

# Verify rename tools
rename_tools = [t for t in mcp._tool_registry.keys() if 'rename' in t.lower()]
print(f"Rename tools: {rename_tools}")

# Verify view tools
view_tools = [t for t in mcp._tool_registry.keys() if 'list_view' in t.lower()]
print(f"View tools: {view_tools}")
```

## Key Improvements Made

| Issue | Fix |
|-------|-----|
| Missing imports (Label, FormMessage) | Now imports all needed components |
| Raw `<div>` with `<Label>` | Now uses proper `<FormField>` + `<FormItem>` + `<FormLabel>` pattern |
| Wrong API endpoints (`/api/method/`) | Now uses Frappe REST API (`/api/resource/`) |
| No workflow rename rules | Added `Workflow Rename Rule` DocType + MCP tools |
| No list view config registry | Added `List View Configuration` DocType + MCP tools |

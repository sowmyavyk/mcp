# Frappe MCP Test DocType

This is the DocType definition for testing the React/ShadCN UI generation.

## How to Create

### Option 1: Using bench

```bash
cd /path/to/your/bench
bench new-app mcp_test_app --create-new-repo
cd mcp_test_app
```

Then create the DocType file:

```bash
bench create-doctype --app mcp_test_app MCPTestDoc
```

### Option 2: Manual Creation

Create this JSON in your app:

```json
{
  "name": "MCP Test Doc",
  "doctype": "DocType",
  "module": "MCP Test App",
  "autoname": "field:title",
  "is_submittable": 1,
  "fields": [
    {
      "fieldname": "title",
      "fieldtype": "Data",
      "label": "Title",
      "reqd": 1
    },
    {
      "fieldname": "customer",
      "fieldtype": "Link",
      "label": "Customer",
      "options": "Customer"
    },
    {
      "fieldname": "status",
      "fieldtype": "Select",
      "label": "Status",
      "options": "Draft\nIn Progress\nCompleted\nCancelled"
    },
    {
      "fieldname": "description",
      "fieldtype": "Text",
      "label": "Description"
    },
    {
      "fieldname": "amount",
      "fieldtype": "Currency",
      "label": "Amount"
    },
    {
      "fieldname": "is_active",
      "fieldtype": "Check",
      "label": "Active"
    },
    {
      "fieldname": "start_date",
      "fieldtype": "Date",
      "label": "Start Date"
    },
    {
      "fieldname": "end_date",
      "fieldtype": "Date",
      "label": "End Date"
    },
    {
      "fieldname": "priority",
      "fieldtype": "Select",
      "label": "Priority",
      "options": "Low\nMedium\nHigh"
    },
    {
      "fieldname": "items",
      "fieldtype": "Table",
      "label": "Items",
      "options": "MCP Test Doc Item"
    }
  ]
}
```

## Child Table DocType

```json
{
  "name": "MCP Test Doc Item",
  "doctype": "DocType",
  "module": "MCP Test App",
  "autoname": "hash",
  "is_submittable": 0,
  "fields": [
    {
      "fieldname": "item_name",
      "fieldtype": "Data",
      "label": "Item Name",
      "reqd": 1
    },
    {
      "fieldname": "quantity",
      "fieldtype": "Int",
      "label": "Quantity",
      "default": "1"
    },
    {
      "fieldname": "rate",
      "fieldtype": "Currency",
      "label": "Rate"
    },
    {
      "fieldname": "amount",
      "fieldtype": "Currency",
      "label": "Amount",
      "formula": "quantity * rate"
    }
  ]
}
```

## Testing Steps

1. Install the DocType in your Frappe bench
2. Create some test records
3. Run the MCP tool:

```python
from frappe_mcp.server.tools.react_tools import frappe_generate_shadcn_crud

# Generate React UI for your test DocType
result = frappe_generate_shadcn_crud("MCP Test Doc")
print(result['components']['form_page'])
print(result['components']['list_page'])
```

4. Copy the generated code to a React project with shadcn/ui installed

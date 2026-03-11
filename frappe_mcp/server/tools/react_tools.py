from __future__ import annotations

import frappe
from frappe import _
from typing import Any


def frappe_get_doctype_for_react(doctype: str) -> dict[str, Any]:
    """Get DocType schema optimized for React/ShadCN UI generation."""
    
    meta = frappe.get_meta(doctype)
    
    fields = []
    required_fields = []
    
    for field in meta.fields:
        if field.fieldname in ["amended_from", "amendment", "docstatus"]:
            continue
        
        field_info = {
            "name": field.fieldname,
            "label": field.label,
            "type": _map_fieldtype_to_react(field.fieldtype),
            "required": bool(field.reqd),
            "read_only": bool(field.read_only),
            "options": field.options,
            "default": field.default,
        }
        
        if field.description:
            field_info["description"] = field.description
        
        if field.reqd:
            required_fields.append(field.fieldname)
        
        fields.append(field_info)
    
    return {
        "name": doctype,
        "module": meta.module,
        "title_field": meta.title_field or "name",
        "is_submittable": meta.is_submittable,
        "is_tree": meta.is_tree,
        "autoname": meta.autoname,
        "fields": fields,
        "required_fields": required_fields,
        "permissions": _get_permissions(doctype),
    }


def _map_fieldtype_to_react(fieldtype: str) -> str:
    mapping = {
        "Data": "Input",
        "Small Text": "Textarea",
        "Text": "Textarea",
        "Long Text": "Textarea",
        "Code": "Textarea",
        "Link": "Combobox",
        "Dynamic Link": "Combobox",
        "Select": "Select",
        "Table": "Table",
        "Table Multiselect": "MultiSelect",
        "Check": "Checkbox",
        "Int": "InputNumber",
        "Float": "InputNumber",
        "Currency": "InputNumber",
        "Percent": "Slider",
        "Date": "DatePicker",
        "Datetime": "DateTimePicker",
        "Time": "Input",
        "Email": "Input",
        "URL": "Input",
        "Phone": "Input",
        "Color": "Input",
        "Geolocation": "Input",
        "JSON": "Textarea",
        "Password": "Input",
        "Rating": "Slider",
        "Barcode": "Input",
        "Button": "Button",
        "Image": "Image",
        "Attach": "FileUpload",
        "Attach Image": "FileUpload",
        "Signature": "SignaturePad",
    }
    return mapping.get(fieldtype, "Input")


def _get_permissions(doctype: str) -> dict[str, bool]:
    return {
        "can_read": frappe.has_permission(doctype, "read"),
        "can_create": frappe.has_permission(doctype, "create"),
        "can_write": frappe.has_permission(doctype, "write"),
        "can_delete": frappe.has_permission(doctype, "delete"),
        "can_submit": frappe.has_permission(doctype, "submit"),
    }


def frappe_generate_react_form(doctype: str) -> dict[str, Any]:
    """Generate React form component code for a DocType."""
    schema = frappe_get_doctype_for_react(doctype)
    
    used_components = set()
    field_components = []
    validation_rules = []
    
    for field in schema["fields"]:
        field_type = field["type"]
        
        if field_type == "Input":
            used_components.update(["Input", "FormField", "FormItem", "FormLabel", "FormMessage"])
            field_components.append(_generate_input_field(field))
        elif field_type == "Select":
            used_components.update(["Select", "FormField", "FormItem", "FormLabel", "FormMessage"])
            field_components.append(_generate_select_field(field))
        elif field_type == "Checkbox":
            used_components.update(["Checkbox", "FormField", "FormItem", "FormLabel", "FormMessage"])
            field_components.append(_generate_checkbox_field(field))
        elif field_type in ["DatePicker", "DateTimePicker"]:
            used_components.update(["DatePicker", "FormField", "FormItem", "FormLabel", "FormMessage"])
            field_components.append(_generate_date_field(field))
        elif field_type == "Textarea":
            used_components.update(["Textarea", "FormField", "FormItem", "FormLabel", "FormMessage"])
            field_components.append(_generate_textarea_field(field))
        else:
            used_components.update(["Input", "FormField", "FormItem", "FormLabel", "FormMessage"])
            field_components.append(_generate_input_field(field))
        
        if field["required"]:
            validation_rules.append(f'  {field["name"]}: z.string().min(1, "{field.get("label", field["name"])} is required"),')
    
    import_string = _build_import_string(used_components, schema["required_fields"])
    
    return {
        "doctype": doctype,
        "schema": schema,
        "react_code": {
            "imports": import_string,
            "validation_schema": "\n".join(validation_rules) or "  // No required fields",
            "fields": "\n".join(field_components),
        }
    }


def _build_import_string(components: set, required_fields: list) -> str:
    """Build proper import string for shadcn components."""
    ui_components = list(components)
    
    import_parts = [
        'import { z } from "zod"',
        'import { useForm } from "react-hook-form"',
        'import { zodResolver } from "@hookform/resolvers/zod"',
        f'import {{ {", ".join(sorted(ui_components))} }} from "@/components/ui"',
    ]
    
    return "\n".join(import_parts)


def _generate_input_field(field: dict) -> str:
    """Generate Input field using shadcn FormField pattern."""
    label = field.get("label", field["name"])
    field_name = field["name"]
    readonly = "disabled" if field.get("read_only") else ""
    
    return f'''        <FormField control={{control}} name="{field_name}" render={{{{ ({{ field }}) => (
          <FormItem>
            <FormLabel>{label}</FormLabel>
            <FormControl>
              <Input
                {...field}
                placeholder="{label}"
                {readonly}
              />
            </FormControl>
            <FormMessage />
          </FormItem>
        )}}}}/>'''


def _generate_textarea_field(field: dict) -> str:
    """Generate Textarea field using shadcn FormField pattern."""
    label = field.get("label", field["name"])
    field_name = field["name"]
    readonly = "disabled" if field.get("read_only") else ""
    
    return f'''        <FormField control={{control}} name="{field_name}" render={{{{ ({{ field }}) => (
          <FormItem>
            <FormLabel>{label}</FormLabel>
            <FormControl>
              <Textarea
                {...field}
                placeholder="{label}"
                {readonly}
              />
            </FormControl>
            <FormMessage />
          </FormItem>
        )}}}}/>'''


def _generate_select_field(field: dict) -> str:
    """Generate Select field using shadcn FormField pattern."""
    label = field.get("label", field["name"])
    field_name = field["name"]
    options = field.get("options", "").split("\n")
    options_html = "\n".join([
        f'              <SelectItem value="{opt.strip()}">{opt.strip()}</SelectItem>' 
        for opt in options if opt.strip()
    ])
    
    return f'''        <FormField control={{control}} name="{field_name}" render={{{{ ({{{{ field }}) => (
          <FormItem>
            <FormLabel>{label}</FormLabel>
            <Select onValueChange={{field.onChange}} defaultValue={{field.value}}>
              <FormControl>
                <SelectTrigger>
                  <SelectValue placeholder="Select {label}" />
                </SelectTrigger>
              </FormControl>
              <SelectContent>
{options_html}
              </SelectContent>
            </Select>
            <FormMessage />
          </FormItem>
        )}}}}/>'''


def _generate_checkbox_field(field: dict) -> str:
    """Generate Checkbox field using shadcn FormField pattern."""
    label = field.get("label", field["name"])
    field_name = field["name"]
    
    return f'''        <FormField control={{control}} name="{field_name}" render={{{{ ({{{{ field }}) => (
          <FormItem className="flex flex-row items-start space-x-3 space-y-0">
            <FormControl>
              <Checkbox
                checked={field.value}
                onCheckedChange={field.onChange}
              />
            </FormControl>
            <FormLabel className="font-normal">
              {label}
            </FormLabel>
            <FormMessage />
          </FormItem>
        )}}}}/>'''


def _generate_date_field(field: dict) -> str:
    """Generate DatePicker field using shadcn FormField pattern."""
    label = field.get("label", field["name"])
    field_name = field["name"]
    
    return f'''        <FormField control={{control}} name="{field_name}" render={{{{ ({{{{ field }}) => (
          <FormItem className="flex flex-col">
            <FormLabel>{label}</FormLabel>
            <FormControl>
              <DatePicker
                date={field.value}
                setDate={field.onChange}
              />
            </FormControl>
            <FormMessage />
          </FormItem>
        )}}}}/>'''


def frappe_generate_react_list_view(doctype: str) -> dict[str, Any]:
    """Generate React list view component code for a DocType.
    
    Args:
        doctype: The DocType name
        
    Returns:
        React DataTable component code
    """
    meta = frappe.get_meta(doctype)
    
    columns = []
    for i, field in enumerate(meta.fields[:10]):  # Limit to 10 columns
        if field.fieldtype in ["Table", "Long Text", "Code", "JSON"]:
            continue
        columns.append({
            "key": field.fieldname,
            "label": field.label or field.fieldname,
            "type": _map_fieldtype_to_table(field.fieldtype),
        })
    
    return {
        "doctype": doctype,
        "columns": columns,
        "react_code": {
            "columns_definition": _generate_columns_code(columns),
            "data_table_imports": 'import { DataTable } from "@/components/ui"',
        }
    }


def _map_fieldtype_to_table(fieldtype: str) -> str:
    """Map fieldtype for table display."""
    mapping = {
        "Date": "date",
        "Datetime": "datetime",
        "Check": "badge",
        "Int": "number",
        "Float": "number",
        "Currency": "currency",
        "Link": "text",
    }
    return mapping.get(fieldtype, "text")


def _generate_columns_code(columns: list[dict]) -> str:
    """Generate columns definition code."""
    lines = []
    for col in columns:
        lines.append(f'''    {{
      accessorKey: "{col["key"]}",
      header: "{col["label"]}",
      cell: {{ row => <span>{{row.getValue("{col["key"]}")}}</span> }}
    }}''')
    return ",\n".join(lines)


def frappe_generate_shadcn_crud(doctype: str) -> dict[str, Any]:
    """Generate complete CRUD pages (List, Form, View) in React/ShadCN.
    
    Args:
        doctype: The DocType name
        
    Returns:
        All React component codes
    """
    form = frappe_generate_react_form(doctype)
    list_view = frappe_generate_react_list_view(doctype)
    
    return {
        "doctype": doctype,
        "components": {
            "list_page": _generate_list_page_code(doctype, list_view),
            "form_page": _generate_form_page_code(doctype, form),
            "view_page": _generate_view_page_code(doctype),
            "api_hooks": _generate_api_hooks_code(doctype),
        }
    }


def _generate_list_page_code(doctype: str, list_view: dict) -> str:
    """Generate list page component."""
    columns = list_view["react_code"]["columns_definition"]
    
    return f'''// {doctype} List Page
"use client"

import {{ useState, useEffect }} from "react"
import {{ Link }} from "react-router-dom"
import {{ Button }} from "@/components/ui"
import {{ DataTable, columnsToExcel }} from "@/components/ui"
import {{ use{doctype}Api }} from "./use{doctype}Api"

export default function {doctype}ListPage() {{
  const {{ data, isLoading, refetch }} = use{doctype}Api().list()
  const columns = [
{columns}
  ]

  return (
    <div className="container mx-auto p-6">
      <div className="flex justify-between items-center mb-4">
        <h1 className="text-2xl font-bold">{doctype}</h1>
        <div className="space-x-2">
          <Button variant="outline" onClick={{() => columnsToExcel(columns, data)}}>
            Export
          </Button>
          <Button asChild>
            <Link to="/{{doctype}}/new">New {doctype}</Link>
          </Button>
        </div>
      </div>
      
      <DataTable columns={{columns}} data={{data || []}} isLoading={{isLoading}} />
    </div>
  )
}}
'''


def _generate_form_page_code(doctype: str, form: dict) -> str:
    """Generate form page component."""
    return f'''// {doctype} Form Page
"use client"

import {{ zodResolver }} from "@hookform/resolvers/zod"
import {{ useForm }} from "react-hook-form"
import {{ z }} from "zod"
import {{ Button }} from "@/components/ui"
import {{ Form, FormControl, FormField, FormItem, FormLabel, FormMessage }} from "@/components/ui"
import {{ use{doctype}Api }} from "./use{doctype}Api"

const formSchema = z.object({{
{form["react_code"]["validation_schema"]}
}})

export default function {doctype}FormPage({{ id }}) {{
  const {{ create, update, isPending }} = use{doctype}Api()
  const form = useForm({{
    resolver: zodResolver(formSchema),
  }})

  const onSubmit = async (values) => {{
    if (id) {{
      await update(id, values)
    }} else {{
      await create(values)
    }}
  }}

  return (
    <div className="container mx-auto p-6">
      <h1 className="text-2xl font-bold mb-4">{{id ? "Edit" : "New"}} {doctype}</h1>
      <Form {{...form}}>
        <form onSubmit={{form.handleSubmit(onSubmit)}} className="space-y-4">
{form["react_code"]["fields"]}
          <div className="flex justify-end gap-2">
            <Button type="submit" disabled={{isPending}}>
              {{id ? "Update" : "Create"}}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}}
'''


def _generate_view_page_code(doctype: str) -> str:
    """Generate view page component."""
    return f'''// {doctype} View Page
"use client"

import {{ Button }} from "@/components/ui"
import {{ Card, CardContent, CardHeader, CardTitle }} from "@/components/ui"
import {{ use{doctype}Api }} from "./use{doctype}Api"

export default function {doctype}ViewPage({{ id }}) {{
  const {{ data, isLoading }} = use{doctype}Api().get(id)

  if (isLoading) return <div>Loading...</div>

  return (
    <div className="container mx-auto p-6">
      <div className="flex justify-between items-center mb-4">
        <h1 className="text-2xl font-bold">{{data?.name}}</h1>
        <div className="space-x-2">
          <Button variant="outline" asChild>
            <Link to={{`/${{doctype}}/${{id}}/edit`}}>Edit</Link>
          </Button>
        </div>
      </div>
      
      <Card>
        <CardHeader>
          <CardTitle>Details</CardTitle>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-2 gap-4">
            {{Object.entries(data || {{}}).map(([key, value]) => (
              <div key={{key}}>
                <dt className="font-medium">{{key}}</dt>
                <dd>{{value}}</dd>
              </div>
            ))}}
          </dl>
        </CardContent>
      </Card>
    </div>
  )
}}
'''


def _generate_api_hooks_code(doctype: str) -> str:
    """Generate API hooks for Frappe integration using REST API."""
    return f'''// use{doctype}Api hooks - Using Frappe REST API
import {{ useMutation, useQuery }} from "@tanstack/react-query"
import {{ api }} from "@/lib/axios"

const RESOURCE_ENDPOINT = "/api/resource/{doctype}"

export function use{doctype}Api() {{
  // List documents with filters
  const list = (filters?: Record<string, any>, fields?: string[]) => useQuery({{
    queryKey: ["{doctype}", filters],
    queryFn: () => {{
      const params = new URLSearchParams()
      if (filters) {{
        Object.entries(filters).forEach(([key, value]) => {{
          params.append("filters", JSON.stringify([key, "=", value]))
        }})
      }}
      if (fields) {{
        params.append("fields", fields.join(","))
      }}
      const queryString = params.toString()
      return api.get(`${{RESOURCE_ENDPOINT}}?${{queryString}}`).then(res => res.data.data)
    }},
  }})

  // Get single document
  const get = (name: string) => useQuery({{
    queryKey: ["{doctype}", name],
    queryFn: () => api.get(`${{RESOURCE_ENDPOINT}}/${{name}}`).then(res => res.data.data),
    enabled: !!name,
  }})

  // Create document
  const create = useMutation({{
    mutationFn: (data: Record<string, any>) => 
      api.post(RESOURCE_ENDPOINT, {{ ...data }}).then(res => res.data.data),
  }})

  // Update document
  const update = (name: string, data: Record<string, any>) => useMutation({{
    mutationFn: () => 
      api.put(`${{RESOURCE_ENDPOINT}}/${{name}}`, {{ ...data }}).then(res => res.data.data),
  }})

  // Delete document
  const remove = (name: string) => useMutation({{
    mutationFn: () => 
      api.delete(`${{RESOURCE_ENDPOINT}}/${{name}}`).then(res => res.data.data),
  }})

  // Submit document (for submittable DocTypes)
  const submit = (name: string) => useMutation({{
    mutationFn: () => 
      api.post(`/api/method/frappe.client.submit`, {{ doc: {{ doctype: "{doctype}", name }} }}).then(res => res.data.message),
  }})

  // Cancel document (for submittable DocTypes)
  const cancel = (name: string) => useMutation({{
    mutationFn: () => 
      api.post(`/api/method/frappe.client.cancel`, {{ doc: {{ doctype: "{doctype}", name }} }}).then(res => res.data.message),
  }})

  return {{ list, get, create, update, remove, submit, cancel }}
}}
'''

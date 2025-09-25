# your_app/your_app/custom/custom_fields.py
import frappe, os, json
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def create_fields():
        frappe.logger().info("Creating custom fields...")

        path = os.path.join(os.path.dirname(__file__), "custom_fields.json")

        with open(path, "r") as f:
            custom_fields = json.load(f)

        create_custom_fields(custom_fields)
        frappe.clear_cache()
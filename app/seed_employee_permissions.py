from app.models.employee_permission_master import EmployeePermissionMaster

PERMISSIONS = [
    ("can_add_product", "Can add product"),
    ("can_edit_product", "Can edit product"),
    ("can_delete_product", "Can delete product"),
    ("can_view_product", "Can view product"),

    ("can_add_category", "Can add category"),
    ("can_view_category", "Can view category"),
    ("can_edit_category", "Can edit category"),
    ("can_delete_category", "Can delete category"),

    ("can_add_subcategory", "Can add subcategory"),
    ("can_view_subcategory", "Can view subcategory"),
    ("can_edit_subcategory", "Can edit subcategory"),
    ("can_delete_subcategory", "Can delete subcategory"),

    ("can_manage_orders", "Can manage orders"),
    ("can_manage_delivery_status", "Can manage delivery status"),
    ("can_view_payment", "Can view payment"),
    ("can_view_users", "Can view users"),
    ("can_update_users", "Can update users"),
    ("can_delete_users", "Can delete users"),
]
def seed_employee_permissions(db):
    for code, label in PERMISSIONS:
        exists = db.query(EmployeePermissionMaster).filter(
            EmployeePermissionMaster.code == code
        ).first()
        if not exists:
            db.add(EmployeePermissionMaster(code=code, label=label))
    db.commit()
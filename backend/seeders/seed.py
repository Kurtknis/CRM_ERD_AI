import os
import random
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from faker import Faker
from sqlalchemy import inspect


CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app import create_app, db  # noqa: E402
from app.models import (  # noqa: E402
    AuditLog,
    Branch,
    Employee,
    FinanceTransaction,
    InventoryMovement,
    Product,
    PurchaseDelivery,
    PurchaseDeliveryItem,
    PurchaseInvoice,
    PurchaseOrder,
    PurchaseOrderItem,
    PurchasePayment,
    PurchaseRequest,
    PurchaseRequestItem,
    Sale,
    SaleItem,
    Receipt,
    ExportHistory,
    StockTransfer,
    User,
    Vendor,
)
from app.models.stock_transfer import StockTransferItem  # noqa: E402


fake = Faker("id_ID")
Faker.seed(20260513)
random.seed(20260513)

TAX_RATE = Decimal("0.10")
DEFAULT_PASSWORD = "burger123"

MENU_PRODUCTS = [
    {
        "name": "Burger Classic",
        "category": "Burgers",
        "sku": "BRG-CLASSIC",
        "price": 28000,
        "cost": 11800,
        "stock": 170,
        "threshold": 18,
        "weight": 26,
        "recipe": {
            "Burger Bun": 1,
            "Beef Patty": 1,
            "Lettuce": 1,
            "Tomato": 1,
            "Sauce": 1,
            "Packaging": 1,
        },
    },
    {
        "name": "Burger BBQ",
        "category": "Burgers",
        "sku": "BRG-BBQ",
        "price": 34000,
        "cost": 14500,
        "stock": 150,
        "threshold": 16,
        "weight": 21,
        "recipe": {
            "Burger Bun": 1,
            "Beef Patty": 1,
            "Cheese Slice": 1,
            "Lettuce": 1,
            "Sauce": 2,
            "Packaging": 1,
        },
    },
    {
        "name": "Double Cheese Burger",
        "category": "Burgers",
        "sku": "BRG-DOUBLE-CHEESE",
        "price": 46000,
        "cost": 22400,
        "stock": 96,
        "threshold": 15,
        "weight": 17,
        "recipe": {
            "Burger Bun": 1,
            "Beef Patty": 2,
            "Cheese Slice": 2,
            "Lettuce": 1,
            "Sauce": 2,
            "Packaging": 1,
        },
    },
    {
        "name": "Chicken Wings",
        "category": "Sides",
        "sku": "SID-WINGS",
        "price": 32000,
        "cost": 14200,
        "stock": 120,
        "threshold": 14,
        "weight": 15,
        "recipe": {"Cooking Oil": 1, "Sauce": 1, "Packaging": 1},
    },
    {
        "name": "French Fries",
        "category": "Sides",
        "sku": "SID-FRIES",
        "price": 18000,
        "cost": 6200,
        "stock": 210,
        "threshold": 25,
        "weight": 24,
        "recipe": {"Cooking Oil": 1, "Packaging": 1},
    },
    {
        "name": "Onion Rings",
        "category": "Sides",
        "sku": "SID-ONION-RINGS",
        "price": 21000,
        "cost": 8200,
        "stock": 100,
        "threshold": 14,
        "weight": 10,
        "recipe": {"Cooking Oil": 1, "Sauce": 1, "Packaging": 1},
    },
    {
        "name": "Cola",
        "category": "Drinks",
        "sku": "DRK-COLA",
        "price": 12000,
        "cost": 4300,
        "stock": 260,
        "threshold": 30,
        "weight": 20,
        "recipe": {"Packaging": 1},
    },
    {
        "name": "Mineral Water",
        "category": "Drinks",
        "sku": "DRK-WATER",
        "price": 8000,
        "cost": 2500,
        "stock": 240,
        "threshold": 35,
        "weight": 14,
        "recipe": {"Packaging": 1},
    },
    {
        "name": "Iced Tea",
        "category": "Drinks",
        "sku": "DRK-ICED-TEA",
        "price": 10000,
        "cost": 3200,
        "stock": 230,
        "threshold": 30,
        "weight": 18,
        "recipe": {"Packaging": 1},
    },
]

INVENTORY_ITEMS = [
    ("Burger Bun", "INV-BUN", 880, 120, 2600),
    ("Beef Patty", "INV-PATTY", 620, 90, 8500),
    ("Cheese Slice", "INV-CHEESE", 520, 80, 1800),
    ("Lettuce", "INV-LETTUCE", 300, 55, 1200),
    ("Tomato", "INV-TOMATO", 340, 60, 1300),
    ("Sauce", "INV-SAUCE", 720, 100, 950),
    ("Cooking Oil", "INV-OIL", 180, 35, 18500),
    ("Packaging", "INV-PACKAGING", 960, 150, 900),
]

SUPPLIERS = [
    ("PT Daging Segar Nusantara", "Budi Santoso", "Jl. Raya Bogor No. 88, Jakarta Timur"),
    ("CV Roti Harian Makmur", "Siti Aminah", "Jl. Kopo No. 41, Bandung"),
    ("UD Sayur Pagi Jaya", "Agus Pratama", "Pasar Induk Kramat Jati, Jakarta Timur"),
    ("PT Minuman Sejuk Indonesia", "Dewi Lestari", "Jl. Industri No. 22, Bekasi"),
    ("CV Kemasan Murah Abadi", "Rizky Maulana", "Jl. Pangeran Jayakarta No. 17, Jakarta Pusat"),
]

EXPENSES = [
    ("rent", "Sewa kios BurgerPOS bulan berjalan", 5500000, 6500000),
    ("utilities", "Tagihan listrik dan air outlet", 950000, 1650000),
    ("labor", "Gaji dan uang makan karyawan", 8500000, 12500000),
    ("marketing", "Promo GoFood, spanduk, dan konten Instagram", 450000, 1400000),
    ("maintenance", "Servis fryer, kompor, dan exhaust", 300000, 1100000),
    ("supplies", "Tisu, sarung tangan, sabun, dan perlengkapan kasir", 250000, 850000),
]


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def short_phone():
    return fake.phone_number()[:20]


def model_columns(model):
    return {column.key for column in inspect(model).mapper.column_attrs}


def build(model, **values):
    columns = model_columns(model)
    return model(**{key: value for key, value in values.items() if key in columns})


def set_existing(instance, **values):
    columns = model_columns(instance.__class__)
    for key, value in values.items():
        if key in columns:
            setattr(instance, key, value)
    return instance


def table_exists(model):
    return inspect(db.engine).has_table(model.__tablename__)


def safe_delete(model):
    if table_exists(model):
        db.session.query(model).delete(synchronize_session=False)


def clear_old_dummy_data():
    for model in [
        ExportHistory,
        Receipt,
        PurchasePayment,
        PurchaseInvoice,
        PurchaseDeliveryItem,
        PurchaseDelivery,
        PurchaseOrderItem,
        PurchaseOrder,
        PurchaseRequestItem,
        PurchaseRequest,
        SaleItem,
        Sale,
        InventoryMovement,
        StockTransferItem,
        StockTransfer,
        FinanceTransaction,
        AuditLog,
        Employee,
        User,
        Product,
        Vendor,
        Branch,
    ]:
        safe_delete(model)
    db.session.commit()


def random_sale_time(base_date=None):
    target_date = base_date or date.today()
    hour = random.choices(
        [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
        weights=[2, 4, 10, 18, 14, 7, 5, 6, 10, 18, 20, 13, 5],
        k=1,
    )[0]
    return datetime.combine(
        target_date,
        time(hour=hour, minute=random.randint(0, 59), second=random.randint(0, 59)),
    )


def create_branch():
    branch = build(
        Branch,
        name="BurgerPOS Kemang",
        code="BGR-KMG",
        address="Jl. Kemang Raya No. 12, Jakarta Selatan",
        phone="021-7788-1200",
        email="kemang@burgerpos.id",
        manager_name="Ari Wibowo",
        manager_contact="0812-3456-7890",
        tax_id="09.876.543.2-012.000",
        business_license="NIB-9120312456789",
        timezone="Asia/Jakarta",
        currency="IDR",
        opening_time="09:00",
        closing_time="22:00",
        is_active=True,
        is_main_branch=True,
        created_at=datetime.utcnow() - timedelta(days=420),
        updated_at=datetime.utcnow(),
    )
    db.session.add(branch)
    db.session.flush()
    return branch


def create_users_and_employees(branch):
    profiles = [
        ("owner", "admin", "Owner", "Operations", True, 8500000),
        ("manager", "manager", "Outlet Manager", "Operations", True, 6500000),
        ("cashier1", "cashier", "Cashier", "Sales", False, 3800000),
        ("cashier2", "cashier", "Cashier", "Sales", False, 3600000),
        ("kitchen1", "cashier", "Kitchen Crew", "Kitchen", False, 3900000),
        ("finance1", "finance", "Finance Staff", "Finance", False, 4800000),
        ("procurement1", "procurement", "Procurement Staff", "Procurement", False, 4700000),
    ]
    users = []
    for index, (username, role, position, department, manager, salary) in enumerate(profiles, start=1):
        first_name = fake.first_name()
        last_name = fake.last_name()
        user = build(
            User,
            username=username,
            email=f"{username}@burgerpos.id",
            role=role,
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=random.randint(90, 390)),
            updated_at=datetime.utcnow(),
        )
        if hasattr(user, "set_password"):
            user.set_password(DEFAULT_PASSWORD)
        elif "password_hash" in model_columns(User):
            from werkzeug.security import generate_password_hash

            user.password_hash = generate_password_hash(DEFAULT_PASSWORD)
        db.session.add(user)
        db.session.flush()

        employee = build(
            Employee,
            user_id=user.id,
            branch_id=branch.id,
            first_name=first_name,
            last_name=last_name,
            phone=short_phone(),
            address=fake.address(),
            email=user.email,
            position=position,
            department=department,
            employee_id=f"EMP-{index:03d}",
            salary=money(salary),
            hire_date=date.today() - timedelta(days=random.randint(90, 390)),
            is_branch_manager=manager,
            managed_branches=f"[{branch.id}]" if manager else None,
            status="active",
            created_at=user.created_at,
            updated_at=datetime.utcnow(),
        )
        db.session.add(employee)
        users.append(user)
    db.session.commit()
    return users


def create_products():
    products = []
    product_by_name = {}

    for item in MENU_PRODUCTS:
        product = build(
            Product,
            name=item["name"],
            description=f"Menu favorit UMKM burger: {item['name']}",
            category=item["category"],
            sku=item["sku"],
            price=money(item["price"]),
            cost=money(item["cost"]),
            stock_quantity=item["stock"],
            low_stock_threshold=item["threshold"],
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=180),
            updated_at=datetime.utcnow(),
        )
        db.session.add(product)
        products.append(product)
        product_by_name[item["name"]] = product

    for name, sku, stock, threshold, cost in INVENTORY_ITEMS:
        product = build(
            Product,
            name=name,
            description=f"Bahan baku operasional untuk produksi {name.lower()}",
            category="Inventory",
            sku=sku,
            price=money(cost),
            cost=money(cost),
            stock_quantity=stock,
            low_stock_threshold=threshold,
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=180),
            updated_at=datetime.utcnow(),
        )
        db.session.add(product)
        products.append(product)
        product_by_name[name] = product

    db.session.commit()
    return products, product_by_name


def create_suppliers():
    vendors = []
    for name, contact, address in SUPPLIERS:
        vendor = build(
            Vendor,
            name=name,
            contact_person=contact,
            email=f"{contact.lower().replace(' ', '.')}@supplier.id",
            phone=short_phone(),
            address=address,
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=random.randint(120, 360)),
            updated_at=datetime.utcnow(),
        )
        db.session.add(vendor)
        vendors.append(vendor)
    db.session.commit()
    return vendors


def add_inventory_movement(product, branch, movement_type, quantity, previous, new, user_id, when, **extra):
    movement = build(
        InventoryMovement,
        branch_id=branch.id,
        product_id=product.id,
        movement_type=movement_type,
        quantity=quantity,
        previous_quantity=previous,
        new_quantity=new,
        unit_cost=int(money(extra.get("unit_cost", product.cost or 0))),
        reference_type=extra.get("reference_type"),
        reference_id=extra.get("reference_id"),
        reason=extra.get("reason"),
        notes=extra.get("notes"),
        created_by=user_id,
        created_at=when,
    )
    db.session.add(movement)
    return movement


def generate_procurements(branch, users, vendors, product_by_name):
    requester = next((u for u in users if u.role == "procurement"), users[0])
    approver = next((u for u in users if u.role in {"admin", "manager"}), users[0])
    receiver = next((u for u in users if u.role == "cashier"), users[0])
    procurements = []

    for index, (item_name, _, _, _, base_cost) in enumerate(INVENTORY_ITEMS, start=1):
        product = product_by_name[item_name]
        vendor = random.choice(vendors)
        ordered_at = datetime.utcnow() - timedelta(days=random.randint(4, 31), hours=random.randint(0, 8))
        quantity = random.randint(45, 220)
        unit_cost = money(base_cost * random.uniform(0.90, 1.16))
        subtotal = money(quantity * unit_cost)
        tax = money(subtotal * Decimal("0.02"))
        shipping = money(random.randint(25000, 175000))
        total = money(subtotal + tax + shipping)

        pr = build(
            PurchaseRequest,
            pr_number=f"PR-{ordered_at.strftime('%Y%m%d')}-{index:04d}",
            branch_id=branch.id,
            title=f"Restock {item_name}",
            description=f"Pembelian {item_name} untuk menjaga stok produksi outlet Kemang.",
            priority=random.choice(["normal", "normal", "high"]),
            category="raw_materials",
            status="completed",
            workflow_stage="completed",
            requested_by=requester.id,
            request_date=ordered_at - timedelta(days=2),
            needed_by_date=(ordered_at + timedelta(days=2)).date(),
            approved_by=approver.id,
            approved_at=ordered_at - timedelta(days=1),
            approval_notes="Disetujui karena stok mulai menipis.",
            po_number=f"PO-{ordered_at.strftime('%Y%m%d')}-{index:04d}",
            ordered_at=ordered_at,
            expected_delivery_date=(ordered_at + timedelta(days=2)).date(),
            delivered_at=ordered_at + timedelta(days=2),
            delivery_notes="Barang diterima sesuai pesanan.",
            received_by=receiver.id,
            invoice_number=f"INV-SUP-{ordered_at.strftime('%Y%m%d')}-{index:04d}",
            invoice_date=(ordered_at + timedelta(days=2)).date(),
            invoice_amount=total,
            invoice_received_at=ordered_at + timedelta(days=2, hours=2),
            paid_at=ordered_at + timedelta(days=3),
            payment_method=random.choice(["cash", "transfer"]),
            payment_reference=f"BCA-{random.randint(100000, 999999)}",
            estimated_total=total,
            actual_total=total,
            notes="Generated by BurgerPOS demo seeder.",
            created_at=ordered_at - timedelta(days=2),
            updated_at=ordered_at + timedelta(days=3),
        )
        db.session.add(pr)
        db.session.flush()

        pr_item = build(
            PurchaseRequestItem,
            purchase_request_id=pr.id,
            product_id=product.id,
            item_name=item_name,
            sku=product.sku,
            quantity_requested=money(quantity),
            quantity_ordered=money(quantity),
            quantity_delivered=money(quantity),
            unit_cost=unit_cost,
            total_cost=subtotal,
            specifications="Kualitas layak jual, fresh, dan sesuai standar outlet.",
            brand_preference=vendor.name,
            delivery_location=branch.address,
            status="delivered",
            created_at=ordered_at - timedelta(days=2),
            updated_at=ordered_at + timedelta(days=2),
        )
        db.session.add(pr_item)
        db.session.flush()

        po = build(
            PurchaseOrder,
            po_number=pr.po_number,
            purchase_request_id=pr.id,
            vendor_id=vendor.id,
            branch_id=branch.id,
            order_date=ordered_at,
            expected_delivery_date=(ordered_at + timedelta(days=2)).date(),
            actual_delivery_date=(ordered_at + timedelta(days=2)).date(),
            subtotal=subtotal,
            tax_amount=tax,
            shipping_cost=shipping,
            total_amount=total,
            status="completed",
            payment_terms="COD",
            delivery_terms="Kirim ke outlet sebelum jam buka",
            vendor_contact=vendor.contact_person,
            vendor_phone=vendor.phone,
            vendor_email=vendor.email,
            created_by=requester.id,
            approved_by=approver.id,
            approved_at=ordered_at - timedelta(hours=4),
            notes=f"PO bahan baku {item_name}.",
            terms_conditions="Barang rusak dapat diretur pada hari yang sama.",
            created_at=ordered_at,
            updated_at=ordered_at + timedelta(days=3),
        )
        db.session.add(po)
        db.session.flush()

        po_item = build(
            PurchaseOrderItem,
            purchase_order_id=po.id,
            pr_item_id=pr_item.id,
            item_name=item_name,
            sku=product.sku,
            quantity=money(quantity),
            unit_price=unit_cost,
            total_price=subtotal,
            specifications="Fresh stock",
            quantity_delivered=money(quantity),
            delivery_status="complete",
            created_at=ordered_at,
            updated_at=ordered_at + timedelta(days=2),
        )
        db.session.add(po_item)
        db.session.flush()

        delivery = build(
            PurchaseDelivery,
            purchase_order_id=po.id,
            delivery_number=f"DEL-{ordered_at.strftime('%Y%m%d')}-{index:04d}",
            delivery_date=ordered_at + timedelta(days=2),
            carrier_name=random.choice(["Kurir Supplier", "Gojek Logistics", "Pick Up Internal"]),
            tracking_number=f"TRK{random.randint(100000, 999999)}",
            received_by=receiver.id,
            status="delivered",
            delivery_notes="Diterima oleh crew outlet.",
            condition_notes="Kondisi baik.",
            delivery_cost=shipping,
            created_at=ordered_at + timedelta(days=2),
            updated_at=ordered_at + timedelta(days=2),
        )
        db.session.add(delivery)
        db.session.flush()

        previous = product.stock_quantity
        product.stock_quantity += quantity
        movement = add_inventory_movement(
            product,
            branch,
            "purchase",
            quantity,
            previous,
            product.stock_quantity,
            receiver.id,
            ordered_at + timedelta(days=2),
            reference_type="purchase_order",
            reference_id=po.id,
            unit_cost=unit_cost,
            reason=f"Procurement received: {po.po_number}",
        )
        db.session.flush()

        db.session.add(
            build(
                PurchaseDeliveryItem,
                delivery_id=delivery.id,
                po_item_id=po_item.id,
                quantity_delivered=money(quantity),
                quantity_accepted=money(quantity),
                quantity_rejected=money(0),
                condition_status="good",
                quality_notes="Sesuai standar dapur.",
                inventory_updated=True,
                inventory_movement_id=movement.id,
                created_at=ordered_at + timedelta(days=2),
                updated_at=ordered_at + timedelta(days=2),
            )
        )

        invoice = build(
            PurchaseInvoice,
            purchase_order_id=po.id,
            invoice_number=pr.invoice_number,
            invoice_date=pr.invoice_date,
            due_date=(ordered_at + timedelta(days=3)).date(),
            received_date=ordered_at + timedelta(days=2, hours=2),
            subtotal=subtotal,
            tax_amount=tax,
            shipping_cost=shipping,
            total_amount=total,
            status="paid",
            payment_status="paid",
            paid_amount=total,
            paid_date=ordered_at + timedelta(days=3),
            payment_method=pr.payment_method,
            payment_reference=pr.payment_reference,
            approved_by=approver.id,
            approved_at=ordered_at + timedelta(days=2, hours=3),
            approval_notes="Invoice cocok dengan PO dan delivery.",
            notes="Invoice supplier untuk demo data.",
            created_at=ordered_at + timedelta(days=2),
            updated_at=ordered_at + timedelta(days=3),
        )
        db.session.add(invoice)
        db.session.flush()

        db.session.add(
            build(
                PurchasePayment,
                invoice_id=invoice.id,
                payment_number=f"PAY-{ordered_at.strftime('%Y%m%d')}-{index:04d}",
                payment_date=ordered_at + timedelta(days=3),
                amount=total,
                payment_method=pr.payment_method,
                reference_number=pr.payment_reference,
                bank_name="BCA" if pr.payment_method == "transfer" else None,
                transaction_id=f"TXN{random.randint(100000, 999999)}",
                approved_by=approver.id,
                approved_at=ordered_at + timedelta(days=3),
                notes="Pembayaran supplier selesai.",
                status="completed",
                created_at=ordered_at + timedelta(days=3),
                updated_at=ordered_at + timedelta(days=3),
            )
        )

        db.session.add(
            build(
                FinanceTransaction,
                branch_id=branch.id,
                transaction_type="expense",
                category="procurement",
                amount=total,
                description=f"Pembelian {item_name} dari {vendor.name}",
                reference_type="purchase_order",
                reference_id=po.id,
                created_by=requester.id,
                transaction_date=ordered_at + timedelta(days=3),
                created_at=ordered_at + timedelta(days=3),
                updated_at=ordered_at + timedelta(days=3),
            )
        )
        procurements.append(po)

    db.session.commit()
    return procurements


def reduce_inventory(product, quantity, branch, user_id, when, reference_id=None, product_by_name=None):
    previous = product.stock_quantity
    product.stock_quantity = max(product.stock_quantity - quantity, 0)
    add_inventory_movement(
        product,
        branch,
        "sale",
        -quantity,
        previous,
        product.stock_quantity,
        user_id,
        when,
        reference_type="sale",
        reference_id=reference_id,
        unit_cost=product.cost,
        reason=f"Sale stock deduction for {product.name}",
    )

    if product_by_name:
        recipe = next((item["recipe"] for item in MENU_PRODUCTS if item["name"] == product.name), {})
        for ingredient_name, ingredient_qty in recipe.items():
            ingredient = product_by_name.get(ingredient_name)
            if not ingredient:
                continue
            used = ingredient_qty * quantity
            old = ingredient.stock_quantity
            ingredient.stock_quantity = max(ingredient.stock_quantity - used, 0)
            add_inventory_movement(
                ingredient,
                branch,
                "sale",
                -used,
                old,
                ingredient.stock_quantity,
                user_id,
                when,
                reference_type="sale",
                reference_id=reference_id,
                unit_cost=ingredient.cost,
                reason=f"Recipe usage for {product.name}",
            )


def create_sale(branch, cashier, products, product_by_name, sequence, when=None):
    sold_at = when or random_sale_time()
    item_count = random.choices([1, 2, 3, 4], weights=[24, 38, 28, 10], k=1)[0]
    selected = random.choices(products, weights=[p.seed_weight for p in products], k=item_count)

    sale_lines = []
    subtotal = money(0)
    total_cost = money(0)
    for product in selected:
        quantity = random.choices([1, 2, 3], weights=[74, 22, 4], k=1)[0]
        line_total = money(product.price * quantity)
        line_cost = money(product.cost * quantity)
        subtotal += line_total
        total_cost += line_cost
        sale_lines.append((product, quantity, line_total, line_cost))

    discount = money(random.choice([0, 0, 0, 1000, 2000, 3000, 5000]))
    if discount > subtotal * Decimal("0.20"):
        discount = money(0)
    taxable = subtotal - discount
    tax = money(taxable * TAX_RATE)
    grand_total = money(taxable + tax)
    payment_method = random.choices(["cash", "qris", "debit", "gofood"], weights=[36, 34, 18, 12], k=1)[0]
    cash_received = money(((int(grand_total) + 9999) // 10000) * 10000 if payment_method == "cash" else grand_total)
    change = money(cash_received - grand_total if payment_method == "cash" else 0)
    invoice_number = f"INV-{sold_at.strftime('%Y%m%d')}-{sequence:04d}"

    sale = build(
        Sale,
        invoice_number=invoice_number,
        branch_id=branch.id,
        cashier_id=cashier.id,
        customer_name=random.choice([fake.first_name(), "Pelanggan GoFood", "Walk-in Customer", fake.name()]),
        subtotal=subtotal,
        tax_amount=tax,
        discount_amount=discount,
        grand_total=grand_total,
        payment_method=payment_method,
        payment_status="completed",
        cash_received=cash_received,
        change_amount=change,
        order_type=random.choices(["dine_in", "takeaway", "delivery"], weights=[42, 38, 20], k=1)[0],
        table_number=str(random.randint(1, 9)) if random.random() < 0.42 else None,
        service_charge=money(0),
        status="completed",
        notes=random.choice([None, None, "Extra sauce", "No onion", "Takeaway rush hour"]),
        created_at=sold_at,
        updated_at=sold_at,
    )
    db.session.add(sale)
    db.session.flush()

    for product, quantity, line_total, _ in sale_lines:
        db.session.add(
            build(
                SaleItem,
                sale_id=sale.id,
                product_id=product.id,
                product_name=product.name,
                quantity=quantity,
                unit_price=product.price,
                unit_cost=product.cost,
                subtotal=line_total,
                created_at=sold_at,
            )
        )
        reduce_inventory(product, quantity, branch, cashier.id, sold_at, sale.id, product_by_name)

    profit = money(taxable - total_cost)
    db.session.add(
        build(
            FinanceTransaction,
            branch_id=branch.id,
            transaction_type="revenue",
            category="sales",
            amount=grand_total,
            description=f"Penjualan {invoice_number}",
            reference_type="sale",
            reference_id=sale.id,
            created_by=cashier.id,
            transaction_date=sold_at,
            created_at=sold_at,
            updated_at=sold_at,
        )
    )
    db.session.add(
        build(
            FinanceTransaction,
            branch_id=branch.id,
            transaction_type="revenue",
            category="profit",
            amount=profit,
            description=f"Gross profit {invoice_number}",
            reference_type="sale",
            reference_id=sale.id,
            created_by=cashier.id,
            transaction_date=sold_at,
            created_at=sold_at,
            updated_at=sold_at,
        )
    )
    db.session.add(
        build(
            AuditLog,
            user_id=cashier.id,
            action="create",
            module="pos",
            entity_type="sale",
            entity_id=sale.id,
            description=f"Transaksi {invoice_number} senilai Rp {int(grand_total):,}".replace(",", "."),
            ip_address=f"192.168.10.{random.randint(2, 240)}",
            user_agent="BurgerPOS Cashier Terminal",
            created_at=sold_at,
        )
    )
    return sale


def generate_sales(branch, users, product_by_name):
    cashiers = [u for u in users if u.role == "cashier"] or users
    sale_products = [product_by_name[item["name"]] for item in MENU_PRODUCTS]
    for product, item in zip(sale_products, MENU_PRODUCTS):
        product.seed_weight = item["weight"]

    sale_count = random.randint(70, 96)
    today_count = random.randint(10, 18)
    dates = [date.today()] * today_count
    for _ in range(sale_count - today_count):
        days_back = random.choices(
            list(range(1, 31)),
            weights=[30 - day if day < 30 else 1 for day in range(1, 31)],
            k=1,
        )[0]
        dates.append(date.today() - timedelta(days=days_back))
    random.shuffle(dates)

    sales = []
    for sequence, sale_date in enumerate(dates, start=1):
        sales.append(
            create_sale(
                branch,
                random.choice(cashiers),
                sale_products,
                product_by_name,
                sequence,
                random_sale_time(sale_date),
            )
        )
    db.session.commit()
    return sales


def generate_expenses(branch, users):
    finance_user = next((u for u in users if u.role == "finance"), users[0])
    created = []
    for month_offset in [1, 0]:
        month_anchor = date.today().replace(day=1) - timedelta(days=month_offset * 28)
        for index, (category, description, low, high) in enumerate(EXPENSES):
            expense_date = datetime.combine(
                month_anchor + timedelta(days=min(index * 4 + random.randint(0, 2), 26)),
                time(hour=random.randint(9, 17), minute=random.randint(0, 59)),
            )
            amount = money(random.randint(low, high))
            tx = build(
                FinanceTransaction,
                branch_id=branch.id,
                transaction_type="expense",
                category=category,
                amount=amount,
                description=description,
                reference_type="manual",
                created_by=finance_user.id,
                transaction_date=expense_date,
                created_at=expense_date,
                updated_at=expense_date,
            )
            db.session.add(tx)
            created.append(tx)

    for _ in range(8):
        expense_date = datetime.utcnow() - timedelta(days=random.randint(0, 28), hours=random.randint(0, 10))
        category, description, low, high = random.choice(EXPENSES[3:])
        tx = build(
            FinanceTransaction,
            branch_id=branch.id,
            transaction_type="expense",
            category=category,
            amount=money(random.randint(low // 3, high // 2)),
            description=f"{description} - pengeluaran kecil harian",
            reference_type="manual",
            created_by=finance_user.id,
            transaction_date=expense_date,
            created_at=expense_date,
            updated_at=expense_date,
        )
        db.session.add(tx)
        created.append(tx)
    db.session.commit()
    return created


def generate_audit_logs(users):
    actions = [
        ("login", "auth", "user", "Login dashboard BurgerPOS"),
        ("update", "inventory", "product", "Menyesuaikan stok setelah stock opname"),
        ("approve", "procurement", "purchase_order", "Menyetujui pembelian supplier"),
        ("export", "finance", "report", "Export laporan keuangan bulanan"),
        ("update", "employee", "employee", "Memperbarui jadwal shift karyawan"),
    ]
    for _ in range(35):
        user = random.choice(users)
        action, module, entity_type, description = random.choice(actions)
        created_at = datetime.utcnow() - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
        db.session.add(
            build(
                AuditLog,
                user_id=user.id,
                action=action,
                module=module,
                entity_type=entity_type,
                entity_id=random.randint(1, 90),
                description=description,
                ip_address=f"192.168.10.{random.randint(2, 240)}",
                user_agent="Mozilla/5.0 BurgerPOS Admin",
                created_at=created_at,
            )
        )
    db.session.commit()


def force_low_stock(product_by_name):
    for name, quantity in {
        "Double Cheese Burger": 9,
        "Onion Rings": 8,
        "Cooking Oil": 18,
        "Packaging": 91,
    }.items():
        product = product_by_name.get(name)
        if product:
            product.stock_quantity = quantity
    db.session.commit()


def seed():
    app = create_app(os.getenv("FLASK_ENV", "development"))
    with app.app_context():
        try:
            clear_old_dummy_data()

            branch = create_branch()
            users = create_users_and_employees(branch)
            products, product_by_name = create_products()
            print("[✓] Products seeded")

            vendors = create_suppliers()
            generate_procurements(branch, users, vendors, product_by_name)

            sales = generate_sales(branch, users, product_by_name)
            print("[✓] Sales generated")

            force_low_stock(product_by_name)
            print("[✓] Inventory updated")

            generate_expenses(branch, users)
            print("[✓] Finance synced")

            generate_audit_logs(users)
            print("[✓] Seeder completed")
            print(f"    Users: {len(users)}")
            print(f"    Products + inventory: {len(products)}")
            print(f"    Suppliers: {len(vendors)}")
            print(f"    Sales transactions: {len(sales)}")
            print(f"    Demo login: owner / {DEFAULT_PASSWORD}")
        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    seed()

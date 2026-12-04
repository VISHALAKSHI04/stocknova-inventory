import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Profile
from products.models import Product
from purchases.models import Purchase
from sales.models import Sale, SaleItem
from suppliers.models import Supplier

USERS = [
    ("admin", "Admin@12345", "Admin", "Arun Admin"),
    ("manager", "Manager@12345", "Manager", "Meena Manager"),
    ("staff", "Staff@12345", "Staff", "Sathish Staff"),
]

SUPPLIERS = [
    ("Fresh Farms Traders", "Ravi Kumar", "+91 98400 11111", "orders@freshfarms.example", "12 Market Road, Coimbatore"),
    ("Metro Wholesale Hub", "Anita Das", "+91 98400 22222", "sales@metrohub.example", "45 Anna Salai, Chennai"),
    ("Techline Distributors", "Imran Khan", "+91 98400 33333", "hello@techline.example", "8 Brigade Road, Bengaluru"),
]

# name, code, category, cost, price, qty, min
PRODUCTS = [
    ("Basmati Rice 5kg", "GRO-001", "Groceries", "380", "450", 60, 15),
    ("Sunflower Oil 1L", "GRO-002", "Groceries", "120", "145", 8, 15),
    ("Toor Dal 1kg", "GRO-003", "Groceries", "125", "150", 40, 12),
    ("Full Cream Milk 1L", "DAI-001", "Dairy", "52", "62", 30, 20),
    ("Butter 500g", "DAI-002", "Dairy", "240", "275", 5, 8),
    ("Cold Coffee Can", "BEV-001", "Beverages", "45", "60", 0, 12),
    ("Orange Juice 1L", "BEV-002", "Beverages", "85", "110", 26, 10),
    ("Wireless Mouse", "ELE-001", "Electronics", "420", "599", 14, 5),
    ("USB-C Cable 1m", "ELE-002", "Electronics", "110", "199", 35, 10),
    ("Notebook A4 (200pg)", "STA-001", "Stationery", "55", "85", 70, 20),
    ("Gel Pen Pack (10)", "STA-002", "Stationery", "70", "110", 4, 10),
    ("Hand Wash 250ml", "HOM-001", "Household", "60", "89", 22, 10),
]


class Command(BaseCommand):
    help = "Create demo users, suppliers, products and sample history for StockNova."

    def handle(self, *args, **options):
        for username, password, role, name in USERS:
            user, created = User.objects.get_or_create(
                username=username, defaults={"first_name": name, "email": f"{username}@stocknova.local"}
            )
            if created:
                user.set_password(password)
                user.is_staff = user.is_superuser = role == "Admin"
                user.save()
            Profile.objects.update_or_create(user=user, defaults={"role": role, "status": "Active"})

        suppliers = [
            Supplier.objects.get_or_create(
                name=n, defaults={"contact_person": c, "phone": p, "email": e, "address": a}
            )[0]
            for n, c, p, e, a in SUPPLIERS
        ]
        products = []
        for name, code, cat, cost, price, qty, mn in PRODUCTS:
            product, _ = Product.objects.get_or_create(
                code=code,
                defaults={"name": name, "category": cat, "cost_price": Decimal(cost),
                          "selling_price": Decimal(price), "quantity": qty, "minimum_stock": mn},
            )
            products.append(product)

        if not Purchase.objects.exists():
            manager = User.objects.get(username="manager")
            for i in range(8):
                p = random.choice(products)
                qty = random.randint(10, 40)
                Purchase.objects.create(
                    supplier=random.choice(suppliers), product=p, quantity=qty, unit_cost=p.cost_price,
                    total_cost=qty * p.cost_price, purchase_date=timezone.localdate() - timedelta(days=i), created_by=manager,
                )

        if not Sale.objects.exists():
            staff = User.objects.get(username="staff")
            for i in range(14):
                sale = Sale.objects.create(invoice_no=f"DEMO-{i + 1:04d}", payment_method=random.choice(["Cash", "UPI", "Card"]), sold_by=staff)
                subtotal = Decimal("0")
                for p in random.sample(products, random.randint(1, 3)):
                    qty = random.randint(1, 4)
                    line = qty * p.selling_price
                    SaleItem.objects.create(sale=sale, product=p, product_name=p.name, quantity=qty,
                                            unit_price=p.selling_price, line_total=line)
                    subtotal += line
                sale.subtotal = sale.total_amount = subtotal
                sale.invoice_no = f"SN-DEMO-{sale.pk:04d}"
                sale.save()
                Sale.objects.filter(pk=sale.pk).update(
                    created_at=timezone.now() - timedelta(days=i // 2, hours=random.randint(0, 6))
                )

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("Logins -> admin / Admin@12345 | manager / Manager@12345 | staff / Staff@12345")

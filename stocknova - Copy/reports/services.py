from decimal import Decimal

from django.db.models import F
from django.utils import timezone

from products.models import Product
from purchases.models import Purchase
from sales.models import SaleItem

STOCK_HEADERS = ["Code", "Product", "Category", "Qty", "Min level", "Cost (₹)", "Price (₹)", "Stock value (₹)", "Status"]
STATUS_TEXT = {"ok": "In stock", "low": "Low stock", "out": "Out of stock"}


def _stock_rows(qs):
    rows, units, value = [], 0, Decimal("0")
    for p in qs:
        rows.append([p.code, p.name, p.category, p.quantity, p.minimum_stock, p.cost_price,
                     p.selling_price, p.stock_value, STATUS_TEXT[p.stock_status]])
        units += p.quantity
        value += p.stock_value
    return rows, [("Total units", units), ("Total stock value (₹)", value)]


def build_report(cleaned):
    """Fetch matching records from the database, calculate totals (steps 6.5 - 6.7)."""
    rtype = cleaned["report_type"]
    d1, d2 = cleaned.get("date_from"), cleaned.get("date_to")
    product, supplier, category = cleaned.get("product"), cleaned.get("supplier"), cleaned.get("category")

    parts = []
    if d1:
        parts.append(f"from {d1:%d %b %Y}")
    if d2:
        parts.append(f"to {d2:%d %b %Y}")
    if product:
        parts.append(f"product: {product.name}")
    if supplier and rtype == "purchase":
        parts.append(f"supplier: {supplier.name}")
    if category and rtype in ("stock", "low"):
        parts.append(f"category: {category}")
    subtitle = ", ".join(parts) if parts else "All records"
    subtitle += f" — generated {timezone.localtime():%d %b %Y %H:%M}"

    if rtype in ("stock", "low"):
        qs = Product.objects.all().order_by("category", "name")
        if rtype == "low":
            qs = qs.filter(quantity__lte=F("minimum_stock"))
        if product:
            qs = qs.filter(pk=product.pk)
        if category:
            qs = qs.filter(category=category)
        rows, totals = _stock_rows(qs)
        title = "Low stock report" if rtype == "low" else "Stock report"
        headers = STOCK_HEADERS

    elif rtype == "purchase":
        qs = Purchase.objects.select_related("supplier", "product").order_by("-purchase_date", "-id")
        if d1:
            qs = qs.filter(purchase_date__gte=d1)
        if d2:
            qs = qs.filter(purchase_date__lte=d2)
        if product:
            qs = qs.filter(product=product)
        if supplier:
            qs = qs.filter(supplier=supplier)
        rows, units, amount = [], 0, Decimal("0")
        for p in qs:
            rows.append([f"{p.purchase_date:%d %b %Y}", p.supplier.name, p.product.name, p.quantity, p.unit_cost, p.total_cost])
            units += p.quantity
            amount += p.total_cost
        totals = [("Total quantity", units), ("Total purchase amount (₹)", amount)]
        title, headers = "Purchase report", ["Date", "Supplier", "Product", "Qty", "Unit cost (₹)", "Total (₹)"]

    else:  # sales
        qs = SaleItem.objects.select_related("sale").order_by("-sale__created_at", "-id")
        if d1:
            qs = qs.filter(sale__created_at__date__gte=d1)
        if d2:
            qs = qs.filter(sale__created_at__date__lte=d2)
        if product:
            qs = qs.filter(product=product)
        rows, units, amount = [], 0, Decimal("0")
        for it in qs:
            rows.append([it.sale.invoice_no, f"{timezone.localtime(it.sale.created_at):%d %b %Y %H:%M}",
                         it.product_name, it.quantity, it.unit_price, it.line_total])
            units += it.quantity
            amount += it.line_total
        totals = [("Total quantity sold", units), ("Total sales amount (₹)", amount)]
        title, headers = "Sales report", ["Invoice", "Date", "Product", "Qty", "Unit price (₹)", "Total (₹)"]

    return {"title": title, "subtitle": subtitle, "headers": headers, "rows": rows, "totals": totals}

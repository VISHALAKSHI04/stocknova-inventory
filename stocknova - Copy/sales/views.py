from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.utils import get_role
from core.utils import log_activity
from products.models import Product

from .forms import SaleConfirmForm
from .models import Sale, SaleItem

CENT = Decimal("0.01")


class StockError(Exception):
    pass


def _money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _cart(request):
    return request.session.get("cart", {})


def _cart_items(request):
    cart = _cart(request)
    products = Product.objects.in_bulk([int(pk) for pk in cart])
    items, subtotal = [], Decimal("0")
    for pk, qty in cart.items():
        product = products.get(int(pk))
        if not product:
            continue
        line = product.selling_price * qty
        items.append({"product": product, "qty": qty, "line": line})
        subtotal += line
    return items, subtotal


def _totals(subtotal, discount_percent, gst_percent):
    discount = _money(subtotal * Decimal(discount_percent) / 100)
    taxable = subtotal - discount
    gst = _money(taxable * Decimal(gst_percent) / 100)
    return discount, gst, _money(taxable + gst)


# ------------------------------------------------------------------ sales flow
@login_required
def sale_new(request):
    """5.1-5.3: search and select product (price shown automatically), enter quantity."""
    q = request.GET.get("q", "").strip()
    products = Product.objects.filter(quantity__gt=0)
    if q:
        products = products.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(category__icontains=q))
    items, subtotal = _cart_items(request)
    return render(
        request, "sales/new.html",
        {"products": products[:40], "q": q, "items": items, "subtotal": subtotal},
    )


@login_required
@require_POST
def cart_add(request):
    product = get_object_or_404(Product, pk=request.POST.get("product"))
    try:
        qty = int(request.POST.get("quantity", "0"))
    except ValueError:
        qty = 0
    if qty <= 0:  # must be greater than 0
        messages.error(request, "Quantity must be greater than 0.")
        return redirect("sales:new")
    cart = _cart(request)
    wanted = cart.get(str(product.pk), 0) + qty
    if wanted > product.quantity:  # quantity <= available stock?
        messages.error(request, f"Insufficient stock: only {product.quantity} x {product.name} available.")
    else:
        cart[str(product.pk)] = wanted
        request.session["cart"] = cart
        messages.success(request, f"{qty} x {product.name} added to the bill.")
    return redirect("sales:new")


@login_required
@require_POST
def cart_remove(request, pk):
    cart = _cart(request)
    cart.pop(str(pk), None)
    request.session["cart"] = cart
    return redirect("sales:new")


@login_required
@require_POST
def cart_clear(request):
    request.session["cart"] = {}
    messages.info(request, "Bill cleared.")
    return redirect("sales:new")


@login_required
def sale_confirm(request):
    """5.5 calculate total, 5.6 confirm sale? (NO -> cancel)."""
    items, subtotal = _cart_items(request)
    if not items:
        messages.warning(request, "Add at least one product before confirming.")
        return redirect("sales:new")

    if request.method == "POST":
        if request.POST.get("action") == "cancel":
            request.session["cart"] = {}
            messages.info(request, "Sale cancelled. No stock was changed.")
            return redirect("sales:new")
        form = SaleConfirmForm(request.POST)
        if form.is_valid():
            d = form.cleaned_data
            discount, gst, total = _totals(subtotal, d["discount_percent"], d["gst_percent"])
            try:
                with transaction.atomic():
                    sale = Sale.objects.create(
                        invoice_no=f"TMP-{uuid4().hex[:12]}",
                        customer_name=d["customer_name"], payment_method=d["payment_method"],
                        subtotal=subtotal, discount_percent=d["discount_percent"], discount_amount=discount,
                        gst_percent=d["gst_percent"], gst_amount=gst, total_amount=total, sold_by=request.user,
                    )
                    for it in items:
                        p = it["product"]
                        # stock = stock - sold qty (only if enough stock is still available)
                        updated = Product.objects.filter(pk=p.pk, quantity__gte=it["qty"]).update(
                            quantity=F("quantity") - it["qty"]
                        )
                        if not updated:
                            raise StockError(f"Insufficient stock for {p.name}.")
                        SaleItem.objects.create(
                            sale=sale, product=p, product_name=p.name, quantity=it["qty"],
                            unit_price=p.selling_price, line_total=it["line"],
                        )
                    sale.invoice_no = f"SN-{timezone.localdate():%Y%m%d}-{sale.pk:04d}"
                    sale.save(update_fields=["invoice_no"])
            except StockError as exc:
                messages.error(request, f"{exc} Please review the bill.")
                return redirect("sales:new")

            request.session["cart"] = {}
            log_activity(request.user, f"Sale {sale.invoice_no}: {len(items)} item(s), total {sale.total_amount}")
            messages.success(request, f"Sale {sale.invoice_no} saved. Stock updated.")
            # Alert check: compare stock with minimum level
            for it in items:
                p = Product.objects.get(pk=it["product"].pk)
                if p.quantity <= p.minimum_stock:
                    messages.warning(request, f"Low-stock alert: {p.name} has only {p.quantity} left (minimum {p.minimum_stock}).")
            return redirect("sales:invoice", pk=sale.pk)
    else:
        form = SaleConfirmForm()

    return render(request, "sales/confirm.html", {"form": form, "items": items, "subtotal": subtotal})


@login_required
def sale_list(request):
    q = request.GET.get("q", "").strip()
    sales = Sale.objects.select_related("sold_by").prefetch_related("items")
    if get_role(request.user) == "Staff":
        sales = sales.filter(sold_by=request.user)
    if q:
        sales = sales.filter(Q(invoice_no__icontains=q) | Q(customer_name__icontains=q))
    total = sales.aggregate(v=Sum("total_amount"))["v"] or 0
    return render(request, "sales/list.html", {"sales": sales[:300], "q": q, "total": total})


@login_required
def invoice(request, pk):
    """5.9 generate bill / invoice (print or save as PDF from the browser)."""
    sale = get_object_or_404(Sale.objects.prefetch_related("items"), pk=pk)
    if get_role(request.user) == "Staff" and sale.sold_by_id != request.user.pk:
        messages.error(request, "You can only open your own invoices.")
        return redirect("sales:list")
    return render(request, "sales/invoice.html", {"sale": sale})

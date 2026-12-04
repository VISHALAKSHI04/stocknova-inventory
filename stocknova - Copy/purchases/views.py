from django.contrib import messages
from django.db import transaction
from django.db.models import F, Q, Sum
from django.shortcuts import redirect, render

from accounts.decorators import role_required
from core.utils import log_activity
from products.models import Product
from suppliers.models import Supplier

from .forms import PurchaseForm
from .models import Purchase


@role_required("Manager")
def purchase_list(request):
    q = request.GET.get("q", "").strip()
    supplier = request.GET.get("supplier", "")
    purchases = Purchase.objects.select_related("supplier", "product")
    if q:
        purchases = purchases.filter(Q(product__name__icontains=q) | Q(product__code__icontains=q))
    if supplier.isdigit():
        purchases = purchases.filter(supplier_id=supplier)
    totals = purchases.aggregate(amount=Sum("total_cost"), units=Sum("quantity"))
    return render(
        request,
        "purchases/list.html",
        {"purchases": purchases[:300], "q": q, "supplier": supplier, "totals": totals,
         "suppliers": Supplier.objects.all()},
    )


@role_required("Manager")
def purchase_add(request):
    initial = {}
    if request.GET.get("product", "").isdigit():
        initial["product"] = request.GET["product"]
    if request.GET.get("supplier", "").isdigit():
        initial["supplier"] = request.GET["supplier"]
    form = PurchaseForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            purchase = form.save(commit=False)
            purchase.total_cost = purchase.quantity * purchase.unit_cost  # total = qty x unit cost
            purchase.created_by = request.user
            purchase.save()
            Product.objects.filter(pk=purchase.product_id).update(quantity=F("quantity") + purchase.quantity)
        purchase.product.refresh_from_db()
        log_activity(
            request.user, f"Purchase #{purchase.pk}: +{purchase.quantity} x {purchase.product.name} from {purchase.supplier.name}"
        )
        messages.success(
            request,
            f"Purchase saved. {purchase.product.name} stock updated to {purchase.product.quantity}.",
        )
        return redirect("purchases:list")

    costs = {str(p.pk): str(p.cost_price) for p in Product.objects.all()}
    return render(
        request,
        "purchases/form.html",
        {"form": form, "title": "Record purchase", "subtitle": "Stock increases automatically when saved.",
         "back_url": "purchases:list", "submit_label": "Save purchase", "product_costs": costs,
         "has_suppliers": Supplier.objects.filter(is_active=True).exists()},
    )

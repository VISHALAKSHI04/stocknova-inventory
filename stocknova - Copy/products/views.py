from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from core.utils import log_activity, safe_next

from .forms import ProductForm
from .models import Product


def _categories():
    return Product.objects.order_by("category").values_list("category", flat=True).distinct()


@login_required
def product_list(request):
    """Show product list with live stock status; search + filter."""
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    qs = Product.objects.all()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(category__icontains=q))
    if category:
        qs = qs.filter(category=category)
    if status == "low":
        qs = qs.filter(quantity__gt=0, quantity__lte=F("minimum_stock"))
    elif status == "out":
        qs = qs.filter(quantity__lte=0)
    elif status == "ok":
        qs = qs.filter(quantity__gt=F("minimum_stock"))
    low_total = Product.objects.filter(quantity__lte=F("minimum_stock")).count()
    return render(
        request,
        "products/list.html",
        {"products": qs, "q": q, "category": category, "status": status,
         "categories": _categories(), "low_total": low_total},
    )


@role_required("Manager")
def product_add(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        log_activity(request.user, f"Added product {product.name} ({product.code})")
        messages.success(request, f"{product.name} saved to products.")
        return redirect(safe_next(request, "products:list"))
    return render(
        request,
        "generic_form.html",
        {"form": form, "title": "Add product", "subtitle": "Enter product details. Code must be unique.",
         "back_url": "products:list", "submit_label": "Save product", "categories": _categories(),
         "next": request.GET.get("next", "")},
    )


@role_required("Manager")
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_activity(request.user, f"Updated product {product.name} ({product.code})")
        messages.success(request, "Product updated.")
        return redirect("products:list")
    return render(
        request,
        "generic_form.html",
        {"form": form, "title": f"Edit {product.name}", "subtitle": product.code,
         "back_url": "products:list", "submit_label": "Update product", "categories": _categories()},
    )


@role_required("Manager")
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    try:
        product.delete()
    except ProtectedError:
        messages.error(request, f"{name} has purchase / sales history and cannot be deleted.")
    else:
        log_activity(request.user, f"Deleted product {name}")
        messages.success(request, f"{name} deleted.")
    return redirect("products:list")

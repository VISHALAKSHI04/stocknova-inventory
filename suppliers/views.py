from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from core.utils import log_activity, safe_next

from .forms import SupplierForm
from .models import Supplier


@role_required("Manager")
def supplier_list(request):
    q = request.GET.get("q", "").strip()
    suppliers = Supplier.objects.annotate(purchase_count=Count("purchases"))
    if q:
        suppliers = suppliers.filter(
            Q(name__icontains=q) | Q(contact_person__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q)
        )
    return render(request, "suppliers/list.html", {"suppliers": suppliers, "q": q})


@role_required("Manager")
def supplier_add(request):
    form = SupplierForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        supplier = form.save()
        log_activity(request.user, f"Added supplier {supplier.name}")
        messages.success(request, f"{supplier.name} saved to suppliers.")
        return redirect(safe_next(request, "suppliers:list"))
    return render(
        request,
        "generic_form.html",
        {"form": form, "title": "Add supplier", "subtitle": "Name, contact person, phone, e-mail and address.",
         "back_url": "suppliers:list", "submit_label": "Save supplier", "next": request.GET.get("next", "")},
    )


@role_required("Manager")
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    form = SupplierForm(request.POST or None, instance=supplier)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_activity(request.user, f"Updated supplier {supplier.name}")
        messages.success(request, "Supplier updated.")
        return redirect("suppliers:list")
    return render(
        request,
        "generic_form.html",
        {"form": form, "title": f"Edit {supplier.name}", "subtitle": "Update supplier details.",
         "back_url": "suppliers:list", "submit_label": "Update supplier"},
    )


@role_required("Manager")
def supplier_detail(request, pk):
    """Supplier-wise purchase history (step 3.7)."""
    supplier = get_object_or_404(Supplier, pk=pk)
    purchases = supplier.purchases.select_related("product").order_by("-purchase_date", "-id")
    totals = purchases.aggregate(amount=Sum("total_cost"), units=Sum("quantity"))
    return render(request, "suppliers/detail.html", {"supplier": supplier, "purchases": purchases, "totals": totals})


@role_required("Manager")
@require_POST
def supplier_delete(request, pk):
    """Linked to purchases? YES -> block delete and deactivate; NO -> delete."""
    supplier = get_object_or_404(Supplier, pk=pk)
    if supplier.purchases.exists():
        supplier.is_active = False
        supplier.save(update_fields=["is_active"])
        log_activity(request.user, f"Deactivated supplier {supplier.name} (has purchases)")
        messages.warning(request, f"{supplier.name} has purchase history, so it was deactivated instead of deleted.")
    else:
        name = supplier.name
        supplier.delete()
        log_activity(request.user, f"Deleted supplier {name}")
        messages.success(request, f"{name} deleted.")
    return redirect("suppliers:list")

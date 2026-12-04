from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import render
from django.utils import timezone

from accounts.models import Profile
from accounts.utils import get_role
from products.models import Product
from purchases.models import Purchase
from sales.models import Sale
from suppliers.models import Supplier

from .models import ActivityLog

MONEY = DecimalField(max_digits=14, decimal_places=2)


def home(request):
    """Open website / home page: system introduction and navigation."""
    return render(request, "home.html")


@login_required
def dashboard(request):
    """Identify user role -> Admin / Manager / Staff dashboard."""
    role = get_role(request.user)
    today = timezone.localdate()
    products = Product.objects.all()
    low_qs = products.filter(quantity__lte=F("minimum_stock")).order_by("quantity", "name")

    ctx = {
        "role": role,
        "low_products": low_qs[:8],
        "total_products": products.count(),
        "stock_units": products.aggregate(v=Sum("quantity"))["v"] or 0,
    }

    if role == "Staff":
        mine = Sale.objects.filter(sold_by=request.user)
        today_mine = mine.filter(created_at__date=today)
        ctx.update(
            my_sales_today=today_mine.count(),
            my_total_today=today_mine.aggregate(v=Sum("total_amount"))["v"] or Decimal("0"),
            recent_sales=mine.order_by("-created_at")[:6],
            available_products=products.filter(quantity__gt=0).order_by("name")[:8],
        )
        return render(request, "dashboard.html", ctx)

    # Admin + Manager
    stock_value = products.aggregate(
        v=Sum(ExpressionWrapper(F("quantity") * F("cost_price"), output_field=MONEY))
    )["v"] or Decimal("0")
    sales_today = Sale.objects.filter(created_at__date=today).aggregate(v=Sum("total_amount"), n=Count("id"))
    purchases_today = Purchase.objects.filter(purchase_date=today).aggregate(v=Sum("total_cost"))

    start = today - timedelta(days=6)
    sales_by_day = {
        r["d"]: r["t"]
        for r in Sale.objects.filter(created_at__date__gte=start)
        .annotate(d=TruncDate("created_at"))
        .values("d")
        .annotate(t=Sum("total_amount"))
        .order_by()
    }
    purchases_by_day = {
        r["purchase_date"]: r["t"]
        for r in Purchase.objects.filter(purchase_date__gte=start)
        .values("purchase_date")
        .annotate(t=Sum("total_cost"))
        .order_by()
    }
    days = [start + timedelta(days=i) for i in range(7)]
    cats = products.values("category").annotate(c=Count("id")).order_by("-c")[:8]

    ctx.update(
        stock_value=stock_value,
        total_suppliers=Supplier.objects.filter(is_active=True).count(),
        sales_today=sales_today["v"] or Decimal("0"),
        sales_count_today=sales_today["n"] or 0,
        purchases_today=purchases_today["v"] or Decimal("0"),
        recent_sales=Sale.objects.select_related("sold_by").order_by("-created_at")[:6],
        recent_purchases=Purchase.objects.select_related("product", "supplier").order_by("-created_at")[:6],
        chart={
            "labels": [d.strftime("%d %b") for d in days],
            "sales": [float(sales_by_day.get(d, 0)) for d in days],
            "purchases": [float(purchases_by_day.get(d, 0)) for d in days],
            "cat_labels": [c["category"] for c in cats],
            "cat_values": [c["c"] for c in cats],
        },
    )

    if role == "Admin":
        ctx.update(
            active_users=User.objects.filter(is_active=True).count(),
            pending_users=Profile.objects.filter(status="Pending").select_related("user")[:5],
            recent_activity=ActivityLog.objects.all()[:7],
        )
    return render(request, "dashboard.html", ctx)

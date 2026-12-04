from django.db.models import F


def app_globals(request):
    ctx = {"APP_NAME": "StockNova"}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        from accounts.models import Profile
        from accounts.utils import get_role
        from products.models import Product

        role = get_role(user)
        ctx["role"] = role
        ctx["is_admin"] = role == "Admin"
        ctx["can_manage"] = role in ("Admin", "Manager")
        ctx["low_stock_count"] = Product.objects.filter(quantity__lte=F("minimum_stock")).count()  # alert check
        if role == "Admin":
            ctx["pending_count"] = Profile.objects.filter(status="Pending").count()
    return ctx

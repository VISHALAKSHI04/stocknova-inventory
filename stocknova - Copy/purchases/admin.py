from django.contrib import admin

from .models import Purchase


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ("id", "supplier", "product", "quantity", "unit_cost", "total_cost", "purchase_date")
    list_filter = ("supplier",)

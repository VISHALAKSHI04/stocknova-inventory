from django.contrib import admin

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "category", "quantity", "minimum_stock", "selling_price")
    search_fields = ("name", "code", "category")
    list_filter = ("category",)

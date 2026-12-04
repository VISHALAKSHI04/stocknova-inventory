from django.urls import path

from . import views

app_name = "sales"

urlpatterns = [
    path("", views.sale_list, name="list"),
    path("new/", views.sale_new, name="new"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("cart/clear/", views.cart_clear, name="cart_clear"),
    path("confirm/", views.sale_confirm, name="confirm"),
    path("<int:pk>/invoice/", views.invoice, name="invoice"),
]

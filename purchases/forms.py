from django import forms
from django.utils import timezone

from core.forms import BootstrapMixin
from products.models import Product
from suppliers.models import Supplier

from .models import Purchase


class PurchaseForm(BootstrapMixin, forms.ModelForm):
    purchase_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), initial=timezone.localdate
    )

    class Meta:
        model = Purchase
        fields = ["supplier", "product", "quantity", "unit_cost", "purchase_date"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["supplier"].queryset = Supplier.objects.filter(is_active=True)
        self.fields["product"].queryset = Product.objects.all()
        self.fields["quantity"].widget.attrs["min"] = 1

    def clean_quantity(self):
        qty = self.cleaned_data["quantity"]
        if qty < 1:
            raise forms.ValidationError("Quantity must be at least 1.")
        return qty

    def clean_unit_cost(self):
        cost = self.cleaned_data["unit_cost"]
        if cost <= 0:
            raise forms.ValidationError("Unit cost must be greater than 0.")
        return cost

    def clean_purchase_date(self):
        d = self.cleaned_data["purchase_date"]
        if d > timezone.localdate():
            raise forms.ValidationError("Purchase date cannot be in the future.")
        return d

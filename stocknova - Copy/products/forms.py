from django import forms

from core.forms import BootstrapMixin

from .models import Product


class ProductForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "code", "category", "cost_price", "selling_price", "quantity", "minimum_stock", "image"]
        widgets = {"category": forms.TextInput(attrs={"list": "category-list", "autocomplete": "off"})}

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean_code(self):
        code = self.cleaned_data["code"].strip().upper()
        clash = Product.objects.filter(code__iexact=code).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("A product with this code already exists.")
        return code

    def clean_category(self):
        return self.cleaned_data["category"].strip().title()

    def clean_cost_price(self):
        v = self.cleaned_data["cost_price"]
        if v < 0:
            raise forms.ValidationError("Price cannot be negative.")
        return v

    def clean_selling_price(self):
        v = self.cleaned_data["selling_price"]
        if v <= 0:
            raise forms.ValidationError("Selling price must be greater than 0.")
        return v

    def clean_quantity(self):
        v = self.cleaned_data["quantity"]
        if v < 0:
            raise forms.ValidationError("Quantity cannot be negative.")
        return v

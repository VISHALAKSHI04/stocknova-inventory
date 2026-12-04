from django import forms

from core.forms import BootstrapMixin

from .models import Sale


class SaleConfirmForm(BootstrapMixin, forms.Form):
    customer_name = forms.CharField(max_length=120, required=False, initial="Walk-in Customer")
    payment_method = forms.ChoiceField(choices=Sale.PAYMENT_CHOICES)
    discount_percent = forms.DecimalField(
        label="Discount %", min_value=0, max_value=100, decimal_places=2, max_digits=5, initial=0, required=False
    )
    gst_percent = forms.DecimalField(
        label="GST %", min_value=0, max_value=28, decimal_places=2, max_digits=5, initial=0, required=False
    )

    def clean_customer_name(self):
        return self.cleaned_data.get("customer_name", "").strip() or "Walk-in Customer"

    def clean_discount_percent(self):
        return self.cleaned_data.get("discount_percent") or 0

    def clean_gst_percent(self):
        return self.cleaned_data.get("gst_percent") or 0

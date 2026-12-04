from django import forms

from core.forms import BootstrapMixin
from products.models import Product
from suppliers.models import Supplier

REPORT_TYPES = [
    ("stock", "Stock report"),
    ("purchase", "Purchase report"),
    ("sales", "Sales report"),
    ("low", "Low stock report"),
]


class ReportFilterForm(BootstrapMixin, forms.Form):
    report_type = forms.ChoiceField(choices=REPORT_TYPES, label="Report type")
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    product = forms.ModelChoiceField(queryset=Product.objects.none(), required=False, empty_label="All products")
    supplier = forms.ModelChoiceField(queryset=Supplier.objects.none(), required=False, empty_label="All suppliers")
    category = forms.ChoiceField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.all()
        self.fields["supplier"].queryset = Supplier.objects.all()
        cats = Product.objects.order_by("category").values_list("category", flat=True).distinct()
        self.fields["category"].choices = [("", "All categories")] + [(c, c) for c in cats]

    def clean(self):
        data = super().clean()
        d1, d2 = data.get("date_from"), data.get("date_to")
        if d1 and d2 and d1 > d2:
            self.add_error("date_to", "End date must be on or after the start date.")
        return data

import re

from django import forms

from core.forms import BootstrapMixin

from .models import Supplier


class SupplierForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ["name", "contact_person", "phone", "email", "address", "is_active"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if Supplier.objects.filter(name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("A supplier with this name already exists.")
        return name

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"[+\d][\d\s\-]{6,18}", phone):
            raise forms.ValidationError("Enter a valid phone number (digits, spaces, + or -).")
        return phone

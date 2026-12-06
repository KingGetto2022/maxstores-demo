from django import forms
from .models import Product, Sale, Expense, Branch, Catalog

class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values(): field.widget.attrs["class"] = "form-control"

class ProductForm(StyledModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["quantity"].disabled = True
            self.fields["quantity"].help_text = "For existing products, update stock under Branch stock so each shop stays accurate."
    class Meta:
        model = Product
        fields = ["name", "sku", "catalog", "category", "description", "selling_price", "cost_price", "quantity", "low_stock_level", "location_label"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

class CatalogForm(StyledModelForm):
    class Meta:
        model = Catalog
        fields = ["name", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True
class MultipleFileField(forms.FileField):
    widget = MultipleFileInput
    def clean(self, data, initial=None):
        clean = super().clean
        if isinstance(data, (list, tuple)): return [clean(d, initial) for d in data]
        return [clean(data, initial)] if data else []
class ProductImageUploadForm(forms.Form):
    images = MultipleFileField(required=False, widget=MultipleFileInput(attrs={"multiple": True, "class": "form-control"}), help_text="Upload up to five product photos.")

class SaleForm(StyledModelForm):
    class Meta:
        model = Sale
        fields = ["product", "branch", "quantity", "unit_price", "customer_name", "reference", "channel", "date", "notes"]
        widgets = {"date": forms.DateTimeInput(attrs={"type":"datetime-local"})}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True).order_by("name")
        self.fields["branch"].queryset = Branch.objects.filter(is_active=True)
        self.fields["branch"].required = True
        self.fields["date"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]

class ExpenseForm(StyledModelForm):
    class Meta:
        model = Expense
        fields = ["title", "category", "amount", "date", "notes"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import Branch

class SignupForm(forms.Form):
    full_name = forms.CharField(max_length=160, label="Full names", widget=forms.TextInput(attrs={"class":"form-control"}))
    phone = forms.CharField(max_length=40, label="Phone number", widget=forms.TextInput(attrs={"class":"form-control"}))
    location = forms.CharField(max_length=180, label="Your location", widget=forms.TextInput(attrs={"class":"form-control"}))
    email = forms.EmailField(max_length=150, widget=forms.EmailInput(attrs={"class":"form-control"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control"}), validators=[validate_password])
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control"}))
    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username__iexact=email).exists(): raise forms.ValidationError("An account with this email already exists.")
        return email
    def clean(self):
        data = super().clean()
        if data.get("password") and data.get("confirm_password") and data["password"] != data["confirm_password"]: self.add_error("confirm_password", "Passwords do not match.")
        return data

class CheckoutForm(forms.Form):
    full_name = forms.CharField(max_length=160, label="Full names", widget=forms.TextInput(attrs={"class":"form-control"}))
    phone = forms.CharField(max_length=40, label="Cell number", widget=forms.TextInput(attrs={"class":"form-control"}))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={"class":"form-control"}))
    delivery_method = forms.ChoiceField(choices=[("Collection", "Collect from store"), ("Delivery", "Delivery")], widget=forms.Select(attrs={"class":"form-control"}))
    collection_branch = forms.ModelChoiceField(queryset=Branch.objects.none(), required=True, empty_label="Choose a branch", label="Fulfilment / collection branch", widget=forms.Select(attrs={"class":"form-control"}))
    delivery_address = forms.CharField(required=False, label="Delivery location / address", widget=forms.Textarea(attrs={"class":"form-control", "rows":2}))
    item_description = forms.CharField(required=False, max_length=255, label="Item details (size, colour, etc.)", widget=forms.TextInput(attrs={"class":"form-control"}))
    customer_notes = forms.CharField(required=False, label="Additional instructions", widget=forms.Textarea(attrs={"class":"form-control", "rows":2}))
    payment_proof = forms.ImageField(required=True, label="Mobile money proof of payment", widget=forms.ClearableFileInput(attrs={"class":"form-control", "accept":"image/*"}))
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs); self.fields["collection_branch"].queryset = Branch.objects.filter(is_active=True)
    def clean_payment_proof(self):
        upload = self.cleaned_data["payment_proof"]
        if upload.size > 8 * 1024 * 1024:
            raise forms.ValidationError("The payment screenshot must be 8 MB or smaller.")
        return upload
    def clean(self):
        data = super().clean()
        if data.get("delivery_method") == "Delivery" and not data.get("delivery_address", "").strip(): self.add_error("delivery_address", "Enter your delivery location.")
        if not data.get("collection_branch"): self.add_error("collection_branch", "Choose the branch that will fulfil your order.")
        return data

class RestockAlertForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class":"form-control", "placeholder":"Your email address"}))

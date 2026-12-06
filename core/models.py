from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal

class Branch(models.Model):
    name = models.CharField(max_length=80, unique=True)
    city = models.CharField(max_length=80)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["city", "name"]

    def __str__(self):
        return f"{self.name} — {self.city}"


class Catalog(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["name"]
    def __str__(self): return self.name

class Product(models.Model):
    CATEGORY_CHOICES = [
        ("Women", "Women's clothing"), ("Men", "Men's clothing"),
        ("Children", "Children's clothing"), ("Bedding", "Blankets & bedding"),
        ("Appliances", "Household appliances"), ("Kitchen", "Kitchenware"),
        ("Household", "Other household items"), ("Other", "Other"),
    ]
    name = models.CharField(max_length=160)
    catalog = models.ForeignKey(Catalog, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    description = models.TextField(blank=True, help_text="Size, use, material, value and other product details")
    location_label = models.CharField(max_length=120, blank=True, default="All shops")
    is_active = models.BooleanField(default=True)
    sku = models.CharField(max_length=40, unique=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(default=0)
    low_stock_level = models.PositiveIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    @property
    def stock_value(self):
        return self.cost_price * self.quantity

    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_level

    def __str__(self):
        return f"{self.name} ({self.sku})"

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/%Y/%m/")
    alt_text = models.CharField(max_length=160, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"Image for {self.product.name}"


class BranchStock(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="stock")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="branch_stock")
    quantity = models.PositiveIntegerField(default=0)
    low_stock_level = models.PositiveIntegerField(default=5)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["branch", "product"], name="unique_branch_product_stock")]
        ordering = ["branch__city", "product__name"]

    def __str__(self):
        return f"{self.branch}: {self.product} ({self.quantity})"


class Sale(models.Model):
    CHANNEL_CHOICES = [("ONLINE", "Online order"), ("IN_STORE", "In-store / manual sale")]
    channel = models.CharField(max_length=12, choices=CHANNEL_CHOICES, default="IN_STORE")
    notes = models.CharField(max_length=255, blank=True)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="sales")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateTimeField(default=timezone.now)
    customer_name = models.CharField(max_length=120, blank=True)
    reference = models.CharField(max_length=40, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="sales")

    @property
    def total(self):
        return self.quantity * self.unit_price

    @property
    def cost_total(self):
        return self.quantity * self.product.cost_price

    @property
    def gross_profit(self):
        return self.total - self.cost_total

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

class Expense(models.Model):
    CATEGORY_CHOICES = [
        ("Transport", "Transport"), ("Rent", "Rent"), ("Utilities", "Utilities"),
        ("Salaries", "Salaries"), ("Packaging", "Packaging"),
        ("Marketing", "Marketing"), ("Other", "Other"),
    ]
    title = models.CharField(max_length=160)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.localdate)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.title

class CustomerOrder(models.Model):
    STATUS_CHOICES = [("PENDING", "Pending"), ("SORTED", "Sorted / prepared"), ("CONFIRMED", "Confirmed"), ("PROCESSING", "Processing"), ("READY", "Ready for collection"), ("COMPLETED", "Completed"), ("CANCELLED", "Cancelled")]
    user = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="maxstores_orders")
    reference = models.CharField(max_length=24, unique=True)
    full_name = models.CharField(max_length=160)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40)
    delivery_address = models.TextField(blank=True)
    delivery_method = models.CharField(max_length=30, default="Collection")
    collection_branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    payment_proof = models.ImageField(upload_to="payment_proofs/%Y/%m/", null=True, blank=True)
    payment_reviewed = models.BooleanField(default=False)
    customer_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def total(self):
        return sum((item.line_total for item in self.items.all()), Decimal("0.00"))

    def __str__(self):
        return self.reference

class OrderItem(models.Model):
    order = models.ForeignKey(CustomerOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    product_name = models.CharField(max_length=160)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    item_description = models.CharField(max_length=255, blank=True)

    @property
    def line_total(self):
        return self.quantity * self.unit_price

class RestockAlert(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="restock_alerts")
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)
    notified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["product", "email"], name="unique_restock_alert_email")]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.email} — {self.product.name}"


class CustomerProfile(models.Model):
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="maxstores_profile")
    phone = models.CharField(max_length=40)
    location = models.CharField(max_length=180)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.user.get_full_name() or self.user.username

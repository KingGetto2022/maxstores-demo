from django.contrib import admin
from .models import Product, ProductImage, Branch, BranchStock, Sale, Expense, CustomerOrder, OrderItem, RestockAlert, Catalog, CustomerProfile

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    max_num = 5

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "quantity", "cost_price", "selling_price", "is_active")
    search_fields = ("name", "sku")
    list_filter = ("category",)
    inlines = [ProductImageInline]

@admin.register(Catalog)
class CatalogAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)

@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "location", "created_at")
    search_fields = ("user__email", "phone", "location")

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("product", "quantity", "unit_price", "date", "customer_name", "channel", "branch")
    date_hierarchy = "date"

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "amount", "date")
    list_filter = ("category",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "quantity", "unit_price")

@admin.register(CustomerOrder)
class CustomerOrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "full_name", "phone", "email", "collection_branch", "status", "payment_reviewed", "created_at")
    list_filter = ("status", "delivery_method", "collection_branch", "created_at")
    search_fields = ("reference", "full_name", "email", "phone")
    readonly_fields = ("reference", "created_at")
    inlines = [OrderItemInline]

@admin.register(RestockAlert)
class RestockAlertAdmin(admin.ModelAdmin):
    list_display = ("product", "email", "created_at", "notified_at")
    list_filter = ("notified_at", "created_at")
    search_fields = ("product__name", "email")

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "phone", "is_active")
    list_filter = ("city", "is_active")
    search_fields = ("name", "city", "address")

@admin.register(BranchStock)
class BranchStockAdmin(admin.ModelAdmin):
    list_display = ("branch", "product", "quantity", "low_stock_level", "updated_at")
    list_filter = ("branch",)
    search_fields = ("product__name", "product__sku", "branch__city")

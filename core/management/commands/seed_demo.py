from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from core.models import Product, Sale, Expense, Branch, BranchStock, Catalog
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = "Load illustrative Maxs Stores demonstration data"

    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(username="maxadmin", defaults={"email":"admin@maxstores.local", "is_staff":True, "is_superuser":True})
        if created: admin.set_password("MaxStoresDemo2026!"); admin.save()
        else:
            admin.is_staff = True; admin.is_superuser = True; admin.save(update_fields=["is_staff", "is_superuser"])
        catalog_map = {name: Catalog.objects.get_or_create(name=name)[0] for name in ["Men's Clothing", "Women's Clothing", "Children's Clothing", "Kitchen & Home", "Bedding & Household"]}
        branches = [
            Branch.objects.get_or_create(name="Lusaka Store", city="Lusaka")[0],
            Branch.objects.get_or_create(name="Ndola Store", city="Ndola")[0],
            Branch.objects.get_or_create(name="Luanshya Store", city="Luanshya")[0],
        ]
        if Product.objects.exists():
            for product in Product.objects.all():
                if not product.branch_stock.exists():
                    remaining = product.quantity
                    allocations = [remaining // 3, remaining // 3, remaining - 2 * (remaining // 3)]
                    for branch, qty in zip(branches, allocations):
                        BranchStock.objects.get_or_create(branch=branch, product=product, defaults={"quantity": qty, "low_stock_level": product.low_stock_level})
                else:
                    for branch in branches:
                        BranchStock.objects.get_or_create(branch=branch, product=product, defaults={"quantity": 0, "low_stock_level": product.low_stock_level})
            self.stdout.write(self.style.WARNING("Products already exist; branch locations and missing stock records were checked without duplicating products."))
            if created: self.stdout.write(self.style.WARNING("Demo admin login: username maxadmin | password MaxStoresDemo2026! — change this before any live deployment."))
            else: self.stdout.write(self.style.WARNING("Existing maxadmin account retained; its password was not reset."))
            return
        sample = [
            ("Ladies Summer Dress","WOM-001","Women",95,180,18,5),
            ("Men's Casual Shirt","MEN-001","Men",110,220,14,4),
            ("Children's Tracksuit","KID-001","Children",130,250,9,3),
            ("King Size Blanket","BED-001","Bedding",160,280,4,5),
            ("2L Blender","APP-001","Appliances",320,480,7,2),
            ("Non-stick Cooking Pot","KIT-001","Kitchen",145,250,22,5),
            ("Hair Dryer","APP-002","Appliances",190,320,3,4),
            ("Frying Pan Set","KIT-002","Kitchen",210,350,11,4),
            ("Men's Jeans","MEN-002","Men",180,300,16,5),
            ("Women's Handbag","WOM-002","Women",140,260,2,4),
        ]
        products = []
        for name, sku, cat, cost, price, qty, low in sample:
            catalog_name = {"Women":"Women's Clothing", "Men":"Men's Clothing", "Children":"Children's Clothing", "Kitchen":"Kitchen & Home", "Appliances":"Kitchen & Home", "Bedding":"Bedding & Household"}.get(cat, "Kitchen & Home")
            products.append(Product.objects.create(name=name, sku=sku, category=cat, catalog=catalog_map[catalog_name], cost_price=cost, selling_price=price, quantity=qty, low_stock_level=low))
        for product in products:
            remaining = product.quantity
            allocations = [remaining // 3, remaining // 3, remaining - 2 * (remaining // 3)]
            for branch, qty in zip(branches, allocations):
                BranchStock.objects.get_or_create(branch=branch, product=product, defaults={"quantity": qty, "low_stock_level": product.low_stock_level})
        today = timezone.localdate()
        for i, p in enumerate(products):
            if i % 2 == 0:
                Sale.objects.create(product=p, quantity=1, unit_price=p.selling_price, customer_name="Walk-in customer", date=timezone.now()-timedelta(days=i))
        Expense.objects.create(title="Local deliveries", category="Transport", amount=Decimal("450.00"), date=today)
        Expense.objects.create(title="Shop utilities", category="Utilities", amount=Decimal("280.00"), date=today)
        Expense.objects.create(title="Packaging materials", category="Packaging", amount=Decimal("160.00"), date=today-timedelta(days=2))
        self.stdout.write(self.style.SUCCESS("Demo data created successfully."))
        if created: self.stdout.write(self.style.WARNING("Demo admin login: username maxadmin | password MaxStoresDemo2026! — change this before any live deployment."))
        else: self.stdout.write(self.style.WARNING("Existing maxadmin account retained; its password was not reset."))

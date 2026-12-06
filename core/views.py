from datetime import date, timedelta
from decimal import Decimal
from PIL import Image, UnidentifiedImageError
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.db.models import Sum, F, Count
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .models import Product, Sale, Expense, Branch, BranchStock, ProductImage, Catalog, CustomerProfile
from .forms import ProductForm, SaleForm, ExpenseForm, ProductImageUploadForm, CatalogForm

def money(value):
    return value or Decimal("0.00")

def staff_required(view):
    return login_required(user_passes_test(lambda u: u.is_staff)(view))


def validate_product_uploads(uploads):
    if len(uploads) > 5: return "A product can have a maximum of five images."
    for upload in uploads:
        if upload.size > 5 * 1024 * 1024: return "Each product image must be 5 MB or smaller."
        try:
            image = Image.open(upload); image.verify(); upload.seek(0)
        except (UnidentifiedImageError, OSError, ValueError):
            return "Upload valid image files only."
    return ""

@staff_required
def dashboard(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)
    sales = Sale.objects.filter(date__date__gte=month_start, date__date__lte=today)
    revenue = sum((s.total for s in sales), Decimal("0.00"))
    cost = sum((s.cost_total for s in sales), Decimal("0.00"))
    expenses = money(Expense.objects.filter(date__gte=month_start, date__lte=today).aggregate(v=Sum("amount"))["v"])
    low_stock = Product.objects.filter(is_active=True, quantity__lte=F("low_stock_level")).order_by("quantity")[:6]
    top_products = (Sale.objects.values("product__name").annotate(units=Sum("quantity"), revenue=Sum(F("quantity")*F("unit_price"))).order_by("-units")[:5])
    recent_sales = Sale.objects.select_related("product").order_by("-date")[:6]
    # Last seven calendar days, including today.
    labels, daily_values = [], []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        labels.append(day.strftime("%a"))
        amount = sum((s.total for s in Sale.objects.filter(date__date=day)), Decimal("0.00"))
        daily_values.append(float(amount))
    from django.contrib.auth.models import User
    from .models import CustomerOrder
    context = {
        "active": "dashboard", "today": today, "product_count": Product.objects.filter(is_active=True).count(),
        "pending_orders": CustomerOrder.objects.filter(status="PENDING").count(),
        "pending_proofs": CustomerOrder.objects.filter(status="PENDING", payment_reviewed=False).count(),
        "customer_count": User.objects.filter(is_staff=False, is_superuser=False, maxstores_profile__isnull=False).count(),
        "stock_units": Product.objects.filter(is_active=True).aggregate(v=Sum("quantity"))["v"] or 0,
        "revenue": revenue, "gross_profit": revenue-cost, "expenses": expenses,
        "net_profit": revenue-cost-expenses, "low_stock": low_stock,
        "top_products": top_products, "recent_sales": recent_sales,
        "chart_labels": labels, "chart_values": daily_values,
    }
    return render(request, "core/dashboard.html", context)

@staff_required
def products(request):
    q = request.GET.get("q", "").strip()
    items = Product.objects.filter(is_active=True)
    if q:
        items = items.filter(name__icontains=q) | items.filter(sku__icontains=q)
    return render(request, "core/products.html", {"active":"products", "products":items.prefetch_related("images"), "q":q, "branches":Branch.objects.filter(is_active=True)})

@staff_required
def product_add(request):
    form = ProductForm(request.POST or None)
    uploads = request.FILES.getlist("images")
    if request.method == "POST" and form.is_valid():
        upload_error = validate_product_uploads(uploads)
        if upload_error:
            form.add_error(None, upload_error)
        else:
            product = form.save()
            branches = list(Branch.objects.filter(is_active=True))
            chosen = [b for b in branches if b.city.lower() in (product.location_label or "").lower() or b.name.lower() in (product.location_label or "").lower()]
            if not chosen: chosen = branches
            if chosen:
                base, extra = divmod(product.quantity, len(chosen))
                allocations = {b.pk: (base + (1 if i < extra else 0)) for i, b in enumerate(chosen)}
                for branch in branches:
                    BranchStock.objects.update_or_create(branch=branch, product=product, defaults={"quantity":allocations.get(branch.pk, 0), "low_stock_level":product.low_stock_level})
            for image in uploads:
                ProductImage.objects.create(product=product, image=image, alt_text=product.name)
            messages.success(request, "Product added and its opening quantity allocated to the selected shop(s). You can adjust each branch under Branch stock.")
            return redirect("products")
    return render(request, "core/form.html", {"active":"products", "form":form, "heading":"Add product", "back":"products"})

@staff_required
def product_edit(request, pk):
    item = get_object_or_404(Product, pk=pk, is_active=True)
    form = ProductForm(request.POST or None, instance=item)
    uploads = request.FILES.getlist("images")
    if request.method == "POST" and form.is_valid():
        upload_error = validate_product_uploads(uploads)
        if uploads and item.images.count() + len(uploads) > 5:
            form.add_error(None, "A product can have a maximum of five images in total.")
        elif upload_error:
            form.add_error(None, upload_error)
        else:
            form.save()
            for image in uploads:
                ProductImage.objects.create(product=item, image=image, alt_text=item.name)
            messages.success(request, "Product updated.")
            return redirect("products")
    return render(request, "core/form.html", {"active":"products", "form":form, "heading":"Edit product", "back":"products", "product":item})

@staff_required
def product_delete(request, pk):
    if request.method == "POST":
        item = get_object_or_404(Product, pk=pk); item.is_active = False; item.save(update_fields=["is_active"]); messages.success(request, "Product removed from the active catalogue. Past sales and orders are preserved.")
    return redirect("products")

@staff_required
def sales(request):
    ranked = Product.objects.filter(is_active=True).annotate(units=Sum("sales__quantity")).order_by("-units", "name")
    return render(request, "core/sales.html", {"active":"sales", "sales":Sale.objects.select_related("product", "branch").order_by("-date")[:100], "best_sellers":ranked[:5], "slow_sellers":ranked.order_by("units", "name")[:5]})

@staff_required
def sale_add(request):
    form = SaleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            sale = form.save(commit=False)
            product = Product.objects.select_for_update().get(pk=sale.product_id)
            branch_stock = None
            if sale.branch_id:
                branch_stock = BranchStock.objects.select_for_update().filter(branch=sale.branch, product=product).first()
            available = (branch_stock.quantity if branch_stock else 0) if sale.branch_id else product.quantity
            if sale.quantity > available:
                form.add_error("quantity", f"Only {available} units are currently available at the selected location.")
            else:
                sale.product = product
                sale.save()
                product.quantity -= sale.quantity
                product.save(update_fields=["quantity"])
                if branch_stock:
                    branch_stock.quantity -= sale.quantity
                    branch_stock.save(update_fields=["quantity", "updated_at"])
                messages.success(request, "Sale recorded and inventory updated automatically.")
                return redirect("sales")
    return render(request, "core/form.html", {"active":"sales", "form":form, "heading":"Record a sale", "back":"sales"})

@staff_required
def expenses(request):
    return render(request, "core/expenses.html", {"active":"expenses", "expenses":Expense.objects.all()[:100]})

@staff_required
def expense_add(request):
    form = ExpenseForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Expense recorded.")
        return redirect("expenses")
    return render(request, "core/form.html", {"active":"expenses", "form":form, "heading":"Add expense", "back":"expenses"})

@staff_required
def reports(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)
    sales = Sale.objects.filter(date__date__gte=month_start)
    revenue = sum((s.total for s in sales), Decimal("0.00"))
    cogs = sum((s.cost_total for s in sales), Decimal("0.00"))
    expenses_total = money(Expense.objects.filter(date__gte=month_start).aggregate(v=Sum("amount"))["v"])
    best = Sale.objects.values("product__name").annotate(units=Sum("quantity"), turnover=Sum(F("quantity")*F("unit_price"))).order_by("-turnover")[:10]
    return render(request, "core/reports.html", {"active":"reports", "revenue":revenue, "cogs":cogs, "gross":revenue-cogs, "expenses_total":expenses_total, "net":revenue-cogs-expenses_total, "best":best, "month_start":month_start})

# Customer storefront: account creation is optional; checkout also supports guests.
import uuid
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.http import HttpResponseBadRequest
from .models import CustomerOrder, OrderItem, RestockAlert
from .storefront_forms import SignupForm, CheckoutForm, RestockAlertForm
from PIL import Image, UnidentifiedImageError

def shop(request):
    items = Product.objects.filter(is_active=True)
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    catalog_id = request.GET.get("catalog", "")
    availability = request.GET.get("availability", "")
    if q:
        items = items.filter(name__icontains=q) | items.filter(sku__icontains=q)
    if category:
        items = items.filter(category=category)
    if catalog_id:
        items = items.filter(catalog_id=catalog_id)
    if availability == "in": items = items.filter(quantity__gt=0)
    elif availability == "out": items = items.filter(quantity=0)
    return render(request, "storefront/shop.html", {"products":items, "q":q, "category":category, "availability":availability, "categories":Product.CATEGORY_CHOICES, "catalogs":Catalog.objects.all(), "catalog_id":catalog_id})

def signup(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        user = User.objects.create_user(username=data["email"], email=data["email"], password=data["password"])
        parts = data["full_name"].strip().split(" ", 1); user.first_name = parts[0]; user.last_name = parts[1] if len(parts)>1 else ""; user.save()
        CustomerProfile.objects.create(user=user, phone=data["phone"], location=data["location"])
        login(request, user); messages.success(request, "Your MaxStores account has been created.")
        return redirect("shop")
    return render(request, "storefront/account_form.html", {"form":form, "heading":"Create your account", "submit":"Create account"})

def customer_login(request):
    from django.contrib.auth import authenticate
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        user = authenticate(request, username=email, password=request.POST.get("password", ""))
        if user:
            login(request, user); return redirect("shop")
        messages.error(request, "Email or password was incorrect.")
    return render(request, "storefront/login.html")

def customer_logout(request):
    logout(request)
    return redirect("shop")

def _cart(request):
    return request.session.setdefault("cart", {})

def cart_add(request, pk):
    if request.method != "POST": return HttpResponseBadRequest("POST required")
    product = get_object_or_404(Product, pk=pk, is_active=True)
    if product.quantity < 1:
        messages.error(request, "This item is currently out of stock."); return redirect("shop")
    cart = _cart(request); key = str(pk)
    try:
        requested = max(1, int(request.POST.get("quantity", 1)))
    except (TypeError, ValueError):
        requested = 1
    wanted = int(cart.get(key, 0)) + requested
    cart[key] = min(wanted, product.quantity)
    request.session.modified = True
    messages.success(request, "Added to your cart.")
    return redirect("cart")

def cart(request):
    entries, total = [], Decimal("0.00")
    stored = request.session.get("cart", {})
    for key, qty in stored.items():
        product = Product.objects.filter(pk=key, is_active=True).first()
        if product:
            line = product.selling_price * int(qty); total += line
            entries.append({"product":product, "quantity":int(qty), "line_total":line})
    return render(request, "storefront/cart.html", {"entries":entries, "total":total})

def cart_update(request, pk):
    if request.method == "POST":
        product = get_object_or_404(Product, pk=pk, is_active=True)
        try: qty = max(1, int(request.POST.get("quantity", 1)))
        except (TypeError, ValueError): qty = 1
        if product.quantity < 1: request.session.get("cart", {}).pop(str(pk), None)
        else: request.session.setdefault("cart", {})[str(pk)] = min(qty, product.quantity)
        request.session.modified = True
    return redirect("cart")

def cart_remove(request, pk):
    if request.method == "POST":
        request.session.get("cart", {}).pop(str(pk), None); request.session.modified = True
    return redirect("cart")

def checkout(request):
    stored = request.session.get("cart", {})
    if not stored:
        messages.info(request, "Your cart is empty."); return redirect("shop")
    initial = {}
    if request.user.is_authenticated:
        initial = {"full_name":request.user.get_full_name(), "email":request.user.email}
        profile = getattr(request.user, "maxstores_profile", None)
        if profile: initial.update({"phone":profile.phone, "delivery_address":profile.location})
    form = CheckoutForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                locked = {}
                for key, qty in stored.items():
                    product = Product.objects.select_for_update().get(pk=int(key), is_active=True)
                    branch = form.cleaned_data.get("collection_branch")
                    branch_stock = BranchStock.objects.select_for_update().filter(branch=branch, product=product).first() if branch else None
                    available = branch_stock.quantity if branch_stock else product.quantity
                    if int(qty) > available: raise ValueError(f"Only {available} of {product.name} are available at the selected location.")
                    locked[product.pk] = (product, int(qty), branch_stock)
                data = form.cleaned_data
                order = CustomerOrder.objects.create(user=request.user if request.user.is_authenticated else None,
                    reference="MS-" + uuid.uuid4().hex[:10].upper(), full_name=data["full_name"], email=data["email"], phone=data["phone"],
                    delivery_method=data["delivery_method"], delivery_address=data["delivery_address"],
                    collection_branch=data.get("collection_branch"),
                    payment_proof=data["payment_proof"], customer_notes=data.get("customer_notes", ""))
                for product, qty, branch_stock in locked.values():
                    OrderItem.objects.create(order=order, product=product, product_name=product.name, quantity=qty, unit_price=product.selling_price, item_description=data.get("item_description", ""))
                    product.quantity -= qty; product.save(update_fields=["quantity"])
                    if branch_stock: branch_stock.quantity -= qty; branch_stock.save(update_fields=["quantity", "updated_at"])
            request.session["cart"] = {}; request.session.modified = True
            return redirect("order_success", reference=order.reference)
        except (ValueError, Product.DoesNotExist) as exc:
            form.add_error(None, str(exc) if isinstance(exc, ValueError) else "A product is no longer available. Please review your cart.")
    return render(request, "storefront/checkout.html", {"form":form, "cart_items":stored})

def order_success(request, reference):
    order = get_object_or_404(CustomerOrder.objects.prefetch_related("items"), reference=reference)
    if order.user_id and order.user_id != request.user.id:
        return redirect("shop")
    return render(request, "storefront/order_success.html", {"order":order})

def restock_alert(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    if product.quantity > 0:
        messages.info(request, "This product is already back in stock."); return redirect("shop")
    form = RestockAlertForm(request.POST or None, initial={"email":request.user.email if request.user.is_authenticated else ""})
    if request.method == "POST" and form.is_valid():
        try:
            RestockAlert.objects.get_or_create(product=product, email=form.cleaned_data["email"].lower())
        except IntegrityError:
            pass
        messages.success(request, "You're on the restock notification list for this product.")
        return redirect("shop")
    return render(request, "storefront/alert_form.html", {"form":form, "product":product})

@login_required
def my_orders(request):
    return render(request, "storefront/my_orders.html", {"orders":CustomerOrder.objects.filter(user=request.user).prefetch_related("items")})


@staff_required
def team_management(request):
    from django.contrib.auth.models import User
    from django.contrib.auth.forms import UserCreationForm
    from django import forms
    class StaffCreateForm(UserCreationForm):
        email = forms.EmailField(required=True)
        class Meta(UserCreationForm.Meta):
            model = User
            fields = ("username", "email", "first_name", "last_name")
    if not request.user.is_superuser:
        messages.error(request, "Only a superuser can add or remove administrators.")
        return redirect("dashboard")
    form = StaffCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        member = form.save(commit=False)
        member.is_staff = True
        member.save()
        messages.success(request, f"Administrator account {member.username} created.")
        return redirect("team_management")
    users = User.objects.filter(is_staff=True).order_by("username")
    return render(request, "core/team.html", {"active":"team", "form":form, "staff_users":users})

@staff_required
def staff_remove(request, pk):
    from django.contrib.auth.models import User
    if not request.user.is_superuser:
        messages.error(request, "Only a superuser can remove administrators.")
        return redirect("dashboard")
    member = get_object_or_404(User, pk=pk, is_staff=True)
    if member.pk == request.user.pk or member.is_superuser:
        messages.error(request, "You cannot remove your own account or another superuser here.")
    elif request.method == "POST":
        member.is_staff = False
        member.save(update_fields=["is_staff"])
        messages.success(request, f"{member.username} no longer has administrator access.")
    return redirect("team_management")

@staff_required
def branch_stock(request):
    branches = Branch.objects.filter(is_active=True)
    selected = request.GET.get("branch") or (str(branches.first().pk) if branches.exists() else "")
    if request.method == "POST":
        row = get_object_or_404(BranchStock, pk=request.POST.get("stock_id"), branch_id=selected)
        try: row.quantity = max(0, int(request.POST.get("quantity", 0)))
        except ValueError: row.quantity = 0
        row.save()
        total = BranchStock.objects.filter(product=row.product).aggregate(v=Sum("quantity"))["v"] or 0
        row.product.quantity = total; row.product.save(update_fields=["quantity"])
        messages.success(request, f"{row.product.name} stock updated for {row.branch.city}.")
        return redirect(f"{request.path}?branch={selected}")
    rows = BranchStock.objects.filter(branch_id=selected, product__is_active=True).select_related("branch", "product") if selected else BranchStock.objects.none()
    return render(request, "core/branch_stock.html", {"active":"branches", "branches":branches, "selected":selected, "stock_rows":rows})


@staff_required
def catalogs(request):
    form = CatalogForm(request.POST or None)
    if request.method == "POST" and form.is_valid(): form.save(); messages.success(request, "Catalogue created."); return redirect("catalogs")
    return render(request, "core/catalogs.html", {"active":"catalogs", "form":form, "catalogs":Catalog.objects.all()})

@staff_required
def catalog_delete(request, pk):
    if request.method == "POST":
        catalog = get_object_or_404(Catalog, pk=pk); catalog.delete(); messages.success(request, "Catalogue deleted. Products were retained without a catalogue.")
    return redirect("catalogs")

@staff_required
def orders_admin(request):
    from .models import CustomerOrder
    if request.method == "POST":
        order = get_object_or_404(CustomerOrder, pk=request.POST.get("order_id"))
        new_status = request.POST.get("status")
        allowed = dict(CustomerOrder.STATUS_CHOICES)
        if new_status in allowed:
            previous_status = order.status
            if previous_status == "CANCELLED" and new_status != "CANCELLED":
                messages.error(request, "A cancelled order cannot be reactivated. Create a new order instead.")
                return redirect("orders_admin")
            if new_status == "CANCELLED" and previous_status != "CANCELLED":
                Sale.objects.filter(reference=order.reference).delete()
                for line in order.items.select_related("product"):
                    product = Product.objects.select_for_update().get(pk=line.product_id)
                    product.quantity += line.quantity; product.save(update_fields=["quantity"])
                    if order.collection_branch_id:
                        stock, _ = BranchStock.objects.get_or_create(branch=order.collection_branch, product=product)
                        stock.quantity += line.quantity; stock.save(update_fields=["quantity", "updated_at"])
            if request.POST.get("payment_reviewed") == "yes": order.payment_reviewed = True
            if new_status in ("SORTED", "CONFIRMED", "PROCESSING", "READY", "COMPLETED") and not order.payment_reviewed:
                messages.error(request, "Review and tick the payment proof before preparing this order.")
                return redirect("orders_admin")
            order.status = new_status
            order.save()
            if new_status in ("SORTED", "CONFIRMED", "PROCESSING", "READY", "COMPLETED") and not Sale.objects.filter(reference=order.reference).exists():
                for item in order.items.select_related("product"):
                    Sale.objects.create(product=item.product, quantity=item.quantity, unit_price=item.unit_price, customer_name=order.full_name, reference=order.reference, branch=order.collection_branch, channel="ONLINE")
            messages.success(request, f"Order {order.reference} updated.")
        return redirect("orders_admin")
    return render(request, "core/orders.html", {"active":"orders", "orders":CustomerOrder.objects.select_related("collection_branch").prefetch_related("items").order_by("payment_reviewed", "-created_at"), "status_choices":CustomerOrder.STATUS_CHOICES})

@staff_required
def customers_admin(request):
    from django.contrib.auth.models import User
    customers = User.objects.filter(is_staff=False, is_superuser=False).select_related("maxstores_profile").annotate(order_count=Count("maxstores_orders" )).order_by("-date_joined")
    return render(request, "core/customers.html", {"active":"customers", "customers":customers})

@staff_required
def sales_trends(request):
    product_id = request.GET.get("product")
    products = Product.objects.filter(is_active=True).order_by("name")
    selected = products.filter(pk=product_id).first() if product_id else products.first()
    labels, values = [], []
    ranked = Product.objects.filter(is_active=True).annotate(units=Sum("sales__quantity")).order_by("-units", "name")
    if selected:
        for offset in range(29, -1, -1):
            day = timezone.localdate() - timedelta(days=offset)
            labels.append(day.strftime("%d %b"))
            amount = Sale.objects.filter(product=selected, date__date=day).aggregate(v=Sum("quantity"))["v"] or 0
            values.append(int(amount))
    return render(request, "core/sales_trends.html", {"active":"sales", "products":products, "selected":selected, "labels":labels, "values":values, "best_sellers":ranked[:5], "slow_sellers":ranked.order_by("units", "name")[:5]})

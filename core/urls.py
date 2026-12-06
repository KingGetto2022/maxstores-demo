from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("products/", views.products, name="products"),
    path("products/add/", views.product_add, name="product_add"),
    path("products/<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("products/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("sales/", views.sales, name="sales"),
    path("sales/add/", views.sale_add, name="sale_add"),
    path("expenses/", views.expenses, name="expenses"),
    path("expenses/add/", views.expense_add, name="expense_add"),
    path("reports/", views.reports, name="reports"),
    path("team/", views.team_management, name="team_management"),
    path("team/<int:pk>/remove/", views.staff_remove, name="staff_remove"),
    path("branches/stock/", views.branch_stock, name="branch_stock"),
    path("catalogs/", views.catalogs, name="catalogs"),
    path("catalogs/<int:pk>/delete/", views.catalog_delete, name="catalog_delete"),
    path("orders/", views.orders_admin, name="orders_admin"),
    path("customers/", views.customers_admin, name="customers_admin"),
    path("sales/trends/", views.sales_trends, name="sales_trends"),
]

# Public customer storefront
urlpatterns += [
    path("shop/", views.shop, name="shop"),
    path("account/signup/", views.signup, name="signup"),
    path("account/login/", views.customer_login, name="customer_login"),
    path("account/password-reset/", auth_views.PasswordResetView.as_view(template_name="storefront/password_reset.html", email_template_name="storefront/password_reset_email.html", success_url="/account/password-reset/done/"), name="password_reset"),
    path("account/password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="storefront/password_reset_done.html"), name="password_reset_done"),
    path("account/reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="storefront/password_reset_confirm.html", success_url="/account/reset/complete/"), name="password_reset_confirm"),
    path("account/reset/complete/", auth_views.PasswordResetCompleteView.as_view(template_name="storefront/password_reset_complete.html"), name="password_reset_complete"),
    path("account/logout/", views.customer_logout, name="customer_logout"),
    path("account/orders/", views.my_orders, name="my_orders"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:pk>/", views.cart_add, name="cart_add"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("cart/update/<int:pk>/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<str:reference>/", views.order_success, name="order_success"),
    path("products/<int:pk>/notify/", views.restock_alert, name="restock_alert"),
]

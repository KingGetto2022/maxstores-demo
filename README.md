# Maxs Stores — Full Local Commerce & Admin Demonstration

This is a Django application intended to run on the Maxs Stores demonstration computer. It uses a relational SQLite database, local media uploads, real Django authentication and server-side order/inventory logic. The email backend prints reset emails to the terminal instead of sending them through an external provider.

## Windows / PowerShell setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py makemigrations core
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8000
```

Open the customer shop at `http://127.0.0.1:8000/shop/` and the staff dashboard at `http://127.0.0.1:8000/`.

To let another device on the same Wi-Fi test the demo, find the computer's local IPv4 address with `ipconfig`, then open `http://YOUR-COMPUTER-IP:8000/shop/` on the other device. Allow Python through Windows Firewall on the private network. Both devices must be on the same local network. This is not public internet hosting.

## Demonstration administrator

`seed_demo` creates this superuser if it does not already exist:

- Username: `maxadmin`
- Password: `MaxStoresDemo2026!`

Change this password immediately after the first login. It is a known demo credential and must never be used on a public/live deployment. The seed command does not reset the password of an existing `maxadmin` account.

## Implemented features

### Staff / administration
- Dashboard with sales totals, estimated gross/net profit, low-stock attention, recent sales and a seven-day revenue chart.
- Three seeded branches: Lusaka, Ndola and Luanshya.
- Per-branch stock entry and inventory totals; stock is checked when an order or in-store sale is entered.
- Product management with name, SKU, catalogue, category, cost/selling price, description, quantity, stock alert level and location label.
- Up to five uploaded product images per product.
- Create and delete catalogues; reassign products by editing them; product deletion archives products so old order and sales history remains intact.
- Superuser-only staff account creation and removal of staff access.
- Online and manually recorded in-store sales, with branch and sales channel captured.
- Best- and least-selling item summaries and a selectable 30-day item sales trend graph.
- Order list with timestamps, customer/item details, uploaded proof-of-payment screenshot, payment review checkbox and order status workflow.
- Registered customer list with signup details and purchase counts, including one-time vs repeat indicators.
- Expenses and business reports.

### Customer storefront
- Men, women, children and kitchen/home category showcase imagery loaded from Unsplash; product photos can be uploaded by staff.
- Product search, catalogue/category filters, and in-stock/out-of-stock visibility.
- Guest checkout and optional registered customer accounts.
- Registration requires full name, phone, location, email and password. Registered customers can see their order history; guest orders are not attached to an account.
- Cart quantity controls, live total display, and server-side stock validation. Out-of-stock products cannot be added.
- Checkout captures customer name, phone, delivery/collection location, item details such as size/colour, and a required image proof of mobile-money payment.
- Orders remain pending until staff review the payment proof. Staff must tick payment checked before moving an order into preparation/sorted statuses.
- Password reset flow is wired to Django's email system; reset messages are printed in the terminal by the local console email backend.

## Important workflow notes

- Checkout reserves/deducts available stock to prevent overselling. When an order is cancelled, its reserved stock is restored. The sale record is posted when staff verify payment and move the order into a prepared/confirmed workflow.
- Manual in-store sales are recorded from the Sales screen and deduct branch inventory.
- SQLite and uploaded images are stored locally in `db.sqlite3` and `media/`. Back up both.
- Unsplash category images require an internet connection; locally uploaded product and payment images are stored on the computer.
- This is a realistic local demo, not yet production-hardened. Before launch, use PostgreSQL, private secret keys, restricted `ALLOWED_HOSTS`, HTTPS, production web hosting, a real email provider, a trusted payment integration or verified manual settlement process, role-specific permissions, audit logs, database/media backups, upload scanning/limits, privacy and retention policies, and tested stock reservation/refund flows. The demo uses `DEBUG=True`, a permissive host setting for LAN testing, SQLite and a public demo credential.

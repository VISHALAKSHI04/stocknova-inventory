# StockNova — Django Inventory Management System

Luxury **Obsidian & Champagne Gold** theme · Django + SQLite + Bootstrap 5 · built from the
"Inventory Management System — Complete Roadmap" flowchart.

## Quick start (Windows, PowerShell / CMD)
```
setup.bat
```
or manually:
```
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations core accounts products suppliers purchases sales reports
python manage.py migrate
python manage.py seed_demo        # demo users + sample products (optional)
python manage.py runserver
```
Open http://127.0.0.1:8000/

## Demo logins (created by `seed_demo` — change them!)
| Role | Username | Password |
|------|----------|----------|
| Administrator | admin | Admin@12345 |
| Inventory Manager | manager | Manager@12345 |
| Staff | staff | Staff@12345 |

No demo data? Run `python manage.py createsuperuser` — superusers are treated as Administrators.

## Flowchart → feature map
| Flowchart step | Where |
|---|---|
| Open website / home page | `/` |
| User access: login, forgot password, new user request | `/accounts/login/`, `/accounts/forgot-password/`, `/accounts/register/` |
| Credentials valid? error / retry / **locked after 5 tries** | `accounts/views.py` (15-minute lock) |
| Admin approval → account activated | Admin → Users & roles → *Approve* |
| Create session + role-based access control | `accounts/decorators.py` (`role_required`) |
| Identify user role → Admin / Manager / Staff dashboard | `core/views.py` `dashboard` |
| 1. Admin module (users, roles, reset password, activity log) | `/accounts/users/`, `/accounts/activity-log/` |
| 2. Product module (validate, no duplicate code, live stock, low-stock highlight) | `/products/` |
| 3. Supplier module (linked to purchases → **block delete & deactivate**, purchase history) | `/suppliers/` |
| 4. Purchase module (total = qty × cost, **stock = stock + purchased**, confirmation) | `/purchases/` |
| 5. Sales module (price auto, qty > 0, **qty ≤ stock**, confirm / cancel, **stock = stock − sold**, invoice) | `/sales/new/` |
| 6. Report module (type → filters → valid? → records found? → totals → **PDF / Excel**) | `/reports/` |
| Alert check (compare stock with minimum level) | sidebar badge, dashboard banner, post-sale alert |
| Database | SQLite (`db.sqlite3`) |

## Role permissions
| Module | Admin | Manager | Staff |
|---|:-:|:-:|:-:|
| Users / roles / activity log | ✔ | | |
| Products (add/edit/delete) | ✔ | ✔ | view only |
| Suppliers, Purchases, Reports | ✔ | ✔ | |
| Sales (new sale, invoice) | ✔ | ✔ | ✔ (own bills) |

## Notes
* Forgot-password e-mails are printed in the terminal (console backend). Set SMTP in `stocknova/settings.py` for real mail.
* Passwords are hashed by Django (never stored in plain text).
* Production: set `DJANGO_DEBUG=0`, a real `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, use PostgreSQL + HTTPS.
* Bootstrap, icons, fonts and Chart.js load from CDN, so internet is needed in the browser.

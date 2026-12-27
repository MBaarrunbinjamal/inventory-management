# Intelligent Inventory Management System

A polished Streamlit dashboard for stock monitoring, low-stock alerts, sales analysis and replenishment suggestions.

## Run locally

```bash
cd "D:\Baarrun\itc project"
pip install -r requirements.txt
streamlit run inventory_app.py
```

The app starts with realistic sample data. Products and transactions can also be uploaded from the sidebar as CSV files.

## Gemini and automatic stock movements

Put `GEMINI_API_KEY` in the project root `.env` file. `GEMINI_MODEL` is configurable and defaults to `gemini-2.5-flash`. Install updated dependencies with `python -m pip install -r requirements.txt`. Open **AI Insights** and click **Generate Gemini recommendations**. This sends product IDs, categories, stock, reorder levels, lead times and recent sales totals to Google. API usage may incur charges. Recommendations require human review.

In MySQL mode a sale subtracts stock, while restock and return add stock. Editing or deleting a transaction reverses its previous movement and applies the new one where applicable. Insufficient stock is rejected. Existing stock is treated as the current balance, so historical transactions are not replayed. Reconcile any previously entered records before using edits or deletes.

Run offline unit tests with `python -m unittest -v test_inventory`. These use a temporary SQLite adapter and mocked Gemini responses. Live MySQL concurrency and Gemini delivery require a separate local integration check.

## MySQL / WAMP setup

1. Start WAMP and create a database called `inventory_db` in phpMyAdmin.
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
3. Update the MySQL password if your WAMP root user has one.
4. Install dependencies and run the app.
5. In the sidebar, enable **Use MySQL (WAMP)** and click **Create tables + seed demo data**.

The app creates the `products` and `transactions` tables automatically. If MySQL is unavailable, the dashboard safely falls back to local demo data.

## CRUD

Enable **Use MySQL (WAMP)** and open the **Manage Data** tab. You can create, update and delete products and transactions. Delete actions require confirmation; products with linked transactions must be cleaned up first because of the foreign-key relationship.

## Email notifications with Nodemailer

The `mailer_service` folder contains a small Node.js service for low-stock emails. Keep it running in a second terminal:

```powershell
cd "D:\Baarrun\itc project\mailer_service"
npm install
Copy-Item .env.example .env
# Edit .env with your SMTP credentials
npm start
```

Then enter a recipient email in the Streamlit sidebar and click **Email low-stock report**. The app never sends automatically to an unknown recipient.

## CSV columns

Products: `product_id, product_name, category, stock, reorder_level, lead_time_days, unit_price`

Transactions: `date, product_id, type, quantity, unit_price`

Ready-made upload files are available in the `data` folder:

- `data/products.csv`
- `data/transactions.csv`

## UI improvements

- Animated gradient hero section
- Glass-style KPI cards with hover lift
- Responsive layout and cleaner typography
- Accessible reduced-motion fallback
- Sidebar branding and clearer context labels

## Semester project evidence

The project is aligned with the UIT ITC semester requirements for Project 13:

- `ai_module/` contains the explainable replenishment intelligence.
- `mailer_service/` demonstrates Node.js, HTTP, JSON and SMTP integration.
- `data/` contains synthetic sample records.
- `requirements_mapping.md`, `architecture.md`, `testing_report.md`, `security_and_ethics.md` and `number_systems_and_boolean_logic.md` provide demonstration and report evidence.
- `hardware_software_inventory.md` and `ai_test_inputs.md` support the hardware, software and AI evidence sections.

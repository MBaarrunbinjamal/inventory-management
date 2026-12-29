# GODOWN

Inventory management and AI-assisted operations for the ITC semester project.

## Run locally

Start WAMP/MySQL and configure `.streamlit/secrets.toml` using the example in that folder. The app initializes its inventory tables on startup.

```powershell
cd "D:\Baarrun\itc project"
python -m pip install -r requirements.txt
python -m streamlit run inventory_app.py
```

## AI configuration

Add these values to the project root `.env` file. Keep your existing values if already configured.

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
```

Gemini provides AI reports and automatic insights. Provider access and usage charges depend on your account.

Reports cover operations, replenishment, sales, data quality and purchasing. Dashboard, Inventory, Sales, Transactions, Warehouses and Purchase Orders have contextual AI drafts. In AI Insights, opt in to automatic reports on data changes. Automation runs on Streamlit reruns in the current browser session, and each selected report uses an API request when the data changes. Reports send up to 100 prioritized product records and category sales totals. AI suggestions never modify stock or place orders.

## Inventory and CSV

Manage Data provides product and transaction CRUD and a validated bulk CSV import with preview. Import products first, then transactions. Product imports add new IDs only. Transaction imports change stock in CSV row order, so do not replay movements already included in the opening balance. A failed batch rolls back. Identical normalized batches are rejected. Linked products cannot be deleted while history or orders reference them.

## Mailer

Start the Node service in a second terminal after configuring its SMTP .env file.

```powershell
cd "D:\Baarrun\itc project\mailer_service"
npm install
npm start
```

Enter the recipient in the app and use the low-stock report button.

## Tests

```powershell
python -m unittest -v test_inventory test_admin test_import test_providers
```

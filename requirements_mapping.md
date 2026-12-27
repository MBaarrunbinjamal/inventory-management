# Inventory Project Requirements Mapping

## Selected project

Project 13, Intelligent Inventory Management System. The application addresses stock visibility, stock transactions, low-stock alerts, sales analysis and replenishment suggestions using synthetic data.

## Technology integration

| Layer | Implementation | Evidence |
|---|---|---|
| Frontend | Streamlit, HTML and CSS | `inventory_app.py`, six dashboard views |
| Application logic | Python, Pandas and NumPy | Metrics, validation and CRUD functions |
| Intelligent feature | Explainable replenishment engine | `ai_module/replenishment.py`, AI Insights view |
| Database | MySQL on WAMPServer | `products` and `transactions` tables |
| Networking | HTTP request with JSON payload | Streamlit to Nodemailer service on port 3001 |
| Email service | Node.js and Nodemailer | `mailer_service/server.js` |

## Coverage

- Six meaningful frontend views with input, navigation, validation and output.
- Related MySQL tables with primary key, foreign key, persistence and CRUD.
- Inventory filtering and downloadable reports.
- Explainable demand, risk, reorder-point and suggested-order intelligence.
- JSON HTTP request/response between Streamlit and the local mailer service.
- Secrets are outside source code, delete actions require confirmation and synthetic data is used.
- Evidence screenshots should be captured during the live demonstration: Task Manager, phpMyAdmin schema, API health response, dashboard views and five recommendation inputs.

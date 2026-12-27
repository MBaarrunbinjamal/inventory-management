# Security Privacy and Ethics

| Risk | Impact | Protection |
|---|---|---|
| Exposed SMTP password | Unauthorized email access | `.env` is ignored by Git |
| Exposed database password | Unauthorized data access | MySQL credentials stay in Streamlit secrets |
| Invalid input | Incorrect records | Required fields, ranges and CSV checks |
| Accidental deletion | Data loss | Confirmation and foreign-key enforcement |
| Incorrect recommendation | Poor purchase decision | Explainable formulas and human verification warning |
| Unwanted email | Privacy issue | Recipient is entered explicitly and email is manually triggered |

Confidentiality is supported by secret configuration and synthetic data. Integrity is supported by primary keys, foreign keys and validation. Availability is supported by MySQL persistence and local demo-data fallback.

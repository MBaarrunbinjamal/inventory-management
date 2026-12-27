# System Architecture

```text
User -> Browser -> Streamlit frontend (localhost:8501)
                    |
                    +-> Python application logic
                    |       +-> Explainable replenishment engine
                    |       +-> MySQL on WAMP (localhost:3306)
                    |
                    +-> HTTP JSON request -> Node mailer (localhost:3001)
                                               |
                                               +-> SMTP provider -> recipient
```

Information flow: the user selects a period, uploads a CSV or enables MySQL mode; Streamlit validates input; Python reads or writes records; the intelligence module calculates demand and risk; the dashboard renders results; and an explicit email action sends a JSON request to Nodemailer.

# Nodemailer notification service

## Setup

```powershell
cd "D:\Baarrun\itc project\mailer_service"
npm install
Copy-Item .env.example .env
```

Edit `.env` with your SMTP credentials. For Gmail, use a Google App Password instead of your normal password.

## Start

```powershell
npm start
```

The Streamlit dashboard calls `POST /send-low-stock` when the user enters a recipient and clicks **Email low-stock report**.

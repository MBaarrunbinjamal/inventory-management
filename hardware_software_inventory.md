# Hardware and Software Inventory

## Hardware evidence to capture

| Component | Role in this project | Evidence |
|---|---|---|
| CPU | Executes Python, Streamlit and Node instructions | Task Manager screenshot during run |
| GPU | Optional browser rendering and future AI acceleration | Explain as non-essential for current prototype |
| RAM | Holds Streamlit session data and Pandas tables temporarily | Task Manager screenshot |
| Secondary storage | Stores source code, MySQL files, CSVs and configuration | Project folder and WAMP data directory |
| Input devices | Keyboard/mouse enter filters and CRUD values | Live demonstration |
| Output devices | Monitor displays dashboard and email result | Live demonstration |
| Network interface | Connects browser, localhost services and SMTP | `localhost:8501`, `localhost:3001` and SMTP |

## Software inventory

| Software | Category | Purpose |
|---|---|---|
| Windows | Operating system | Runs the application environment |
| Python | Programming language/runtime | Streamlit application logic |
| Streamlit | Frontend framework | Dashboard interface |
| Pandas | Data library | Tabular processing and reports |
| NumPy | Numerical library | Demand and risk calculations |
| MySQL/WAMP | Relational DBMS | Persistent inventory records |
| Node.js | Runtime | Runs the notification service |
| Nodemailer | Node library | Sends SMTP email |
| VS Code | Development tool | Source code and project management |
| Chrome | End-user application | Opens the Streamlit web interface |

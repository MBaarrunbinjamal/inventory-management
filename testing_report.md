# Testing and Troubleshooting Report

| ID | Function | Input | Expected result | Actual / status |
|---|---|---|---|---|
| TC-01 | Dashboard startup | Valid local run | Overview loads | Pending live run |
| TC-02 | MySQL connection | Valid WAMP credentials | Live records load | Pending live run |
| TC-03 | Empty product form | Missing product ID | Validation warning | Pending live run |
| TC-04 | Product create | Valid fields | Record persists | Pending live run |
| TC-05 | Product update | Changed stock | Update persists | Pending live run |
| TC-06 | Product delete | Confirmed delete | Record removed safely | Pending live run |
| TC-07 | Transaction create | Valid sale | Transaction persists | Pending live run |
| TC-08 | Transaction update | Changed quantity | Update persists | Pending live run |
| TC-09 | Inventory filter | Critical status | Matching SKUs shown | Pending live run |
| TC-10 | AI recommendation | Low stock and sales history | Risk and order calculated | Pending live run |
| TC-11 | CSV validation | Missing column | Clear error shown | Pending live run |
| TC-12 | Mailer health | GET `/health` | JSON success response | Pending live run |
| TC-13 | Communication failure | Stop Node service | Error message shown | Pending live run |
| TC-14 | Empty data | Empty table or CSV | Safe empty state | Pending live run |

## Troubleshooting

- MySQL connection failure: check WAMP, database name, port and secrets.
- Email failure: check Node `/health`, SMTP host and Gmail App Password.
- CSV failure: compare headers with `data/products.csv` and `data/transactions.csv`.

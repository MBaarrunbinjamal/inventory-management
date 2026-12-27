# AI Recommendation Test Inputs

The recommendation engine is explainable and deterministic. Each test changes recent sales or stock values and verifies the calculated status, risk and suggested order.

| Test | Stock | Reorder level | Lead time | Recent sales | Expected output |
|---|---:|---:|---:|---:|---|
| AI-01 | 5 | 10 | 7 | 40 | Critical, positive order recommendation |
| AI-02 | 20 | 10 | 7 | 5 | Healthy or low risk, monitor demand |
| AI-03 | 25 | 20 | 14 | 60 | Reorder Soon, higher risk score |
| AI-04 | 100 | 20 | 5 | 0 | Healthy, zero suggested order |
| AI-05 | 12 | 12 | 10 | 80 | Critical, immediate replenishment |

For each live demonstration, record the actual dashboard status, risk score, daily demand and suggested order beside the expected output.

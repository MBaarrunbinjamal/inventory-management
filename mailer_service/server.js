require("dotenv").config();

const express = require("express");
const nodemailer = require("nodemailer");
const { randomUUID } = require("crypto");

const app = express();
app.use(express.json({ limit: "256kb" }));

const port = Number(process.env.PORT || 3001);
const transporter = nodemailer.createTransport({
  pool: true,
  maxConnections: 2,
  maxMessages: 50,
  host: process.env.SMTP_HOST,
  port: Number(process.env.SMTP_PORT || 587),
  secure: String(process.env.SMTP_SECURE).toLowerCase() === "true",
  connectionTimeout: 15000,
  greetingTimeout: 15000,
  socketTimeout: 30000,
  auth: {
    user: process.env.SMTP_USER,
    pass: process.env.SMTP_PASS,
  },
});

// Jobs live in memory for this process. A restart loses their status.
const jobs = new Map();
app.get("/jobs/:id", (req, res) => {
  const job = jobs.get(req.params.id);
  return job ? res.json(job) : res.status(404).json({ status: "unknown" });
});

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function validEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value || ""));
}

app.get("/health", (_req, res) => {
  res.json({ success: true, service: "inventory-mailer", status: "ready" });
});

app.post("/send-low-stock", async (req, res) => {
  const { to, generatedAt, products } = req.body || {};
  if (!validEmail(to)) {
    return res.status(400).json({ success: false, message: "Valid recipient email required." });
  }
  if (!Array.isArray(products)) {
    return res.status(400).json({ success: false, message: "Products alert list required." });
  }

  const rows = products.length
    ? products.map((item) => `
      <tr>
        <td>${escapeHtml(item.name)}</td>
        <td><strong>${escapeHtml(item.status)}</strong></td>
        <td>${escapeHtml(item.stock)}</td>
        <td>${escapeHtml(item.reorderPoint)}</td>
        <td>${escapeHtml(item.suggestedOrder)}</td>
      </tr>`).join("")
    : '<tr><td colspan="5">No low-stock products found.</td></tr>';

  const html = `
    <div style="font-family:Arial,sans-serif;max-width:720px;margin:auto;color:#102033">
      <div style="background:#061321;color:#e8f7ff;padding:24px;border-radius:16px 16px 16px 5px">
        <div style="color:#00e5ff;font-size:12px;font-weight:700;letter-spacing:2px">INVENTORY INTELLIGENCE</div>
        <h1 style="margin:10px 0 4px">Low-stock alert report</h1>
        <p style="margin:0;color:#bdefff">Generated ${escapeHtml(generatedAt || new Date().toISOString())}</p>
      </div>
      <p style="font-size:16px;line-height:1.5">The following products need replenishment attention:</p>
      <table style="width:100%;border-collapse:collapse;font-size:14px">
        <thead><tr style="background:#e8f7ff;text-align:left"><th style="padding:10px">Product</th><th style="padding:10px">Status</th><th style="padding:10px">Stock</th><th style="padding:10px">Reorder point</th><th style="padding:10px">Suggested order</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <p style="margin-top:24px;color:#64748b">Open the Streamlit dashboard to review and manage inventory.</p>
    </div>`;

  if ([...jobs.values()].filter(job => job.status === "queued").length >= 50) {
    return res.status(503).json({ success: false, message: "Mail queue is full. Try later." });
  }
  const jobId = randomUUID();
  const job = { status: "queued" };
  jobs.set(jobId, job);
  const expiry = setTimeout(() => jobs.delete(jobId), 15 * 60 * 1000);
  expiry.unref();
  res.status(202).json({ success: true, jobId, status: "queued" });
  transporter.sendMail({
      from: process.env.SMTP_FROM || process.env.SMTP_USER,
      to,
      subject: `Inventory alert: ${products.length} SKU(s) need attention`,
      text: `Low-stock report generated ${generatedAt || new Date().toISOString()}. ${products.length} SKU(s) need attention.`,
      html,
    }).then(() => {
      job.status = "sent";
    }).catch((error) => {
    job.status = "failed";
    console.error("Mailer error:", error.message);
  });
});

app.listen(port, () => {
  console.log(`Inventory mailer listening on http://localhost:${port}`);
});

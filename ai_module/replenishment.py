"""Explainable replenishment recommendation engine.

This is an intentionally transparent decision engine for a semester project:
it turns recent sales history into demand, risk and order recommendations.
Every recommendation includes the values used, so it can be explained in a viva.
"""

import numpy as np
import pandas as pd


def enrich_inventory(products: pd.DataFrame, transactions: pd.DataFrame, days: int = 90) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Calculate demand, risk and replenishment recommendations."""
    cutoff = pd.Timestamp.today().normalize() - pd.Timedelta(days=days - 1)
    recent = transactions[transactions["date"] >= cutoff].copy()
    sales = recent.loc[recent["type"].eq("sale")].copy()
    sold_by_product = sales.groupby("product_id")["quantity"].sum()

    result = products.copy()
    result["units_sold"] = result["product_id"].map(sold_by_product).fillna(0)
    result["daily_demand"] = result["units_sold"] / max(days, 1)
    result["reorder_point"] = result["daily_demand"] * result["lead_time_days"] + result["reorder_level"]
    result["stock_cover_days"] = np.where(result["daily_demand"] > 0, result["stock"] / result["daily_demand"], np.inf)
    result["risk_score"] = np.clip((result["reorder_point"] - result["stock"]) / result["reorder_point"].replace(0, 1) * 100, 0, 100).round(1)
    result["status"] = np.select(
        [result["stock"] <= result["reorder_level"], result["stock"] <= result["reorder_point"]],
        ["Critical", "Reorder Soon"],
        default="Healthy",
    )
    result["suggested_order"] = np.maximum(0, np.ceil(result["reorder_point"] * 1.25 - result["stock"]).astype(int))
    result["inventory_value"] = result["stock"] * result["unit_price"]
    result["recommendation"] = np.select(
        [result["status"].eq("Critical"), result["status"].eq("Reorder Soon")],
        ["Order immediately", "Plan replenishment"],
        default="Monitor demand",
    )
    return result, recent, sales


def insight_summary(inventory: pd.DataFrame) -> list[str]:
    """Create concise, explainable insights for the dashboard."""
    if inventory.empty:
        return ["No inventory records are available for analysis."]
    alerts = inventory[inventory["status"] != "Healthy"]
    critical = inventory[inventory["status"] == "Critical"]
    top = inventory.sort_values("units_sold", ascending=False).iloc[0]
    insights = [f"{len(alerts)} of {len(inventory)} SKUs need replenishment attention."]
    insights.append(f"{len(critical)} SKU(s) are at or below their reorder level.")
    insights.append(f"{top['product_name']} has the highest recent demand at {top['units_sold']:.0f} units sold.")
    if not alerts.empty:
        order_units = int(alerts["suggested_order"].sum())
        insights.append(f"The current recommendation is to order approximately {order_units:,} units across alert SKUs.")
    return insights

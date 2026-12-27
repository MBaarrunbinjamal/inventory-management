"""Local inventory metrics and threshold alerts. Gemini provides purchase advice."""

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
    result["inventory_value"] = result["stock"] * result["unit_price"]
    return result, recent, sales

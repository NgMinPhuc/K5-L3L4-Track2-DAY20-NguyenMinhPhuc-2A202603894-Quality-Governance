from collections import defaultdict

from lib.clock import parse_utc


def check_training(rows):
    """Nhận các hàng kèm order_id, feature_id, split và hai mốc UTC.
    Trả {"decision": "HOLD" hoặc "PASS", "future_features": [feature_id, đã sắp xếp],
    "overlap_orders": [order_id, đã sắp xếp]}.
    Feature đúng mốc dự báo được chấp nhận. Một đơn có thể có nhiều hàng trong cùng split.
    Một đơn xuất hiện ở 2 split dẫn đến HOLD.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch8 s83–s92.
    """
    splits = defaultdict(set)
    future = set()
    for row in rows:
        splits[row["order_id"]].add(row["split"])
        if parse_utc(row["available_at"]) > parse_utc(row["prediction_at"]):
            future.add(row["feature_id"])
    overlap = sorted(order for order, seen in splits.items() if len(seen) > 1)
    return {"decision": "HOLD" if future or overlap else "PASS",
            "future_features": sorted(future), "overlap_orders": overlap}

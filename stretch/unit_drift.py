from statistics import median


def classify_unit_change(base_props: list, candidate_props: list) -> list:
    """Nhận danh sách property ODCS của bản base và candidate.
    Đơn vị nằm trong customProperties với property == "unit" (ODCS 3.x không có trường unit cho cột).
    Trả [{"column", "from", "to", "change": "major"}] cho mỗi cột có mặt ở cả hai bản mà đơn vị khác nhau,
    sắp theo tên cột. Kiểu dữ liệu giữ nguyên vẫn là major vì ý nghĩa giá trị đổi (km → m).

    Khi bị kẹt, xem Track 5 Ngày 4, tình huống km → m.
    """
    def units(properties):
        return {column["name"]: next((item["value"] for item in column.get("customProperties", [])
                                      if item["property"] == "unit"), None)
                for column in properties}

    old, new = units(base_props), units(candidate_props)
    return [{"column": name, "from": old[name], "to": new[name], "change": "major"}
            for name in sorted(old.keys() & new.keys()) if old[name] != new[name]]


def unit_drift_check(baseline: list, observed: list, low: float = 0.5, high: float = 2.0) -> dict:
    """So trung vị quan sát với trung vị nền của cùng cột.
    Trả {"median_ratio": float làm tròn 3 chữ số hoặc None, "action": "PASS" | "BLOCK" | "NO_DATA"}.
    Danh sách rỗng hoặc trung vị nền bằng 0 cho NO_DATA. Tỷ lệ ngoài [low, high] cho BLOCK.
    """
    if not baseline or not observed or (reference := median(baseline)) == 0:
        return {"median_ratio": None, "action": "NO_DATA"}
    ratio = median(observed) / reference
    return {"median_ratio": round(ratio, 3), "action": "PASS" if low <= ratio <= high else "BLOCK"}

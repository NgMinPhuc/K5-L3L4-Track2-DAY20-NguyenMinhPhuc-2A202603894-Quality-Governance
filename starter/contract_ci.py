from typing import Literal

from lib.contracts import (contract_columns, contract_primary_key, enum, fixture_valid, logical_type,
                           migration_matches, valid_contract, version)
from lib.types import Approval, Change, CiResult, Contract, Migration, Ownership


def classify_changes(base: Contract, proposed: Contract) -> list[Change]:
    """Nhận hợp đồng ODCS base và candidate đã đọc.
    Trả danh sách Change có trường, dạng thay đổi và mức tương thích.
    Đổi tên được biểu diễn bằng hai thay đổi. Xét cả enum, khóa chính và mô tả.
    Đổi status thành order_status từ 1.4.0 lên 1.5.0 tạo 2 thay đổi phá tương thích.
    kind thuộc REMOVE, ADD, TYPE, REQUIRED, ENUM, DESCRIPTION, CLASSIFICATION, PRIMARY_KEY.
    classification là BREAKING hoặc COMPATIBLE theo docs/CONTRACT_RULES.md.
    Phần cột mất và cột thêm đã cấp sẵn. Cần bổ sung cột chung và khóa chính.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    old, new = contract_columns(base), contract_columns(proposed)
    changes = []
    for field in sorted(old.keys() - new.keys()):
        changes.append(Change(field, "REMOVE", "BREAKING", old[field]))
    for field in sorted(new.keys() - old.keys()):
        classification = "BREAKING" if new[field].get("required") else "COMPATIBLE"
        changes.append(Change(field, "ADD", classification, after=new[field]))
    # Cột chung: dùng logical_type, enum, required, description, classification.
    # Khóa chính: so contract_primary_key(base) với contract_primary_key(proposed).
    for field in sorted(old.keys() & new.keys()):
        before, after = old[field], new[field]
        old_type, new_type = logical_type(before), logical_type(after)
        old_enum, new_enum = enum(before), enum(after)
        old_domain = None if old_enum is None else set(old_enum)
        new_domain = None if new_enum is None else set(new_enum)
        enum_narrows = new_domain is not None and (
            old_domain is None or not old_domain <= new_domain)
        comparisons = [
            ("TYPE", old_type, new_type, (old_type, new_type) != ("int", "bigint")),
            ("REQUIRED", bool(before.get("required")), bool(after.get("required")),
             bool(after.get("required"))),
            ("ENUM", old_domain, new_domain, enum_narrows),
            ("DESCRIPTION", before.get("description"), after.get("description"), False),
            ("CLASSIFICATION", before.get("classification"), after.get("classification"), False),
        ]
        for kind, previous, current, breaking in comparisons:
            if previous != current:
                if kind == "ENUM":
                    previous, current = old_enum, new_enum
                changes.append(Change(field, kind, "BREAKING" if breaking else "COMPATIBLE",
                                      previous, current))
    old_key, new_key = contract_primary_key(base), contract_primary_key(proposed)
    if old_key != new_key:
        changes.append(Change("primaryKey", "PRIMARY_KEY", "BREAKING", old_key, new_key))
    return changes


def required_bump(changes: list[Change]) -> Literal["major", "minor", "patch"]:
    """Nhận danh sách Change từ phép so hợp đồng.
    Trả major, minor hoặc patch tối thiểu theo thay đổi nghiêm trọng nhất.
    Danh sách rỗng có mức tối thiểu patch.
    Thêm 1 cột optional và sửa 1 mô tả yêu cầu minor, ví dụ 1.4.0 lên 1.5.0.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    if any(change.classification == "BREAKING" for change in changes):
        return "major"
    if any(change.kind != "DESCRIPTION" for change in changes):
        return "minor"
    return "patch"


def contract_gate(base: Contract, proposed: Contract, migration: Migration | None,
                  trusted_approvals: list[Approval], ownership: Ownership,
                  rows: list[dict[str, object]]) -> CiResult:
    """Nhận base, candidate, migration tùy chọn, registry phê duyệt tin cậy, ownership và các hàng fixture.
    Trả CiResult(decision, reason, fixture_check, changes). decision là PASS hoặc BLOCK.
    reason theo bảng "Thứ tự quyết định" trong docs/CONTRACT_RULES.md. Hai reason khi PASS là
    COMPATIBLE_CHANGE (không tăng major) và MIGRATION_VERIFIED (tăng major).
    fixture_check là SKIPPED khi chưa chạy fixture, PASS hoặc FAIL khi đã chạy.
    version(contract) trả bộ số (major, minor, patch). migration_matches và fixture_valid
    được cấp sẵn trong lib/contracts.py.
    Kiểm hình dạng và phiên bản trước khi kiểm phê duyệt, migration và fixture. Fixture rỗng không xác nhận migration.
    Đổi cột ở 1.5.0 bị BLOCK. Candidate 2.0.0 cần đủ phê duyệt khớp digest và fixture đạt.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    if (not valid_contract(base) or not valid_contract(proposed)
            or base.document["id"] != proposed.document["id"]):
        return CiResult("BLOCK", "INVALID_CONTRACT")
    changes = classify_changes(base, proposed)
    old, new = version(base), version(proposed)
    bump = required_bump(changes)
    major_increased = new[0] > old[0]
    if bump == "major" and not major_increased:
        return CiResult("BLOCK", "BREAKING_REQUIRES_MAJOR", changes=changes)
    if new <= old or (bump == "minor" and new[:2] <= old[:2]):
        return CiResult("BLOCK", "VERSION_BUMP_TOO_SMALL", changes=changes)
    if not major_increased:
        return CiResult("PASS", "COMPATIBLE_CHANGE", changes=changes)
    approved = {approval.consumer_id for approval in trusted_approvals
                if approval.to_version == proposed.document["version"]
                and approval.candidate_sha256 == proposed.sha256}
    if not ownership.required_consumers <= approved:
        return CiResult("BLOCK", "MISSING_CONSUMER_APPROVAL", changes=changes)
    if not migration_matches(base, proposed, migration):
        return CiResult("BLOCK", "MIGRATION_MISMATCH", changes=changes)
    if not rows or not fixture_valid(proposed, rows, migration):
        return CiResult("BLOCK", "FIXTURE_FAILED", "FAIL", changes)
    return CiResult("PASS", "MIGRATION_VERIFIED", "PASS", changes)

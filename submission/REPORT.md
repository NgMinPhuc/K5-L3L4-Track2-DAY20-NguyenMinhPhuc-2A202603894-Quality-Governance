# Báo cáo công bố orders

## R1 · Chất lượng và đối soát

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Trong `results/quality.json`, Q01 có 32/4.054 đơn vị lỗi và Q02 có 8/2.000, cả hai trả HOLD. Q03 có 9/4.252 và Q04 có 27/4.252 lỗi, cả hai trả QUARANTINE. Q05 có 162/4.090 khóa trùng và trả WARN, còn Q06 có 60/4.252 lần nhận lỗi và vẫn PASS vì tỷ lệ đạt vượt 95%. Nếu dùng HOLD cho Q05 hoặc khi Q06 xuống dưới ngưỡng, các lỗi có thể xử lý bằng loại replay hoặc theo dõi độ trễ sẽ chặn cả lô. Gold đối soát số dòng và số tiền theo cutoff, ngày, vùng và tiền tệ để phát hiện lệch giữa các nhóm có thể triệt tiêu ở tổng toàn bảng. Trong `results/gate.json`, O-1042 có 240.000 VND ở Silver và 480.000 VND ở ứng viên lỗi, nên cổng trả HOLD và giữ `gold-prev`.

## R2 · Nguồn đối chứng

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

Q01 cách ly O-00141 với `source_seq=2`, trỏ đến dòng 817 trong `data/integration/order_events.jsonl`. Sự kiện có số tiền nguyên không âm 261.500 VND và trạng thái `paid`, đủ điều kiện qua Q04. Sổ thanh toán `data/integration/payments_ledger.csv` ghi 261.000 VND cho cùng khóa, chênh 500 VND. Kiểm tra validity xác nhận miền giá trị, còn accuracy cần đối chiếu với sổ giao dịch độc lập theo đơn và phiên bản nguồn.

## R3 · Hợp đồng và RACI

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`.

JUnit ghi `BREAKING_REQUIRES_MAJOR` cho ca 1.5.0 vì bỏ `status` và thêm cột bắt buộc `order_status`. Ca major thiếu phê duyệt bị `MISSING_CONSUMER_APPROVAL`, còn ca được duyệt đúng digest và qua fixture đạt `MIGRATION_VERIFIED`. Đề xuất giữ hai cột song song trong 30 ngày và chỉ bỏ cột cũ ở 2.0.0 sau khi các consumer chuyển xong. Theo `contracts/ownership.yaml`, RACI cho đổi hợp đồng gồm A `orders_owner`, R `orders_steward` và `platform_custodian`, C `privacy_officer` cùng ba consumer `revenue_dashboard`, `cancel_training_set` và `orders_agent`. Ba consumer này cần duyệt đúng phiên bản và SHA-256 của candidate. Với sự cố SEV1 INC-20, charter S10 giao `orders_owner` quyết định, `data_council` duyệt ngoại lệ và yêu cầu phản hồi trước 07:40 UTC, chỉ thông báo consumer đọc cột bị ảnh hưởng là `cancel_training_set` theo `results/stretch/escalation.json`.

## R4 · Lineage và độ phủ

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Job `normalize_orders` có run ID `7924f02e-8cad-5692-bb04-7b3993fccb16` trong deck. Đường tác động đi từ `source.orders/status` qua `bronze.order_events/after.status` và `silver.orders/status` đến `serving.orders_agent/order_status`. Deck đạt 2/3 và ghi `POSSIBLE_IMPACT` cho view. Full đạt 3/3 và ghi `CONFIRMED_IMPACT` khi run `serve_orders_agent` có START và COMPLETE cùng job, trong đó COMPLETE công bố facet nối cạnh Silver sang view.

## R5 · Quyền đọc và lưu giữ

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` có `ALLOW_REGION`, trả một hàng NORTH với một truy vấn, còn `req-03` yêu cầu SOUTH từ principal NORTH nên có `REGION_DENIED` và 0 truy vấn. `results/pii.json` ghi `errors: []` trên fixture, còn nhãn hợp đồng và danh sách cột của view tiếp tục hạn chế công bố các cột nhạy cảm khi mẫu nhận diện bỏ sót. Với dữ liệu thật, họ tên, số điện thoại, số định danh, email và mã khách hàng có thể nối với hồ sơ cần được bảo vệ theo Điều 2 khoản 1 Luật 91/2025/QH15 và Điều 3 khoản 1, 7, 11 Nghị định 356/2025/NĐ-CP. View lọc vùng, che email và gateway che span trong ghi chú, nhưng mã đơn và email đã che vẫn có thể liên kết theo tiêu chí khử nhận dạng tại Điều 2 khoản 11 của Luật. Đề xuất giữ quarantine tối đa 30 ngày để đối soát và phát lại, xóa an toàn sớm khi xong mục đích và ghi nhận ngoại lệ có căn cứ theo Điều 3 khoản 2–4 và Điều 14 khoản 1, 3 của Luật. Xem [ghi chú căn cứ pháp lý](../docs/LEGAL_NOTES.md).

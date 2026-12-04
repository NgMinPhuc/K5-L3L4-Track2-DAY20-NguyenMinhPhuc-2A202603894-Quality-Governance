# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | Baseline cộng hai lần nhận O-1042 thành 480.000 VND. Sau khi đối chiếu bằng baseline và CP2, bước Silver giữ một lần nhận theo khóa nguồn và thứ tự nhận, còn hai payload khác nhau cùng khóa được cách ly. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Detector dựa trên mẫu. Số điện thoại có định dạng ngoài phạm vi, chẳng hạn dùng dấu ngoặc quanh mã vùng, có thể lọt trong ghi chú tự do nếu xuất hiện trong dữ liệu thật. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. | Dùng Codex đọc đặc tả, sinh mã Python, SQL, workflow và bản thảo báo cáo. Kiểm chứng bằng test công khai, pipeline tích hợp và đối chiếu kết quả với ledger, JUnit, lineage và audit đã sinh. Codex cũng hỗ trợ S6–S10, S13 và S14. Kiểm tra lại bằng 17 phép kiểm stretch và bằng chứng trong `results/stretch/`. |

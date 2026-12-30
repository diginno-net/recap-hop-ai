---
name: recap-hop-ai
description: Chép ghi âm hoặc video họp tiếng Việt ra chữ rồi viết recap có việc, người làm, hạn. Dùng khi người dùng đưa file ghi âm, video họp hoặc bản chép và muốn biên bản, recap, danh sách việc.
---

# Recap họp

Làm trong thư mục kit (có `chep.py`, `cau-lenh/`, `mau-bien-ban.md`).

1. Hỏi một câu: file này có được gửi lên mạng không? Không được hoặc chưa rõ thì chép trên máy. Được thì hỏi thêm tên người dự và từ riêng.
2. Chạy `python3 chep.py <file>`, hoặc thêm `--gemini --nguoi "..." --tu-rieng "..."`. Người dùng muốn Gemini viết recap luôn thì thêm `--recap`; cờ này gửi phần chữ lên mạng kể cả khi chép trên máy. Lệnh báo còn đoạn chưa chép được thì dừng, chưa viết recap.
3. Đọc hết bản chép. Có hai bản thì so theo `cau-lenh/so-hai-ban.md` trước.
4. Viết theo `mau-bien-ban.md`. Đã có `<tên>.recap.md` thì dò lại từng việc với bản chép trước khi dùng: nó hay sót việc nhỏ. Bản chép trên máy không ghi ai nói: đừng gán lời cho ai nếu không có căn cứ trong câu. Không tự điền người làm hay hạn.
5. Đưa người dùng danh sách câu cần nghe lại kèm mốc phút. Chỉ sửa cột "Đã xác nhận" khi họ xác nhận.
6. Không tự gửi recap cho ai.

Bạn là model chạy trên mạng thì nội dung bản chép cũng đi ra ngoài khi bạn đọc nó. Người dùng cấm gửi cả phần chữ thì nói rõ điều này rồi dừng ở bước 2.

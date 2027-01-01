---
name: recap-hop-ai
description: Bóc tách ghi âm hoặc video họp tiếng Việt ra chữ bằng Gemini (tách người nói) hoặc ngay trên máy bằng TinyASR, rồi viết recap có việc, người làm, hạn. Dùng khi người dùng đưa file ghi âm, video họp hoặc bản chép và muốn gỡ băng, biên bản, recap, danh sách việc.
---

# Recap họp

`S` là thư mục chứa file này. Script nằm ở `S/scripts/chep.py`, cần Python 3.9+ và ffmpeg.

## 1. Chọn cách bóc tách

Hỏi một câu: file này có được gửi lên mạng không?

| Trả lời | Lệnh | Cái gì đi ra ngoài |
|---|---|---|
| Được | `python3 S/scripts/chep.py hop.mp4 --gemini --nguoi "Lan, Minh" --tu-rieng "MISA, KiotViet"` | phần tiếng |
| Không, hoặc chưa rõ | `python3 S/scripts/chep.py hop.mp4` | không có gì |

- Dùng Gemini thì hỏi thêm tên người dự và tên riêng hay nhắc tới, rồi điền vào `--nguoi`, `--tu-rieng`. Bước này làm bản chép đúng hơn hẳn.
- Người dùng muốn Gemini viết recap luôn thì thêm `--recap`. Cờ này gửi phần chữ lên mạng, kể cả khi chép trên máy.
- Chép trên máy cần cài một lần: `uv tool install --python 3.12 tinyasr`.

## 2. Gọi Gemini

Script đọc `API_KEY` từ biến môi trường. Chưa có thì bảo người dùng tự lấy ở openrouter.ai/keys và tự đặt; đừng bảo họ dán khoá vào khung chat.

Script tự lo các việc sau, đừng làm lại bằng tay:
- Lấy phần tiếng của video, cắt khúc 2 phút, gửi 4 khúc một lúc. Mốc phút lấy từ chỗ cắt, không lấy mốc model tự ghi.
- Khúc im lặng thì không gửi, vì model hay tự nghĩ ra lời.
- Model đầu không gọi được thì đổi sang model sau. Mặc định Gemini 3.8 Flash rồi 3.7 Flash, đổi bằng `MODEL="a,b"`. Cổng khác kiểu OpenAI thì đặt `API_BASE`.
- In ra model đã dùng, tiền (nếu cổng có báo) và các khúc ít chữ bất thường.

| Script báo | Làm gì |
|---|---|
| Còn đoạn chưa chép được | Chưa có bản chép mới, chưa viết recap. Chạy lại đúng lệnh cũ, chỉ đoạn lỗi bị gửi lại |
| Khúc bị Google chặn, đã chép trên máy thay | Bộ lọc nội dung chặn nhầm. Bản chép vẫn đủ, nhưng khúc đó không có tên người nói: đưa vào danh sách cần nghe lại |
| Đoạn bị Google chặn thì cài TinyASR | Chạy lại đúng lệnh cũ sau khi cài |
| Khúc có ít chữ | Đưa mốc đó vào danh sách cần nghe lại |
| Không đủ tiền | Báo người dùng. OpenRouter cần còn ít nhất 0,5 USD mới nhận âm thanh |
| Sai API_KEY, khoá không được dùng model này | Báo người dùng, không tự đi tìm khoá khác trên máy |

## 3. Viết recap

1. Đọc hết bản chép `<tên>.gemini.md` hoặc `<tên>.tren-may.md`. Có cả hai thì so theo `S/cau-lenh/so-hai-ban.md` trước.
2. Viết theo `S/mau-bien-ban.md`. Muốn Gemini viết từ bản chép đã sửa: `python3 S/scripts/chep.py hop.gemini.md --recap`.
3. Đã có `<tên>.recap.md` thì dò lại từng việc với bản chép: nó hay sót việc nhỏ.
4. Bản chép trên máy không ghi ai nói: đừng gán lời cho ai nếu không có căn cứ trong câu. Không tự điền người làm hay hạn.
5. Đưa người dùng danh sách câu cần nghe lại kèm mốc phút. Chỉ sửa cột "Đã xác nhận" khi họ xác nhận.
6. Không tự gửi recap cho ai.

Bạn là model chạy trên mạng thì nội dung bản chép cũng đi ra ngoài khi bạn đọc nó. Người dùng cấm gửi cả phần chữ thì nói rõ điều này rồi dừng ở bước chép.

# Recap họp bằng AI, tiếng Việt

Từ file ghi âm hoặc video họp ra chữ, rồi ra biên bản có việc, người làm, hạn. Có hai cách chép:

| | Chép trên máy | Chép bằng Gemini |
|---|---|---|
| File ghi âm | **không rời máy** | gửi lên mạng |
| Chi phí | 0đ | khoảng 3.000đ cho cuộc họp 33 phút, gồm cả viết recap (ước tính theo giá niêm yết của OpenRouter) |
| Tách ai nói câu nào | không | có |
| Tên riêng, từ tiếng Anh | hay sai | tốt hơn, dặn trước được |
| Nên dùng khi | họp có lương, giá, thông tin khách | họp được phép gửi file đi, cần biên bản kỹ |

## Không cần cài gì

1. Mở [trang TinyASR](https://dkaraush.github.io/tinyasr/web/) trên máy tính, chọn **Vietnamese**.
2. Bấm **Transcribe a file…**, chọn file ghi âm hoặc video. Lần đầu nó tải bộ nghe khoảng 37 MB.
3. Chép chữ ra, che tên và số tiền nếu cần, rồi dán vào ChatGPT, Claude hoặc Gemini kèm [câu lệnh recap](skill/cau-lenh/recap.md).

Thử ngày 30/12/2026: thả file vào thì trang không gửi dữ liệu nào ra ngoài, ngắt mạng vẫn chép được. Mới thử tới file 10 phút, file dài hơn thì nên dùng lệnh ở dưới. Trang này của người làm TinyASR, không phải của Diginno.

## Chạy bằng lệnh

Cần Python 3.9 trở lên và ffmpeg.

```bash
export API_KEY=...                          # lấy ở openrouter.ai/keys

# Từ video ra thẳng recap: Gemini nghe, chép, rồi viết recap
python3 skill/scripts/chep.py hop.mp4 --gemini --recap --nguoi "Lan, Minh" --tu-rieng "MISA, KiotViet"

# Không muốn gửi file ghi âm: máy mình chép, Gemini chỉ đọc phần chữ để viết recap
uv tool install --python 3.12 tinyasr      # một lần, Linux x86-64 hoặc Mac chip M
python3 skill/scripts/chep.py hop.mp4 --recap

# Không gửi gì đi hết: chỉ chép trên máy, không cần API_KEY
python3 skill/scripts/chep.py hop.mp4
```

Mới có bản chép và vừa sửa lại vài tên trong đó thì viết lại recap bằng `python3 skill/scripts/chep.py hop.gemini.md --recap`.

Kết quả nằm cạnh file gốc: bản chép `hop.gemini.md` hoặc `hop.tren-may.md`, recap `hop.recap.md`.

- Mặc định gọi Gemini qua OpenRouter. Tài khoản cần còn ít nhất 0,5 USD thì OpenRouter mới nhận file âm thanh, dù mỗi cuộc họp tốn ít hơn thế. Dùng cổng khác kiểu OpenAI thì đặt thêm `API_BASE` và `MODEL`.
- Gemini 3.8 Flash không gọi được thì tự đổi sang 3.7 Flash.
- Bộ lọc nội dung của Google đôi khi chặn nhầm một khúc bình thường (thử 7 file giọng đọc thì dính 1). Có cài TinyASR thì khúc đó tự chép trên máy và được ghi chú, chưa cài thì lệnh báo đúng khúc nào.
- Mạng rớt giữa chừng thì chạy lại đúng lệnh cũ, chỉ khúc bị lỗi mới gửi lại.
- Video thì chỉ lấy phần tiếng, Gemini không nhìn slide hay màn hình chia sẻ.
- Họp có lương, giá, thông tin khách thì đừng dùng `--recap`: phần chữ vẫn được gửi đi.
- Recap vẫn có thể sót việc. Xem lại bảng việc và mục "câu cần nghe lại" trước khi gửi cho mọi người.

## Cài làm skill cho AI

Thư mục `skill/` có đủ script, câu lệnh và mẫu biên bản, chép nguyên thư mục là dùng được:

```bash
cp -r skill ~/.claude/skills/recap-hop-ai            # Claude Code
cp -r skill ~/.codex/skills/recap-hop-ai             # Codex
cp -r skill ~/.config/opencode/skills/recap-hop-ai   # OpenCode
```

Rồi bảo nó: "Recap giúp mình file hop.mp4, họp có Lan và Minh".

## Có hai bản chép thì so với nhau

AI tóm tắt chỉ đọc chữ, không nghe file, nên câu nghe nhầm mà đọc vẫn xuôi thì nó tin luôn. Chép bằng cả hai cách rồi dùng [câu lệnh so hai bản](skill/cau-lenh/so-hai-ban.md): nó chỉ ra những câu có ngày, tên, số tiền mà hai máy nghe khác nhau, bạn chỉ phải nghe lại mấy câu đó.

## Số đo

Máy i5-14600K, không dùng card đồ hoạ, 30/12/2026.

| Phép thử | Kết quả |
|---|---|
| Họp thật 33 phút, chép trên máy bằng lệnh | 50 giây |
| Video họp đó, Gemini chép rồi viết recap (`--gemini --recap`) | 60 giây, đo qua một cổng Gemini khác, bản 3.7 Flash |
| Cuộc họp đó, so chữ với bản Gemini | lệch khoảng 15% số từ, chưa có người nghe lại để chấm bên nào đúng |
| File giọng đọc 10 phút, chép trên trang web | 27 giây |
| 4 đoạn tổng 171 giây | TinyASR 7 giây, Whisper large-v3-turbo 72 giây |

Đo ít, trên một máy. Đừng coi là chuẩn chung.

## Trong bộ này

- `skill/SKILL.md`: để Claude Code, Codex hoặc OpenCode tự làm cả quy trình.
- `skill/scripts/chep.py`: gọi Gemini hoặc TinyASR bóc tách video, ghi âm ra chữ, rồi gọi Gemini viết recap.
- `skill/cau-lenh/`: câu lệnh recap và so hai bản chép.
- `skill/mau-bien-ban.md`: mẫu biên bản một trang.

Bộ nghe [TinyASR](https://github.com/dkaraush/tinyasr) và gói lệnh [tinyasr-python](https://github.com/yshalsager/tinyasr-python) là của tác giả khác, có giấy phép riêng. Phần còn lại do [Diginno](https://diginno.net/go/gh-recaphop-diginno) làm, giấy phép MIT.

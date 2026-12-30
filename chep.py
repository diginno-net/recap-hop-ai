#!/usr/bin/env python3
"""Từ video hoặc ghi âm cuộc họp ra chữ, rồi ra recap. Chỉ cần Python 3.9+ và ffmpeg.

  python3 chep.py hop.mp4                                   # chép trên máy bằng TinyASR, file không gửi đi đâu
  python3 chep.py hop.mp4 --gemini --nguoi "Lan, Minh"      # chép bằng Gemini, tách người nói, có gửi tiếng lên mạng
  python3 chep.py hop.mp4 --gemini --recap                  # chép xong gọi Gemini viết recap luôn
  python3 chep.py hop.mp4 --recap                           # chép trên máy, chỉ gửi phần chữ cho Gemini viết recap

--gemini và --recap đọc API_KEY từ biến môi trường. Mặc định gọi OpenRouter; đổi API_BASE, MODEL nếu dùng cổng khác kiểu OpenAI.
Kết quả ghi cạnh file gốc: <tên>.tren-may.md hoặc <tên>.gemini.md, và <tên>.recap.md
"""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KHUC = 120  # giây mỗi khúc gửi Gemini: gửi cả buổi một lần thì dễ mất đoạn, và mốc phút dễ sai
LENH = """Chép lại đúng lời nói trong đoạn ghi âm cuộc họp tiếng Việt này.
- Mỗi lượt nói một dòng, mở đầu bằng tên người nói: {nguoi}. Không chắc ai nói thì ghi "Chưa rõ:".
- Giữ đúng các từ riêng: {tu}.
- Chỗ nghe không rõ ghi [không rõ]. Không tóm tắt, không thêm ý, không ghi mốc giờ.
- Đoạn không có tiếng nói thì trả về đúng một dòng: [im lặng]."""


def chay(*lenh):
    r = subprocess.run(lenh, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Lỗi khi chạy {lenh[0]}: {r.stderr.strip()[-300:]}")
    return r


def moc(giay):
    return f"{int(giay) // 3600:02d}:{int(giay) % 3600 // 60:02d}:{int(giay) % 60:02d}"


def tren_may(wav, _):
    exe = shutil.which("tinyasr") or sys.exit("Chưa có TinyASR. Cài một lần: uv tool install --python 3.12 tinyasr")
    manh = json.loads(chay(exe, "transcribe", str(wav), "--model", "vi", "--threads", str(min(4, os.cpu_count() or 2)), "--json").stdout)
    doan, dau, chu = [], 0, ""
    for w in (w for p in manh["pieces"] for w in p["words"]):
        if chu and w["start"] - dau > (30 if chu.endswith((".", "?", "!")) else 60):
            doan.append((dau, chu))
            chu = ""
        if not chu:
            dau = w["start"]
        chu += ("" if not chu or w.get("join") else " ") + w["text"]
    return doan + ([(dau, chu)] if chu else [])


def im_lang(mp3):
    m = re.search(r"mean_volume: (-?[\d.]+) dB", chay("ffmpeg", "-nostdin", "-i", str(mp3), "-af", "volumedetect", "-f", "null", "-").stderr)
    return bool(m) and float(m.group(1)) < -45


def goi_gemini(noi_dung):
    """Trả về (chữ, USD). Lỗi thì ném RuntimeError kèm lý do đọc được."""
    base, model = os.environ.get("API_BASE", "https://openrouter.ai/api/v1").rstrip("/"), os.environ.get("MODEL", "google/gemini-3.8-flash")
    than = json.dumps({"model": model, "temperature": 0, "max_tokens": 16000, "messages": [{"role": "user", "content": noi_dung}]}).encode()
    ly_do = ""
    for lan in range(3):
        if lan:
            time.sleep(5 * lan)
        try:
            q = urllib.request.Request(base + "/chat/completions", than, {
                "Authorization": "Bearer " + os.environ["API_KEY"], "Content-Type": "application/json", "User-Agent": "recap-hop-ai/1.1"})
            d = json.load(urllib.request.urlopen(q, timeout=240))
            chu = (d["choices"][0]["message"]["content"] or "").strip()
            if d["choices"][0].get("finish_reason") == "length":
                ly_do = "Gemini trả lời quá dài nên bị cắt"
                break
            if chu:
                return chu, (d.get("usage") or {}).get("cost") or 0
            ly_do = "Gemini trả về rỗng"
        except urllib.error.HTTPError as e:
            ly_do = {401: "sai API_KEY", 402: "tài khoản hoặc khoá không đủ tiền (OpenRouter cần còn ít nhất 0,5 USD mới nhận file âm thanh)", 403: "khoá không được dùng model này", 404: "không có model này"}.get(e.code, f"lỗi {e.code}")
            if e.code not in (429, 500, 502, 503):
                break
        except (OSError, KeyError, IndexError, ValueError, TypeError) as e:
            ly_do = f"lỗi mạng hoặc dữ liệu ({type(e).__name__})"
    raise RuntimeError(ly_do)


def chep_khuc(mp3, a):
    if im_lang(mp3):  # khúc im lặng thì không gửi, model hay tự nghĩ ra lời
        return "[im lặng]", 0
    lenh = LENH.format(nguoi=a.nguoi or "Người 1, Người 2, Người 3", tu=a.tu_rieng or "(không có)")
    try:
        return goi_gemini([{"type": "text", "text": lenh}, {"type": "input_audio", "input_audio": {
            "data": base64.b64encode(mp3.read_bytes()).decode(), "format": "mp3"}}])
    except RuntimeError as e:
        return f"[KHÔNG CHÉP ĐƯỢC: {e}]", 0


def bang_gemini(wav, a):
    chay("ffmpeg", "-nostdin", "-v", "error", "-i", str(wav), "-f", "segment", "-segment_time", str(KHUC), "-b:a", "64k", str(wav.parent / "k%04d.mp3"))
    khuc = sorted(wav.parent.glob("k*.mp3"))
    with ThreadPoolExecutor(4) as ex:
        kq = list(ex.map(lambda k: chep_khuc(k, a), khuc))
    if tien := sum(t for _, t in kq):
        print(f"Tiền chép: {tien:.4f} USD")
    return [(i * KHUC, chu) for i, (chu, _) in enumerate(kq)]


def viet_recap(ban_chep, a):
    lenh = (Path(__file__).resolve().parent / "cau-lenh/recap.md").read_text(encoding="utf-8").split("```")[1].strip()
    them = f"\nNgười dự họp: {a.nguoi}." if a.nguoi else ""
    chu, tien = goi_gemini(f"{lenh}{them}\nTrả về Markdown, không lời dẫn.\n\nBẢN CHÉP:\n{ban_chep}")
    if tien:
        print(f"Tiền viết recap: {tien:.4f} USD")
    return chu


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    p.add_argument("--gemini", action="store_true", help="chép bằng Gemini thay vì trên máy")
    p.add_argument("--recap", action="store_true", help="chép xong thì gọi Gemini viết recap (gửi phần chữ lên mạng)")
    p.add_argument("--nguoi", default="", help='tên người họp, ví dụ "Lan, Minh"')
    p.add_argument("--tu-rieng", default="", help='tên sản phẩm, phần mềm, ví dụ "MISA, KiotViet"')
    a = p.parse_args()
    src = Path(a.file).expanduser()
    if not src.is_file():
        sys.exit(f"Không thấy file {src}")
    if not shutil.which("ffmpeg"):
        sys.exit("Chưa có ffmpeg. Cài ffmpeg trước rồi chạy lại.")
    if (a.gemini or a.recap) and not os.environ.get("API_KEY"):
        sys.exit("Thiếu API_KEY. Lấy ở openrouter.ai/keys rồi chạy: export API_KEY=...")
    dau = time.time()
    with tempfile.TemporaryDirectory() as t:
        wav = Path(t) / "a.wav"
        chay("ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(wav))
        doan = (bang_gemini if a.gemini else tren_may)(wav, a)
    ra = src.with_name(src.stem + (".gemini.md" if a.gemini else ".tren-may.md"))
    ghi_chu = "Bản máy chép, chưa có người nghe lại. Câu có ngày, tên, số tiền thì nghe lại trước khi chốt."
    ban_chep = "\n\n".join(f"## [{moc(s)}]\n{c}" for s, c in doan)
    ra.write_text(f"# {src.name}\n\n> {ghi_chu}\n\n{ban_chep}\n", encoding="utf-8")
    print(f"Chép xong sau {time.time() - dau:.0f} giây: {ra}")
    if loi := [moc(s) for s, c in doan if "KHÔNG CHÉP ĐƯỢC" in c]:
        sys.exit(f"Còn đoạn chưa chép được: {', '.join(loi)}. Mở file xem lý do, chạy lại trước khi làm recap.")
    if a.recap:
        try:
            chu = viet_recap(ban_chep, a)
        except RuntimeError as e:
            sys.exit(f"Chưa viết được recap: {e}. Bản chép vẫn còn ở {ra}")
        rc = src.with_name(src.stem + ".recap.md")
        rc.write_text(f"> Recap do AI viết từ bản máy chép. Nghe lại các câu ở mục cuối trước khi gửi hoặc giao việc.\n\n{chu}\n", encoding="utf-8")
        print(f"Recap xong sau {time.time() - dau:.0f} giây: {rc}")


if __name__ == "__main__":
    main()

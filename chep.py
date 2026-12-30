#!/usr/bin/env python3
"""Chép ghi âm cuộc họp ra chữ. Chỉ cần Python 3.9+ và ffmpeg.

  python3 chep.py hop.mp4                                   # chép trên máy bằng TinyASR, file không gửi đi đâu
  python3 chep.py hop.mp4 --gemini --nguoi "Lan, Minh"      # chép bằng Gemini, tách người nói, có gửi file lên mạng

Bản --gemini đọc API_KEY từ biến môi trường. Mặc định gọi OpenRouter; đổi API_BASE, MODEL nếu dùng cổng khác kiểu OpenAI.
Kết quả ghi cạnh file ghi âm: <tên>.tren-may.md hoặc <tên>.gemini.md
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


def goi_gemini(mp3, a):
    base, model = os.environ.get("API_BASE", "https://openrouter.ai/api/v1").rstrip("/"), os.environ.get("MODEL", "google/gemini-3.8-flash")
    than = {"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": LENH.format(nguoi=a.nguoi or "Người 1, Người 2, Người 3", tu=a.tu_rieng or "(không có)")},
        {"type": "input_audio", "input_audio": {"data": base64.b64encode(mp3.read_bytes()).decode(), "format": "mp3"}}]}]}
    for lan in range(3):
        try:
            q = urllib.request.Request(base + "/chat/completions", json.dumps(than).encode(),
                                       {"Authorization": "Bearer " + os.environ["API_KEY"], "Content-Type": "application/json", "User-Agent": "recap-hop-ai/1.0"})
            d = json.load(urllib.request.urlopen(q, timeout=180))
            return (d["choices"][0]["message"]["content"] or "").strip(), (d.get("usage") or {}).get("cost") or 0
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or lan == 2:
                ly_do = {401: "sai API_KEY", 402: "tài khoản hết tiền", 404: "không có model này"}.get(e.code, f"lỗi {e.code}")
                return f"[KHÔNG CHÉP ĐƯỢC: {ly_do}]", 0
        except (OSError, KeyError, ValueError, TypeError) as e:
            if lan == 2:
                return f"[KHÔNG CHÉP ĐƯỢC: {type(e).__name__}]", 0
        time.sleep(5 * (lan + 1))


def bang_gemini(wav, a):
    if not os.environ.get("API_KEY"):
        sys.exit("Thiếu API_KEY. Lấy ở openrouter.ai/keys rồi chạy: export API_KEY=...")
    chay("ffmpeg", "-nostdin", "-v", "error", "-i", str(wav), "-f", "segment", "-segment_time", str(KHUC), "-b:a", "64k", str(wav.parent / "k%04d.mp3"))
    khuc = sorted(wav.parent.glob("k*.mp3"))
    with ThreadPoolExecutor(4) as ex:  # khúc im lặng thì không gửi, model hay tự nghĩ ra lời
        kq = list(ex.map(lambda k: ("[im lặng]", 0) if im_lang(k) else goi_gemini(k, a), khuc))
    if tien := sum(t for _, t in kq):
        print(f"Chi phí: {tien:.4f} USD")
    return [(i * KHUC, chu) for i, (chu, _) in enumerate(kq)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    p.add_argument("--gemini", action="store_true", help="chép bằng Gemini thay vì trên máy")
    p.add_argument("--nguoi", default="", help='tên người họp, ví dụ "Lan, Minh"')
    p.add_argument("--tu-rieng", default="", help='tên sản phẩm, phần mềm, ví dụ "MISA, KiotViet"')
    a = p.parse_args()
    src = Path(a.file).expanduser()
    if not src.is_file():
        sys.exit(f"Không thấy file {src}")
    if not shutil.which("ffmpeg"):
        sys.exit("Chưa có ffmpeg. Cài ffmpeg trước rồi chạy lại.")
    dau = time.time()
    with tempfile.TemporaryDirectory() as t:
        wav = Path(t) / "a.wav"
        chay("ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(wav))
        doan = (bang_gemini if a.gemini else tren_may)(wav, a)
    ra = src.with_name(src.stem + (".gemini.md" if a.gemini else ".tren-may.md"))
    ghi_chu = "Bản máy chép, chưa có người nghe lại. Câu có ngày, tên, số tiền thì nghe lại trước khi chốt."
    ra.write_text(f"# {src.name}\n\n> {ghi_chu}\n\n" + "\n\n".join(f"## [{moc(s)}]\n{c}" for s, c in doan) + "\n", encoding="utf-8")
    print(f"Xong sau {time.time() - dau:.0f} giây: {ra}")
    if loi := [moc(s) for s, c in doan if "KHÔNG CHÉP ĐƯỢC" in c]:
        sys.exit(f"Còn đoạn chưa chép được: {', '.join(loi)}. Mở file xem lý do, chạy lại trước khi làm recap.")


if __name__ == "__main__":
    main()

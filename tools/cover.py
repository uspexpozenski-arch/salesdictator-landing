#!/usr/bin/env python3
"""Обложка для статьи или услуги в едином стиле сайта (сервис PoYo, модель nano-banana-3).

  python3 tools/cover.py balance
  python3 tools/cover.py <имя-файла> "<что изображено, по-английски>"

Имя файла = последний кусок адреса статьи (для услуги — с приставкой usluga-).
Результат: img/covers/<имя>.jpg, 1200×675. Ключ берётся из .env (IMAGE_API_KEY) и нигде не печатается.
После этого запустить python3 build.py — обложка сама встанет в карточку и на страницу.
"""
import json, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.poyo.ai"
STYLE = (
    "Minimalist 3D isometric illustration, deep dark navy background (#080d1a), glowing electric blue (#3b82f6) "
    "neon accents and soft blue rim light, translucent glass and matte dark surfaces, faint grid floor, clean centered "
    "composition with empty space around the subject, premium tech product style, consistent series look. "
    "Absolutely no text, no letters, no numbers, no logos, no watermark, no human faces. Subject: "
)


def key():
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("IMAGE_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("в .env нет IMAGE_API_KEY")


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path, method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "image-client/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"code": e.code, "error": e.read().decode("utf-8", "replace")[:400]}


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "balance":
        r = call("GET", "/api/user/balance")
        print("кредитов:", (r.get("data") or {}).get("credits_amount", r.get("error", r.get("code"))))
        return
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    name, subject = sys.argv[1], sys.argv[2]
    r = call("POST", "/api/generate/submit", {"model": "nano-banana-3", "input": {
        "prompt": STYLE + subject, "size": "16:9", "resolution": "1K", "output_format": "png"}})
    task = (r.get("data") or {}).get("task_id")
    if not task:
        raise SystemExit("не отправилось: " + json.dumps(r, ensure_ascii=False)[:300])
    for _ in range(90):
        time.sleep(4)
        d = call("GET", "/api/generate/status/" + task).get("data") or {}
        if d.get("status") == "failed":
            raise SystemExit("не удалось: " + str(d.get("error_message")))
        if d.get("status") == "finished":
            out = ROOT / "img" / "covers" / f"{name}.jpg"
            out.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
                req = urllib.request.Request(d["files"][0]["file_url"], headers={"User-Agent": "image-client/1.0"})
                with urllib.request.urlopen(req, timeout=120) as f:
                    tmp.write(f.read())
                tmp.flush()
                subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "-Z", "1200", tmp.name, "--out", str(out)],
                               check=True, capture_output=True)
            print("готово:", out.relative_to(ROOT), f"· списано кредитов: {d.get('credits_amount')}")
            return
    raise SystemExit("не дождался результата")


if __name__ == "__main__":
    main()

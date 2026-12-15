import os, re, shutil, tempfile
from urllib.parse import urlparse
from flask import Flask, request, send_file, jsonify, send_from_directory, after_this_request
import yt_dlp

app = Flask(__name__, static_folder="static")
HOSTS = ("tiktok.com", "vm.tiktok.com", "vt.tiktok.com")

def es_tiktok(url):
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    return any(host == h or host.endswith("." + h) for h in HOSTS)

@app.get("/")
def home():
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)), "index.html")

@app.post("/api/descargar")
def descargar():
    url = (request.json or {}).get("url", "").strip()
    if not es_tiktok(url):
        return jsonify(error="Pega un enlace válido de TikTok."), 400
    tmp = tempfile.mkdtemp()
    opts = {
        "outtmpl": os.path.join(tmp, "%(id)s.%(ext)s"),
        "format": "b/bv*+ba",
        "merge_output_format": "mp4",
        "quiet": True,
        "noplaylist": True,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            ruta = ydl.prepare_filename(info)
            if not os.path.exists(ruta):
                ruta = os.path.splitext(ruta)[0] + ".mp4"
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return jsonify(error="No se pudo descargar. Revisa que el video sea público."), 500

    @after_this_request
    def limpiar(resp):
        shutil.rmtree(tmp, ignore_errors=True)
        return resp

    nombre = re.sub(r"[^\w\-]", "_", info.get("id", "tiktok")) + ".mp4"
    return send_file(ruta, as_attachment=True, download_name=nombre)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

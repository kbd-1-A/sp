#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音黑白漫画剧情号 · 一键出片 Web 工具
------------------------------------------------------------
本地服务（stdlib http.server，零依赖）。接收图片 + 每镜时长/字幕，
后台跑已验证的 ffmpeg 流水线（超采样 + lanczos + tblend 运动模糊），
产出 4:3 或 9:16 / 60fps / 黑白漫画线稿视频。

启动: python app.py  (默认 http://localhost:8777)
"""
import os
import io
import re
import json
import uuid
import base64
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# 所有路径基于本文件定位，clone 到任意目录均可直接运行
WEBAPP = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(WEBAPP)
FRAMES_DIR = os.path.join(REPO, "assets", "frames")
JOBS_DIR = os.path.join(WEBAPP, "jobs")
# ffmpeg 优先从 PATH 探测，回退到常见 Windows WinGet 安装位置
FFMPEG = shutil.which("ffmpeg") or r"C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
PORT = 8777
os.makedirs(JOBS_DIR, exist_ok=True)

# 现有样片（与 build_sample.py 的 SHOTS 同步）
SAMPLE = [
    ("first_person_view__young_adult_2026-08-28T05-06-22.png", 6, "你有没有过这种感觉——"),
    ("late_night_office__young_perso_2026-08-28T05-06-23.png", 8, "明明什么都没做错，却累得像打了一场输了的仗。"),
    ("split_manga_panel__left_side_p_2026-08-28T05-06-26.png", 8, "刷到别人的生活，突然觉得自己白活了。"),
    ("multi_panel_manga__same_protag_2026-08-28T05-06-28.png", 8, "于是你更努力：健身、读书、熬夜、内卷。"),
    ("protagonist_slumped_in_office__2026-08-28T05-06-23.png", 8, "可越努力，越焦虑。像个追着自己尾巴跑的陀螺。"),
    ("Q_version_chibi_protagonist_ti_2026-08-28T05-06-23.png", 8, "“应该”这两个字，勒得人喘不过气。"),
    ("protagonist_looking_out_of_a_w_2026-08-28T05-07-43.png", 8, "直到有一天，我看见一只猫。"),
    ("protagonist_with_a_relieved_ge_2026-08-28T05-07-38.png", 8, "它什么都不“应该”，却活得很自在。"),
    ("protagonist_turning_off_a_phon_2026-08-28T05-07-42.png", 8, "我决定，先放过自己。"),
    ("protagonist_walking_away_in_su_2026-08-28T05-07-32.png", 8, "不卷了。不是认输，是终于学会，为自己活一次。"),
    ("manga_style_end_card__simple_m_2026-08-28T05-07-37.png", 7, "关注我，一起停止内耗。"),
]

JOBS = {}
JOBS_LOCK = threading.Lock()

# ---------------------------------------------------------------------------
# ffmpeg 流水线（与已验证的"终杀组合"一致）
# ---------------------------------------------------------------------------
def build_filter(out_w, out_h, zoom, fps, duration):
    frames = max(1, int(round(duration * fps)))
    inc = (zoom - 1.0) / frames
    # 超采样画布（2.667x）与 zoompan 中间画布（2x），保证降采样充足、lanczos 抑制振铃
    cw, ch = int(round(out_w * 2.6667)), int(round(out_h * 2.6667))
    zpw, zph = int(round(out_w * 2)), int(round(out_h * 2))
    return (
        f"scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch},"
        f"zoompan=z='min(zoom+{inc:.6f},{zoom})':d={frames}:fps={fps}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={zpw}x{zph},"
        f"scale={out_w}x{out_h}:flags=lanczos,tblend=all_mode=average"
    )

def sec_to_ass(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60)
    cs = int(round((t % 1) * 100))
    if cs >= 100: cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def write_ass(shots, out_w, out_h, path):
    font = max(28, round(42 * out_w / 960))
    lines = [
        "[Script Info]", "Title: douyin_manga", "ScriptType: v4.00+",
        f"PlayResX: {out_w}", f"PlayResY: {out_h}", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,Microsoft YaHei,{font},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,2,30,30,50,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    t = 0.0
    for sh in shots:
        dur = float(sh.get("duration", 6))
        text = sh.get("subtitle", "") or ""
        esc = text.replace("\\", "\\\\").replace(",", "\\,").replace("{", "\\{").replace("}", "\\}")
        lines.append(f"Dialogue: 0,{sec_to_ass(t)},{sec_to_ass(t+dur)},Default,,0,0,0,,{esc}")
        t += dur
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

def decode_image(data_url):
    """data:image/png;base64,xxxx -> (ext, bytes)"""
    m = re.match(r"^data:(image/\w+);base64,(.*)$", data_url, re.S)
    if not m:
        raise ValueError("图片格式不支持，请用 dataURL")
    mime, b64 = m.group(1), m.group(2)
    ext = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(mime, "png")
    return ext, base64.b64decode(b64)

def run(cmd, cwd=None):
    subprocess.run(cmd, check=True, cwd=cwd,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)

def render_job(job_id, shots, settings):
    job = JOBS[job_id]
    work = os.path.join(JOBS_DIR, job_id)
    os.makedirs(work, exist_ok=True)
    # 比例选择：9:16 竖版（抖音主流）或 4:3 横版
    ratio = str(settings.get("ratio", "4:3"))
    if ratio == "9:16":
        out_w, out_h = 1080, 1920
    else:
        out_w, out_h = 960, 720
    fps = int(settings.get("fps", 60))
    zoom = float(settings.get("zoom", 1.08))

    try:
        job["state"] = "running"
        job["message"] = "正在解码图片…"
        # 1) 解码图片到 frames/
        img_paths = []
        for i, sh in enumerate(shots, 1):
            if sh.get("image"):
                ext, data = decode_image(sh["image"])
            elif sh.get("server_file"):
                src = os.path.join(FRAMES_DIR, os.path.basename(sh["server_file"]))
                if not os.path.exists(src):
                    raise FileNotFoundError(f"找不到服务器样片: {src}")
                with open(src, "rb") as f:
                    data = f.read()
                ext = src.rsplit(".", 1)[-1]
            else:
                raise ValueError("镜头缺少图片")
            p = os.path.join(work, f"shot_{i:03d}.{ext}")
            with open(p, "wb") as f:
                f.write(data)
            img_paths.append(p)

        total = len(img_paths)
        # 2) 逐镜 zoompan 微动效
        clips = []
        for i, (img, sh) in enumerate(zip(img_paths, shots), 1):
            dur = max(1, float(sh.get("duration", 6)))
            vf = build_filter(out_w, out_h, zoom, fps, dur)
            out = os.path.join(work, f"clip_{i:03d}.mp4")
            cmd = [
                FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                "-r", str(fps), "-loop", "1", "-i", img,
                "-vf", vf,
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-r", str(fps), "-t", str(dur), out,
            ]
            run(cmd)
            clips.append(out)
            job["progress"] = round(0.8 * i / total, 3)
            job["message"] = f"镜头 {i}/{total} 完成"

        # 3) 拼接
        job["progress"] = 0.85
        job["message"] = "拼接中…"
        concat_list = os.path.join(work, "concat_list.txt")
        with open(concat_list, "w", encoding="utf-8") as f:
            for c in clips:
                f.write(f"file '{os.path.basename(c)}'\n")
        no_subs = os.path.join(work, "no_subs.mp4")
        run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_list,
            "-c", "copy", no_subs,
        ], cwd=work)

        # 4) 字幕烧入（相对路径规避 Windows 中文/冒号坑）
        job["progress"] = 0.92
        job["message"] = "烧入字幕…"
        ass = os.path.join(work, "subs.ass")
        write_ass(shots, out_w, out_h, ass)
        final = os.path.join(work, "final.mp4")
        run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", "no_subs.mp4",
            "-vf", "subtitles='subs.ass'",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
            "-r", str(fps), final,
        ], cwd=work)

        job["state"] = "done"
        job["progress"] = 1.0
        job["message"] = "完成"
        job["final"] = final
        job["size"] = os.path.getsize(final)
    except Exception as e:
        job["state"] = "error"
        job["message"] = f"失败: {e}"

# ---------------------------------------------------------------------------
# HTTP 处理
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    def _send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(length)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/" or path == "/index.html":
            self._serve_file(os.path.join(WEBAPP, "index.html"), "text/html; charset=utf-8")
        elif path == "/api/health":
            self._send_json({"ok": True})
        elif path == "/api/sample":
            self._send_json({
                "shots": [{"server_file": n, "duration": d, "subtitle": s} for n, d, s in SAMPLE]
            })
        elif path.startswith("/api/frame/"):
            name = path.rsplit("/", 1)[-1]
            fp = os.path.join(FRAMES_DIR, os.path.basename(name))
            if os.path.exists(fp):
                self._serve_file(fp, "image/png")
            else:
                self.send_error(404)
        elif path.startswith("/api/status/"):
            jid = path.rsplit("/", 1)[-1]
            with JOBS_LOCK:
                job = JOBS.get(jid)
            if not job:
                self._send_json({"state": "not_found"}, 404)
            else:
                self._send_json({
                    "state": job["state"], "progress": job["progress"],
                    "message": job["message"],
                    "size": job.get("size"),
                })
        elif path.startswith("/api/video/"):
            jid = path.rsplit("/", 1)[-1]
            with JOBS_LOCK:
                job = JOBS.get(jid)
            if not job or job.get("state") != "done" or not job.get("final"):
                self.send_error(404)
            else:
                self._serve_file_range(job["final"], "video/mp4")
        else:
            self.send_error(404)

    def do_POST(self):
        path = self.path.split("?")[0]
        if path == "/api/render":
            try:
                data = json.loads(self._read_body().decode("utf-8"))
                shots = data.get("shots", [])
                settings = data.get("settings", {})
                if not shots:
                    return self._send_json({"error": "没有镜头"}, 400)
                jid = uuid.uuid4().hex
                with JOBS_LOCK:
                    JOBS[jid] = {"state": "queued", "progress": 0.0,
                                 "message": "排队中…", "final": None, "size": None}
                t = threading.Thread(target=render_job, args=(jid, shots, settings), daemon=True)
                t.start()
                self._send_json({"job_id": jid})
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
        else:
            self.send_error(404)

    # ---- 文件服务（含 range 支持，便于 <video> 拖拽） ----
    def _serve_file(self, fp, ctype):
        try:
            with open(fp, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(data)
        except Exception:
            self.send_error(404)

    def _serve_file_range(self, fp, ctype):
        size = os.path.getsize(fp)
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            parts = rng[6:].split("-")
            start = int(parts[0]) if parts[0] else 0
            end = int(parts[1]) if len(parts) > 1 and parts[1] else size - 1
            end = min(end, size - 1)
            length = end - start + 1
            with open(fp, "rb") as f:
                f.seek(start)
                chunk = f.read(length)
            self.send_response(206)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(chunk)
        else:
            with open(fp, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(data)

    def log_message(self, *args):
        pass  # 静默

if __name__ == "__main__":
    print(f"抖音漫画出片工具 → http://localhost:{PORT}")
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        httpd.shutdown()

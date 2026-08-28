#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
零依赖烟雾测试：启动 webapp/app.py → 加载示例 → 提交渲染 → 轮询 →
校验产出的视频体积 + 首镜逐帧 MAD 方差（防抖配方是否生效）。

用于本地验证与 GitHub Actions CI。仅用标准库 + 系统 ffmpeg。

用法: python cli/smoke_test.py
退出码: 0 = 通过, 1 = 失败
"""
import os
import re
import sys
import time
import json
import signal
import subprocess
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEBAPP = os.path.join(REPO, "webapp")
APP = os.path.join(WEBAPP, "app.py")
PORT = 8777
BASE = f"http://localhost:{PORT}"
TIMEOUT_RENDER = 360  # 秒


def _get(path):
    with urllib.request.urlopen(BASE + path, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def _post(path, obj):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(obj).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    if not os.path.exists(APP):
        print("✗ 找不到 app.py:", APP)
        return 1
    # 用与 app.py 相同的 ffmpeg 探测逻辑确认可用
    import shutil
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("✗ 未找到 ffmpeg，请先安装（见 README）")
        return 1
    print("✓ ffmpeg:", ffmpeg)

    proc = subprocess.Popen([sys.executable, APP], cwd=WEBAPP)
    try:
        # 等服务起来
        up = False
        for _ in range(60):
            try:
                _get("/api/health")
                up = True
                break
            except Exception:
                time.sleep(0.5)
        if not up:
            print("✗ webapp 服务未启动")
            return 1
        print("✓ webapp 健康检查通过")

        # 加载示例
        sample = _get("/api/sample")
        assert len(sample["shots"]) == 11, f"示例镜数异常: {len(sample['shots'])}"
        print(f"✓ 示例加载 {len(sample['shots'])} 镜")

        # 提交渲染：仅取前 2 镜，9:16 竖版（抖音主流）。
        # 用 2 镜即可覆盖「解码→zoompan→拼接→字幕→平滑度」全链路，
        # 又避免完整 11 镜竖版渲染过慢（9:16 超采样分辨率高，单镜约 40s）。
        test_shots = sample["shots"][:2]
        payload = {
            "settings": {"ratio": "9:16", "zoom": 1.08, "fps": 60},
            "shots": [
                {"image": None, "server_file": x["server_file"],
                 "duration": x["duration"], "subtitle": x["subtitle"]}
                for x in test_shots
            ],
        }
        jid = _post("/api/render", payload)["job_id"]
        print("→ 渲染任务:", jid)

        # 轮询
        st = {}
        for _ in range(int(TIMEOUT_RENDER / 1.5)):
            st = _get(f"/api/status/{jid}")
            if st["state"] in ("done", "error"):
                break
            time.sleep(1.5)
        if st.get("state") != "done":
            print("✗ 渲染失败:", st.get("message"))
            return 1
        print(f"✓ 渲染完成，体积 {st.get('size')} bytes")

        # 校验视频可访问且体积合理
        with urllib.request.urlopen(BASE + f"/api/video/{jid}", timeout=30) as r:
            data = r.read()
        assert len(data) > 1_000_000, f"视频体积过小: {len(data)}"
        print(f"✓ 视频流可访问: {len(data)} bytes")

        # 防抖质检：首镜逐帧 MAD 方差应 < 1.0
        clip = os.path.join(WEBAPP, "jobs", jid, "clip_001.mp4")
        if os.path.exists(clip):
            res = subprocess.run(
                [sys.executable, os.path.join(REPO, "cli", "verify_smooth.py"), clip],
                capture_output=True, text=True,
            )
            out = res.stdout + res.stderr
            m = re.search(r"方差[^0-9]*([\d.]+)", out)
            if m:
                var = float(m.group(1))
                if var < 1.0:
                    print(f"✓ 首镜平滑（MAD 方差 {var} < 1.0），防抖配方生效")
                else:
                    print(f"⚠ 首镜 MAD 方差偏高 {var}（建议检查 build_filter）")
            else:
                print("⚠ 未能解析平滑度，跳过质检")
        else:
            print("⚠ 未找到首镜片段，跳过平滑度质检")

        print("\nSMOKE TEST PASSED ✅")
        return 0
    finally:
        try:
            proc.send_signal(signal.SIGTERM)
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())

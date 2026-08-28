import subprocess, sys, os, re, shutil

# ffmpeg 优先从 PATH 探测，回退到常见 Windows WinGet 安装位置
FFMPEG = shutil.which("ffmpeg") or r"C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
FRAMES = 60
# 默认校验 cli/../output/clip_01.mp4（也可传参指定任意片段）
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CLIP = os.path.join(REPO, "output", "clip_01.mp4")
CLIP = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CLIP
RAW = os.path.join(os.path.dirname(os.path.abspath(CLIP)), "_verify.raw")

# 自动探测分辨率（兼容 4:3 / 9:16 任意比例），避免写死 960x720 导致帧字节数算错
probe = subprocess.run(
    [FFMPEG, "-hide_banner", "-i", CLIP],
    stderr=subprocess.PIPE, text=True,
)
m = re.search(r"Stream #\d+:\d+.*? (\d{2,5})x(\d{2,5})", probe.stderr)
if not m:
    print("✗ 无法探测视频分辨率")
    sys.exit(1)
W, H = int(m.group(1)), int(m.group(2))

# 取中段 1 秒（60fps=60帧）的灰度裸数据
cmd = [
    FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
    "-ss", "1.5", "-t", "1.0",
    "-i", CLIP,
    "-vf", "format=gray,fps=60",
    "-f", "rawvideo", "-pix_fmt", "gray",
    RAW
]
subprocess.run(cmd, check=True)

with open(RAW, "rb") as f:
    data = f.read()

frame_bytes = W * H
n = len(data) // frame_bytes
frames = [data[i*frame_bytes:(i+1)*frame_bytes] for i in range(n)]

def mad(a, b):
    s = 0
    # 逐字节做差（灰度，0-255）
    for x, y in zip(a, b):
        s += abs(x - y)
    return s / frame_bytes

mads = [mad(frames[i], frames[i+1]) for i in range(n-1)]
mean = sum(mads) / len(mads)
mx = max(mads)
mn = min(mads)
var = sum((m - mean)**2 for m in mads) / len(mads)

print(f"帧数: {n}  逐帧MAD(0-255灰度):")
print(f"  均值 = {mean:.3f}")
print(f"  最小 = {mn:.3f}   最大 = {mx:.3f}")
print(f"  方差 = {var:.4f}")
if var < 0.5:
    print("✅ 判定：运动平滑，微抖已被超采样抑制（MAD 方差低且稳定）")
elif var < 2.0:
    print("⚠️ 判定：基本平滑，但存在轻微不稳定（建议检查 zoom 幅度）")
else:
    print("⚠️ 判定：仍存在明显抖动或运动不稳")
os.remove(RAW)

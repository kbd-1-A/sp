import os
import sys
import shutil
import subprocess
import math

# 路径基于本文件定位（本文件位于 cli/，repo 根为上一级）
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES_DIR = os.path.join(REPO, "assets", "frames")
OUT_DIR = os.path.join(REPO, "output")
# ffmpeg 优先从 PATH 探测，回退到常见 Windows WinGet 安装位置
FFMPEG = shutil.which("ffmpeg") or r"C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
os.makedirs(OUT_DIR, exist_ok=True)

# 11 镜：文件名（由 ImageGen 返回，按生成顺序对应 镜1-11）、时长(秒)、字幕
SHOTS = [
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

def sec_to_ass(t):
    """秒数转为 ASS 时间 HH:MM:SS.cc"""
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    cs = int(round((t % 1) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def make_clip(img_path, duration, idx):
    """单镜：超采样 Ken Burns → 960x720/60fps，消除 zoompan 重采样微抖。

    关键修复：
    1. 先 scale 到 2560x1920 大画布（4:3），给 zoompan 充足像素源；
    2. zoompan 在 1920x1440 上算运动（s=1920x1440），而非直接出 960；
    3. 再用 lanczos 高质量降采样到 960x720；
    4. unsharp 抵消降采样发虚，保持线稿锐利。
    这样逐帧重采样的"网格游移"被平均掉，画面顺滑。
    """
    out_path = os.path.join(OUT_DIR, f"clip_{idx:02d}.mp4")
    frames = duration * 60
    # 从 1.0 缓慢 zoom 到 1.08（inc 仍按最终帧数计）
    inc = 0.08 / frames
    # 终杀组合：超采样(2560)→zoompan在1920算运动→lanczos降到960→时间域混合(tblend)
    # tblend 把每帧与上一帧平均 = 运动模糊，吃掉 zoompan 重采样尖刺，画面彻底丝滑。
    vf = (
        "scale=2560:1920:force_original_aspect_ratio=increase,crop=2560:1920,"
        f"zoompan=z='min(zoom+{inc:.6f},1.08)':d={frames}:fps=60:"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1440,"
        "scale=960:720:flags=lanczos,"
        "tblend=all_mode=average"
    )
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-r", "60", "-loop", "1", "-i", img_path,
        "-vf", vf,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-r", "60", "-t", str(duration),
        out_path
    ]
    print(f"[镜 {idx}] 生成 {duration}s 片段（超采样）→ {out_path}")
    subprocess.run(cmd, check=True)
    return out_path

def make_concat(clips):
    list_file = os.path.join(OUT_DIR, "concat_list.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for c in clips:
            f.write(f"file '{c}'\n")
    concat_out = os.path.join(OUT_DIR, "no_subs.mp4")
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-c", "copy",
        concat_out
    ]
    print(f"[拼接] 合并为 {concat_out}")
    subprocess.run(cmd, check=True)
    return concat_out

def make_ass():
    ass_path = os.path.join(OUT_DIR, "subs.ass")
    lines = []
    lines.append("[Script Info]")
    lines.append("Title: 反内耗样片")
    lines.append("ScriptType: v4.00+")
    lines.append("PlayResX: 960")
    lines.append("PlayResY: 720")
    lines.append("")
    lines.append("[V4+ Styles]")
    lines.append("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
    # 粗黑描边白字，底部居中
    lines.append("Style: Default,Microsoft YaHei,42,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,2,30,30,50,1")
    lines.append("")
    lines.append("[Events]")
    lines.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")

    t = 0.0
    for idx, (_, dur, text) in enumerate(SHOTS, 1):
        start = sec_to_ass(t)
        end = sec_to_ass(t + dur)
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}")
        t += dur

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[字幕] 生成 ASS → {ass_path}")
    return ass_path

def burn_subs(video_path, ass_path):
    final_path = os.path.join(OUT_DIR, "sample_01_final.mp4")
    # ffmpeg filter 语法在 Windows 下对含冒号/反斜杠/中文的路径极敏感，
    # 切换到字幕所在目录，用相对路径调用 subtitles 滤镜最稳。
    video_rel = os.path.basename(video_path)
    ass_rel = os.path.basename(ass_path)
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", video_rel,
        "-vf", f"subtitles='{ass_rel}'",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-r", "60",
        final_path
    ]
    print(f"[成片] 烧入字幕 → {final_path}")
    subprocess.run(cmd, check=True, cwd=OUT_DIR)
    return final_path

def main():
    clips = []
    for idx, (filename, duration, _) in enumerate(SHOTS, 1):
        img = os.path.join(FRAMES_DIR, filename)
        if not os.path.exists(img):
            raise FileNotFoundError(f"找不到图片: {img}")
        clip = make_clip(img, duration, idx)
        clips.append(clip)

    no_subs = make_concat(clips)
    ass = make_ass()
    final = burn_subs(no_subs, ass)
    print(f"\n✅ 样片完成: {final}")

if __name__ == "__main__":
    main()

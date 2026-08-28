# 样片 01 · 反内耗（抖音黑白漫画剧情号）

> 赛道：抖音黑白漫画剧情号（日漫黑白线稿 / 60fps 微动效 / 字幕驱动 / Q版+正比混合）
> 主题：反内耗 · 拒绝自我感动式努力
> 目标时长：约 85 秒
> 画幅：4:3（960×720）· 60fps · H.264
> 调性：纯黑白线稿，第一人称内心独白 + 隐喻画面

---

## 一、文案（第一人称独白，字幕驱动）

你有没有过这种感觉——
明明什么都没做错，却累得像打了一场输了的仗。

刷到别人的生活，突然觉得自己白活了。
于是你更努力：健身、读书、熬夜、内卷。
可越努力，越焦虑。
像个追着自己尾巴跑的陀螺。

"应该"这两个字，勒得人喘不过气。
应该买房、应该结婚、应该永远优秀。

直到有一天，我看见一只猫。
它什么都不"应该"，却活得很自在。
我突然懂了：
不是我不行，是那场游戏本身就有问题。

我决定，先放过自己。
不卷了。
不是认输，是终于学会，为自己活一次。

关注我，一起停止内耗。

---

## 二、分镜表（11 镜）

| 镜 | 时长 | 画面 | 字幕 | 运镜 |
|---|---|---|---|---|
| 1 | 0-6s | 第一人称，凌晨卧室，坐床边看手机，黑眼圈 | 你有没有过这种感觉—— | 缓慢推近手机屏幕 |
| 2 | 6-14s | 深夜办公室，独自加班，屏幕光照脸，疲惫 | 明明什么都没做错，却累得像打了一场输了的仗 | 固定微摇 |
| 3 | 14-22s | 分格：别人朋友圈成功 vs Q版主角缩成小球 | 刷到别人的生活，突然觉得自己白活了 | 左右分切 |
| 4 | 22-30s | 多格漫画：健身/读书/加班循环 | 于是你更努力：健身、读书、熬夜、内卷 | 格间快切 |
| 5 | 30-38s | 瘫椅子上，头发乱，眼神空洞 | 可越努力，越焦虑。像个追着自己尾巴跑的陀螺 | 缓慢拉远 |
| 6 | 38-46s | Q版主角被"应该"绳子捆住 | "应该"这两个字，勒得人喘不过气 | 轻微抖动 |
| 7 | 46-54s | 看窗外路边小猫，突然愣住 | 直到有一天，我看见一只猫 | 推近主角侧脸 |
| 8 | 54-62s | 释然微笑，线稿变轻快 | 它什么都不"应该"，却活得很自在 | 固定 |
| 9 | 62-70s | 关手机躺平深呼吸 | 我决定，先放过自己 | 缓慢下移 |
| 10 | 70-78s | 阳光下轻松背影 | 不卷了。不是认输，是终于学会，为自己活一次 | 跟随背影 |
| 11 | 78-85s | 引流定格帧（顶部抖音号占位） | 关注我，一起停止内耗 | 固定 |

---

## 三、ImageGen Prompt（黑白漫画线稿 · 统一模板）

**风格锚点（每镜英文 prompt 末尾追加）：**
`, black and white manga style, clean comic line art, no shading, no gradient, monochrome ink lines, minimalist japanese manga aesthetic, simple flat background, expressive emotional face, no color, no watermark`

| 镜 | 中文画面描述 | 英文 prompt（前段） |
|---|---|---|
| 1 | 第一人称视角，年轻人凌晨坐床边看手机，黑眼圈，昏暗卧室 | first person view, young adult sitting on bed edge at midnight looking at phone, dark circles under eyes, dim bedroom |
| 2 | 深夜办公室，年轻人独自加班，电脑屏幕光照脸，疲惫 | late night office, young person alone working overtime, computer screen light on face, tired expression |
| 3 | 分格漫画：手机朋友圈成功动态 vs Q版主角缩成小球 | split manga panel: phone showing friends success posts versus tiny Q-version protagonist curled into a small ball, feeling small |
| 4 | 多格漫画，主角健身/读书/加班循环 | multi-panel manga, protagonist exercising, reading, working late in different panels, busy loop |
| 5 | 主角瘫椅子上，头发乱，眼神空洞， burnout | protagonist slumped in chair, messy hair, empty vacant eyes, burned out |
| 6 | Q版主角被写有"应该"的绳子捆住（买房/结婚/优秀） | Q-version protagonist tied up by ropes labeled should buy house should marry should be excellent, struggling |
| 7 | 主角看窗外路边自在的小猫，突然愣住 | protagonist looking out window at a relaxed cat on the street, suddenly pausing |
| 8 | 主角释然微笑，轻快表情 | protagonist relieved gentle smile, light carefree expression |
| 9 | 主角关掉手机躺平深呼吸，平静 | protagonist turning off phone, lying down flat, deep breath, peaceful |
| 10 | 主角在阳光下轻松行走的背影 | protagonist walking in sunlight, relaxed back view, light and free |
| 11 | 漫画结尾卡，顶部留出账号占位，极简 | manga style end card, simple frame with space for account handle at top, calm minimalist composition |

---

## 四、合成规范

- 画幅：960×720（4:3）
- 帧率：60fps
- 微动效：zoompan，缩放 1.0→1.08，缓慢，时长按分镜
- 字幕：ASS，底部粗黑描边白字，字号 ~48，行高居中
- 导出：H.264 / AAC / mp4

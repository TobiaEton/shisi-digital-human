---
name: shisi-digital-human
description: 把用户提供的口播文案，用用户有权使用的 Fish Audio 音色和飞影数字人做成带字幕的 1080P MP4。用户要求让数字人说一段话，或在已约定的数字人口播任务中发来文案时使用。仅配音或润色文案时沿用对应流程。
---

# 十四数字人

用用户确认的口播文案、Fish Audio 音色和飞影数字人。默认交付 1080×1920 竖屏 MP4，字幕保留原文。首次配置见 [使用备忘录](MEMO.md)。

## 执行

1. 确认文案、可用的 Fish Audio `reference_id`、环境变量 `FISH_API_KEY`、已授权的飞影 MCP。用户只给了飞影形象名称时，用 `list_avatars` 查询对应的 `avatar`。网页素材编号与 MCP 的 `avatar` 是两个字段。有多个同名形象时再澄清。工作时使用独立临时目录，以下命令在该目录执行。
2. 将口播文案保存为 UTF-8 的 `script.txt`，将选定的音色 ID 放入变量 `voice_id`。用 Fish Audio 合成 MP3，默认使用 `s3-pro-free`。按账号可用模型调整，并检查 MP3 可解码且有时长。 [Fish Audio 配音接口](https://docs.fish.audio/api-reference/endpoint/openapi-v1/text-to-speech)

   ```bash
   python3 - "$voice_id" > tts-request.json <<'PY'
   import json
   import sys
   from pathlib import Path

   script = Path("script.txt").read_text(encoding="utf-8").strip()
   if not script or not sys.argv[1].strip():
       raise SystemExit("请先准备口播文案和音色 ID。")
   print(json.dumps({"text": script, "reference_id": sys.argv[1], "format": "mp3"}))
   PY
   curl --fail --silent --show-error \
     -H "Authorization: Bearer ${FISH_API_KEY:?请先配置 Fish Audio API 密钥}" \
     -H 'Content-Type: application/json' -H 'model: s3-pro-free' \
     --data-binary @tts-request.json https://api.fish.audio/v1/tts -o voice.mp3
   ```
3. 用飞影 `upload_material` 申请 MP3 上传地址。对返回的 `upload_url` 发 HTTPS PUT，使用 MP3 原始字节和返回的 `content_type`。PUT 成功后，用返回的 `file_id`、核对过的 `avatar` 和标题提交 `create_video_by_audio`。按工具返回的任务类型和 ID 跟进至终态。已有任务 ID 时继续查询该任务。成功后将成片下载到临时目录的 `input.mp4`。
4. 从成片抽取 WAV 并转写带时间戳的原声。转写结果用于定位开口时间。 [Fish Audio 转写接口](https://docs.fish.audio/api-reference/endpoint/openapi-v1/speech-to-text)

   ```bash
   ffmpeg -n -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le speech.wav

   curl --fail --silent --show-error \
     -H "Authorization: Bearer ${FISH_API_KEY:?请先配置 Fish Audio API 密钥}" \
     -H 'model: transcribe-2-pro' -F 'audio=@speech.wav' \
     -F 'language=zh' -F 'ignore_timestamps=false' -F 'diarize=false' \
     -F 'text_format=spoken' -F 'tag_audio_events=false' \
     https://api.fish.audio/v1/asr -o transcript.json
   ```
5. 按语义把原文断成短句，写入 UTF-8 的 `lines.txt`，一行一条。运行 [align_captions.py](scripts/align_captions.py)。将 `skill_dir` 设为此 Skill 的安装目录。对齐失败时先听成片，修正转写误差或重做实际念错的配音。遇到数字等书写和读法不同的内容，用实际读法对齐时间，再将 SRT 对应字幕换回原文。

   ```bash
   python3 "$skill_dir/scripts/align_captions.py" lines.txt transcript.json captions.srt
   ```
6. 如用户要求修补其有权处理的左上角角标，且 720×1280 源视频的标记位置符合 [prepare_corner_mask.py](scripts/prepare_corner_mask.py) 的取样范围，可用该脚本输出 PGM，并把 `removelogo=corner-mask.pgm` 放在导出滤镜最前面。先确认实际画面和发布平台需要保留的标识，再检查修补效果。
7. 保留画幅、帧率和配音。以下示例用于竖屏源视频。选用本机可用的中文字体，按实际画幅调整尺寸和字幕安全边距。音轨兼容 MP4 时直接复制，其他情况下用 AAC 编码。

   ```bash
   ffmpeg -n -i input.mp4 \
     -vf "scale=1080:1920:flags=lanczos,unsharp=5:5:0.25:5:5:0,subtitles=captions.srt:force_style='FontName=Noto Sans CJK SC,FontSize=11,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=0.85,Shadow=0,Alignment=2,MarginV=31,MarginL=14,MarginR=14'" \
     -c:v libx264 -pix_fmt yuv420p -crf 16 -c:a copy -movflags +faststart final.mp4
   ```
8. 核对分辨率、字幕原文和时间、开口和嘴型、角色和音色，确认视频与音轨可解码。通过后按用户指定位置保存独立的 MP4 文件，并在回复中提供成片链接。

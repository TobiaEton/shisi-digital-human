#!/usr/bin/env python3
"""Align verbatim caption lines to a timestamped Fish Audio transcript."""

import argparse
import json
import math
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path


def spoken_characters(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return "".join(char for char in normalized if char.isalnum())


def timed_characters(segments):
    text = []
    intervals = []
    for segment in segments:
        spoken = spoken_characters(re.sub(r"\[[^\]]*\]", "", segment["text"]))
        if not spoken:
            continue
        start, end = float(segment["start"]), float(segment["end"])
        if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
            raise ValueError(f"无效的转写时间范围 {start}–{end}")
        step = (end - start) / len(spoken)
        text.append(spoken)
        intervals.extend((start + step * index, start + step * (index + 1)) for index in range(len(spoken)))
    return "".join(text), intervals


def srt_time(seconds):
    total = round(seconds * 1000)
    minutes, remainder = divmod(total, 60000)
    hours, minutes = divmod(minutes, 60)
    seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"


def align(lines, transcript):
    counts = [len(spoken_characters(line)) for line in lines]
    if not lines or 0 in counts:
        raise ValueError("每条字幕须包含实际朗读的文字。")
    expected = spoken_characters("".join(lines))
    actual, intervals = timed_characters(transcript["segments"])
    if expected != actual:
        differences = SequenceMatcher(a=expected, b=actual, autojunk=False).get_opcodes()
        _, a1, a2, b1, b2 = next(item for item in differences if item[0] != "equal")
        raise ValueError(f"朗读与原文有差异，先复核音轨：原文 {expected[a1:a2]!r}，转写 {actual[b1:b2]!r}")

    index = 0
    cues = []
    for line, count in zip(lines, counts):
        start = intervals[index][0]
        index += count
        speech_end = intervals[index - 1][1]
        next_start = intervals[index][0] if index < len(intervals) else float(transcript["duration"])
        end = min(speech_end + 0.16, next_start)
        if end <= start or (cues and start < cues[-1][1]):
            raise ValueError(f"字幕时间范围重叠或为空：{line}")
        cues.append((start, end, line))
    return "\n\n".join(f"{number}\n{srt_time(start)} --> {srt_time(end)}\n{line}" for number, (start, end, line) in enumerate(cues, 1)) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("caption_lines", type=Path, help="UTF-8 原文，一行一条字幕")
    parser.add_argument("transcript", type=Path, help="包含 segments 和 duration 的 Fish Audio JSON")
    parser.add_argument("output", type=Path, help="新建 SRT 文件")
    args = parser.parse_args()
    lines = [line.strip() for line in args.caption_lines.read_text(encoding="utf-8").splitlines() if line.strip()]
    transcript = json.loads(args.transcript.read_text(encoding="utf-8"))
    try:
        captions = align(lines, transcript)
        with args.output.open("x", encoding="utf-8") as output:
            output.write(captions)
    except (FileExistsError, KeyError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

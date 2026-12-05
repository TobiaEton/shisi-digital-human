#!/usr/bin/env python3
"""Prepare the top-left watermark mask for the verified 720×1280 Hifly render."""

import argparse
from pathlib import Path
from statistics import median
import subprocess


FRAME_WIDTH, FRAME_HEIGHT = 720, 1280
SAMPLE_WIDTH, SAMPLE_HEIGHT = 142, 62
REPAIR_REGION = "delogo=x=20:y=20:w=103:h=34"


def corner_samples(ffmpeg, source, filters):
    sample_filter = f"fps=2,crop={SAMPLE_WIDTH}:{SAMPLE_HEIGHT}:0:0,format=gray"
    if filters:
        sample_filter = f"{filters},{sample_filter}"
    samples = subprocess.check_output([
        ffmpeg, "-v", "error", "-i", str(source), "-t", "12",
        "-map", "0:v:0", "-vf", sample_filter, "-f", "rawvideo", "-",
    ])
    sample_size = SAMPLE_WIDTH * SAMPLE_HEIGHT
    return [samples[start:start + sample_size] for start in range(0, len(samples), sample_size)]


def make_mask(original, repaired):
    if not original or len(original) != len(repaired):
        raise ValueError("无法取得足够的角落画面，先检查飞影原片。")
    pairs = list(zip(original, repaired))
    mask = bytearray(FRAME_WIDTH * FRAME_HEIGHT)
    for y in range(23, 52):
        for x in range(23, 120):
            index = y * SAMPLE_WIDTH + x
            contrast = median(background[index] - source[index] for source, background in pairs)
            if contrast < 5:
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    if dx * dx + dy * dy <= 6:
                        mask[(y + dy) * FRAME_WIDTH + x + dx] = 255
    if not any(mask):
        raise ValueError("预期位置未提取到水印像素，请先核对画面。")
    header = f"P5\n{FRAME_WIDTH} {FRAME_HEIGHT}\n255\n".encode("ascii")
    return header + mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="已确认左上角标记位置的 720×1280 飞影原片")
    parser.add_argument("output", type=Path, help="新建的 PGM 遮罩文件")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg 命令或绝对路径")
    args = parser.parse_args()
    try:
        original = corner_samples(args.ffmpeg, args.source, "")
        repaired = corner_samples(args.ffmpeg, args.source, REPAIR_REGION)
        pixels = make_mask(original, repaired)
        with args.output.open("xb") as output:
            output.write(pixels)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

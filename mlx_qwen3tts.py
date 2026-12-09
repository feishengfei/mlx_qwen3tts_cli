#!/usr/bin/env python3
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from mlx_audio.tts.utils import load_model
from mlx_audio.tts.generate import generate_audio
# ===================== 配置区 =====================
DEBUG = False  # False:播放后删除临时音频；True:保留并打印路径
DEFAULT_MODEL = "/Users/felix/mlx/Qwen3-TTS-12Hz-0.6B-CustomVoice-bf16"
DEFAULT_EN_SP = "Aiden"   # 欧洲语种fallback默认音色，集中调整点

LANG_DEFAULT_SPEAKER = {
    "cn": "Serena",
    "en": "Aiden",
    "jp": "Ono_Anna",
    "ko": "Sohee",
    "de": DEFAULT_EN_SP,
    "fr": DEFAULT_EN_SP,
    "ru": DEFAULT_EN_SP,
    "pt": DEFAULT_EN_SP,
    "es": DEFAULT_EN_SP,
    "it": DEFAULT_EN_SP,
}

SPEAKER_LIST = [
    "Vivian", "Serena", "Uncle_Fu", "Dylan", "Eric",
    "Ryan", "Aiden", "Ono_Anna", "Sohee",
]

LANG_CODE_MAP = {
    "cn": "zh",
    "en": "en",
    "jp": "ja",
    "ko": "ko",
    "de": "de",
    "fr": "fr",
    "ru": "ru",
    "pt": "pt",
    "es": "es",
    "it": "it",
}
FILE_PREFIX = "qwen3tts_out"
# ==================================================


def get_input_text(pos_parts: list[str]) -> str:
    if pos_parts:
        return " ".join(pos_parts)
    return sys.stdin.read()


def play_wav(path: str) -> None:
    subprocess.run(["afplay", path], check=False)


def main():
    parser = argparse.ArgumentParser(description="Qwen3‑TTS MLX 命令行工具，支持10语种")
    valid_langs = list(LANG_DEFAULT_SPEAKER.keys())
    parser.add_argument("-M", "--model", default=DEFAULT_MODEL, help="模型路径或 HF repo id")
    parser.add_argument("-l", "--lang", default="jp", choices=valid_langs,
                        help=f"目标语言：{','.join(valid_langs)}，默认 jp")
    parser.add_argument("-s", "--speaker", choices=SPEAKER_LIST, help="覆盖默认音色")
    # 支持：qwen3tts.py hello world
    parser.add_argument("text", nargs="*", default=[], help="待合成文本，不传则读取 stdin")
    args = parser.parse_args()

    text = get_input_text(args.text)
    if not text.strip():
        print("error: empty input text", file=sys.stderr)
        sys.exit(1)

    speaker = args.speaker if args.speaker else LANG_DEFAULT_SPEAKER[args.lang]
    lang_code = LANG_CODE_MAP[args.lang]
    print(f"[tts] lang={args.lang} lang_code={lang_code} speaker={speaker}", file=sys.stderr)

    model = load_model(args.model)
    tmpdir = tempfile.mkdtemp(prefix="qwen3tts_")
    wav_path = Path(tmpdir) / f"{FILE_PREFIX}.wav"
    try:
        generate_audio(
            model=model,
            text=text,
            voice=speaker,
            lang_code=lang_code,
            output_path=tmpdir,
            file_prefix=FILE_PREFIX,
            audio_format="wav",
            join_audio=True,
            play=False,
            verbose=DEBUG,
        )
        if not wav_path.is_file():
            print(f"error: expected joined wav not found: {wav_path}", file=sys.stderr)
            sys.exit(2)
        play_wav(str(wav_path))
        if DEBUG:
            print(f"[DEBUG] temp wav kept: {wav_path}", file=sys.stderr)
            print(f"[DEBUG] temp dir kept: {tmpdir}", file=sys.stderr)
    finally:
        if not DEBUG:
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    main()

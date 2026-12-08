# mlx_qwen3tts.py
本地命令行 TTS 工具，基于 **mlx‑community/Qwen3‑TTS‑12Hz‑0.6B‑CustomVoice‑bf16**（MLX 版本），面向 macOS Apple Silicon，可与 `lmt.py` 翻译脚本流水线串联，也可用于 Automator 右键选中文本朗读服务。

## 特性
- 基于 MLX 运行 Qwen3‑TTS‑0.6B‑CustomVoice，支持 **cn / en / jp / ko** 四种语言。
- 内置官方全部9种角色音色，每种语言绑定默认 speaker，支持 `-s` 手动覆盖音色。
- 输入兼容两种模式：命令行直接传文本 / `stdin` 管道输入，和 `lmt.py` 输入风格统一，便于管道串联。
- 使用 `join_audio=True` 将长文本自动合并为单条 wav；关闭模型内置 `play`，使用 macOS 原生 `afplay` 阻塞播放。
- `tempfile` 创建临时音频目录；`DEBUG` 开关控制是否保留调试音频文件，默认播放结束自动清理。
- 默认语言：`jp`，默认音色：`Ono_Anna`。

## 环境前置
1. Apple Silicon Mac，安装 miniconda。
2. 创建 conda 环境 `mlx`，安装依赖：
```bash
conda activate mlx
pip install -U mlx-audio
```
3. 下载模型到本地路径，脚本默认路径：
`/Users/felix/mlx/Qwen3‑TTS‑12Hz‑0.6B‑CustomVoice‑bf16`
> 如果你的模型存放位置不同，修改脚本顶部 `DEFAULT_MODEL` 常量，或者运行时通过 `-M / --model` 参数指定模型路径/HF repo。

## 音色映射表
|语言|默认 Speaker|可选全部 Speaker|
|---|---|---|
|cn|Serena|Vivian, Serena, Uncle_Fu, Dylan, Eric|
|en|Aiden|Ryan, Aiden|
|jp|Ono_Anna|Ono_Anna|
|ko|Sohee|Sohee|

## 参数说明
```
usage: mlx_qwen3tts.py [-h] [-M MODEL] [-l {cn,en,jp,ko}]
                       [-s {Vivian,Serena,Uncle_Fu,Dylan,Eric,Ryan,Aiden,Ono_Anna,Sohee}]
                       [text ...]

Qwen3‑TTS MLX 命令行工具

positional arguments:
  text                  待合成文本，不传则读取 stdin

options:
  -h, --help            show this help message and exit
  -M, --model           模型本地路径或者 HuggingFace repo id
  -l, --lang            目标语言：cn / en / jp / ko；默认 jp
  -s, --speaker         手动覆盖默认音色
```

## 使用示例
### 1. 直接传入文本
```bash
# 默认日语 + Ono_Anna
python3 mlx_qwen3tts.py "朝の光が窓から差し込んで、風がそっとカーテンを揺らしている"

# 指定中文，使用默认 Serena
python3 mlx_qwen3tts.py -l cn "清晨推开窗，微风带着草木的清香缓缓吹过来"

# 指定中文，强制 Vivian 音色
python3 mlx_qwen3tts.py -l cn -s Vivian "生活里那些温柔又细碎的美好，往往藏在不起眼的日常瞬间"

# 指定英文
python3 mlx_qwen3tts.py -l en "When the sun goes down, the soft glow of twilight wraps the whole city in a warm and gentle atmosphere."

# 指定韩语
python3 mlx_qwen3tts.py -l ko "아침 햇살이 창문으로 들어오고 부드러운 바람이 방 안을 가득 채워요."
```

### 2. 管道 stdin 输入（适合流水线串联）
```bash
# 管道直接送入文本
echo "こんにちは、元気ですか。" | python3 mlx_qwen3tts.py

# 和 lmt.py 翻译脚本串联：翻译结果直接朗读
echo "Good morning" | python3 lmt.py | python3 mlx_qwen3tts.py -l jp
```

### 3. 指定自定义模型路径
```bash
python3 mlx_qwen3tts.py -M ~/my_models/qwen3tts-bf16 "テスト文章"
```

## DEBUG 调试模式
修改脚本顶部常量：
```python
DEBUG = True
```
- 生成的临时 wav 文件不会自动删除，终端打印临时目录路径。
- `generate_audio` 开启 verbose 输出，方便定位模型加载、合成异常。

> ⚠️ 调试结束务必切回 `DEBUG=False`，避免磁盘残留临时音频。

## Automator macOS 右键服务集成
> 重要：Automator 是非交互 shell，不会自动加载 zshrc / conda。推荐使用 `conda run -n mlx` 方式运行脚本。

示例 zsh shell 脚本（Automator，shell选择 `/bin/zsh`，输入传递：至 stdin）
```zsh
#!/bin/zsh
PATH="$HOME/bin:/usr/bin:/bin"

SELECTED_TEXT=$(cat)

if [[ -z "$SELECTED_TEXT" ]]; then
    osascript -e 'display dialog "未获取选中的文本！" buttons {"OK"} default button 1 with title "日语朗读"'
    exit 0
fi

CONDA_ROOT="/opt/homebrew/Caskroom/miniconda/base"
source "${CONDA_ROOT}/etc/profile.d/conda.sh"

echo "$SELECTED_TEXT" | conda run -n mlx python3 "$HOME/bin/mlx_qwen3tts.py"
EXIT_CODE=$?

if [[ $EXIT_CODE -ne 0 ]]; then
    osascript -e 'display dialog "TTS 朗读失败！检查mlx环境、模型路径。" buttons {"OK"} default button 1 with title "错误"'
fi
```

## 工作流链路示意
```
选中文本 → Automator → conda run(mlx环境) → mlx_qwen3tts.py → MLX生成wav → afplay播放 → 自动删除临时音频
```

## 已知限制 & 注意事项
1. 模型首次运行会做权重加载，M 芯片内存会有明显占用，第一次合成会有延迟，属于正常现象。
2. `join_audio=True` 会合并片段，但文本不能超过模型 `max_tokens` 上限，超长文本建议外部做分句截断。
3. 不同 speaker 存在原生适配语种，跨语种使用原生以外 speaker，合成音质会下降，建议遵循 speaker 原生语言。
4. `afplay` 是阻塞调用，上一段音频播放完毕，才会执行下一次合成播放，不会声音重叠。
5. conda 自动化脚本务必使用 `conda run -n mlx`，避免非交互 shell `conda activate` 返回码异常问题。

## 配套项目
- `lmt.py`：Gemma4 本地多语种字幕翻译脚本，支持输出译文直接管道送入本工具做语音合成。

## License
底层模型遵循 Qwen3‑TTS Apache‑2.0 license。

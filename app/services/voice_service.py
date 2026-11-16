"""Push-to-talk transcription and Piper speech. Models are optional drop-ins."""

from __future__ import annotations

from pathlib import Path

from app.config import MODELS_DIR


def voice_status() -> dict:
    whisper = MODELS_DIR / "whisper-base"
    piper = MODELS_DIR / "piper-ru" / "ru_RU-irina-medium.onnx"
    return {
        "whisper_ready": (whisper / "genai_config.json").is_file() and (whisper / "model.onnx").is_file(),
        "piper_ready": piper.is_file(),
        "whisper_dir": str(whisper),
        "piper_file": str(piper),
    }


def transcribe(wav_path: Path) -> str:
    status = voice_status()
    if not status["whisper_ready"]:
        raise FileNotFoundError(
            "Положите ONNX Whisper в models_cache/whisper-base (model.onnx и genai_config.json)."
        )
    try:
        import onnxruntime_genai as og
    except ImportError as exc:
        raise RuntimeError(
            "Распознавание речи не собрано в переносную папку: нет onnxruntime-genai. Ответы модели от этого не зависят."
        ) from exc

    model = og.Model(status["whisper_dir"])
    processor = model.create_multimodal_processor()
    opener = getattr(og.Audios, "open", None) or og.Audios.open_audios
    audios = opener(str(wav_path))
    params = og.GeneratorParams(model)
    params.set_search_options(max_length=128, do_sample=False)
    generator = og.Generator(model, params)
    generator.set_inputs(processor(audios=audios))
    stream = processor.create_stream()
    parts = []
    while not generator.is_done():
        generator.generate_next_token()
        parts.append(stream.decode(generator.get_next_tokens()[0]))
    if _TABLE_STEM.fullmatch(stem):.join(parts).strip()

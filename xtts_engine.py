"""Local Romanian XTTS-v2 inference engine for Persona Voice Studio."""
from __future__ import annotations
from datetime import datetime
import io, json, os, tempfile
from pathlib import Path

MODEL_REPO = "eduardem/xtts-v2-romanian-v2"
MODEL_FILES = ("config.json", "model.pth", "dvae.pth", "mel_stats.pth", "vocab.json", "speakers_xtts.pth")
CEDILLA_TO_COMMA = str.maketrans({"ş":"ș","ţ":"ț","Ş":"Ș","Ţ":"Ț"})
VOICE_FILE_INFO = {
 "costel": ("Costel", "Masculin · narare literară"),
 "marioara": ("Mărioara", "Feminin · povestire expresivă"),
 "lacramioara": ("Lăcrămioara", "Feminin · stil radio"),
 "georgel": ("Georgel", "Masculin · lectură solemnă"),
 "dorel": ("Dorel", "Masculin · conversațional"),
 "adrian": ("Adrian", "Masculin · voce naturală"),
 "ciprian": ("Ciprian", "Masculin · voce naturală"),
 "mihai": ("Mihai", "Masculin · voce naturală"),
 "raluca": ("Raluca", "Feminin · voce naturală"),
 "vasile": ("Vasile", "Masculin · voce naturală"),
 "elena": ("Elena", "Feminin · voce naturală"),
 "ioana": ("Ioana", "Feminin · voce naturală"),
 "ana": ("Ana", "Feminin · voce naturală"),
 "cristina": ("Cristina", "Feminin · voce naturală"),
 "ion": ("Ion", "Masculin · voce naturală"),
}

def normalize_romanian(text: str) -> str:
    return str(text or "").translate(CEDILLA_TO_COMMA).strip()

def _model_dir() -> Path:
    base = Path(os.environ.get("PERSONA_MODELS_DIR", Path.home() / ".cache" / "persona"))
    target = base / "xtts-v2-romanian-v2"
    target.mkdir(parents=True, exist_ok=True)
    return target

def list_reference_voices() -> dict[str, str]:
    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise RuntimeError("Lipsește huggingface_hub. Instalează requirements-xtts.txt.") from exc
    files = HfApi().list_repo_files(repo_id=MODEL_REPO, repo_type="model")
    result = {}
    for path in files:
        if not path.startswith("reference_voices/") or not path.lower().endswith((".wav",".mp3",".flac")):
            continue
        stem = Path(path).stem
        voice_info = VOICE_FILE_INFO.get(stem.lower())
        if voice_info:
            name, desc = voice_info
            label = f"{name} — {desc}"
        else:
            label = stem.replace("_"," ").title()
        result[label] = path
    if not result:
        raise RuntimeError("Nu am găsit mostre vocale în folderul reference_voices al modelului.")
    return dict(sorted(result.items()))

def download_reference_voice(repo_path: str) -> str:
    from huggingface_hub import hf_hub_download
    return hf_hub_download(repo_id=MODEL_REPO, filename=repo_path, repo_type="model", local_dir=str(_model_dir()))

def load_model():
    try:
        import torch
        from TTS.tts.configs.xtts_config import XttsConfig
        from TTS.tts.models.xtts import Xtts
        from huggingface_hub import hf_hub_download
    except ImportError as exc:
        raise RuntimeError("Motorul XTTS nu este instalat. Folosește Python 3.10/3.11 și ghidul requirements-xtts.txt din README.") from exc
    model_dir = _model_dir()
    for filename in MODEL_FILES:
        hf_hub_download(repo_id=MODEL_REPO, filename=filename, repo_type="model", local_dir=str(model_dir))
    config = XttsConfig()
    config.load_json(str(model_dir / "config.json"))
    model = Xtts.init_from_config(config)
    model.load_checkpoint(config, checkpoint_dir=str(model_dir), use_deepspeed=False)
    # Low-VRAM systems default to CPU; CUDA must be explicitly opted into.
    requested_device = os.environ.get("PERSONA_TTS_DEVICE", "cpu").strip().lower()
    if requested_device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("Ai cerut CUDA, dar PyTorch nu detectează un GPU CUDA funcțional.")
        model.cuda()
        device = "CUDA"
    else:
        model.cpu()
        device = "CPU"
        try:
            torch.set_num_threads(max(1, min(int(os.environ.get("PERSONA_TTS_CPU_THREADS", "4")), 8)))
        except (ValueError, RuntimeError):
            torch.set_num_threads(4)
    model.tokenizer.char_limits["ro"] = 250
    return model, device



def trim_trailing_silence(audio, sample_rate=24000, threshold_db=-40, window_ms=25, margin_ms=50):
    """Trim generated trailing silence without altering the speech body."""
    import numpy as np
    values = np.asarray(audio, dtype=np.float32).squeeze()
    if values.size == 0:
        return values
    window = max(1, int(sample_rate * window_ms / 1000))
    margin = max(0, int(sample_rate * margin_ms / 1000))
    threshold = 10 ** (threshold_db / 20)
    for start in range(max(0, len(values) - window), 0, -window):
        segment = values[start:min(start + window, len(values))]
        if segment.size and float(np.sqrt(np.mean(segment ** 2))) > threshold:
            return values[:min(start + window + margin, len(values))]
    return values

def generate_wav(model, text: str, reference_audio_path: str, temperature: float = 0.3) -> bytes:
    import numpy as np
    import soundfile as sf
    import torch
    clean_text = normalize_romanian(text)
    if not clean_text:
        raise ValueError("Introdu textul pe care dorești să îl transformi în voce.")
    if not reference_audio_path or not Path(reference_audio_path).is_file():
        raise ValueError("Mostra vocală selectată nu a fost găsită.")
    gpt_cond_latent, speaker_embedding = model.get_conditioning_latents(audio_path=[reference_audio_path])
    word_count = len(clean_text.split())
    max_new_tokens = max(min(word_count * 50, 500), 150)
    with torch.inference_mode():
        output = model.inference(
            text=clean_text, language="ro", gpt_cond_latent=gpt_cond_latent,
            speaker_embedding=speaker_embedding, temperature=float(temperature),
            top_p=0.7, top_k=30, length_penalty=0.8, repetition_penalty=10.0,
            enable_text_splitting=True, max_new_tokens=max_new_tokens,
        )
    audio = trim_trailing_silence(output["wav"], sample_rate=24000)
    if audio.size == 0:
        raise RuntimeError("Modelul nu a produs audio. Încearcă din nou cu un text mai scurt.")
    buffer = io.BytesIO()
    sf.write(buffer, audio, 24000, format="WAV", subtype="PCM_16")
    return buffer.getvalue()



def _library_dir() -> Path:
    target = Path(os.environ.get("PERSONA_TTS_OUTPUT_DIR", Path(__file__).parent / "data" / "tts_library"))
    target.mkdir(parents=True, exist_ok=True)
    return target


def save_generation(audio_bytes: bytes, filename: str, text: str, voice: str) -> dict:
    """Persist a generated WAV and its metadata in the local library."""
    safe_name = Path(filename).name
    if not safe_name.lower().endswith(".wav"):
        safe_name += ".wav"
    audio_path = _library_dir() / safe_name
    audio_path.write_bytes(audio_bytes)
    metadata = {
        "title": Path(safe_name).stem.replace("_", " "),
        "created": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "voice": voice,
        "text": text,
        "filename": safe_name,
    }
    meta_path = audio_path.with_suffix(".json")
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return metadata


def list_saved_generations() -> list[dict]:
    """Read the persistent local audio library, newest first."""
    entries = []
    for meta_path in _library_dir().glob("*.json"):
        try:
            item = json.loads(meta_path.read_text(encoding="utf-8"))
            audio_path = _library_dir() / item.get("filename", "")
            if audio_path.is_file():
                item["audio"] = audio_path.read_bytes()
                entries.append(item)
        except (OSError, ValueError, TypeError):
            continue
    return sorted(entries, key=lambda item: item.get("created", ""), reverse=True)


def save_uploaded_reference(uploaded_file) -> str:
    suffix = Path(uploaded_file.name or "reference.wav").suffix.lower()
    if suffix not in {".wav",".mp3",".m4a",".flac",".ogg"}:
        suffix = ".wav"
    handle = tempfile.NamedTemporaryFile(prefix="persona_voice_", suffix=suffix, delete=False)
    handle.write(uploaded_file.getvalue())
    handle.flush()
    handle.close()
    return handle.name

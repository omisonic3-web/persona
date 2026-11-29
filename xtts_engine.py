"""Local Romanian XTTS-v2 inference engine for Persona Voice Studio."""
from __future__ import annotations
import io, os, tempfile
from pathlib import Path

MODEL_REPO = "eduardem/xtts-v2-romanian-v2"
MODEL_FILES = ("config.json", "model.pth", "dvae.pth", "mel_stats.pth", "vocab.json", "speakers_xtts.pth")
CEDILLA_TO_COMMA = str.maketrans({"ş":"ș","ţ":"ț","Ş":"Ș","Ţ":"Ț"})
VOICE_INFO = {
 "speaker_male_literature":("Costel","Masculin · narare literară"),
 "speaker_female_hp":("Mărioara","Feminin · povestire expresivă"),
 "speaker_female_adr":("Lăcrămioara","Feminin · stil radio"),
 "speaker_male_bible":("Georgel","Masculin · lectură solemnă"),
 "speaker_male_4":("Dorel","Masculin · conversațional"),
 "ds1_Adrian":("Adrian","Masculin · voce naturală"),
 "ds1_Ciprian":("Ciprian","Masculin · voce naturală"),
 "ds1_Mihai":("Mihai","Masculin · voce naturală"),
 "ds1_Raluca":("Raluca","Feminin · voce naturală"),
 "ds1_Vasile":("Vasile","Masculin · voce naturală"),
 "ds2_cartia_100":("Elena","Feminin · voce naturală"),
 "ds2_cartia_142":("Ioana","Feminin · voce naturală"),
 "ds2_cartia_254":("Ana","Feminin · voce naturală"),
 "ds2_cartia_486":("Cristina","Feminin · voce naturală"),
 "ds2_cartia_490":("Ion","Masculin · voce naturală"),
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
        matched = next((key for key in VOICE_INFO if key.lower() in stem.lower()), None)
        if matched:
            name, desc = VOICE_INFO[matched]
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
    if torch.cuda.is_available():
        model.cuda()
        device = "CUDA"
    else:
        model.cpu()
        device = "CPU"
    model.tokenizer.char_limits["ro"] = 250
    return model, device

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
    audio = np.asarray(output["wav"], dtype=np.float32).squeeze()
    if audio.size == 0:
        raise RuntimeError("Modelul nu a produs audio. Încearcă din nou cu un text mai scurt.")
    buffer = io.BytesIO()
    sf.write(buffer, audio, 24000, format="WAV", subtype="PCM_16")
    return buffer.getvalue()

def save_uploaded_reference(uploaded_file) -> str:
    suffix = Path(uploaded_file.name or "reference.wav").suffix.lower()
    if suffix not in {".wav",".mp3",".m4a",".flac",".ogg"}:
        suffix = ".wav"
    handle = tempfile.NamedTemporaryFile(prefix="persona_voice_", suffix=suffix, delete=False)
    handle.write(uploaded_file.getvalue())
    handle.flush()
    handle.close()
    return handle.name

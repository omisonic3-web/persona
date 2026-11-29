---
title: Persona
emoji: 🎭
colorFrom: pink
colorTo: purple
sdk: streamlit
pinned: false
---

# Persona — AI Companion App

Aplicație de companie AI cu **clonare vocală în limba română** (Fish Audio).

**Caracteristici principale:**
- 🎤 **Clonare vocală cu Fish Audio** (model `s2.1-pro-free`) — creează voci unice din mostre audio, în română
- 🌍 **Suport complet pentru limba română**
- 🎵 **150+ sunete ambientale** — ploaie, mare, oraș, fermă, sport, sărbători
- 🔊 **Mixaj voce + ambient** — vocile personajelor se aud natural
- 💾 **Date persistente** — PostgreSQL pentru salvare personaje și conversații
- 🔁 **Fallback automat** — Chatterbox/F5-TTS ca rezervă când Fish Audio nu e disponibil
- 100% gratuit și open-source

---

## 🎤 Clonare Vocală — Ghid Rapid

### 1. Creează un personaj
### 2. Încarcă o mostră audio (10-30 secunde, wav/mp3/ogg)
### 3. Dă un nume vocii (ex: "Vocea Mariei")
### 4. Salvează personajul — Fish Audio va clona vocea!

**Recomandări pentru mostra audio:**
- Voce clară, fără zgomot de fundal
- 10-30 secunde
- Română sau altă limbă
- Fără muzică în fundal

---

## 🔑 Configurare Fish Audio (metoda principală de clonare a vocii)

1. Obține o cheie gratuită de la https://fish.audio (Settings → API Keys).
2. În **Streamlit Cloud → Settings → Secrets**, adaugă secretul cu numele exact:
   `FISH_AUDIO_API_KEY` = valoarea cheii (codul acceptă și `FISH_API_KEY` ca alias).
3. Codul folosește implicit modelul `s2.1-pro-free` (opțional, se poate schimba prin `FISH_AUDIO_MODEL`).

Vezi exemplul complet în `.streamlit_secrets.toml.example`.

---

## 🖥️ Deploy

```bash
# Instalează dependențele
pip install -r requirements.txt

# Setează variabilele de mediu
export DATABASE_URL="postgresql://..."  # opțional
export FISH_AUDIO_API_KEY="..."  # metoda principală de clonare a vocii
export HF_TOKEN="hf_..."  # opțional — pentru rezerva Chatterbox

# Pornește aplicația
streamlit run app.py --server.port 8501
```

---

## 📚 Voci (Clonare)

Poți crea voci nelimitate din mostre audio:

| Tip | Descriere |
|-----|-----------|
| Voce proprie | Încarcă o mostră cu vocea ta |
| Voce de altcineva | Cu acordul persoanei |
| Personaj fictiv | Folosește o voce din film/joc |
| Celebritate | Cu atenție la drepturi de autor |

**Vocea se salvează cu personajul** (asociată prin `voice_id`) și poate fi reutilizată oricând.

---

## 🔊 Biblioteca de Sunete Ambientale — 150+ sunete

### Categorii principale:

| Categorie | Exemple |
|-----------|---------|
| 🌧️ Natură și vreme | Ploaie, furtună, ninsoare, vânt |
| 🌊 Apă și mare | Mare, lac, râu, cascadă |
| 🌲 Pădure | Pădure, păsări, greieri |
| 🐄 Fermă | Vaci, oi, găini, cai |
| 🏙️ Oraș | Trafic, metrou, sirene |
| 🚂 Transport | Tren, autobuz, avion |
| ☕ Cafenele | Cafenea, brutărie, restaurant |
| 🏠 Casă | Bucătărie, TV, aspirator |
| 👶 Copii | Bebeluși, joacă, carusel |
| 🏥 Medical | Spital, dentist |
| ⚽ Sport | Stadion, sală de sport |
| 🎄 Sărbători | Crăciun, Anul Nou, Halloween |
| 🎵 Muzică | Concert, karaoke, jazz |
| 🌌 Spațiu | Nave spațiale, UFO |

---

## 🔧 Cerințe Tehnice

### Streamlit Cloud:
- Python 3.9+
- Cheie Fish Audio (`FISH_AUDIO_API_KEY`) — pentru clonarea vocii în română
- PostgreSQL (opțional dar recomandat)


---

## Romanian Voice Studio — TTS local

Ramura feature/music-studio transformă vechea pagină Music Studio într-un studio dedicat exclusiv sintezei vocale în limba română.

### Motor vocal
- Model: https://huggingface.co/eduardem/xtts-v2-romanian-v2
- 15 mostre vocale incluse în repository-ul modelului (Costel, Mărioara, Lăcrămioara, Georgel, Dorel și 10 voci DS1/DS2).
- Clonarea unei voci dintr-o mostră audio proprie (aprox. 6–15 secunde).
- Texte lungi cu împărțire automată în fragmente.
- Normalizarea automată a diacriticelor românești ş/ţ în ș/ț.
- Export WAV și bibliotecă persistentă pe discul local.

### Rulare locală
Motorul XTTS nu este potrivit pentru Streamlit Cloud standard: descarcă aproximativ 2,3 GB de greutăți și are nevoie de PyTorch. Rulează aplicația pe calculatorul propriu sau pe un server cu resurse suficiente.

1. Folosește Python 3.10 sau 3.11 într-un mediu virtual.
2. Instalează o versiune PyTorch și torchaudio compatibile cu sistemul tău (CPU sau CUDA).
3. Aplică patch-urile de compatibilitate descrise în model card, deoarece TTS 0.22.0 necesită ajustări pentru PyTorch 2.x și tokenizerul românesc.
4. Instalează dependențele opționale: pip install -r requirements-xtts.txt.
5. Pornește aplicația: streamlit run app.py.

La prima utilizare, modelul și mostrele vocale se descarcă automat în cache-ul local. Setează PERSONA_MODELS_DIR pentru a schimba directorul de cache.

### Licență și utilizare responsabilă
Modelul este publicat sub Coqui Public Model License (CPML). Verifică termenii licenței înainte de utilizare comercială sau redistribuire. Clonează numai voci proprii sau pentru care ai consimțământul explicit al persoanei.

### Instalare asistată pe Windows — configurație CPU

Pentru calculatoare cu memorie video redusă (de exemplu GTX 1050 2 GB), folosește modul CPU. Scriptul PowerShell creează mediul izolat `.venv-xtts`, instalează dependențele aplicației, PyTorch CPU 2.1.2 și pachetele XTTS:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\setup_windows_cpu.ps1
```

Cerințe: Windows 10/11 x64, Python 3.10 x64 disponibil prin launcher-ul `py`, minimum 8 GB spațiu liber (10 GB recomandat). După instalare, pornește din folderul repository-ului:

```powershell
$env:PERSONA_TTS_DEVICE = "cpu"
.\.venv-xtts\Scripts\python.exe -m streamlit run app.py
```

Scriptul instalează dependențele, dar **nu pretinde că aplică automat toate patch-urile modelului**. XTTS-v2 Romanian v2 cere patch-uri suplimentare pentru TTS 0.22.0 (încărcarea checkpoint-urilor PyTorch și tokenizerul românesc); acestea trebuie verificate pe versiunea instalată înainte de prima generare. Nu rula `setup_runpod.sh` în PowerShell: este un script Linux/RunPod. Modelul descarcă aproximativ 2,3 GB la prima utilizare. Cu 12 GB RAM, închide aplicațiile mari înainte de generare; viteza pe CPU poate fi redusă.
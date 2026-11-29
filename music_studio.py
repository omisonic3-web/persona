"""Beginner-friendly music generation studio for Persona.

Uses Stability AI Stable Audio 3.0 text-to-audio API.
The API key is read from STABILITY_API_KEY in environment/Streamlit secrets.
"""
from __future__ import annotations

import os
import time
from datetime import datetime

import requests
import streamlit as st


_API_BASE = "https://api.stability.ai"
_GENERATE_URL = f"{_API_BASE}/v2beta/audio/stable-audio/text-to-audio"
_RESULT_URL = f"{_API_BASE}/v2beta/audio/results"
_MODEL = "stable-audio-3"
_SUCCESS_COST_CREDITS = 26  # Stability AI pricing page, checked 2026-11-29.


GENRES = {
    "🎻 Cinematică": "cinematic instrumental soundtrack",
    "🎹 Pian": "emotional solo piano instrumental",
    "🎸 Pop": "modern pop instrumental production",
    "🥁 Rock": "energetic rock instrumental with live drums and electric guitars",
    "🎧 Electronică": "modern electronic instrumental music",
    "🌙 Lo-fi": "warm lo-fi hip hop instrumental beat",
    "🪗 Folclor": "Romanian folk inspired instrumental, traditional acoustic instruments",
    "🎼 Clasică": "orchestral classical instrumental composition",
    "🌿 Ambient": "calm atmospheric ambient instrumental soundscape",
    "🎷 Jazz": "smooth jazz instrumental with piano, bass and brushed drums",
}

MOODS = {
    "Inspirațională": "uplifting, hopeful and inspiring",
    "Emoționantă": "deeply emotional, warm and expressive",
    "Energică": "energetic, powerful and driving",
    "Relaxantă": "peaceful, gentle and relaxing",
    "Misterioasă": "mysterious, atmospheric and suspenseful",
    "Romantică": "romantic, tender and melodic",
    "Epică": "epic, grand and cinematic",
    "Melancolică": "nostalgic, melancholic and reflective",
}

INSTRUMENTS = {
    "Automat": "",
    "Pian": "piano",
    "Chitară": "acoustic guitar",
    "Vioară și coarde": "violins and orchestral strings",
    "Tobe și percuție": "drums and percussion",
    "Sintetizatoare": "analog synthesizers",
    "Instrumente tradiționale": "traditional Romanian folk instruments",
}


def _api_key() -> str:
    return os.environ.get("STABILITY_API_KEY", "").strip()


def _build_prompt(genre: str, mood: str, instrument: str, idea: str, instrumental: bool) -> str:
    parts = [
        GENRES[genre],
        MOODS[mood],
        "high quality studio production, coherent musical structure",
    ]
    if instrument:
        parts.append(f"featuring {instrument}")
    if instrumental:
        parts.append("instrumental only, no singing, no spoken words, no vocals")
    if idea.strip():
        parts.append(idea.strip())
    return ", ".join(part for part in parts if part)


def _error_message(response: requests.Response) -> str:
    try:
        payload = response.json()
        details = payload.get("errors") or payload.get("message") or payload
        if isinstance(details, list):
            details = "; ".join(str(item) for item in details)
        return str(details)
    except Exception:
        return (response.text or "Eroare necunoscută")[:500]


def _generate(prompt: str, duration: int) -> bytes:
    key = _api_key()
    if not key:
        raise RuntimeError("Lipsește cheia STABILITY_API_KEY din Streamlit Secrets.")

    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    data = {
        "model": _MODEL,
        "prompt": prompt,
        "duration": str(duration),
        "output_format": "mp3",
    }
    response = requests.post(_GENERATE_URL, headers=headers, files={"none": ""}, data=data, timeout=90)
    if response.status_code not in (200, 202):
        raise RuntimeError(f"Stability AI ({response.status_code}): {_error_message(response)}")

    try:
        generation_id = response.json().get("id")
    except Exception:
        generation_id = None
    if not generation_id:
        # Some API deployments may return the audio directly.
        if response.content and response.headers.get("content-type", "").startswith("audio/"):
            return response.content
        raise RuntimeError("Furnizorul nu a returnat un ID de generare.")

    result_headers = {"Authorization": f"Bearer {key}", "Accept": "audio/mpeg"}
    deadline = time.monotonic() + 600
    while time.monotonic() < deadline:
        time.sleep(10)
        result = requests.get(
            f"{_RESULT_URL}/{generation_id}",
            headers=result_headers,
            timeout=90,
        )
        if result.status_code == 202:
            continue
        if result.status_code == 200:
            if result.content:
                return result.content
            raise RuntimeError("Generarea s-a încheiat, dar fișierul audio este gol.")
        raise RuntimeError(f"Nu am putut prelua audio-ul ({result.status_code}): {_error_message(result)}")
    raise TimeoutError("Generarea durează mai mult decât limita de așteptare. Încearcă din nou mai târziu.")


def _render_library() -> None:
    items = st.session_state.get("music_library", [])
    if not items:
        st.info("Nu ai creat încă nicio piesă. Prima ta creație va apărea aici.")
        return

    st.markdown("#### 🎵 Biblioteca mea")
    for index, item in enumerate(reversed(items)):
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.markdown(f"**{item['title']}**")
                st.caption(
                    f"{item['created']} · {item['duration']} secunde · MP3"
                )
            with right:
                st.download_button(
                    "⬇️ Descarcă",
                    data=item["audio"],
                    file_name=item["filename"],
                    mime="audio/mpeg",
                    key=f"music_download_{index}",
                    use_container_width=True,
                )
            st.audio(item["audio"], format="audio/mpeg")
            with st.expander("Vezi descrierea folosită"):
                st.write(item["prompt"])


def render_music_studio() -> None:
    st.markdown(
        """
        <div style="border:1px solid #292932;border-radius:22px;padding:1.6rem 1.8rem;
        margin-bottom:1.2rem;background:radial-gradient(120% 120% at 0% 0%,#241a25 0%,#111116 68%);">
          <div style="font-size:.78rem;letter-spacing:.12em;color:#FF9A7F;font-weight:700;">PERSONA · MUSIC STUDIO</div>
          <h1 style="margin:.45rem 0 .35rem 0;">Hai să creăm muzică! 🎧</h1>
          <p style="color:#aaaab5;margin:0;max-width:680px;">
            Alege un stil, spune-ne ce atmosferă dorești și Persona compune o piesă instrumentală pentru tine.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    create_tab, library_tab = st.tabs(["✨ Creează muzică", "🎵 Biblioteca mea"])
    with create_tab:
        if not _api_key():
            st.warning(
                "Music Studio este instalat, dar generatorul nu este încă conectat. "
                "Adaugă cheia Stability AI pentru a activa generarea."
            )
            st.markdown(
                "1. Creează o cheie pe [Stability AI](https://platform.stability.ai/).\n"
                "2. În Streamlit Cloud deschide aplicația → **Settings → Secrets**.\n"
                "3. Adaugă linia de mai jos și salvează:"
            )
            st.code('STABILITY_API_KEY = "cheia_ta_api"', language="toml")
            st.caption("Cheia rămâne în Secrets și nu trebuie introdusă în cod sau publicată pe GitHub.")

        st.markdown("#### 1. Alege stilul muzical")
        col1, col2 = st.columns(2)
        with col1:
            genre = st.selectbox("Gen muzical", list(GENRES.keys()), index=0)
            mood = st.selectbox("Atmosferă", list(MOODS.keys()), index=0)
        with col2:
            instrument_label = st.selectbox("Instrument principal", list(INSTRUMENTS.keys()))
            duration = st.select_slider(
                "Durata piesei",
                options=[15, 30, 45, 60, 90, 120, 180],
                value=30,
                format_func=lambda value: f"{value} secunde",
            )

        st.markdown("#### 2. Descrie ce ai în minte")
        idea = st.text_area(
            "Descriere suplimentară (opțional)",
            placeholder="Exemplu: A warm piano melody that slowly builds into an emotional orchestral finale.",
            height=100,
            max_chars=1800,
            help="Pentru rezultate mai bune, descrierea suplimentară poate fi scrisă în engleză.",
        )
        instrumental = st.checkbox(
            "Doar instrumentală, fără voce sau versuri",
            value=True,
            help="Stable Audio 3.0 este destinat muzicii instrumentale și efectelor sonore, nu cântecului cu voce.",
        )
        prompt_preview = _build_prompt(
            genre, mood, INSTRUMENTS[instrument_label], idea, instrumental
        )
        with st.expander("Vezi descrierea pe care o va primi generatorul"):
            st.write(prompt_preview)

        st.markdown("---")
        st.markdown(
            f"**Cost estimat:** { _SUCCESS_COST_CREDITS } credite "
            f"(aprox. 0,26 USD) pentru o generare reușită. "
            "Tariful este stabilit de Stability AI și se poate modifica."
        )
        accepted = st.checkbox(
            "Înțeleg că generarea folosește credite Stability AI și poate avea cost.",
            value=False,
            key="music_cost_consent",
        )
        generate_disabled = not bool(_api_key()) or not accepted
        if st.button(
            "✨ GENEREAZĂ MUZICA",
            type="primary",
            use_container_width=True,
            disabled=generate_disabled,
            help="Conectează cheia API și confirmă costul pentru a continua.",
        ):
            status = st.status("Pregătim generarea...", expanded=True)
            try:
                status.update(label="Persona compune piesa...", state="running")
                audio = _generate(prompt_preview, int(duration))
                item = {
                    "title": f"{genre.split(' ', 1)[-1]} · {mood}",
                    "created": datetime.now().strftime("%d.%m.%Y %H:%M"),
                    "duration": int(duration),
                    "prompt": prompt_preview,
                    "audio": audio,
                    "filename": f"persona_music_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3",
                }
                st.session_state.setdefault("music_library", []).append(item)
                status.update(label="Piesa ta este gata!", state="complete")
                st.success("Generare reușită! Ascultă piesa și descarc-o.")
                st.audio(audio, format="audio/mpeg")
                st.download_button(
                    "⬇️ Descarcă piesa MP3",
                    data=audio,
                    file_name=item["filename"],
                    mime="audio/mpeg",
                    use_container_width=True,
                    key="music_latest_download",
                )
            except Exception as exc:
                status.update(label="Generarea nu a reușit", state="error")
                st.error(str(exc))
                st.info(
                    "Verifică cheia API și creditele disponibile în contul Stability AI. "
                    "O cerere respinsă nu ar trebui taxată."
                )

    with library_tab:
        _render_library()

    st.caption(
        "Powered by Stability AI · Stable Audio 3.0 · Audio instrumental. "
        "Generările din bibliotecă sunt păstrate în sesiunea curentă a aplicației."
    )

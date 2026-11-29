"""Beginner-friendly Romanian text-to-speech studio powered by local XTTS-v2."""
from __future__ import annotations
from datetime import datetime
import streamlit as st
import xtts_engine

@st.cache_resource(show_spinner=False)
def _load_model():
    return xtts_engine.load_model()

@st.cache_data(show_spinner=False, ttl=3600)
def _reference_voices():
    return xtts_engine.list_reference_voices()

def _render_library():
    items = st.session_state.get("tts_library", [])
    if not items:
        st.info("Biblioteca este goală. Prima ta înregistrare generată va apărea aici.")
        return
    for index, item in enumerate(reversed(items)):
        with st.container(border=True):
            left, right = st.columns([4,1])
            with left:
                st.markdown(f"**{item['title']}**")
                st.caption(f"{item['created']} · {item['voice']} · WAV")
            with right:
                st.download_button("Descarcă", data=item["audio"], file_name=item["filename"],
                    mime="audio/wav", key=f"tts_library_download_{index}", use_container_width=True)
            st.audio(item["audio"], format="audio/wav")
            with st.expander("Textul generat"):
                st.write(item["text"])

def render_music_studio():
    """Existing router entry point, now dedicated to Romanian TTS."""
    st.markdown("""
    <div style="border:1px solid #292932;border-radius:22px;padding:1.7rem 1.8rem;margin-bottom:1.2rem;background:radial-gradient(120% 120% at 0% 0%,#1d202d 0%,#101116 68%);">
      <div style="font-size:.76rem;letter-spacing:.13em;color:#9bb8ff;font-weight:700;">PERSONA · ROMANIAN VOICE STUDIO</div>
      <h1 style="margin:.45rem 0 .35rem 0;">Transformă textul în voce. 🎙️</h1>
      <p style="color:#aaaab5;margin:0;max-width:680px;">Sinteză vocală în limba română, cu 15 voci incluse și clonarea vocii tale. Modelul rulează local pe calculatorul tău.</p>
    </div>""", unsafe_allow_html=True)
    create_tab, library_tab = st.tabs(["🎙️ Generează voce","📚 Biblioteca mea"])
    with create_tab:
        st.markdown("#### 1. Textul care va fi rostit")
        text = st.text_area("Introdu textul în limba română",
            placeholder="Exemplu: Bună ziua! Bine ați venit la Romanian Voice Studio.",
            height=180, max_chars=12000,
            help="Pentru texte lungi, modelul împarte automat conținutul în fragmente.",
            label_visibility="collapsed")
        st.caption(f"{len(text):,} caractere · {len(text.split()):,} cuvinte")
        st.markdown("#### 2. Alege vocea")
        voice_mode = st.radio("Sursa vocii",["Voci incluse","Clonează vocea mea"],
            horizontal=True,label_visibility="collapsed")
        reference_path = None
        voice_label = ""
        if voice_mode == "Voci incluse":
            try:
                voices = _reference_voices()
                labels = list(voices.keys())
                voice_label = st.selectbox("Voce românească",labels)
                if st.button("Pregătește vocea selectată",use_container_width=True):
                    with st.spinner("Descărcăm mostra vocală..."):
                        st.session_state["tts_reference_path"] = xtts_engine.download_reference_voice(voices[voice_label])
                        st.session_state["tts_reference_label"] = voice_label
                if st.session_state.get("tts_reference_label") == voice_label:
                    reference_path = st.session_state.get("tts_reference_path")
                    st.success(f"Vocea {voice_label.split(' — ')[0]} este pregătită.")
                    st.audio(reference_path)
                else:
                    st.info("Apasă «Pregătește vocea selectată» pentru a descărca mostra vocală.")
            except Exception as exc:
                st.error(f"Nu am putut încărca lista vocilor: {exc}")
        else:
            uploaded = st.file_uploader("Încarcă o mostră audio clară (aprox. 6–15 secunde)",
                type=["wav","mp3","m4a","flac","ogg"],
                help="Folosește numai o voce proprie sau o voce pentru care ai permisiunea explicită.")
            if uploaded is not None:
                voice_label = f"Voce personalizată · {uploaded.name}"
                if st.button("Pregătește mostra vocală",use_container_width=True):
                    try:
                        st.session_state["tts_uploaded_reference"] = xtts_engine.save_uploaded_reference(uploaded)
                        st.session_state["tts_uploaded_name"] = voice_label
                    except Exception as exc:
                        st.error(f"Nu am putut pregăti fișierul: {exc}")
                if st.session_state.get("tts_uploaded_name") == voice_label:
                    reference_path = st.session_state.get("tts_uploaded_reference")
                    st.success("Mostra vocală este pregătită pentru clonare.")
        st.markdown("#### 3. Reglaje")
        with st.expander("Setări de voce",expanded=False):
            temperature = st.slider("Expresivitate / variație",0.1,0.8,0.3,0.05,
                help="Valori mai mici tind să ofere o rostire mai constantă.")
        consent = st.checkbox("Confirm că am dreptul să folosesc vocea selectată sau încărcată.",value=False)
        st.markdown("---")
        st.markdown("#### 4. Generează")
        st.caption("Prima pornire descarcă modelul (aproximativ 2,3 GB). Generarea se execută pe calculatorul care găzduiește aplicația.")
        if st.button("✨ GENEREAZĂ AUDIO",type="primary",use_container_width=True,
            disabled=not bool(text.strip()) or not bool(reference_path) or not consent):
            try:
                with st.status("Pornim motorul vocal XTTS-v2...",expanded=True) as status:
                    model, device = _load_model()
                    status.write(f"Model încărcat pe {device}. Pregătim vocea...")
                    audio = xtts_engine.generate_wav(model,text,reference_path,temperature)
                    status.update(label="Vocea ta este gata!",state="complete")
                now = datetime.now()
                item = {"title":f"Înregistrare {now.strftime('%d.%m.%Y %H:%M')}",
                    "created":now.strftime("%d.%m.%Y %H:%M"),"voice":voice_label,
                    "text":text,"audio":audio,
                    "filename":f"persona_tts_{now.strftime('%Y%m%d_%H%M%S')}.wav"}
                st.session_state.setdefault("tts_library",[]).append(item)
                st.success("Generare reușită. Ascultă și descarcă fișierul.")
                st.audio(audio,format="audio/wav")
                st.download_button("⬇️ Descarcă WAV",data=audio,file_name=item["filename"],
                    mime="audio/wav",use_container_width=True,key="tts_latest_download")
            except Exception as exc:
                st.error(f"Generarea nu a reușit: {exc}")
                st.info("Verifică instalarea XTTS, spațiul liber pe disc și memoria RAM/VRAM. Pe CPU, generarea poate dura considerabil mai mult.")
    with library_tab:
        _render_library()
    st.caption("Motor local: eduardem/xtts-v2-romanian-v2 · XTTS-v2 · 15 voci · clonare cu acordul persoanei. Biblioteca rămâne în sesiunea curentă.")

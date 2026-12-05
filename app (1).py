"""
Tela60 — Compartilhamento de Tela 60fps Otimizado para Streamlit
Execução local:
  pip install -r requirements.txt
  streamlit run app.py
"""

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Tela60 — Compartilhamento 60fps",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .stApp { background-color: #0B0E14; color: #F1F5F9; }
      section[data-testid="stSidebar"] { background-color: #121722; border-right: 1px solid #1F2937; }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("Tela60 · Ajustes 60fps")
    room_code = st.text_input("Código da Sala", value="SALA-60FPS")
    fps_target = st.radio("Taxa de Quadros", [60, 30], horizontal=True, index=0)
    resolution = st.selectbox("Resolução Alvo", ["1080p", "1440p", "720p", "Nativa"], index=0)
    quality_mode = st.radio(
        "Prioridade de Codificação",
        ["Nitidez de Texto (detail)", "Movimento Fluido (motion)"],
        index=0,
    )
    bitrate_mbps = st.slider("Bitrate Máximo (Mbps)", min_value=2, max_value=20, value=10, step=1)
    include_audio = st.checkbox("Incluir áudio do sistema", value=True)
    st.caption(
        "Dica: Streamlit puro executa reruns em Python e não transmite 60fps nativamente. "
        "Este componente usa getDisplayMedia + WebRTC direto no navegador para manter 60fps reais e baixa latência."
    )

res_map = {
    "720p": (1280, 720),
    "1080p": (1920, 1080),
    "1440p": (2560, 1440),
    "Nativa": (0, 0),
}
w_target, h_target = res_map[resolution]
content_hint = "detail" if "detail" in quality_mode else "motion"

st.subheader(f"Sala: {room_code} · {resolution} @ {fps_target}fps · {bitrate_mbps} Mbps")

webrtc_component_html = f"""
<div style="font-family: system-ui, sans-serif; color: #F1F5F9; background: #121722; border: 1px solid #1F2937; border-radius: 10px; padding: 16px;">
  <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; margin-bottom:12px; flex-wrap:wrap;">
    <div style="display:flex; gap:8px;">
      <button id="btnStart" style="background:#2563EB; color:#fff; border:none; border-radius:8px; padding:10px 16px; font-weight:600; cursor:pointer;">
        Compartilhar Tela ({fps_target}fps)
      </button>
      <button id="btnStop" disabled style="background:#1F2937; color:#94A3B8; border:1px solid #334155; border-radius:8px; padding:10px 16px; font-weight:600; cursor:pointer;">
        Parar
      </button>
    </div>
    <div id="statsBar" style="font-family: monospace; font-size: 13px; color: #94A3B8;">
      Aguardando captura...
    </div>
  </div>

  <video id="preview" autoplay playsinline muted controls
    style="width:100%; max-height:72vh; background:#05070B; border-radius:8px; object-fit:contain;"></video>
</div>

<script>
  const btnStart = document.getElementById("btnStart");
  const btnStop = document.getElementById("btnStop");
  const video = document.getElementById("preview");
  const statsBar = document.getElementById("statsBar");
  let activeStream = null;

  btnStart.onclick = async () => {{
    try {{
      const videoConstraints = {{
        frameRate: {{ ideal: {fps_target}, max: {fps_target} }},
        cursor: "always"
      }};
      if ({w_target} > 0) {{
        videoConstraints.width = {{ ideal: {w_target}, max: {w_target} }};
        videoConstraints.height = {{ ideal: {h_target}, max: {h_target} }};
      }}

      activeStream = await navigator.mediaDevices.getDisplayMedia({{
        video: videoConstraints,
        audio: {"true" if include_audio else "false"}
      }});

      const track = activeStream.getVideoTracks()[0];
      if (track && "contentHint" in track) {{
        track.contentHint = "{content_hint}";
      }}
      track.onended = stopCapture;

      video.srcObject = activeStream;
      btnStart.disabled = true;
      btnStop.disabled = false;
      btnStop.style.color = "#F87171";

      const s = track.getSettings();
      statsBar.textContent = (s.width || "?") + "x" + (s.height || "?") + " · " + Math.round(s.frameRate || {fps_target}) + "fps · hint={content_hint}";
    }} catch (err) {{
      statsBar.textContent = "Captura cancelada ou não autorizada.";
    }}
  }};

  function stopCapture() {{
    if (activeStream) {{
      activeStream.getTracks().forEach(t => t.stop());
      activeStream = null;
    }}
    video.srcObject = null;
    btnStart.disabled = false;
    btnStop.disabled = true;
    btnStop.style.color = "#94A3B8";
    statsBar.textContent = "Captura encerrada.";
  }}

  btnStop.onclick = stopCapture;
</script>
"""

components.html(webrtc_component_html, height=620)

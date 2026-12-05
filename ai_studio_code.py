"""
Tela60 — Compartilhamento de Tela 60fps com Amigos via Link (Streamlit)
Execucao local:
  pip install -r requirements.txt
  streamlit run app.py
"""

import secrets
import string
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Tela60 — Compartilhar Tela 60fps",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .stApp { background-color: #0B0E14; color: #F1F5F9; }
      section[data-testid="stSidebar"] { background-color: #121722; border-right: 1px solid #1F2937; }
      header[data-testid="stHeader"] { background-color: #0B0E14; }
    </style>
    """,
    unsafe_allow_html=True,
)


def gerar_codigo_sala() -> str:
    alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    p1 = "".join(secrets.choice(alfabeto) for _ in range(4))
    p2 = "".join(secrets.choice(alfabeto) for _ in range(3))
    return f"{p1}-{p2}"


sala_url = st.query_params.get("sala", "")
if isinstance(sala_url, list):
    sala_url = sala_url[0] if sala_url else ""
sala_url = "".join(c for c in sala_url.upper() if c in string.ascii_uppercase + string.digits + "-")

abriu_por_convite = len(sala_url) >= 3

if "room_code" not in st.session_state:
    st.session_state.room_code = sala_url if abriu_por_convite else gerar_codigo_sala()

with st.sidebar:
    st.title("Tela60 · Sala 60fps")

    col_code, col_btn = st.columns([3, 1])
    with col_code:
        novo_codigo = st.text_input(
            "Codigo da Sala",
            value=st.session_state.room_code,
            max_chars=20,
        ).upper().strip()
        st.session_state.room_code = "".join(
            c for c in novo_codigo if c in string.ascii_uppercase + string.digits + "-"
        ) or st.session_state.room_code
    with col_btn:
        st.write("")
        st.write("")
        if st.button("Nova", use_container_width=True):
            st.session_state.room_code = gerar_codigo_sala()
            st.query_params["sala"] = st.session_state.room_code
            st.rerun()

    if st.query_params.get("sala") != st.session_state.room_code:
        st.query_params["sala"] = st.session_state.room_code

    modo_inicial = "Assistir amigo (Convidado)" if abriu_por_convite else "Transmitir minha tela (Anfitriao)"
    papel = st.radio(
        "Seu papel na sala",
        ["Transmitir minha tela (Anfitriao)", "Assistir amigo (Convidado)"],
        index=0 if "Transmitir" in modo_inicial else 1,
    )

    seu_nome = st.text_input(
        "Seu nome",
        value="Amigo" if "Assistir" in papel else "Anfitriao",
        max_chars=24,
    )

    st.divider()
    host_header = ""
    proto_header = "https"
    try:
        host_header = (
            st.context.headers.get("X-Forwarded-Host")
            or st.context.headers.get("Host")
            or ""
        )
        proto_header = st.context.headers.get("X-Forwarded-Proto", "https") or "https"
    except Exception:
        host_header = ""

    is_public_host = bool(host_header) and not host_header.startswith(("127.0.0.1", "localhost"))
    server_origin = f"{proto_header}://{host_header}" if is_public_host else ""
    invite_display = (
        f"{server_origin}/?sala={st.session_state.room_code}"
        if server_origin
        else f"?sala={st.session_state.room_code}"
    )

    st.markdown("**Link de convite para amigos:**")
    st.code(invite_display, language=None)
    st.caption(
        "Envie este link para seus amigos. Quem abrir entra direto como convidado."
    )

role_flag = "host" if "Transmitir" in papel else "viewer"
safe_room = st.session_state.room_code.replace('"', "")
safe_name = seu_nome.replace('"', "").strip() or "Usuario"
safe_origin = server_origin.replace('"', "")

html_studio = """
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <script src="https://unpkg.com/peerjs@1.5.4/dist/peerjs.min.js"></script>
  <style>
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body { margin: 0; background: #0B0E14; color: #F1F5F9; }
    .card { background: #121722; border: 1px solid #1F2937; border-radius: 12px; overflow: hidden; }
    .topbar {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 12px; padding: 12px 16px; border-bottom: 1px solid #1F2937;
    }
    .row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    .btn {
      border: 0; border-radius: 8px; padding: 9px 14px; font-size: 13px; font-weight: 600;
      cursor: pointer; transition: opacity .15s;
    }
    .btn:disabled { opacity: .45; cursor: not-allowed; }
    .btn-primary { background: #2563EB; color: #fff; }
    .btn-danger { background: #DC2626; color: #fff; }
    .btn-ghost { background: #1E293B; color: #E2E8F0; border: 1px solid #334155; }
    .stats { font-family: ui-monospace, monospace; font-size: 12px; color: #94A3B8; }
    .live { color: #34D399; font-weight: 600; }
    .controls {
      display: flex; flex-wrap: wrap; align-items: center; gap: 14px;
      padding: 10px 16px; background: #0E121B; border-bottom: 1px solid #1F2937; font-size: 12px;
    }
    .controls label { color: #94A3B8; display: flex; align-items: center; gap: 6px; }
    select, input[type="range"] { accent-color: #2563EB; }
    select {
      background: #0B0E14; color: #F1F5F9; border: 1px solid #334155;
      border-radius: 6px; padding: 4px 8px; font-size: 12px;
    }
    .stage {
      position: relative; background: #05070B; width: 100%; height: 64vh; min-height: 360px;
      display: flex; align-items: center; justify-content: center;
    }
    video { width: 100%; height: 100%; object-fit: contain; background: #05070B; }
    .empty {
      text-align: center; max-width: 440px; padding: 24px; color: #94A3B8; font-size: 14px; line-height: 1.5;
    }
    .unmute-banner {
      position: absolute; bottom: 16px; left: 50%; transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.92); color: #fff; border: 1px solid #334155;
      border-radius: 8px; padding: 8px 14px; font-size: 12px; cursor: pointer; display: none;
    }
    .invite-bar {
      display: flex; align-items: center; gap: 8px; padding: 10px 16px;
      background: #0E121B; border-top: 1px solid #1F2937; font-size: 12px;
    }
    .invite-input {
      flex: 1; background: #0B0E14; color: #E2E8F0; border: 1px solid #1F2937;
      border-radius: 6px; padding: 6px 10px; font-family: ui-monospace, monospace; font-size: 12px;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="topbar">
      <div class="row">
        <button id="btnShare" class="btn btn-primary">Compartilhar Tela (60fps)</button>
        <button id="btnStop" class="btn btn-danger" style="display:none;">Parar Transmissao</button>
        <button id="btnConnect" class="btn btn-ghost" style="display:none;">Conectar ao Anfitriao</button>
        <button id="btnFullscreen" class="btn btn-ghost">Tela Cheia</button>
      </div>
      <div id="stats" class="stats">Inicializando sala __ROOM_CODE__...</div>
    </div>

    <div id="hostControls" class="controls">
      <label>FPS
        <select id="fpsSelect">
          <option value="60" selected>60 fps</option>
          <option value="30">30 fps</option>
        </select>
      </label>
      <label>Resolucao
        <select id="resSelect">
          <option value="1080p" selected>1080p</option>
          <option value="1440p">1440p</option>
          <option value="720p">720p</option>
          <option value="native">Nativa</option>
        </select>
      </label>
      <label>Prioridade
        <select id="hintSelect">
          <option value="detail" selected>Nitidez (Texto/UI)</option>
          <option value="motion">Movimento (Jogos)</option>
        </select>
      </label>
      <label>Bitrate: <span id="bitrateLabel">10</span> Mbps
        <input id="bitrateRange" type="range" min="2" max="20" step="1" value="10" />
      </label>
      <label>
        <input id="audioCheck" type="checkbox" checked /> Audio do sistema
      </label>
    </div>

    <div id="stage" class="stage">
      <video id="videoEl" autoplay playsinline style="display:none;"></video>
      <div id="emptyState" class="empty"></div>
      <button id="unmuteBtn" class="unmute-banner">Clique para ativar o audio da transmissao</button>
    </div>

    <div class="invite-bar">
      <span style="color:#94A3B8; white-space:nowrap;">Link da sala:</span>
      <input id="inviteUrl" class="invite-input" readonly />
      <button id="btnCopy" class="btn btn-ghost">Copiar link</button>
    </div>
  </div>

  <script>
    var ROOM = "__ROOM_CODE__";
    var ROLE = "__ROLE__";
    var MY_NAME = "__USER_NAME__";
    var HOST_PEER_ID = "tela60-" + ROOM + "-host";

    var ICE_CONFIG = {
      iceServers: [
        { urls: "stun:stun.l.google.com:19302" },
        { urls: "stun:stun1.l.google.com:19302" }
      ]
    };

    var btnShare = document.getElementById("btnShare");
    var btnStop = document.getElementById("btnStop");
    var btnConnect = document.getElementById("btnConnect");
    var btnFullscreen = document.getElementById("btnFullscreen");
    var btnCopy = document.getElementById("btnCopy");
    var inviteInput = document.getElementById("inviteUrl");
    var hostControls = document.getElementById("hostControls");
    var fpsSelect = document.getElementById("fpsSelect");
    var resSelect = document.getElementById("resSelect");
    var hintSelect = document.getElementById("hintSelect");
    var bitrateRange = document.getElementById("bitrateRange");
    var bitrateLabel = document.getElementById("bitrateLabel");
    var audioCheck = document.getElementById("audioCheck");
    var videoEl = document.getElementById("videoEl");
    var emptyState = document.getElementById("emptyState");
    var unmuteBtn = document.getElementById("unmuteBtn");
    var statsEl = document.getElementById("stats");
    var stageEl = document.getElementById("stage");

    var peer = null;
    var localStream = null;
    var activeCalls = new Map();
    var viewerRetryTimer = null;
    var prevBytes = 0;
    var prevTs = 0;

    var SERVER_ORIGIN = "__SERVER_ORIGIN__";
    var originUrl = "";
    try {
      originUrl = new URL(window.parent.location.href).origin;
    } catch (e) {}
    if (!originUrl || originUrl === "null") {
      try {
        if (window.location.origin && window.location.origin !== "null") {
          originUrl = window.location.origin;
        }
      } catch (e) {}
    }
    if (!originUrl || originUrl === "null") {
      originUrl = SERVER_ORIGIN;
    }
    inviteInput.value = (originUrl ? originUrl + "/?sala=" : "?sala=") + ROOM;

    function markCopied() {
      btnCopy.textContent = "Copiado!";
      setTimeout(function() { btnCopy.textContent = "Copiar link"; }, 1800);
    }

    btnCopy.onclick = function() {
      inviteInput.focus();
      inviteInput.select();
      inviteInput.setSelectionRange(0, 99999);
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(inviteInput.value).then(markCopied).catch(function() {
          try { document.execCommand("copy"); } catch (e) {}
          markCopied();
        });
      } else {
        try { document.execCommand("copy"); } catch (e) {}
        markCopied();
      }
    };

    btnFullscreen.onclick = function() {
      if (!document.fullscreenElement) {
        stageEl.requestFullscreen().catch(function() {});
      } else {
        document.exitFullscreen().catch(function() {});
      }
    };

    bitrateRange.oninput = function() {
      bitrateLabel.textContent = bitrateRange.value;
      applyLiveParameters();
    };
    fpsSelect.onchange = applyLiveParameters;
    hintSelect.onchange = applyLiveParameters;

    function getResConstraints(res) {
      if (res === "720p") return { width: { ideal: 1280, max: 1280 }, height: { ideal: 720, max: 720 } };
      if (res === "1080p") return { width: { ideal: 1920, max: 1920 }, height: { ideal: 1080, max: 1080 } };
      if (res === "1440p") return { width: { ideal: 2560, max: 2560 }, height: { ideal: 1440, max: 1440 } };
      return {};
    }

    function applyEncodingToCall(call) {
      if (!call || !call.peerConnection) return;
      var fps = Number(fpsSelect.value);
      var maxBitrate = Number(bitrateRange.value) * 1000000;
      var hint = hintSelect.value;
      var senders = call.peerConnection.getSenders();
      senders.forEach(function(sender) {
        if (!sender.track || sender.track.kind !== "video") return;
        try {
          var p = sender.getParameters();
          if (!p.encodings || p.encodings.length === 0) p.encodings = [{}];
          p.encodings[0].maxBitrate = maxBitrate;
          p.encodings[0].maxFramerate = fps;
          p.degradationPreference = hint === "detail" ? "maintain-resolution" : "maintain-framerate";
          sender.setParameters(p).catch(function() {});
        } catch (err) {}
      });
    }

    function applyLiveParameters() {
      if (!localStream) return;
      var track = localStream.getVideoTracks()[0];
      if (track) {
        if ("contentHint" in track) track.contentHint = hintSelect.value;
        var fps = Number(fpsSelect.value);
        track.applyConstraints({ frameRate: { ideal: fps, max: fps } }).catch(function() {});
      }
      activeCalls.forEach(function(call) { applyEncodingToCall(call); });
    }

    function showVideo(stream, isSelf) {
      emptyState.style.display = "none";
      videoEl.style.display = "block";
      videoEl.srcObject = stream;
      videoEl.muted = isSelf;
      videoEl.controls = !isSelf;
      videoEl.play().then(function() {
        unmuteBtn.style.display = "none";
      }).catch(function() {
        videoEl.muted = true;
        unmuteBtn.style.display = "block";
        videoEl.play().catch(function() {});
      });
    }

    unmuteBtn.onclick = function() {
      videoEl.muted = false;
      unmuteBtn.style.display = "none";
      videoEl.play().catch(function() {});
    };

    function clearVideo(msg) {
      videoEl.srcObject = null;
      videoEl.style.display = "none";
      unmuteBtn.style.display = "none";
      emptyState.style.display = "block";
      emptyState.textContent = msg;
    }

    function initPeer() {
      if (ROLE === "host") {
        btnShare.style.display = "inline-block";
        btnConnect.style.display = "none";
        hostControls.style.display = "flex";
        clearVideo("Sala " + ROOM + " pronta. Copie o link abaixo para seus amigos e clique em Compartilhar Tela.");
        peer = new Peer(HOST_PEER_ID, { config: ICE_CONFIG });
      } else {
        btnShare.style.display = "none";
        btnConnect.style.display = "inline-block";
        hostControls.style.display = "none";
        clearVideo("Aguardando o anfitriao iniciar o compartilhamento na sala " + ROOM + "...");
        peer = new Peer({ config: ICE_CONFIG });
      }

      peer.on("open", function(id) {
        if (ROLE === "host") {
          statsEl.innerHTML = '<span class="live">Sala aberta</span> · ' + ROOM;
        } else {
          statsEl.textContent = "Conectado como " + MY_NAME + " · buscando anfitriao...";
          connectToHost();
          viewerRetryTimer = setInterval(function() {
            if (!videoEl.srcObject) connectToHost();
          }, 3500);
        }
      });

      peer.on("connection", function(conn) {
        if (ROLE !== "host") return;
        conn.on("data", function(data) {
          if (data && data.type === "viewer-ready" && localStream) {
            var call = peer.call(conn.peer, localStream);
            activeCalls.set(conn.peer, call);
            setTimeout(function() { applyEncodingToCall(call); }, 400);
            call.on("close", function() { activeCalls.delete(conn.peer); });
          }
        });
      });

      peer.on("call", function(call) {
        call.answer();
        activeCalls.set(call.peer, call);
        call.on("stream", function(remoteStream) {
          showVideo(remoteStream, false);
          statsEl.innerHTML = '<span class="live">Ao vivo</span> · Recebendo tela';
        });
        call.on("close", function() {
          activeCalls.delete(call.peer);
          clearVideo("Transmissao encerrada pelo anfitriao.");
          statsEl.textContent = "Aguardando nova transmissao...";
        });
      });

      peer.on("error", function(err) {
        if (err.type === "unavailable-id") {
          statsEl.textContent = "Ja existe um anfitriao nesta sala. Mude seu papel para Assistir na barra lateral.";
        } else {
          statsEl.textContent = "Reconectando sinal WebRTC...";
        }
      });
    }

    function connectToHost() {
      if (!peer || peer.disconnected || ROLE !== "viewer") return;
      var conn = peer.connect(HOST_PEER_ID, { reliable: true });
      conn.on("open", function() {
        conn.send({ type: "viewer-ready", name: MY_NAME });
      });
    }

    btnConnect.onclick = connectToHost;

    btnShare.onclick = async function() {
      try {
        var fps = Number(fpsSelect.value);
        var videoConstraints = Object.assign(
          { frameRate: { ideal: fps, max: fps }, cursor: "always" },
          getResConstraints(resSelect.value)
        );
        localStream = await navigator.mediaDevices.getDisplayMedia({
          video: videoConstraints,
          audio: audioCheck.checked
            ? { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
            : false
        });

        var track = localStream.getVideoTracks()[0];
        if (track) {
          if ("contentHint" in track) track.contentHint = hintSelect.value;
          track.onended = stopSharing;
        }

        showVideo(localStream, true);
        btnShare.style.display = "none";
        btnStop.style.display = "inline-block";
        statsEl.innerHTML = '<span class="live">Transmitindo 60fps</span> · Aguardando amigos';
      } catch (err) {
        var msg = (err && err.name) ? (err.name + ": " + err.message) : "Compartilhamento cancelado.";
        statsEl.textContent = msg;
      }
    };

    function stopSharing() {
      if (localStream) {
        localStream.getTracks().forEach(function(t) { t.stop(); });
        localStream = null;
      }
      activeCalls.forEach(function(c) { c.close(); });
      activeCalls.clear();
      btnShare.style.display = "inline-block";
      btnStop.style.display = "none";
      clearVideo("Transmissao encerrada. Clique em Compartilhar Tela para iniciar novamente.");
      statsEl.textContent = "Sala " + ROOM + " em espera";
    }

    btnStop.onclick = stopSharing;

    setInterval(async function() {
      var first = activeCalls.values().next().value;
      if (!first || !first.peerConnection) return;
      try {
        var reportMap = await first.peerConnection.getStats();
        var fps = 0, w = 0, h = 0, bytes = 0, ts = Date.now(), rtt = null;
        reportMap.forEach(function(r) {
          var target = ROLE === "host"
            ? (r.type === "outbound-rtp" && r.kind === "video")
            : (r.type === "inbound-rtp" && r.kind === "video");
          if (target) {
            fps = Math.round(r.framesPerSecond || fps);
            w = r.frameWidth || w;
            h = r.frameHeight || h;
            bytes = (ROLE === "host" ? r.bytesSent : r.bytesReceived) || bytes;
            ts = r.timestamp || ts;
          }
          if (r.type === "candidate-pair" && r.state === "succeeded" && r.currentRoundTripTime) {
            rtt = Math.round(r.currentRoundTripTime * 1000);
          }
        });
        var mbps = "0.0";
        if (bytes > 0 && prevBytes > 0 && ts > prevTs) {
          mbps = (((bytes - prevBytes) * 8) / ((ts - prevTs) / 1000) / 1000000).toFixed(1);
        }
        if (bytes > 0) { prevBytes = bytes; prevTs = ts; }
        var dim = w > 0 ? (w + "x" + h) : resSelect.value;
        var lat = rtt !== null ? (" · " + rtt + " ms") : "";
        statsEl.innerHTML = '<span class="live">Ao vivo</span> · ' + dim + " · " + fps + " fps · " + mbps + " Mbps" + lat + " · " + activeCalls.size + " amigo(s)";
      } catch (e) {}
    }, 1000);

    initPeer();
  </script>
</body>
</html>
"""

rendered = (
    html_studio
    .replace("__ROOM_CODE__", safe_room)
    .replace("__ROLE__", role_flag)
    .replace("__USER_NAME__", safe_name)
    .replace("__SERVER_ORIGIN__", safe_origin)
)

components.html(rendered, height=640)

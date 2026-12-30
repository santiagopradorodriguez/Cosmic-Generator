(() => {
  // 1. Sacred Geometry Ambient Canvas
  const canvas = document.getElementById("sacredCanvas");
  if (canvas) {
    const ctx = canvas.getContext("2d");
    let w = 0;
    let h = 0;
    const mouse = { x: -9999, y: -9999 };
    const nodes = [];
    const NODE_COUNT = 44;

    function resize() {
      w = canvas.width = window.innerWidth;
      h = canvas.height = window.innerHeight;
    }

    function initNodes() {
      nodes.length = 0;
      for (let i = 0; i < NODE_COUNT; i++) {
        nodes.push({
          x: Math.random() * w,
          y: Math.random() * h,
          vx: (Math.random() - 0.5) * 0.28,
          vy: (Math.random() - 0.5) * 0.28,
          r: 1.2 + Math.random() * 1.4,
        });
      }
    }

    window.addEventListener("resize", () => {
      resize();
      initNodes();
    });
    window.addEventListener("mousemove", (ev) => {
      mouse.x = ev.clientX;
      mouse.y = ev.clientY;
    });
    window.addEventListener("mouseleave", () => {
      mouse.x = -9999;
      mouse.y = -9999;
    });

    function step() {
      ctx.clearRect(0, 0, w, h);
      for (let i = 0; i < nodes.length; i++) {
        const a = nodes[i];
        a.x += a.vx;
        a.y += a.vy;
        if (a.x < 0 || a.x > w) a.vx *= -1;
        if (a.y < 0 || a.y > h) a.vy *= -1;

        const dm = Math.hypot(a.x - mouse.x, a.y - mouse.y);
        if (dm < 170) {
          ctx.strokeStyle = `rgba(57, 255, 20, ${(1 - dm / 170) * 0.28})`;
          ctx.lineWidth = 0.8;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(mouse.x, mouse.y);
          ctx.stroke();
        }
        for (let j = i + 1; j < nodes.length; j++) {
          const b = nodes[j];
          const d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < 145) {
            ctx.strokeStyle = `rgba(57, 255, 20, ${(1 - d / 145) * 0.14})`;
            ctx.lineWidth = 0.6;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
        ctx.fillStyle = "rgba(57, 255, 20, 0.55)";
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
        ctx.fill();
      }
      requestAnimationFrame(step);
    }

    resize();
    initNodes();
    requestAnimationFrame(step);
  }

  // 2. Interactive Colab GPU Storyboard Notebook Generator (.ipynb)
  const EP_DEFAULTS = {
    chica_lunar: {
      title: "Chica Lunar",
      artist: "Rebeldia Cosmica",
      audio: "master chica lunar nuevo.wav",
      preset: "cyberpunk_neon",
      artMode: "cinema_hdr",
    },
    sol_soledad: {
      title: "Sol Soledad",
      artist: "Rebeldia Cosmica",
      audio: "Sol Soledad - Master.flac",
      preset: "solar_emerald",
      artMode: "cinema_hdr",
    },
    sol_que_se_va: {
      title: "Sol que se va",
      artist: "Rebeldia Cosmica",
      audio: "Sol que se va - Master.flac",
      preset: "solar_twilight",
      artMode: "analog_cel",
    },
    te_va_a_llevar_a_marte: {
      title: "Te va a llevar a Marte",
      artist: "Rebeldia Cosmica",
      audio: "Te va a llevar a Marte - Master.flac",
      preset: "martian_dusk",
      artMode: "cinema_hdr",
    },
  };

  const trackSel = document.getElementById("cbTrackPreset");
  const inpTitle = document.getElementById("cbTitle");
  const inpArtist = document.getElementById("cbArtist");
  const inpAudio = document.getElementById("cbAudio");
  const selPalette = document.getElementById("cbPalette");
  const selTarget = document.getElementById("cbTarget");
  const selArtMode = document.getElementById("cbArtMode");
  const selDirector = document.getElementById("cbDirector");
  const selWhisper = document.getElementById("cbWhisper");
  const chkOutro = document.getElementById("cbOutro");
  const txtLyrics = document.getElementById("cbLyrics");
  const btnGen = document.getElementById("btnGenerateColab");
  const statusEl = document.getElementById("cbStatus");

  if (trackSel) {
    trackSel.addEventListener("change", () => {
      if (trackSel.value === "custom") {
        inpTitle.value = "";
        inpArtist.value = "";
        inpAudio.value = "";
        selPalette.value = "auto";
        selArtMode.value = "auto";
        return;
      }
      const d = EP_DEFAULTS[trackSel.value];
      if (!d) return;
      inpTitle.value = d.title;
      inpArtist.value = d.artist;
      inpAudio.value = d.audio;
      selPalette.value = d.preset;
      selArtMode.value = d.artMode;
    });
  }

  function toLines(str) {
    return str.split("\n").map((line, idx, arr) => (idx < arr.length - 1 ? line + "\n" : line));
  }

  function buildNotebook(opts) {
    const jobCfg = {
      schema_version: "5.2",
      preset: opts.preset,
      art_mode: opts.artMode,
      project: {
        title: opts.title,
        artist: opts.artist,
        audio_path: opts.audio ? `/content/${opts.audio}` : "/content/my_track.wav",
        cover_art_path: "",
        output_dir: "RENDERS",
      },
      render_options: {
        target: opts.target,
        neon: "high",
        outro_card: opts.outro,
        use_ai_director: true,
        director_model: opts.directorModel,
        whisper_model: opts.whisperModel,
      },
    };

    const md = [
      `# Cosmic Generator V5.2 — ${opts.title} (${opts.artist})`,
      "",
      `Cuaderno generado desde el Storyboarder web para correr en **GPU de Google Colab**.`,
      `- Formato: \`${opts.target}\` | Paleta: \`${opts.preset}\` | Estetica: \`${opts.artMode}\``,
      `- Director IA: \`${opts.directorModel}\` | Whisper GPU: \`${opts.whisperModel}\` + Forced Alignment CTC 20ms`,
      "- Cierre: Portada oficial del EP -> Pantalla negra pura con el ojo animado de Rebeldia Cosmica",
    ].join("\n");

    const c1 = [
      "# 1. Verificar GPU, sincronizar repo e instalar stack completo",
      "!nvidia-smi || echo 'CPU runtime active'",
      "!apt-get -qq update && apt-get -qq install -y ffmpeg rclone >/dev/null",
      "import os",
      "REPO_DIR = '/content/Cosmic-Generator'",
      "if not os.path.isdir(REPO_DIR):",
      "    !git clone https://github.com/santiagopradorodriguez/Cosmic-Generator.git {REPO_DIR}",
      "else:",
      "    !git -C {REPO_DIR} pull --ff-only origin main",
      "%cd /content/Cosmic-Generator",
      "!pip install -q google-genai opencv-python-headless scipy librosa soundfile pillow pydantic fastapi gdown matplotlib tqdm demucs faster-whisper stable-ts",
    ].join("\n");

    const c2 = [
      "# 2. Credenciales sin popups desde Colab Secrets (GEMINI_API_KEY + RCLONE_CONF)",
      "import base64, os, pathlib",
      "def _get_secret(name):",
      "    try:",
      "        from google.colab import userdata",
      "        return userdata.get(name)",
      "    except Exception:",
      "        return os.environ.get(name)",
      "gk = _get_secret('GEMINI_API_KEY')",
      "if gk:",
      "    os.environ['GEMINI_API_KEY'] = gk.strip()",
      `    os.environ['COSMIC_DIRECTOR_MODEL'] = ${JSON.stringify(opts.directorModel)}`,
      "    print('[OK] GEMINI_API_KEY activa -> Director IA V5 listo')",
      "USE_RCLONE = False",
      "rc = _get_secret('RCLONE_CONF')",
      "if rc:",
      "    txt = rc.strip()",
      "    if '[gdrive]' not in txt and '[drive]' not in txt:",
      "        try: txt = base64.b64decode(txt).decode('utf-8')",
      "        except Exception: pass",
      "    p = pathlib.Path.home() / '.config' / 'rclone' / 'rclone.conf'",
      "    p.parent.mkdir(parents=True, exist_ok=True)",
      "    p.write_text(txt, encoding='utf-8')",
      "    USE_RCLONE = True",
      "    print('[OK] rclone configurado -> Google Drive sin popups')",
    ].join("\n");

    const c3 = [
      "# 3. Demucs GPU + Whisper High / Forced Alignment sobre letra oficial + Render Reel 9:16",
      "import json, os, subprocess, sys, torch",
      "import numpy as np, soundfile as sf, librosa",
      "sys.path.insert(0, 'src')",
      "from audio.stems_manager import ensure_stems",
      "from audio.word_aligner_v35 import repair_ctc_segments_cohesion",
      `JOB_CONFIG = ${JSON.stringify(jobCfg, null, 2)}`,
      `OFFICIAL_LYRICS = ${JSON.stringify(opts.lyrics || "")}`,
      "AUDIO_LOCAL = JOB_CONFIG['project']['audio_path']",
      "AUDIO_NAME = os.path.basename(AUDIO_LOCAL)",
      "if USE_RCLONE and not os.path.exists(AUDIO_LOCAL):",
      "    subprocess.run(['rclone', 'copy', f'gdrive:CosmicGenerator_V5/{AUDIO_NAME}', '/content/', '--progress'], check=False)",
      "if not os.path.exists(AUDIO_LOCAL):",
      "    from google.colab import files",
      "    print('Subi tu archivo de audio (.mp3/.wav/.flac) y opcionalmente tu portada (.jpg/.png):')",
      "    uploaded = files.upload()",
      "    for fn in uploaded:",
      "        fl = fn.lower()",
      "        if fl.endswith(('.wav', '.flac', '.mp3', '.ogg', '.m4a')):",
      "            AUDIO_LOCAL = os.path.abspath(fn)",
      "            JOB_CONFIG['project']['audio_path'] = AUDIO_LOCAL",
      "        elif fl.endswith(('.jpg', '.jpeg', '.png', '.webp')):",
      "            JOB_CONFIG['project']['cover_art_path'] = os.path.abspath(fn)",
      "assert os.path.exists(AUDIO_LOCAL), 'Subi tu archivo de audio (.mp3/.wav/.flac)'",
      "st = ensure_stems(AUDIO_LOCAL, stems_root='STEMS', model='htdemucs', force=False)",
      "voc_wav = st['paths'].get('vocals', AUDIO_LOCAL)",
      "lrc_path = None",
      "if OFFICIAL_LYRICS.strip():",
      "    from audio.motor_lyrics import align_lyrics_to_audio",
      "    aligned, method = align_lyrics_to_audio(voc_wav, reference_text=OFFICIAL_LYRICS, language='es', model_size=JOB_CONFIG['render_options']['whisper_model'])",
      "    rep, _ = repair_ctc_segments_cohesion(aligned)",
      "    lrc_path = '/content/official_aligned.json'",
      "    json.dump({'source': method, 'segments': rep}, open(lrc_path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)",
      "else:",
      "    from faster_whisper import WhisperModel",
      "    use_cuda = torch.cuda.is_available()",
      "    wm_name = JOB_CONFIG['render_options']['whisper_model'] if use_cuda else 'medium'",
      "    wm = WhisperModel(wm_name, device='cuda' if use_cuda else 'cpu', compute_type='float16' if use_cuda else 'int8')",
      "    y, sr = sf.read(voc_wav, dtype='float32', always_2d=True)",
      "    y16 = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=16000).astype(np.float32) if sr != 16000 else y.mean(axis=1)",
      "    segs_g, _ = wm.transcribe(y16, language='es', word_timestamps=True, vad_filter=False, beam_size=5)",
      "    raw_s = [{'start': round(float(s.start), 3), 'end': round(float(s.end), 3), 'text': s.text.strip(), 'words': [{'text': w.word.strip(), 'start': round(float(w.start), 3), 'end': round(float(w.end), 3)} for w in (s.words or []) if w.word.strip()]} for s in segs_g if s.text.strip() and s.words]",
      "    rep, _ = repair_ctc_segments_cohesion(raw_s)",
      "    lrc_path = '/content/whisper_high.json'",
      "    json.dump({'source': f'faster_whisper_{wm_name}', 'segments': rep}, open(lrc_path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)",
      "if lrc_path: JOB_CONFIG['project']['lyrics_path'] = lrc_path",
      "json.dump(JOB_CONFIG, open('/content/colab_job.json', 'w', encoding='utf-8'), indent=2, ensure_ascii=False)",
      "opts = JOB_CONFIG['render_options']",
      "cmd = ['python', 'cosmic_v3.py', '/content/colab_job.json', '--target', opts['target'], '--preset', JOB_CONFIG['preset'], '--art-mode', JOB_CONFIG['art_mode'], '--ai-director', '--workers', str(min(4, os.cpu_count() or 2))]",
      "if opts['outro_card']: cmd.append('--outro-card')",
      "subprocess.run(cmd, check=True)",
    ].join("\n");

    const c4 = [
      "# 4. Subir MP4 final a Drive (sin popups) y previsualizar",
      "import base64, glob, os",
      "from IPython.display import HTML, display",
      "mp4s = sorted(glob.glob('RENDERS/**/*.mp4', recursive=True), key=os.path.getmtime, reverse=True)",
      "print('Rendered:', mp4s)",
      "if USE_RCLONE and mp4s:",
      "    !rclone copy RENDERS/ gdrive:CosmicGenerator_V5/renders/ --progress",
      "if mp4s and os.path.getsize(mp4s[0]) < 35 * 1024 * 1024:",
      "    data_url = 'data:video/mp4;base64,' + base64.b64encode(open(mp4s[0], 'rb').read()).decode()",
      "    display(HTML(f'<video controls width=\"360\" src=\"{data_url}\"></video>'))",
    ].join("\n");

    return {
      nbformat: 4,
      nbformat_minor: 5,
      metadata: {
        kernelspec: { display_name: "Python 3", language: "python", name: "python3" },
        language_info: { name: "python", version: "3.11" },
        accelerator: "GPU",
      },
      cells: [
        { cell_type: "markdown", metadata: {}, source: toLines(md) },
        { cell_type: "code", execution_count: null, metadata: {}, outputs: [], source: toLines(c1) },
        { cell_type: "code", execution_count: null, metadata: {}, outputs: [], source: toLines(c2) },
        { cell_type: "code", execution_count: null, metadata: {}, outputs: [], source: toLines(c3) },
        { cell_type: "code", execution_count: null, metadata: {}, outputs: [], source: toLines(c4) },
      ],
    };
  }

  if (btnGen) {
    btnGen.addEventListener("click", () => {
      const opts = {
        title: (inpTitle.value || "Mi Cancion").trim(),
        artist: (inpArtist.value || "Artista Independiente").trim(),
        audio: (inpAudio.value || "").trim(),
        preset: selPalette.value,
        target: selTarget.value,
        artMode: selArtMode.value,
        directorModel: selDirector.value,
        whisperModel: selWhisper.value,
        outro: chkOutro.checked,
        lyrics: txtLyrics.value || "",
      };
      const nb = buildNotebook(opts);
      const slug = opts.title.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "cosmic";
      const blob = new Blob([JSON.stringify(nb, null, 2)], { type: "application/x-ipynb+json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `cosmic_v5_${slug}_colab_gpu.ipynb`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      if (statusEl) {
        statusEl.textContent = `[OK] Descargado cosmic_v5_${slug}_colab_gpu.ipynb (${opts.preset} | ${opts.directorModel} | Whisper ${opts.whisperModel}). Subilo en colab.research.google.com -> Archivo -> Subir cuaderno.`;
      }
    });
  }
})();

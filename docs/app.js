(() => {
  // 1. Mobile navigation toggle
  const navToggle = document.getElementById("navToggle");
  const mainNav = document.getElementById("mainNav");
  if (navToggle && mainNav) {
    navToggle.addEventListener("click", () => {
      const isOpen = mainNav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(isOpen));
    });
    mainNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        mainNav.classList.remove("open");
        navToggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  // 2. Hero safe-zone overlay toggle
  const toggleSafe = document.getElementById("toggleSafeZone");
  const safeOverlay = document.getElementById("safeZoneOverlay");
  if (toggleSafe && safeOverlay) {
    toggleSafe.addEventListener("change", () => {
      safeOverlay.classList.toggle("visible", toggleSafe.checked);
    });
  }

  // 3. Lightweight Retina Ambient Canvas (respects prefers-reduced-motion and pauses when tab hidden)
  const prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canvas = document.getElementById("sacredCanvas");
  if (canvas && !prefersReducedMotion) {
    const ctx = canvas.getContext("2d");
    let w = 0;
    let h = 0;
    let rafId = null;
    const nodes = [];
    const NODE_COUNT = window.innerWidth < 768 ? 18 : 30;

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function initNodes() {
      nodes.length = 0;
      for (let i = 0; i < NODE_COUNT; i++) {
        nodes.push({
          x: Math.random() * w,
          y: Math.random() * h,
          vx: (Math.random() - 0.5) * 0.22,
          vy: (Math.random() - 0.5) * 0.22,
          r: 1.1 + Math.random() * 1.2,
        });
      }
    }

    function step() {
      if (document.hidden) {
        rafId = null;
        return;
      }
      ctx.clearRect(0, 0, w, h);
      for (let i = 0; i < nodes.length; i++) {
        const a = nodes[i];
        a.x += a.vx;
        a.y += a.vy;
        if (a.x < 0 || a.x > w) a.vx *= -1;
        if (a.y < 0 || a.y > h) a.vy *= -1;

        for (let j = i + 1; j < nodes.length; j++) {
          const b = nodes[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < 21025) {
            const d = Math.sqrt(d2);
            ctx.strokeStyle = `rgba(34, 229, 139, ${(1 - d / 145) * 0.14})`;
            ctx.lineWidth = 0.6;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
        ctx.fillStyle = "rgba(0, 217, 255, 0.45)";
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
        ctx.fill();
      }
      rafId = requestAnimationFrame(step);
    }

    window.addEventListener("resize", () => {
      resize();
      initNodes();
    });
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden && rafId === null) {
        rafId = requestAnimationFrame(step);
      }
    });

    resize();
    initNodes();
    rafId = requestAnimationFrame(step);
  }

  // 4. Universal Interactive Colab GPU Notebook Generator (.ipynb)
  const EXAMPLE_PRESETS = {
    chica_lunar: {
      title: "Mi Canción Neón",
      artist: "Tu Nombre o Banda",
      preset: "cyberpunk_neon",
      artMode: "cinema_hdr",
      duration: 30,
      fadeOut: 3.5,
    },
    sol_soledad: {
      title: "Sol Esmeralda",
      artist: "Tu Nombre o Banda",
      preset: "solar_emerald",
      artMode: "cinema_hdr",
      duration: 30,
      fadeOut: 3.5,
    },
    sol_que_se_va: {
      title: "Atardecer 16mm",
      artist: "Tu Nombre o Banda",
      preset: "solar_twilight",
      artMode: "analog_cel",
      duration: 30,
      fadeOut: 3.5,
    },
    te_va_a_llevar_a_marte: {
      title: "Ocaso Marciano",
      artist: "Tu Nombre o Banda",
      preset: "martian_dusk",
      artMode: "cinema_hdr",
      duration: 30,
      fadeOut: 3.5,
    },
  };

  const trackSel = document.getElementById("cbTrackPreset");
  const inpTitle = document.getElementById("cbTitle");
  const inpArtist = document.getElementById("cbArtist");
  const inpAudio = document.getElementById("cbAudio");
  const selPalette = document.getElementById("cbPalette");
  const selTarget = document.getElementById("cbTarget");
  const selArtMode = document.getElementById("cbArtMode");
  const inpDuration = document.getElementById("cbDuration");
  const inpFadeOut = document.getElementById("cbFadeOut");
  const selLanguage = document.getElementById("cbLanguage");
  const selWhisper = document.getElementById("cbWhisper");
  const selDirectionMode = document.getElementById("cbDirectionMode");
  const inpTagline = document.getElementById("cbTagline");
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
        selArtMode.value = "cinema_hdr";
        if (inpDuration) inpDuration.value = "30";
        if (inpFadeOut) inpFadeOut.value = "3.5";
        return;
      }
      const d = EXAMPLE_PRESETS[trackSel.value];
      if (!d) return;
      inpTitle.value = d.title;
      inpArtist.value = d.artist;
      inpAudio.value = "";
      selPalette.value = d.preset;
      selArtMode.value = d.artMode;
      if (inpDuration) inpDuration.value = String(d.duration);
      if (inpFadeOut) inpFadeOut.value = String(d.fadeOut);
    });
  }

  function toLines(str) {
    return str.split("\n").map((line, idx, arr) => (idx < arr.length - 1 ? line + "\n" : line));
  }

  function buildNotebook(opts) {
    const exportOverrides = {};
    if (opts.target === "reel_9x16" || opts.target === "reel_preview") {
      exportOverrides[opts.target] = {
        duration: opts.duration,
        fade_out_sec: opts.fadeOut,
        outro_card: opts.outro,
      };
    }

    const jobCfg = {
      schema_version: "5.2",
      preset: opts.preset,
      art_mode: opts.artMode,
      project: {
        title: opts.title,
        artist: opts.artist,
        audio_path: opts.audio ? `/content/${opts.audio}` : "/content/my_track.wav",
        cover_art_path: "",
        outro_tagline: opts.tagline,
        output_dir: "RENDERS",
      },
      exports: exportOverrides,
      render_options: {
        target: opts.target,
        duration: opts.duration,
        fade_out_sec: opts.fadeOut,
        language: opts.language,
        neon: "high",
        outro_card: opts.outro,
        use_ai_director: opts.useAiDirector,
        whisper_model: opts.whisperModel,
      },
    };

    const md = [
      `# Cosmic Generator V5.2 — ${opts.title} (${opts.artist})`,
      "",
      "Cuaderno generado para renderizar gratis en **Google Colab GPU (T4)**.",
      `- Formato: \`${opts.target}\` | Duración: \`${opts.duration}s\` | Fade-out: \`${opts.fadeOut}s\``,
      `- Paleta: \`${opts.preset}\` | Estética: \`${opts.artMode}\` | Idioma: \`${opts.language}\``,
      "- Cierre personalizable: tu portada + título/artista + mensaje opcional.",
    ].join("\n");

    const c1 = [
      "# 1. Verificar GPU, sincronizar Cosmic-Generator e instalar dependencias",
      "!nvidia-smi || echo 'CPU runtime active — recomendacion: Entorno de ejecucion -> GPU T4'",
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
      "# 2. Credenciales opcionales desde Colab Secrets (GEMINI_API_KEY + RCLONE_CONF)",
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
      "    print('[OK] GEMINI_API_KEY cargada -> Director IA activo')",
      "else:",
      "    print('[INFO] Sin GEMINI_API_KEY -> se usara analisis musical local (100% funcional)')",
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
      "    print('[OK] rclone configurado -> respaldo automatico en Google Drive')",
    ].join("\n");

    const c3 = [
      "# 3. Subir audio/portada, separar 4 stems en GPU, alinear letra y renderizar",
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
      "    subprocess.run(['rclone', 'copy', f'gdrive:CosmicGenerator/{AUDIO_NAME}', '/content/', '--progress'], check=False)",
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
      "lang_opt = JOB_CONFIG['render_options'].get('language', 'es')",
      "lang_arg = None if lang_opt == 'auto' else lang_opt",
      "if OFFICIAL_LYRICS.strip():",
      "    from audio.motor_lyrics import align_lyrics_to_audio",
      "    aligned, method = align_lyrics_to_audio(voc_wav, reference_text=OFFICIAL_LYRICS, language=lang_arg or 'es', model_size=JOB_CONFIG['render_options']['whisper_model'])",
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
      "    segs_g, _ = wm.transcribe(y16, language=lang_arg, word_timestamps=True, vad_filter=False, beam_size=5)",
      "    raw_s = [{'start': round(float(s.start), 3), 'end': round(float(s.end), 3), 'text': s.text.strip(), 'words': [{'text': w.word.strip(), 'start': round(float(w.start), 3), 'end': round(float(w.end), 3)} for w in (s.words or []) if w.word.strip()]} for s in segs_g if s.text.strip() and s.words]",
      "    rep, _ = repair_ctc_segments_cohesion(raw_s)",
      "    lrc_path = '/content/whisper_high.json'",
      "    json.dump({'source': f'faster_whisper_{wm_name}', 'segments': rep}, open(lrc_path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)",
      "if lrc_path: JOB_CONFIG['project']['lyrics_path'] = lrc_path",
      "json.dump(JOB_CONFIG, open('/content/colab_job.json', 'w', encoding='utf-8'), indent=2, ensure_ascii=False)",
      "opts = JOB_CONFIG['render_options']",
      "cmd = ['python', 'cosmic_v3.py', '/content/colab_job.json', '--target', opts['target'], '--preset', JOB_CONFIG['preset'], '--art-mode', JOB_CONFIG['art_mode'], '--workers', str(min(4, os.cpu_count() or 2))]",
      "if opts.get('duration') and opts['target'] in ('reel_9x16', 'reel_preview', 'preview'): cmd.extend(['--duration', str(opts['duration'])])",
      "if opts.get('use_ai_director'): cmd.append('--ai-director')",
      "if opts.get('outro_card'): cmd.append('--outro-card')",
      "subprocess.run(cmd, check=True)",
    ].join("\n");

    const c4 = [
      "# 4. Previsualizar y descargar MP4 final (soporta archivos mayores a 35 MB)",
      "import base64, glob, os",
      "from IPython.display import HTML, display",
      "mp4s = sorted(glob.glob('RENDERS/**/*.mp4', recursive=True), key=os.path.getmtime, reverse=True)",
      "print('Videos generados:', mp4s)",
      "if USE_RCLONE and mp4s:",
      "    !rclone copy RENDERS/ gdrive:CosmicGenerator/renders/ --progress",
      "if mp4s:",
      "    top = mp4s[0]",
      "    size_mb = os.path.getsize(top) / (1024 * 1024)",
      "    print(f'Archivo listo: {top} ({size_mb:.1f} MB)')",
      "    if size_mb < 35.0:",
      "        data_url = 'data:video/mp4;base64,' + base64.b64encode(open(top, 'rb').read()).decode()",
      "        display(HTML(f'<video controls width=\"360\" src=\"{data_url}\"></video>'))",
      "    from google.colab import files",
      "    files.download(top)",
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
      const durVal = Math.max(8, Math.min(180, Number(inpDuration ? inpDuration.value : 30) || 30));
      const fadeVal = Math.max(0, Math.min(10, Number(inpFadeOut ? inpFadeOut.value : 3.5) || 0));
      const opts = {
        title: (inpTitle.value || "Mi Canción").trim(),
        artist: (inpArtist.value || "Artista Independiente").trim(),
        audio: (inpAudio.value || "").trim(),
        preset: selPalette.value,
        target: selTarget.value,
        artMode: selArtMode.value,
        duration: durVal,
        fadeOut: fadeVal,
        language: selLanguage ? selLanguage.value : "es",
        whisperModel: selWhisper.value,
        useAiDirector: selDirectionMode ? selDirectionMode.value === "ai" : true,
        tagline: inpTagline ? inpTagline.value.trim() : "",
        outro: chkOutro.checked,
        lyrics: txtLyrics.value || "",
      };
      const nb = buildNotebook(opts);
      const slug = opts.title
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "_")
        .replace(/^_|_$/g, "") || "cosmic";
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
        statusEl.textContent = `[OK] Descargado cosmic_v5_${slug}_colab_gpu.ipynb (${opts.target} | ${opts.duration}s | fade-out ${opts.fadeOut}s | ${opts.preset}). Subilo en colab.research.google.com -> Archivo -> Subir cuaderno.`;
      }
    });
  }
})();

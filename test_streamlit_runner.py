from streamlit.testing.v1 import AppTest

at = AppTest.from_file("app.py", default_timeout=120)
at.run()

# Force the dropdowns to "Motor ProjectM (MilkDrop)"
at.selectbox("Seleccionar Motor Visual:").select("Motor ProjectM (MilkDrop)")

# Note: We can't easily upload a file, so we'll mock the file or just press generate without audio.
# But wait, without audio, it shows "Sube un archivo primero".
# Let's bypass it in app.py temporarily by forcing target_audio_path to fake_audio.wav

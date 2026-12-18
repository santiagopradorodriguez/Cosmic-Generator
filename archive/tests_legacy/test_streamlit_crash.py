import sys
sys.path.append('src')
from render.stable.render_projectm import render_projectm_engine
import streamlit as st

def test_run():
    print("Iniciando render...")
    render_projectm_engine("fake_audio.wav", "test_output_st.mp4", fps=30)
    print("Render completado")

st.button("Run", on_click=test_run)
test_run()

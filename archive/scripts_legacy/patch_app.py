import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Target 1
old_seed = 'seed_lab = st.number_input("Semilla Inicial (Seed)", value=42)'
new_seed = old_seed + '''
        
        # Controles Dinámicos para Atractores
        lab_params = {}
        if motor_lab == "Caos 3D (Atractores de Lorenz)":
            st.markdown("### Parámetros Lorenz")
            sigma = st.slider("Sigma (σ)", 0.0, 50.0, 10.0, 0.1)
            rho = st.slider("Rho (ρ)", 0.0, 100.0, 28.0, 0.1)
            beta = st.slider("Beta (β)", 0.0, 10.0, 2.667, 0.001)
            lab_params = {'sigma': sigma, 'rho': rho, 'beta': beta}
        elif motor_lab == "Atractor de Clifford (Caos 2D)":
            st.markdown("### Parámetros Clifford")
            a_p = st.slider("Param A", -3.0, 3.0, -1.4, 0.1)
            b_p = st.slider("Param B", -3.0, 3.0, 1.6, 0.1)
            c_p = st.slider("Param C", -3.0, 3.0, 1.0, 0.1)
            d_p = st.slider("Param D", -3.0, 3.0, 0.7, 0.1)
            lab_params = {'a': a_p, 'b': b_p, 'c': c_p, 'd': d_p}
'''
if old_seed in content:
    content = content.replace(old_seed, new_seed)
    print("Seed target replaced.")

# Target 2
old_call = '''                    simular_laboratorio_puro(
                        nombre_salida=temp_video_lab,
                        fps=30,
                        duracion=duracion_lab,
                        seed=seed_lab,
                        engine_code=lab_engines[0],
                        progress_callback=progress_callback
                    )'''
new_call = '''                    simular_laboratorio_puro(
                        nombre_salida=temp_video_lab,
                        fps=30,
                        duracion=duracion_lab,
                        seed=seed_lab,
                        engine_code=lab_engines[0],
                        progress_callback=progress_callback,
                        params=lab_params
                    )'''
if old_call in content:
    content = content.replace(old_call, new_call)
    print("Function call replaced.")

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)

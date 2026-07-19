import sys
import os
import numpy as np
import traceback

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from core.nucleo_espectral import NucleoEspectral

def run_tests():
    print('=== INICIANDO TEST DE EXTREMOS (QA FÍSICO) ===')
    w, h = 64, 64
    nucleo = NucleoEspectral(w, h)
    
    extremos = [
        ('Cero', 0.0),
        ('Negativo Masivo', -1e300),
        ('Positivo Masivo', 1e300),
        ('Infinito Positivo', float('inf')),
        ('Infinito Negativo', float('-inf')),
        ('NaN', float('nan'))
    ]

    print('\n--- TEST: Kuramoto-Sivashinsky (simulacion_ks_espectral) ---')
    for nombre, dt_val in extremos:
        print(f'Probando dt = {nombre} ({dt_val})')
        u_hat = np.ones((h, w), dtype=complex)
        try:
            res = nucleo.simulacion_ks_espectral(u_hat.copy(), dt=dt_val, kick_intensity=dt_val)
            print(f'  [OK] No explotó. Contiene NaNs: {np.isnan(res).any()}')
        except Exception as e:
            print(f'  [ERROR] Explotó con dt={nombre}: {type(e).__name__}: {e}')

    print('\n--- TEST: Gross-Pitaevskii (simulacion_gpe_espectral) ---')
    for nombre, val in extremos:
        print(f'Probando inyección de = {nombre} ({val})')
        psi = np.ones((h, w), dtype=complex)
        V = np.ones((h, w), dtype=float) * val
        g = val
        dt_val = val if val != 0 else 1.0
        try:
            res = nucleo.simulacion_gpe_espectral(psi.copy(), V, g, dt=dt_val)
            print(f'  [OK] No explotó. Contiene NaNs: {np.isnan(res).any()}')
        except Exception as e:
            print(f'  [ERROR] Explotó con inyección={nombre}: {type(e).__name__}: {e}')
            
    print('\n=== TESTS FINALIZADOS ===')

if __name__ == '__main__':
    run_tests()

import ctypes
import ctypes.util

def test_ctypes_loading():
    print("Testing basic ctypes loading...")
    libc_name = ctypes.util.find_library("c")
    if libc_name:
        libc = ctypes.CDLL(libc_name)
        print(f"Success! Loaded libc: {libc_name}")
    else:
        print("Failed to find libc.")

def test_opengl_headless():
    print("\nTesting Headless OpenGL (EGL)...")
    egl_name = ctypes.util.find_library("EGL")
    if egl_name:
        print(f"Found EGL library: {egl_name}")
        try:
            egl = ctypes.CDLL(egl_name)
            print("Successfully loaded EGL library using ctypes.")
            if hasattr(egl, 'eglGetDisplay'):
                print("EGL functions appear to be available (eglGetDisplay found).")
            else:
                print("EGL functions not found in the loaded library.")
        except Exception as e:
            print(f"Error loading EGL: {e}")
    else:
        print("EGL library not found. Headless hardware acceleration might not be available.")

    gl_name = ctypes.util.find_library("GL")
    if gl_name:
        print(f"\nFound OpenGL library: {gl_name}")
        try:
            gl = ctypes.CDLL(gl_name)
            print("Successfully loaded OpenGL library using ctypes.")
        except Exception as e:
            print(f"Error loading GL: {e}")
    else:
        print("\nOpenGL library not found.")

def test_libprojectm():
    print("\nTesting libprojectM loading...")
    lib_name = ctypes.util.find_library("projectM") or ctypes.util.find_library("projectm")
    if lib_name:
        print(f"Found libprojectM in system: {lib_name}")
    else:
        local_paths = ["libprojectM.so", "./libprojectM.so", "../libprojectM.so", "build/libprojectM.so"]
        found = False
        for p in local_paths:
            try:
                lib = ctypes.CDLL(p)
                print(f"Successfully loaded local libprojectM at {p}")
                found = True
                break
            except Exception:
                pass
        
        if not found:
            print("Could not find or load libprojectM.so locally or in system paths.")
            print("Note: This is expected if libprojectM has not been compiled yet.")

if __name__ == '__main__':
    print("--- Headless OpenGL & ctypes Proof of Concept ---")
    test_ctypes_loading()
    test_opengl_headless()
    test_libprojectm()
    print("-------------------------------------------------")

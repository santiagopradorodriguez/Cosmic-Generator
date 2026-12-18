#!/bin/bash
# =====================================================================
# Proyecto: Generador de videos musicales de Rebeldia Cósmica
# Autor: Equipo de Agentes de IA (Build Engineer & Backend Optimizer)
# Descripción: Script para compilar libprojectM localmente sin root
# =====================================================================

echo "[Build Engineer] Iniciando proceso de compilación de libprojectM..."

# Activar entorno virtual
source venv/bin/activate

# Crear directorio de compilación
mkdir -p libprojectM_build
cd libprojectM_build

# Clonar projectM (versión 3.1.12 suele ser la más estable para compilar sin demasiadas dependencias nuevas)
if [ ! -d "projectm" ]; then
    echo "[Build Engineer] Clonando repositorio de projectM..."
    git clone --depth 1 -b v3.1.12 https://github.com/projectM-visualizer/projectm.git
else
    echo "[Build Engineer] Repositorio de projectM ya existe."
fi

cd projectm

# Preparar Autotools para compilar como librería local
echo "[Build Engineer] Configurando Autotools para compilación local..."
./autogen.sh
./configure --prefix="$(pwd)/../install" --disable-qt --disable-sdl

echo "[Build Engineer] Compilando libprojectM..."
make -j4
make install

echo "[Build Engineer] ¡Compilación finalizada con éxito! Las librerías están en libprojectM_build/install/lib"

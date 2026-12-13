@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Versi Python:
python --version
echo.
echo === 1. Tes otomatis ===
python -m unittest discover -s tests -t . -v
echo.
echo === 2. Demo membaca denah ===
python demo_model.py
echo.
echo === 3. Demo pencarian rute ===
python demo_rute.py
echo.
echo === 4. Demo layanan (lapor, statistik, ekspor) ===
python demo_layanan.py
echo.
echo === 5. Pemeriksa data (CSV ke JSON) ===
python data\denah_tools.py bangun
echo.
pause

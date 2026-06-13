@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   Real-Time Emotion ^& Credibility Analyzer - Setup
echo ============================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Install Python 3.10+ from python.org
    echo         Make sure to check "Add Python to PATH"
    pause
    exit /b 1
)

:: Detect GPU
echo [1/4] Detecting GPU...
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}, GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"None\"}')" 2>nul
if errorlevel 1 (
    echo   PyTorch not found - will install CPU version
    set GPU_TYPE=cpu
) else (
    python -c "import torch; exit(0 if torch.cuda.is_available() else 1)"
    if errorlevel 1 (
        echo   No CUDA GPU detected - using CPU
        set GPU_TYPE=cpu
    ) else (
        echo   GPU detected - using CUDA
        set GPU_TYPE=cuda
    )
)

:: Create virtual environment
echo.
echo [2/4] Creating virtual environment...
if not exist "venv" (
    python -m venv venv
    echo   Created venv\
) else (
    echo   venv\ already exists
)

:: Activate and install
echo.
echo [3/4] Installing dependencies...
call venv\Scripts\activate.bat

:: Install PyTorch first (GPU or CPU)
if "%GPU_TYPE%"=="cuda" (
    echo   Installing PyTorch with CUDA...
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121 --quiet
) else (
    echo   Installing PyTorch CPU...
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu --quiet
)

:: Install faster-whisper (needs ctranslate2)
echo   Installing faster-whisper...
pip install faster-whisper --quiet

:: Install other dependencies
echo   Installing remaining packages...
pip install PyQt5 mss opencv-python fer sounddevice webrtcvad keyboard pynput --quiet

:: Download face detection model
echo.
echo [4/4] Downloading face detection model...
python -c "
import urllib.request, os
os.makedirs('models', exist_ok=True)
proto = 'models/deploy.prototxt'
model = 'models/res10_300x300_ssd_iter_140000.caffemodel'
if not os.path.exists(proto):
    print('  Downloading deploy.prototxt...')
    urllib.request.urlretrieve('https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt', proto)
if not os.path.exists(model):
    print('  Downloading face model (~10MB)...')
    urllib.request.urlretrieve('https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel', model)
print('  Models ready!')
"

:: Pre-download whisper model
echo   Pre-downloading Whisper base model...
python -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8'); print('  Whisper model cached!')" 2>nul

echo.
echo ============================================================
echo   Setup complete! Run with: run.bat
echo   Or: venv\Scripts\activate ^& python main.py
echo ============================================================
pause

@echo off
setlocal EnableDelayedExpansion
title AI Dungeon Master - Setup ^& Launcher
color 0A

echo ========================================================
echo        AI Dungeon Master - System Check
echo ========================================================
echo.

:: 1. Hardware Soft-Warning
echo [INFO] Checking system resources...
echo [WARNING] Running AI locally (Llama 3) requires significant resources.
echo           If you experience very slow responses, it may be due to lack of a dedicated GPU or low RAM (under 16GB).
echo           You can always fallback to GPT-4o mode in the application if it's too slow.
echo.

:: 2. Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    color 0E
    echo [INFO] Python not found. Downloading Python 3.12 installer...
    curl -o python_installer.exe https://www.python.org/ftp/python/3.12.3/python-3.12.3-amd64.exe
    if exist python_installer.exe (
        color 0A
        echo [IMPORTANT] The Python installer will open.
        echo             PLEASE CHECK "Add Python 3.12 to PATH" at the bottom before clicking Install!
        start /wait python_installer.exe
        del python_installer.exe
        echo.
        echo [INFO] Installation complete. Please CLOSE THIS WINDOW and run Start_Game.bat again.
        pause
        exit /b
    ) else (
        color 0C
        echo [ERROR] Failed to download Python. Please install manually from python.org
        pause
        exit /b
    )
)

color 0A
:: 3. Virtual Environment
if not exist ".venv\Scripts\activate.bat" (
    echo [INFO] Creating Virtual Environment...
    python -m venv .venv
    if %errorlevel% neq 0 (
        color 0C
        echo [ERROR] Failed to create Virtual Environment.
        pause
        exit /b
    )
)

echo [INFO] Activating Virtual Environment...
call .venv\Scripts\activate.bat

:: 4. Install Requirements
echo [INFO] Installing required packages (this may take a few minutes)...
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Failed to install packages. Check your internet connection.
    pause
    exit /b
)

:: 5. Streamlit Validation
python -c "import streamlit" >nul 2>&1
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Streamlit installation failed validation.
    echo         Please try deleting the .venv folder and run this script again.
    pause
    exit /b
)
echo [OK] Dependencies verified.
echo.

:: 6. Check Ollama
echo [INFO] Checking for Ollama...
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    color 0E
    echo [WARNING] Ollama is not installed.
    echo           Downloading Ollama setup...
    curl -L -o OllamaSetup.exe https://ollama.com/download/OllamaSetup.exe
    if exist OllamaSetup.exe (
        color 0A
        echo [INFO] Please follow the Ollama installation prompts.
        start /wait OllamaSetup.exe
        del OllamaSetup.exe
    ) else (
        echo [ERROR] Failed to download Ollama.
        goto skip_ollama
    )
)

echo [INFO] Ensuring Llama 3 model is available...
ollama list | findstr "llama3" >nul
if %errorlevel% neq 0 (
    color 0B
    echo [INFO] Downloading Llama 3 model 4.7 GB. This will take a while...
    ollama pull llama3
)

:skip_ollama
color 0A
echo.
echo ========================================================
echo        Starting AI Dungeon Master
echo ========================================================
streamlit run app_streamlit.py
pause

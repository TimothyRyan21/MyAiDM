#!/bin/bash
# AI Dungeon Master - macOS Setup & Launcher

echo "========================================================"
echo "       AI Dungeon Master - System Check (macOS)"
echo "========================================================"
echo ""

# Navigate to script directory to ensure relative paths work
cd "$(dirname "$0")"

# 1. Hardware Soft-Warning
echo "[INFO] Checking system resources..."
echo "[WARNING] Running AI locally (Llama 3) requires significant resources."
echo "          If you experience very slow responses, it may be due to low RAM (under 16GB)."
echo "          You can always fallback to GPT-4o mode in the application if it's too slow."
echo ""

# 2. Check Homebrew
if ! command -v brew &> /dev/null; then
    echo "[INFO] Homebrew not found. Homebrew is required to install dependencies."
    echo "[IMPORTANT] Your Mac will now ask for your login password to install Homebrew."
    echo "            When you type your password, it will NOT show on screen. Just type and press Enter."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to install Homebrew."
        exit 1
    fi
    # Add brew to path for Apple Silicon & Intel just in case
    if [ -x "/opt/homebrew/bin/brew" ]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
    elif [ -x "/usr/local/bin/brew" ]; then
        eval "$(/usr/local/bin/brew shellenv)"
    fi
fi

# 3. Check Python 3
if ! command -v python3 &> /dev/null; then
    echo "[INFO] Python 3 not found. Installing via Homebrew..."
    brew install python
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to install Python 3."
        exit 1
    fi
fi

# 4. Virtual Environment
if [ ! -f ".venv/bin/activate" ]; then
    echo "[INFO] Creating Virtual Environment..."
    python3 -m venv .venv
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to create Virtual Environment."
        exit 1
    fi
fi

echo "[INFO] Activating Virtual Environment..."
source .venv/bin/activate

# 5. Install Requirements
echo "[INFO] Installing required packages (this may take a few minutes)..."
pip install -r requirements.txt --quiet
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to install packages. Check your internet connection."
    exit 1
fi

# 6. Streamlit Validation
python -c "import streamlit" >/dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "[ERROR] Streamlit installation failed validation."
    echo "        Please try deleting the .venv folder and run this script again."
    exit 1
fi
echo "[OK] Dependencies verified."
echo ""

# 7. Check Ollama
echo "[INFO] Checking for Ollama..."
if ! command -v ollama &> /dev/null; then
    echo "[WARNING] Ollama is not installed."
    echo "[INFO] Installing Ollama via Homebrew..."
    brew install --cask ollama
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to install Ollama. You can still use GPT-4o."
    else
        echo "[IMPORTANT] Ollama installed. Attempting to start daemon..."
        # On Mac, the app must be open, but we can try to run the daemon in background
        ollama serve >/dev/null 2>&1 &
        sleep 3
    fi
fi

if command -v ollama &> /dev/null; then
    echo "[INFO] Ensuring Llama 3 model is available..."
    if ! ollama list | grep -q "llama3"; then
        echo "[INFO] Downloading Llama 3 model (4.7 GB). This will take a while..."
        ollama pull llama3
    fi
fi

echo ""
echo "========================================================"
echo "       Starting AI Dungeon Master"
echo "========================================================"
streamlit run app_streamlit.py

"""
bootstrap.py — Install heavy packages robustly on Windows with full C: drive.
Run this directly: python bootstrap.py
"""
import subprocess
import sys
import os

# Ensure E: drive temp is used
os.environ["PIP_TMPDIR"] = r"E:\pip_tmp"
os.environ["TEMP"]       = r"E:\pip_tmp"
os.environ["TMP"]        = r"E:\pip_tmp"
os.makedirs(r"E:\pip_tmp", exist_ok=True)

PACKAGES = [
    "chromadb",
    "sentence-transformers",
    "google-generativeai",
    "streamlit",
]

pip = [sys.executable, "-m", "pip", "install", "--no-cache-dir"]

for pkg in PACKAGES:
    print(f"\n{'='*50}\nInstalling: {pkg}\n{'='*50}")
    result = subprocess.run(
        pip + [pkg],
        check=False,
        env=os.environ.copy(),
    )
    if result.returncode == 0:
        print(f"[OK] {pkg} installed successfully.")
    else:
        print(f"[FAIL] {pkg} installation failed with code {result.returncode}.")

# Verify
print("\n--- Verifying imports ---")
for mod, pkg in [("chromadb", "chromadb"), ("sentence_transformers", "sentence-transformers"),
                 ("google.generativeai", "google-generativeai"), ("streamlit", "streamlit")]:
    try:
        __import__(mod)
        print(f"[OK] {pkg} importable")
    except ImportError as e:
        print(f"[FAIL] {pkg}: {e}")

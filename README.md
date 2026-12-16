[![VisoMaster Fusion](https://getgoingfast.pro/assets/images/viso-fusion.jpg)](https://getgoingfast.pro/tools/viso-fusion/)

# VisoMaster Fusion

Use the original [VisoMaster Fusion editor](https://github.com/VisoMasterFusion/VisoMaster-Fusion) on Windows with Git, Python 3.12 and a current NVIDIA driver supporting CUDA 13. The editor and model files are obtained from their respective upstream projects. Their original terms apply.

## Manual setup

From a writable folder containing this source, open Command Prompt and run each command individually.

    py -3.12 -m venv .venv
    .venv\Scripts\python.exe -m pip install torch==2.11.0 torchvision==0.26.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu130
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe app.py

Open Settings and download the models. Choose Essential for RetinaFace, Inswapper128, its recognition model and FFmpeg. Choose All to add the optional models for other features. Use only authorized media and check the original model licenses before use. Close the desktop editor before downloading. Return to Studio to open the desktop editor. Keep the editor folder with its models and settings when upgrading. Choose the CUDA provider to skip initial TensorRT engine compilation.

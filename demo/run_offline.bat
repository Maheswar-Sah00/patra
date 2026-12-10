@echo off
rem Patra fully offline on a laptop CPU: llama.cpp serves Qwen3.5 + the Patra LoRA, the Gradio app talks to it.
rem Usage: demo\run_offline.bat        (4B, most accurate, ~20-60 s per answer on CPU)
rem        demo\run_offline.bat 2b     (2B, ~20 s per answer, refuses more often)
cd /d "%~dp0.."
set SIZE=4B
if /i "%1"=="2b" set SIZE=2B
set SIZE_L=4b
if "%SIZE%"=="2B" set SIZE_L=2b
start "patra-llama" tools\llama-bin\llama-server.exe -m models\gguf\Qwen3.5-%SIZE%-Q4_K_M.gguf --lora models\gguf\patra-%SIZE_L%-lora-f16.gguf -c 8192 -np 1 --port 8091 --host 127.0.0.1 --jinja --chat-template-kwargs "{\"enable_thinking\":false}"
echo Waiting for the model to load...
:wait
timeout /t 2 /nobreak >nul
curl -s http://127.0.0.1:8091/health | find "ok" >nul || goto wait
set PATRA_BACKEND=openai:http://127.0.0.1:8091
.venv\Scripts\python -X utf8 demo\app.py

@echo off
title Bimbo Chain - GPU & CPU Miner
echo Instalare biblioteci necesare...
pip install -r requirements.txt
echo Pornire Miner GPU/CPU Bimbo Chain...
:loop
python bimbo_gpu_miner.py
echo Minerul s-a oprit. Repornire in 5 secunde...
timeout /t 5 /nobreak >nul
goto loop

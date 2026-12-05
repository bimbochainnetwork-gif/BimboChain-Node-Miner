@echo off
title Bimbo Chain - Simple Community Node
echo Instalare biblioteci necesare...
pip install flask requests
echo Pornire Nod Simplu Bimbo Chain...
:loop
python bimbo_simple_node.py
echo Nodul s-a oprit. Repornire in 5 secunde...
timeout /t 5 /nobreak >nul
goto loop

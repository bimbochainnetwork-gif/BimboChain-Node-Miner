@echo off
title Bimbo Chain - Full Archive SuperNode
echo Instalare biblioteci necesare...
pip install flask requests
echo Pornire Super Nod Bimbo Chain...
:loop
python bimbo_supernode.py
echo Super Nodul s-a oprit. Repornire in 5 secunde...
timeout /t 5 /nobreak >nul
goto loop

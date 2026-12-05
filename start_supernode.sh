#!/bin/bash
pip3 install flask requests
nohup bash -c 'while true; do python3 bimbo_supernode.py; sleep 5; done' > supernode.log 2>&1 &
echo "Super Nodul a pornit in fundal! Loguri: tail -f supernode.log"

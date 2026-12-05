#!/bin/bash
pip3 install -r requirements.txt
nohup bash -c 'while true; do python3 bimbo_gpu_miner.py; sleep 5; done' > gpu_miner.log 2>&1 &
echo "Minerul GPU/CPU a pornit in fundal! Loguri: tail -f gpu_miner.log"

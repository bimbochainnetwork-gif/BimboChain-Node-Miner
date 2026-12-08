#!/bin/bash
pip3 install flask requests ecdsa base58 numpy
pip3 install pyopencl >/dev/null 2>&1 || true
nohup bash -c 'while true; do python3 bimbo_gpu_miner.py; sleep 5; done' > gpu_miner.log 2>&1 &
echo "Minerul GPU/CPU/RAM a pornit in fundal! Loguri: tail -f gpu_miner.log"

#!/bin/bash
pip3 install flask requests
nohup bash -c 'while true; do python3 bimbo_simple_node.py; sleep 5; done' > simple_node.log 2>&1 &
echo "Nodul Simplu a pornit in fundal! Loguri: tail -f simple_node.log"

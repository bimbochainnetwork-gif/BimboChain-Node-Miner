# Bimbo Chain (BMC) — Official GPU Miner & Network Nodes
[![CodeQL](https://github.com/bimbochainnetwork-gif/BimboChain-Node-Miner/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/bimbochainnetwork-gif/BimboChain-Node-Miner/actions/workflows/github-code-scanning/codeql)
**Network Status:** `PRE-LAUNCH — OPEN MAINNET CLIENT SUITE`  
> ⚠️ **Note:** The live server currently runs the legacy Public Testnet (Web Wallet & Mobile Miner only). GPU Mining, Simple Nodes, and SuperNodes will activate automatically on Open Mainnet Launch Day.

* **Official Web Wallet & Cloud Miner:** [https://bimbochain.com](https://bimbochain.com)
* **Official Block Explorer:** [https://bimboscan.com](https://bimboscan.com)
* **Stratum RPC Endpoint:** `bimborpc.com:50002`

---

## Network Specifications

* **Max Supply:** `21,000,000 BMC` (18 Decimals)
* **Mining Pool Allocation:** `13,500,000 BMC`
* **Developer / Ecosystem Reserve:** `7,500,000 BMC`
* **Proof-of-Work Algorithm:** `BimboHash` (`SHA-256 -> XOR 0x5A -> SHA-256`)
* **Consensus & Architecture:** Active-Active Parallel Nodes (Deterministic Fork Choice & Local ECDSA secp256k1 Validation)
* **GPU Block Reward:** `0.00002000 BMC` (48h pending lock, 5% pool fee)
* **Transaction Fee:** `0.0001 BMC` (50% Founder / 50% Active SuperNodes)

---

## 1. GPU, CPU & RAM Miner (`bimbo_gpu_miner.py`)

Supports AMD, NVIDIA & Intel GPUs via OpenCL with automatic **CPU + RAM pre-allocated nonce pool fallback**, dynamic P2P peer discovery, and automatic SuperNode / Community Node RPC failover.

```bash
pip install requests numpy pyopencl
# Edit MINER_ADDR = "bm2cYOUR_WALLET_ADDRESS" inside bimbo_gpu_miner.py
python bimbo_gpu_miner.py
```

---

## 2. Simple Community Node (`bimbo_simple_node.py`)

Full-capable Community Validator & Relay Node (**Zero Rewards / no transaction fee share**). Acts as a parallel network server that validates and broadcasts transactions, syncs blocks and balance snapshots, serves Stratum RPC miners (`port 50002`) and HTTP API requests (`port 15497`), and keeps the chain running autonomously in failover mode if the primary server goes offline.

```bash
pip install flask requests ecdsa base58
python bimbo_simple_node.py
```

---

## 3. Full Archive SuperNode (`bimbo_supernode.py`)

Full-capable Validator, Relay & Unlimited SQLite Archive Node with automatic P2P peer discovery, balance/state snapshots, Stratum RPC failover, parallel transaction validation/propagation, and autonomous block production if the primary seed goes offline. Performs the same core validation and relay duties as a Simple Community Node, while earning transaction fee rewards.

* **Requirements:** `25,000 BMC` locked + `$50,000` BTC collateral locked for 3–6 years via BimboWallet.
* **Rewards:** Proportional share of 50% of all network transaction fees.

```bash
pip install flask requests ecdsa base58
# Edit SUPERNODE_ADDR = "bm2cYOUR_SUPERNODE_ADDRESS" inside bimbo_supernode.py
python bimbo_supernode.py
```

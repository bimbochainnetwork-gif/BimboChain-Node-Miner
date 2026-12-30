# Bimbo Chain (BMC) — Official GPU Miner & Network Nodes
[![CodeQL](https://github.com/bimbochainnetwork-gif/BimboChain-Node-Miner/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/bimbochainnetwork-gif/BimboChain-Node-Miner/actions/workflows/github-code-scanning/codeql) 

[![Official Automated Code Audit](https://github.com/bimbochainnetwork-gif/BimboChain-Developer-SDK/actions/workflows/auto-audit.yml/badge.svg)](https://github.com/bimbochainnetwork-gif/BimboChain-Developer-SDK/actions/workflows/auto-audit.yml)

**Network Status:** MAINNET LIVE — ACTIVE
- **Official Developer SDK & API Docs:** https://github.com/bimbochainnetwork-gif/BimboChain-Developer-SDK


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
* **Block & Mobile Session Reward:** 0.0000200000 BMC per valid PoW block or 10h mobile session (doubled to 0.0000400000 BMC with the +6h boost; 48h pending lock)
- **Roadmap & Listing Horizon:** 6–10 year organic distribution and network maturity phase prior to CEX listings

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

Full-capable Community Validator & Relay Node with **identical core validation, Stratum RPC serving, and autonomous failover capabilities as SuperNodes** (**0% transaction fee share — eligible for periodic Community Pool airdrops based on uptime**). Acts as an active parallel server that validates and broadcasts transactions, syncs blocks and state snapshots, serves Stratum miners (port 50002) and HTTP API requests (port 15497), and keeps the entire network running seamlessly if any primary server or peer goes offline.


```bash
pip install flask requests ecdsa base58
python bimbo_simple_node.py
```

---

## 3. Full Archive SuperNode (`bimbo_supernode.py`)

Full-capable Validator, Relay & Unlimited SQLite Archive Node with automatic P2P peer discovery, balance/state snapshots, Stratum RPC failover, parallel transaction validation/propagation, and autonomous block production if the primary seed goes offline. Performs the same core validation and relay duties as a Simple Community Node, while earning transaction fee rewards.

* **Optional Entry:**  `25,000 BMC` locked + `$50,000` BTC collateral locked for 3–6 years via BimboWallet.
* **Rewards:** Proportional share of 50% of all network transaction fees.

```bash
pip install flask requests ecdsa base58
# Edit SUPERNODE_ADDR = "bm2cYOUR_SUPERNODE_ADDRESS" inside bimbo_supernode.py
python bimbo_supernode.py
```

### 📜 Official On-Chain Whitepaper Certification

The official `WHITEPAPER.md` is permanently timestamped and verified on the Bimbo Chain Mainnet:

* **v1.1 (Quantum & Post-Quantum P2P Communications Update):**
  * **Confirmed Block:** `#20508`
  * **File SHA-256:** `085251782d7ed74c3e25964ae80172ddc4ee803c394401adf0f463c402a5d614`
  * **Notary Proof Address:** `bm2cCd5unkJMKCyzwCgokbcK7DY6nLJriVrHJ`
* **v1.0 (Genesis Release):**
  * **Confirmed Block:** `#14287`
  * **File SHA-256:** `2ebb52ba8803148b5bc4ed6090b3362fbc6fc1875331c0550fde37a2fd02abfa`
  * **Notary Proof Address:** `bm2c4CcS6da3s9i1X1XzYUUBgkDBq9HyZU4on`
* **Verify Yourself:** Download `WHITEPAPER.md` and upload it to [BimboChain Notary](https://github.io "BimboChain On-Chain Notary") to confirm the on-chain proof.


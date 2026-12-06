# Bimbo Chain ($BMC) — Technical Whitepaper (v2.0)
**A Hybrid Multi-Consensus Layer 1 Blockchain Combining GPU Proof-of-Work, BTC-Backed SuperNodes, Community Nodes, and Mobile Cloud Mining**

* **Official Wallet & Cloud Miner:** https://bimbochain.com
* **Block Explorer (BimboScan):** https://bimboscan.com
* **Node & Miner Source Code:** https://github.com/bimbochainnetwork-gif/BimboChain-Node-Miner
* **Client Wallet & Android APK:** https://github.com/bimbochainnetwork-gif/BimboWallet-Client/releases/tag/V1.0.0
---

## 1. Executive Summary
**Bimbo Chain ($BMC)** is an independent, non-EVM Layer 1 blockchain designed to combine the cryptographic security and fixed scarcity of Bitcoin with accessible mobile participation and autonomous node redundancy. 

Unlike projects that rely on token inflation or continuous team token sales to fund infrastructure, Bimbo Chain operates on a **self-sustaining dual-engine economic model**:
1. **Rewarded Mobile Cloud Mining** supported by integrated digital advertising (Google AdMob / AdSense).
2. **Collateralized SuperNodes** backed by verifiable on-chain Bitcoin deposits and long-term token locks (3–6 years).

---

## 2. Core Network Specifications & Tokenomics
* **Coin Name:** Bimbo Chain
* **Ticker:** `$BMC`
* **Network Type:** Independent Layer 1 (Non-EVM)
* **Decimals:** 18 (`1 BMC = 10^18 base units`)
* **Maximum Supply (Hard Cap):** **21,000,000 BMC** (strictly enforced at the protocol level; zero inflation).

### Supply Allocation

| Allocation Pool | Amount (BMC) | Percentage | Purpose |
| :--- | :--- | :--- | :--- |
| **Mining Pool** | `13,500,000 BMC` | **64.29%** | Exclusively distributed to GPU/CPU PoW miners and Mobile Cloud Miners. |
| **Ecosystem & Founder Reserve** | `7,500,000 BMC` | **35.71%** | Exchange liquidity, ecosystem growth, and the dedicated 20-SuperNode allocation (`500,000 BMC` max). |

### Anti-Dump Scarcity Mechanics
* **Fixed Block & Session Reward:** `0.00002000 BMC` per valid GPU block or 48-hour mobile mining session.
* **48-Hour Pending Lock:** All newly mined rewards (both GPU Proof-of-Work and Mobile Cloud Mining) enter a `Pending` state for **48 hours** before becoming transferable, preventing immediate market dumping.
* **Transaction Fee:** `0.0001 BMC` per transaction (`50%` allocated to ecosystem maintenance and `50%` distributed equally among active SuperNodes).

---

## 3. Hybrid Multi-Consensus Architecture (The 4 Network Pillars)

Bimbo Chain unites four distinct operational layers into a single decentralized ecosystem:

### 3.1. Hardware Proof-of-Work (`BimboHash` & `Bimbo Protocol`)
* **Algorithm:** `BimboHash` — a custom double-stage cryptographic mixing function (`SHA-256 -> XOR 0x5A + Nonce -> SHA-256`).
* **Protocol:** Open Stratum JSON-RPC over TCP (`Port 50002`), supporting `mining.getwork` and `mining.submit`.
* **Hardware Support:** Open-source OpenCL GPU miner (`bimbo_gpu_miner.py`) compatible with **NVIDIA, AMD, and Intel GPUs**, featuring automatic multi-core **CPU fallback**.
* **Reward Split:** `95%` to the miner (`Pending 48h`) and `5%` automatic protocol fee.

### 3.2. Autonomous Archive SuperNodes (Max 20 Worldwide)
* **Software:** `bimbo_supernode.py` (SQLite unlimited block archive + real-time state replication).
* **Entry & Collateral Requirement:** Operators acquire **25,000 BMC** from the dedicated developer pool (`500,000 BMC` total cap = **20 SuperNodes maximum**) by sending a minimum of **$50,000 USD in Bitcoin** to the official BTC collateral address (`3HeXcW8THGx8E2kvNnn51pX8uT9mZRJtar`), verified automatically on-chain.
* **Contractual Lock:** The `25,000 BMC` stake is locked on-chain for **3 to 6 years**.
* **Rewards & Autonomous Failover:** Active SuperNodes share **50% of all network transaction fees**. They maintain a full copy of the blockchain and balances, automatically taking over block production, wallet transfers, and Stratum mining traffic during primary node maintenance.

### 3.3. Community Simple Nodes (Permissionless)
* **Software:** `bimbo_simple_node.py` (open to anyone with **zero collateral**).
* **Role:** Maintains a rolling archive of the latest **10,000 blocks** and acts as a distributed P2P RPC relay for miners and wallets.

### 3.4. Mobile Cloud Mining (48h Sessions)
* **Software:** Integrated directly into **BimboWallet** (Web & Android APK).
* **Role:** Enables everyday users to mine `0.00002000 BMC` per **48-hour session** (+6-hour bonus) without draining device battery or CPU. Each session is backed by rewarded video advertisements, generating external fiat revenue to support project liquidity and development.

---

## 4. Security & Non-Custodial Cryptography
* **Client-Side Signing (`ECDSA secp256k1`):** Private keys are generated and stored exclusively on the user's local device. Private keys are never transmitted over the network; transactions and SuperNode operations are cryptographically signed locally before submission.
* **Native Address Format:** Base58Check encoded addresses prefixed with `bm2c`.
* **Open-Source Auditability:** All node, miner, and client reference implementations are publicly verifiable on GitHub.

---

## 5. Legal & Compliance
* **Terms of Service:** https://bimbochain.com
* **Privacy Policy:** https://bimbochain.com

# 🌾 Kaggriculture — Autonomous Simulation Decision Agent

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Tests Status](https://img.shields.io/badge/Tests-11%20Passed%20(100%25)-brightgreen.svg)](tests/)
[![Kaggle Challenge](https://img.shields.io/badge/Kaggle-Kaggriculture%20(%2450k%20Pool)-20BEFF.svg)](https://www.kaggle.com/)

> An autonomous multi-agent decision system engineered for the **Kaggle Kaggriculture Simulation Challenge ($50,000 Prize Pool)**. Combines **Breadth-First Search (BFS) grid pathfinding**, a **non-linear market elasticity pricing engine**, and an **adversarial multi-agent scheduler** to maximize net asset value across a 30-day (720 turns) resource-constrained season.

---

## 📑 Table of Contents
- [Architecture Overview](#-architecture-overview)
- [Algorithmic Highlights](#-algorithmic-highlights)
  - [1. Breadth-First Search (BFS) Pathfinding](#1-breadth-first-search-bfs-pathfinding)
  - [2. Non-Linear Market Pricing & Arbitrage Engine](#2-non-linear-market-pricing--arbitrage-engine)
  - [3. Multi-Agent Action Scheduling & Tactics](#3-multi-agent-action-scheduling--tactics)
- [Project Structure](#-project-structure)
- [Quickstart & Verification](#-quickstart--verification)
  - [1. Run 1-Click Interactive Demo](#1-run-1-click-interactive-demo)
  - [2. Execute Unit Test Suite](#2-execute-unit-test-suite)
  - [3. Local Match vs Baseline Agents](#3-local-match-vs-baseline-agents)
- [Deployment & Submission](#-deployment--submission)
- [Author & Contact](#-author--contact)

---

## 🏛️ Architecture Overview

The agent is built with strict separation of concerns, decoupling grid spatial awareness, dynamic macro-economic calculations, and real-time execution pipelines:

```
+-------------------------------------------------------------------------+
|                       Kaggriculture Environment                         |
|                     (10x10 Grid, 720 Game Turns)                        |
+------------------------------------+------------------------------------+
                                     | Observations
                                     v
                           +-------------------+
                           |  agent/state.py   |  (Game State & Parser)
                           +---------+---------+
                                     |
               +---------------------+---------------------+
               |                                           |
               v                                           v
     +-------------------+                       +-------------------+
     | agent/economy.py  |                       |agent/pathfinding.py|
     | (Non-Linear ROI & |                       | (BFS Traversal &  |
     | Scarcity Engine)  |                       |Obstacle Avoidance)|
     +---------+---------+                       +---------+---------+
               |                                           |
               +---------------------+---------------------+
                                     |
                                     v
                           +-------------------+
                           | agent/planner.py  |  (Multi-Agent Action Dispatch)
                           +---------+---------+
                                     |
                                     v Turn Actions
                               [main.py: agent()]
```

---

## 💡 Algorithmic Highlights

### 1. Breadth-First Search (BFS) Pathfinding
* **Obstacle-Aware Navigation**: Implements optimal shortest path resolution on 10x10 grid systems avoiding blocked tiles, fences, and crowded multi-agent bottlenecks.
* **Turn Efficiency**: Replaces greedy approximations with formal BFS traversal when obstacle fields exist, guaranteeing the minimal turn expenditure ($O(V + E)$ complexity) under strict 24 turns/day budgets.

### 2. Non-Linear Market Pricing & Arbitrage Engine
The simulation utilizes non-linear market price response functions based on inventory deviation from baseline equilibrium ($I_0 = 10,000$):
$$\text{price}(\text{inv}) = \text{base} \pm \text{amp} \cdot f(|\text{inv} - I_0|)$$
* **Curve Damping**: Supports mathematical curve shapes (`sqrt`, `log`, `linear`, `sq`) per crop type (Wheat, Carrot, Tomato, Strawberry, Melon) and livestock products (Egg, Milk, Wool).
* **Pre-Emptive Selling & Buffering**: Dynamically calculates whether to liquidate harvests immediately or buffer inventory in the 100-capacity shed until market recovery thresholds are met.

### 3. Multi-Agent Action Scheduling & Tactics
* **Market Sniping**: Detects opponent crop maturity cycles and front-runs sales before market prices crash.
* **Town Shop Synchronization**: Synchronizes sales with municipal consumption cycles (every 4 and 12 steps) to capture peak demand pricing.
* **Labor Coordination**: Orchestrates coordinated movement and tasks between the primary **Farmer** and hired **Farm Hands**.

---

## 📁 Project Structure

```
kaggriculture-ai-agent/
├── agent/
│   ├── __init__.py         # Package exports
│   ├── state.py            # Turn observation parser, farm grid & inventory state
│   ├── economy.py          # Mathematical market pricing & dynamic ROI logic
│   ├── pathfinding.py      # Manhattan heuristics & BFS shortest path engine
│   └── planner.py          # Multi-agent action planner & tactical scheduler
├── tests/
│   └── test_agent.py       # Comprehensive unit tests (11 assertions, 100% pass)
├── benchmarks/             # Local tournament & evolutionary hyperparameter search
├── demo.py                 # Standalone 1-click verification demo (zero dependencies)
├── main.py                 # Official Kaggle tournament submission entrypoint
├── simulator.py            # Local game runner vs baseline bots (random/starter)
├── requirements.txt        # Minimal environment dependencies
├── .gitignore              # Production clean exclusions
└── README.md               # Architecture documentation & guide
```

---

## 🚀 Quickstart & Verification

### 1. Run 1-Click Interactive Demo
No complex dependencies required. Tests BFS pathfinding, market curves, and turn planning:
```bash
python demo.py
```
*Expected Output:*
```text
[1] TESTING BREADTH-FIRST SEARCH (BFS) GRID PATHFINDING:
    • Start Position : (0, 0) -> Target: (6, 5) | Obstacles Wall: 5 tiles
    • Route Traversed: [(0, 0), (0, 1) ... (6, 5)] (12 steps in 0.17 ms)
    -> [STATUS: PASS] BFS Pathfinding with Obstacle Avoidance Verified.

[2] TESTING NON-LINEAR MARKET PRICING ENGINE:
    +------------+------------+-----------------+-----------------+
    |  Resource  | Base Price | Scarcity (9000) | Surplus (11000) |
    +------------+------------+-----------------+-----------------+
    | WHEAT      |         25 |              57 |              19 |
    | CARROT     |         35 |              43 |               1 |
    ...
    -> [STATUS: PASS] Non-linear Supply/Demand Damping Validated.
```

### 2. Execute Unit Test Suite
Run full test coverage validating all modules:
```bash
python -m unittest discover -s tests
```
*Output: `Ran 11 tests in 0.002s — OK`*

### 3. Local Match vs Baseline Agents
*(Requires `kaggle-environments` installed)*:
```bash
pip install -r requirements.txt
python simulator.py random 720
```

---

## 📦 Deployment & Submission

Bundle the agent modules into the official Kaggle submission archive:
```bash
tar -czf submission.tar.gz main.py agent/
```

Submit via Kaggle CLI:
```bash
kaggle competitions submit kaggriculture -f submission.tar.gz -m "Production Agent v2: BFS + Dynamic Arbitrage"
```

---

## 👤 Author & Contact

**M. Athallah Rafif Aldera, S.Kom.**  
*Fresh Graduate in Computer Systems, Universitas Sriwijaya (GPA: 3.77 / 4.00, Cum Laude)*  
* **GitHub**: [@aral3000](https://github.com/aral3000)  
* **LinkedIn**: [linkedin.com/in/mathallahr](https://linkedin.com/in/mathallahr)  
* **Portfolio**: [aral3000.github.io](https://aral3000.github.io)  
* **Email**: [mathallahrafifaldera@gmail.com](mailto:mathallahrafifaldera@gmail.com)

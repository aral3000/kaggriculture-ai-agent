# 🌾 Kaggriculture - Autonomous Farming Simulation Agent

> **Kaggle Simulation Competition: Kaggriculture ($50,000 Prize Pool)**  
> An autonomous AI agent designed to manage a virtual farm, optimize multi-agent labor allocation, navigate a dynamic market economy, and maximize end-of-season profit over a 30-day (720 turns) season.

---

## 🏛️ Project Architecture

```
kaggle-competition/
├── agent/
│   ├── __init__.py
│   ├── state.py        # Game state parser & tile/farm helper functions
│   ├── economy.py      # Dynamic market pricing function & crop/livestock ROI engine
│   ├── pathfinding.py  # 10x10 Grid movement, Manhattan distance & BFS pathing
│   └── planner.py      # Multi-agent action planner (Farmer, Hands & Market queue)
├── main.py             # Official submission entrypoint for Kaggle
├── simulator.py        # Local evaluation harness vs baseline agents
├── requirements.txt    # Project dependencies
├── .gitignore          # Exclude temporary cache & replay files
└── README.md           # Documentation
```

---

## 💡 Core AI & Strategic Features

### 1. Dynamic Market Pricing Engine (`agent/economy.py`)
The environment implements a dynamic non-linear pricing model:
$$\text{price}(\text{inv}) = \text{base} + \text{sign} \cdot \text{amp} \cdot f(|\text{inv} - I_0|)$$
* **scarcity protection**: Solves non-linear price functions (`sqrt`, `log`, `linear`, `sq`) for each crop type (Wheat, Carrot, Tomato, Strawberry, Melon) and livestock products (Egg, Milk, Wool).
* **ROI calculation**: Dynamically calculates per-tile per-day return on investment considering remaining season days.

### 2. Multi-Agent Task Allocation (`agent/planner.py`)
* Coordinates actions between the primary **Farmer** and hired **Farm Hands**.
* Automates planting, watering, fertilizing, animal care (`CARE` + `FEED` bonus banking), and harvesting.
* Manages `shed` inventory capacity (capped at 100 items) and market transactions.

### 3. Grid Navigation & Pathfinding (`agent/pathfinding.py`)
* Minimizes turn waste (24 turns/day) with optimal directional moves (`NORTH`, `SOUTH`, `EAST`, `WEST`).

---

## 🚀 Getting Started

### 1. Installation
Install project dependencies:
```bash
pip install -r requirements.txt
```

### 2. Run Local Simulation Test
Test your agent locally against built-in baseline bots (`random`, `pass`, `starter`):
```bash
python simulator.py random 720
```

### 3. Create Submission Bundle
Package your multi-file agent into `submission.tar.gz` for Kaggle submission:
```bash
tar -czf submission.tar.gz main.py agent/
```

### 4. Submit to Kaggle CLI
```bash
kaggle competitions submit kaggriculture -f submission.tar.gz -m "Multi-Agent AI v1"
```

---

## 👤 Author
Developed by **aral3000** (`morijin734@gmail.com`) for the Kaggle Kaggriculture Competition.

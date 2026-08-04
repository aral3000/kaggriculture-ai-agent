import json

data = json.load(open('episode-89915612-replay.json'))
steps = data['steps']

p0_actions_summary = {}

for s_idx, step in enumerate(steps):
    p0 = step[0]
    p1 = step[1]
    
    # Check day/hour from observation if present
    obs0 = p0.get('observation', {})
    day = obs0.get('day', s_idx // 24)
    hour = obs0.get('hour', s_idx % 24)
    
    act0 = p0.get('action', {})
    if act0 and isinstance(act0, dict):
        market = act0.get('market', [])
        farmer = act0.get('farmer', [])
        hands = act0.get('hands', [])
        
        for m in market:
            cmd = m[0]
            if cmd not in p0_actions_summary:
                p0_actions_summary[cmd] = 0
            p0_actions_summary[cmd] += 1
            
        if day in (1, 2, 5, 10, 15, 20, 25, 29) and hour == 0:
            money0 = obs0.get('farms', [{}, {}])[0].get('money', 0)
            money1 = obs0.get('farms', [{}, {}])[1].get('money', 0)
            print(f"Day {day:2d}: P0 Money={money0:8.1f} | P1 Money={money1:8.1f} | P0 Market Orders: {market}")

print("\nPlayer 0 Market Action Summary:", p0_actions_summary)

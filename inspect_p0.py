import json

data = json.load(open('episode-89915612-replay.json'))
steps = data['steps']

for s_idx, step in enumerate(steps):
    p0 = step[0]
    obs0 = p0.get('observation', {})
    day = obs0.get('day', s_idx // 24)
    hour = obs0.get('hour', s_idx % 24)
    
    if hour == 0 and day in (1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 30):
        farm0 = obs0.get('farms', [{}, {}])[0]
        money0 = farm0.get('money', 0)
        shed0 = obs0.get('private', {}).get('shed', {})
        quads = farm0.get('unlocked_quadrants', [])
        hands = len(farm0.get('hands', []))
        
        animals = []
        crops = {}
        for row in farm0.get('tiles', []):
            for t in row:
                if isinstance(t, dict):
                    if t.get('animal'):
                        animals.append(t.get('animal'))
                    if t.get('kind') == 'PLANT':
                        c = t.get('crop')
                        crops[c] = crops.get(c, 0) + 1
                        
        print(f"Day {day:2d} | Money: ${money0:7.0f} | Hands: {hands} | Quads: {quads} | Crops: {crops} | Animals: {animals} | Shed: {shed0}")

#!/usr/bin/env python3
"""
Generate Liars Dice training data using Docker
Simple and working version
"""

import subprocess
import json
import sys

def generate_one_game():
    """Generate one game in Docker"""
    script = '''
import sys
sys.path.insert(0, "/app")
import pyspiel
import json
import random

game = pyspiel.load_game("liars_dice")
state = game.new_initial_state()

# Roll dice
while state.current_player() == -1:
    state.apply_action(state.legal_actions()[0])

# Play game
conversation = []
while not state.is_terminal():
    player = state.current_player()
    
    if player == 0:
        actions = state.legal_actions()
        action = random.choice(actions)
        conversation.append({"role": "user", "content": f"Your turn. Actions: {actions}"})
        conversation.append({"role": "assistant", "content": str(action)})
    else:
        action = random.choice(state.legal_actions())
    
    state.apply_action(action)

# Output
result = state.returns()[0]
print(json.dumps({
    "result": result,
    "conversation": conversation
}))
'''
    
    result = subprocess.run([
        'docker', 'run', '--rm',
        'affinefoundation/game:openspiel',
        'python3', '-c', script
    ], capture_output=True, text=True, timeout=30)
    
    if result.returncode == 0 and result.stdout:
        return json.loads(result.stdout.strip())
    return None

if __name__ == "__main__":
    NUM_GAMES = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    
    # Load real system prompt
    with open('system_prompt.txt', 'r') as f:
        SYSTEM_PROMPT = f.read()
    
    print(f"Generating {NUM_GAMES} games...", file=sys.stderr)
    
    samples = []
    for i in range(NUM_GAMES):
        print(f"  Game {i+1}/{NUM_GAMES}...", file=sys.stderr)
        
        data = generate_one_game()
        if data:
            sample = {
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT}
                ] + data["conversation"],
                "metadata": {
                    "game": i,
                    "result": "win" if data["result"] > 0 else "loss"
                }
            }
            samples.append(sample)
    
    # Output
    for sample in samples:
        print(json.dumps(sample))
    
    wins = sum(1 for s in samples if s["metadata"]["result"] == "win")
    print(f"\n✅ Generated {len(samples)} samples ({wins} wins, {len(samples)-wins} losses)", file=sys.stderr)






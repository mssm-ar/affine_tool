#!/usr/bin/env python3
"""
Simple demonstration of how to interact with Liars Dice in Docker.
Shows the complete flow from game creation to playing moves.
"""

import subprocess
import sys

# Script to run inside Docker
DOCKER_SCRIPT = '''
import sys
sys.path.insert(0, '/app')

import pyspiel
import random
from agents.liars_dice_agent import LiarsDiceAgent

print("="*80)
print("🎲 HOW TO INTERACT WITH LIARS DICE")
print("="*80)
print()

# Step 1: Create game
print("STEP 1: Create game")
print("-" * 80)
game = pyspiel.load_game("liars_dice")
print(f"✅ Game created: {game}")
print()

# Step 2: Create initial state
print("STEP 2: Create initial state")
print("-" * 80)
state = game.new_initial_state()
print(f"✅ Initial state: {state}")
print()

# Step 3: Create agent for formatting
print("STEP 3: Create agent")
print("-" * 80)
agent = LiarsDiceAgent(game)
print(f"✅ Agent created: {agent.game_name}")
print()

# Step 4: Play through chance nodes (dice rolling)
print("STEP 4: Roll dice for both players")
print("-" * 80)
while state.current_player() == -1:  # -1 = chance node
    actions = state.legal_actions()
    action = random.choice(actions)
    state.apply_action(action)
    print(f"  Dice roll action: {action}")
print("✅ Dice rolled")
print()

# Step 5: Format game state for LLM
print("STEP 5: Format game state")
print("-" * 80)
current_player = state.current_player()
state_str = agent.format_state(state, current_player)
print(state_str)
print()

# Step 6: Get legal actions
print("STEP 6: Get legal actions")
print("-" * 80)
legal_actions = state.legal_actions()
print(f"Number of legal actions: {len(legal_actions)}")
print()
print("First 10 actions:")
for i, action in enumerate(legal_actions[:10]):
    action_str = state.action_to_string(current_player, action)
    print(f"  {action} -> {action_str}")
print()

# Step 7: Make a move
print("STEP 7: Make a move")
print("-" * 80)
chosen_action = legal_actions[5]  # Choose action 5 (arbitrary)
action_str = state.action_to_string(current_player, chosen_action)
print(f"Player {current_player} chooses: {chosen_action} ({action_str})")
state.apply_action(chosen_action)
print("✅ Move applied")
print()

# Step 8: Show updated state
print("STEP 8: Check updated state")
print("-" * 80)
print(f"Current player: {state.current_player()}")
print(f"Is terminal: {state.is_terminal()}")
print()

print("="*80)
print("✅ INTERACTION COMPLETE!")
print("="*80)
print()
print("Summary:")
print("1. Load game with pyspiel.load_game('liars_dice')")
print("2. Create state with game.new_initial_state()")
print("3. Handle chance nodes (dice rolling) when current_player() == -1")
print("4. Use agent.format_state() to get LLM-friendly state")
print("5. Get legal_actions() and choose one")
print("6. Apply with state.apply_action(action)")
print("7. Repeat until state.is_terminal()")
print()
'''

def main():
    print("Running interaction test in Docker...")
    print()
    
    result = subprocess.run([
        'docker', 'run', '--rm',
        'affinefoundation/game:openspiel',
        'python3', '-c', DOCKER_SCRIPT
    ], capture_output=True, text=True, timeout=30)
    
    if result.returncode == 0:
        print(result.stdout)
    else:
        print("Error:", result.stderr)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())






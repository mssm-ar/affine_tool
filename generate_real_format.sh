#!/bin/bash
# Generate Liars Dice training with REAL format from Docker

NUM_GAMES=${1:-10}
OUTPUT_FILE="liars_dice_MCTS_TRAINING.jsonl"

echo "Generating $NUM_GAMES games with REAL format..."

docker run --rm affinefoundation/game:openspiel python3 << 'PYEOF' > "$OUTPUT_FILE"
import sys
sys.path.insert(0, '/app')
import pyspiel
import json
from agents.liars_dice_agent import LiarsDiceAgent

NUM_GAMES = 3  # Start with 3

for game_num in range(NUM_GAMES):
    game = pyspiel.load_game("liars_dice")
    state = game.new_initial_state()
    agent = LiarsDiceAgent()
    
    # Get system prompt
    system_prompt = agent.generate_system_prompt()
    
    # Roll dice
    while state.current_player() == -1:
        state.apply_action(state.legal_actions()[0])
    
    # Play game
    conversation = []
    import random
    
    while not state.is_terminal():
        player = state.current_player()
        
        if player == 0:
            # Format state using agent
            state_str = agent.format_state(state, player)
            legal_actions = state.legal_actions()
            
            # Format legal actions
            actions_str = "Legal Actions:\n"
            for action in legal_actions:
                action_desc = state.action_to_string(player, action)
                actions_str += f"{action} -> {action_desc}\n"
            
            # Create user message
            user_msg = f"Current State:\n{state_str}\n\nYou are Player {player}.\n{actions_str}\nYour choice (ID only):"
            
            # Get action (random for now)
            action = random.choice(legal_actions)
            
            conversation.append({"role": "user", "content": user_msg})
            conversation.append({"role": "assistant", "content": str(action)})
        else:
            action = random.choice(state.legal_actions())
        
        state.apply_action(action)
    
    # Get result
    result = state.returns()[0]
    sample = {
        "messages": [{"role": "system", "content": system_prompt}] + conversation,
        "metadata": {"game": game_num, "result": "win" if result > 0 else "loss"}
    }
    print(json.dumps(sample))
PYEOF

echo "✅ Generated: $OUTPUT_FILE"
wc -l "$OUTPUT_FILE"

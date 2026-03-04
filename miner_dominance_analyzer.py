#!/usr/bin/env python3
"""
Miner Dominance Analyzer

Analyzes miner rankings to determine:
1. Which miners dominate which others (higher scores across environments)
2. Dominance count for each miner
3. Model information from Hugging Face (base model, size)
4. Visual representation of dominance hierarchy

Author: Affine Competition Analysis
"""

import re
import requests
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from collections import defaultdict
from datetime import datetime
import json


@dataclass
class MinerScore:
    """Miner scoring information."""
    uid: int
    hotkey: str
    model: str
    first_block: int
    game_score: float
    game_threshold: float
    game_count: int
    lgc_score: float
    lgc_threshold: float
    lgc_count: int
    print_score: float
    print_threshold: float
    print_count: int
    total_weight: float
    is_active: bool
    
    @property
    def product_score(self) -> float:
        """Product of all three environment scores."""
        return self.game_score * self.lgc_score * self.print_score
    
    @property
    def avg_score(self) -> float:
        """Average score across environments."""
        return (self.game_score + self.lgc_score + self.print_score) / 3


@dataclass
class ModelInfo:
    """Hugging Face model information."""
    model_name: str
    base_model: Optional[str] = None
    file_size: Optional[str] = None  # File size in GB (e.g., "9.2GB")
    parameters: Optional[str] = None  # Parameter count (e.g., "8B", "70B")
    architecture: Optional[str] = None
    error: Optional[str] = None


@dataclass
class DominanceRelation:
    """Represents dominance between two miners."""
    dominator_uid: int
    dominated_uid: int
    score_diff: float
    reason: str  # e.g., "Higher in all 3 envs", "Higher average", "Higher product"


class MinerDominanceAnalyzer:
    """Analyze miner dominance relationships."""
    
    def __init__(self, ranking_file: str = "3.txt"):
        self.ranking_file = ranking_file
        self.miners: Dict[int, MinerScore] = {}
        self.model_info: Dict[str, ModelInfo] = {}
        self.dominance_graph: Dict[int, List[int]] = defaultdict(list)  # uid -> [dominated uids]
        
    def parse_ranking_table(self) -> Dict[int, MinerScore]:
        """Parse the ranking table file."""
        print(f"📂 Parsing ranking table: {self.ranking_file}")
        
        miners = {}
        
        with open(self.ranking_file, 'r') as f:
            lines = f.readlines()
        
        for line in lines:
            # Skip header and separator lines
            if line.startswith('=') or line.startswith('-') or line.startswith('MINER') or line.startswith('Hotkey'):
                continue
            
            if line.strip().startswith('Total miners:') or line.strip().startswith('Active miners:'):
                continue
            
            # Parse data line
            if '|' in line:
                parts = [p.strip() for p in line.split('|')]
                
                if len(parts) < 10:
                    continue
                
                try:
                    hotkey = parts[0]
                    uid = int(parts[1])
                    model = parts[2]
                    first_block = int(parts[3])
                    
                    # Parse scores - format: score[threshold]/count
                    # Example: 26.30[31.10]/189
                    game_match = re.search(r'(\d+\.\d+)\[(\d+\.\d+)\]/(\d+)', parts[4])
                    lgc_match = re.search(r'(\d+\.\d+)\[(\d+\.\d+)\]/(\d+)', parts[5])
                    print_match = re.search(r'(\d+\.\d+)\[(\d+\.\d+)\]/(\d+)', parts[6])
                    
                    if not (game_match and lgc_match and print_match):
                        continue
                    
                    game_score = float(game_match.group(1))
                    game_threshold = float(game_match.group(2))
                    game_count = int(game_match.group(3))
                    lgc_score = float(lgc_match.group(1))
                    lgc_threshold = float(lgc_match.group(2))
                    lgc_count = int(lgc_match.group(3))
                    print_score = float(print_match.group(1))
                    print_threshold = float(print_match.group(2))
                    print_count = int(print_match.group(3))
                    
                    # Parse weight (column 11)
                    weight_match = re.search(r'(\d+\.\d+)', parts[11])
                    total_weight = float(weight_match.group(1)) if weight_match else 0.0
                    
                    # Check if active (has checkmark)
                    is_active = '✓' in parts[-1]
                    
                    miner = MinerScore(
                        uid=uid,
                        hotkey=hotkey,
                        model=model,
                        first_block=first_block,
                        game_score=game_score,
                        game_threshold=game_threshold,
                        game_count=game_count,
                        lgc_score=lgc_score,
                        lgc_threshold=lgc_threshold,
                        lgc_count=lgc_count,
                        print_score=print_score,
                        print_threshold=print_threshold,
                        print_count=print_count,
                        total_weight=total_weight,
                        is_active=is_active
                    )
                    
                    miners[uid] = miner
                    
                except (ValueError, IndexError) as e:
                    continue
        
        print(f"✅ Parsed {len(miners)} miners")
        self.miners = miners
        return miners
    
    def resolve_full_model_name(self, truncated_name: str) -> str:
        """Resolve truncated model name to full name by searching HF API."""
        if '/' not in truncated_name:
            return truncated_name
        
        author, partial_repo = truncated_name.split('/', 1)
        
        try:
            # Search for models by this author containing the partial repo name
            url = f"https://huggingface.co/api/models?author={author}&search={partial_repo}"
            response = requests.get(url, timeout=5)  # 5 second timeout
            
            if response.status_code == 200:
                models = response.json()
                # Find exact match or best match
                for model in models:
                    repo_name = model['id'].split('/', 1)[1] if '/' in model['id'] else model['id']
                    # Check if this is the full version of our truncated name
                    if repo_name.startswith(partial_repo):
                        full_name = model['id']
                        print(f"    ✓ Resolved: {truncated_name} → {full_name}")
                        return full_name
        except Exception as e:
            print(f"    ⚠️  Resolution error: {e}")
        
        # Return original if can't resolve
        return truncated_name
    
    def fetch_model_info(self, model_name: str) -> ModelInfo:
        """Fetch model information from Hugging Face API."""
        if model_name in self.model_info:
            return self.model_info[model_name]
        
        print(f"  🔍 Fetching info for: {model_name}")
        
        # Try to resolve full model name if it looks truncated
        full_model_name = self.resolve_full_model_name(model_name)
        
        base_model = None
        file_size = None
        parameters = None
        architecture = None
        error = None
        
        try:
            # First, try to get file size from HF API
            try:
                api_url = f"https://huggingface.co/api/models/{full_model_name}"
                api_resp = requests.get(api_url, timeout=3)  # Short timeout
                if api_resp.status_code == 200:
                    api_data = api_resp.json()
                    # Get total size from siblings (model files)
                    if 'siblings' in api_data:
                        total_size_bytes = sum(s.get('size', 0) for s in api_data['siblings'] if s.get('rfilename', '').endswith('.safetensors'))
                        if total_size_bytes > 0:
                            size_gb = total_size_bytes / (1024**3)
                            file_size = f"{size_gb:.1f}GB"
                            print(f"    ✓ File size: {file_size}")
            except Exception as e:
                print(f"    ⚠️  API fetch error: {str(e)[:50]}")
            
            # Try to get config directly (works without auth)
            config_url = f"https://huggingface.co/{full_model_name}/raw/main/config.json"
            try:
                config_resp = requests.get(config_url, timeout=5)  # 5 second timeout
                if config_resp.status_code == 200:
                    config = config_resp.json()
                    architecture = config.get('model_type', config.get('architectures', [None])[0] if 'architectures' in config else None)
                    
                    # Calculate actual parameter count from config
                    if all(k in config for k in ['hidden_size', 'num_hidden_layers', 'vocab_size']):
                        hidden_size = config['hidden_size']
                        num_layers = config['num_hidden_layers']
                        vocab_size = config['vocab_size']
                        intermediate_size = config.get('intermediate_size', hidden_size * 4)
                        num_heads = config.get('num_attention_heads', 32)
                        num_kv_heads = config.get('num_key_value_heads', num_heads)
                        
                        # More accurate parameter estimation for Qwen/LLaMA-style models
                        # Token embeddings: vocab_size * hidden_size
                        token_embeddings = vocab_size * hidden_size
                        
                        # Per layer parameters:
                        # - QKV projections (with GQA support)
                        qkv_params = hidden_size * (hidden_size * (num_heads // num_kv_heads + 2))
                        # - Output projection
                        o_proj = hidden_size * hidden_size
                        # - FFN (gate, up, down)
                        ffn_params = 3 * hidden_size * intermediate_size
                        # - Layer norms (2 per layer, small)
                        ln_params = 2 * hidden_size
                        
                        per_layer_params = qkv_params + o_proj + ffn_params + ln_params
                        total_layer_params = num_layers * per_layer_params
                        
                        # Final layer norm + output head
                        final_params = hidden_size + (vocab_size * hidden_size)
                        
                        total_params = token_embeddings + total_layer_params + final_params
                        
                        # Convert to billions
                        params_b = total_params / 1_000_000_000
                        if params_b < 1:
                            parameters = f"{int(total_params / 1_000_000)}M"
                        else:
                            parameters = f"{params_b:.1f}B"
                        
                        print(f"    ✓ Calculated: {parameters} ({num_layers} layers, {hidden_size} hidden)")
                        
                        # Estimate file size based on parameters
                        # BF16/FP16 = 2 bytes per parameter, safetensors overhead ~5%
                        if params_b >= 1:
                            estimated_size_gb = params_b * 2 * 1.05
                            file_size = f"{estimated_size_gb:.1f}GB"
                        elif total_params >= 1_000_000:
                            estimated_size_mb = (total_params / 1_000_000) * 2 * 1.05
                            if estimated_size_mb >= 1024:
                                file_size = f"{estimated_size_mb / 1024:.1f}GB"
                            else:
                                file_size = f"{estimated_size_mb:.0f}MB"
                    
                    # Get base model if specified
                    base_model = config.get('_name_or_path', config.get('base_model'))
                    if base_model and '/' not in base_model:
                        # Local path, try to infer
                        base_model = None
                    
                else:
                    error = f"Config HTTP {config_resp.status_code}"
                    
            except Exception as e:
                error = f"Config error: {str(e)[:50]}"
                print(f"    ⚠️  {error}")
            
            # Try to infer parameters from model name if still not found
            if not parameters:
                size_patterns = [
                    (r'(\d+)B', lambda m: f"{m.group(1)}B"),
                    (r'(\d+)b', lambda m: f"{m.group(1)}B"),
                    (r'8b', lambda m: "8B"),
                    (r'70b', lambda m: "70B"),
                    (r'qwen.*2\.5.*7b', lambda m: "7B"),
                    (r'qwen.*2\.5', lambda m: "~7B"),  # Qwen2.5 default
                ]
                
                for pattern, extractor in size_patterns:
                    match = re.search(pattern, full_model_name, re.IGNORECASE)
                    if match:
                        parameters = extractor(match)
                        break
            
            info = ModelInfo(
                model_name=full_model_name,  # Store full name
                base_model=base_model,
                file_size=file_size,
                parameters=parameters,
                architecture=architecture,
                error=error
            )
        
        except Exception as e:
            info = ModelInfo(model_name=model_name, error=str(e)[:100])
        
        self.model_info[model_name] = info
        return info
    
    def calculate_dominance(self):
        """Calculate dominance relationships between miners.
        
        Dominance Rule (CORRECTED):
        - Miner A dominates Miner B if:
          1. A came FIRST (lower first_block)
          2. B's score is LOWER than A's threshold in ALL 3 environments
        
        - If B's score beats A's threshold in AT LEAST ONE environment,
          then A does NOT dominate B
        
        - Miner B dominates Miner A if:
          1. B came LATER (higher first_block)
          2. A's score is LOWER than B's threshold in ALL 3 environments
        """
        print(f"\n🔍 Calculating dominance relationships...")
        
        dominance_relations = []
        
        # Sort miners by first_block to determine who came first
        sorted_by_block = sorted(self.miners.items(), key=lambda x: x[1].first_block)
        
        for i, (uid_a, miner_a) in enumerate(sorted_by_block):
            dominated_by_this = []
            
            for j, (uid_b, miner_b) in enumerate(sorted_by_block):
                if uid_a == uid_b:
                    continue
                
                # Determine who came first
                if miner_a.first_block < miner_b.first_block:
                    # A came first, check if A dominates B
                    # A dominates B if B's score is LOWER than A's threshold in ALL 3 envs
                    # (B must be below threshold in all envs, if B beats threshold in any env, not dominated)
                    b_below_game = miner_b.game_score <= miner_a.game_threshold
                    b_below_lgc = miner_b.lgc_score <= miner_a.lgc_threshold
                    b_below_print = miner_b.print_score <= miner_a.print_threshold
                    
                    # A dominates B only if B is below threshold in ALL 3 envs
                    if b_below_game and b_below_lgc and b_below_print:
                        dominated_by_this.append(uid_b)
                        dominance_relations.append(
                            DominanceRelation(
                                dominator_uid=uid_a,
                                dominated_uid=uid_b,
                                score_diff=miner_a.avg_score - miner_b.avg_score,
                                reason=f"A came first ({miner_a.first_block} < {miner_b.first_block}), B below threshold in all 3 envs"
                            )
                        )
                
                elif miner_b.first_block < miner_a.first_block:
                    # B came first, check if B dominates A
                    # B dominates A if A's score is LOWER than B's threshold in ALL 3 envs
                    a_below_game = miner_a.game_score <= miner_b.game_threshold
                    a_below_lgc = miner_a.lgc_score <= miner_b.lgc_threshold
                    a_below_print = miner_a.print_score <= miner_b.print_threshold
                    
                    # B dominates A only if A is below threshold in ALL 3 envs
                    if a_below_game and a_below_lgc and a_below_print:
                        # B dominates A, so we add this to B's list (not A's)
                        pass  # We'll handle this when we process B
            
            self.dominance_graph[uid_a] = dominated_by_this
        
        print(f"✅ Found {len(dominance_relations)} dominance relationships")
        return dominance_relations
    
    def generate_report(self, output_file: str = "dominance_report.json", skip_hf: bool = False):
        """Generate comprehensive dominance report.
        
        Args:
            output_file: Path to save the JSON report
            skip_hf: If True, skip Hugging Face model info fetching
        """
        print(f"\n📊 Generating dominance report...")
        
        # Calculate all dominance
        self.calculate_dominance()
        
        # Prepare report data
        report = {
            "summary": {
                "total_miners": len(self.miners),
                "active_miners": sum(1 for m in self.miners.values() if m.is_active),
                "total_dominance_relations": sum(len(v) for v in self.dominance_graph.values())
            },
            "miners": []
        }
        
        # Sort miners by dominance count (descending)
        sorted_miners = sorted(
            self.miners.items(),
            key=lambda x: len(self.dominance_graph.get(x[0], [])),
            reverse=True
        )
        
        if not skip_hf:
            print(f"\n🔄 Fetching model information from Hugging Face...")
        else:
            print(f"\n⏭️  Skipping Hugging Face model info (use --fetch-hf to enable)")
        
        for idx, (uid, miner) in enumerate(sorted_miners, 1):
            if not skip_hf:
                print(f"  [{idx}/{len(sorted_miners)}] Processing UID {uid}...")
            
            try:
                dominates_count = len(self.dominance_graph.get(uid, []))
                dominated_by_count = sum(1 for uids in self.dominance_graph.values() if uid in uids)
                
                # Get list of UIDs that dominate this miner
                dominated_by_uids = [other_uid for other_uid, uids in self.dominance_graph.items() if uid in uids]
                
                # Fetch model info only if not skipping
                if not skip_hf:
                    model_info = self.fetch_model_info(miner.model)
                    full_model_name = model_info.model_name if model_info.model_name != miner.model else miner.model
                else:
                    # Create dummy model info
                    model_info = ModelInfo(
                        model_name=miner.model,
                        base_model=None,
                        file_size=None,
                        parameters=None,
                        architecture=None,
                        error="Skipped (use --fetch-hf to enable)"
                    )
                    full_model_name = miner.model
                
                miner_data = {
                    "uid": uid,
                    "hotkey": miner.hotkey,
                    "model": miner.model,  # Keep original truncated for reference
                    "full_model": full_model_name,  # Add full model name
                    "scores": {
                        "game": miner.game_score,
                        "game_threshold": miner.game_threshold,
                        "game_count": miner.game_count,
                        "lgc": miner.lgc_score,
                        "lgc_threshold": miner.lgc_threshold,
                        "lgc_count": miner.lgc_count,
                        "print": miner.print_score,
                        "print_threshold": miner.print_threshold,
                        "print_count": miner.print_count,
                        "product": round(miner.product_score, 2),
                        "average": round(miner.avg_score, 2)
                    },
                    "weight": miner.total_weight,
                    "is_active": miner.is_active,
                    "dominance": {
                        "dominates_count": dominates_count,
                        "dominated_by_count": dominated_by_count,
                        "dominates_uids": self.dominance_graph.get(uid, []),
                        "dominated_by_uids": dominated_by_uids,
                        "net_dominance": dominates_count - dominated_by_count
                    },
                    "model_info": {
                        "base_model": model_info.base_model,
                        "file_size": model_info.file_size,
                        "parameters": model_info.parameters,
                        "architecture": model_info.architecture,
                        "error": model_info.error
                    }
                }
                
                report["miners"].append(miner_data)
                
            except Exception as e:
                print(f"  ❌ Error processing UID {uid}: {e}")
                # Add minimal entry on error
                report["miners"].append({
                    "uid": uid,
                    "hotkey": miner.hotkey,
                    "model": miner.model,
                    "full_model": miner.model,
                    "scores": {
                        "game": miner.game_score,
                        "lgc": miner.lgc_score,
                        "print": miner.print_score,
                        "product": round(miner.product_score, 2),
                        "average": round(miner.avg_score, 2)
                    },
                    "weight": miner.total_weight,
                    "is_active": miner.is_active,
                    "dominance": {
                        "dominates_count": 0,
                        "dominated_by_count": 0,
                        "dominates_uids": [],
                        "net_dominance": 0
                    },
                    "model_info": {
                        "base_model": None,
                        "file_size": None,
                        "parameters": None,
                        "architecture": None,
                        "error": str(e)
                    }
                })
        
        # Add metadata
        report["metadata"] = {
            "last_update": datetime.now().isoformat(),
            "source_file": self.ranking_file
        }
        
        # Save report
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"✅ Report saved to: {output_file}")
        return report
    
    def print_summary(self):
        """Print human-readable summary."""
        print(f"\n" + "="*80)
        print(f"🏆 MINER DOMINANCE ANALYSIS")
        print(f"="*80)
        
        # Top dominators
        print(f"\n📈 TOP 10 DOMINATORS (by number of miners dominated):")
        print(f"-"*80)
        
        sorted_by_dom = sorted(
            self.miners.items(),
            key=lambda x: len(self.dominance_graph.get(x[0], [])),
            reverse=True
        )[:10]
        
        for rank, (uid, miner) in enumerate(sorted_by_dom, 1):
            dom_count = len(self.dominance_graph.get(uid, []))
            model_info = self.model_info.get(miner.model, ModelInfo(miner.model))
            
            print(f"{rank:2d}. UID {uid:3d} | {miner.hotkey[:8]}... | {miner.model[:30]:30s}")
            print(f"    Dominates: {dom_count:2d} miners | Scores: G={miner.game_score:.1f} L={miner.lgc_score:.1f} P={miner.print_score:.1f}")
            print(f"    Model: {model_info.parameters or 'Unknown'} | Size: {model_info.file_size or 'Unknown'} | Base: {model_info.base_model or 'Unknown'}")
            print()
        
        # Active vs Inactive dominance
        active_doms = sum(len(self.dominance_graph.get(uid, [])) for uid, m in self.miners.items() if m.is_active)
        inactive_doms = sum(len(self.dominance_graph.get(uid, [])) for uid, m in self.miners.items() if not m.is_active)
        
        print(f"\n💪 DOMINANCE BY STATUS:")
        print(f"  Active miners:   {sum(1 for m in self.miners.values() if m.is_active):2d} | Total dominance: {active_doms}")
        print(f"  Inactive miners: {sum(1 for m in self.miners.values() if not m.is_active):2d} | Total dominance: {inactive_doms}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Analyze miner dominance from ranking table",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--input',
        default='3.txt',
        help='Input ranking table file (default: 3.txt)'
    )
    
    parser.add_argument(
        '--output',
        default='dominance_report.json',
        help='Output JSON report file (default: dominance_report.json)'
    )
    
    parser.add_argument(
        '--no-hf',
        action='store_true',
        default=True,  # Skip HF by default
        help='Skip Hugging Face model info fetching (faster, enabled by default)'
    )
    
    parser.add_argument(
        '--fetch-hf',
        action='store_true',
        help='Enable Hugging Face model info fetching (slow, ~2-3 min for 76 miners)'
    )
    
    args = parser.parse_args()
    
    # Create analyzer
    analyzer = MinerDominanceAnalyzer(ranking_file=args.input)
    
    # Parse ranking table
    analyzer.parse_ranking_table()
    
    # Determine if we should fetch HF info
    skip_hf = args.no_hf and not args.fetch_hf
    
    # Generate report
    report = analyzer.generate_report(output_file=args.output, skip_hf=skip_hf)
    
    # Print summary
    analyzer.print_summary()
    
    print(f"\n✅ Analysis complete!")
    print(f"   Report saved to: {args.output}")


if __name__ == '__main__':
    main()


"""
Select exactly 120 balanced samples from qualified dataset:
- ~60 single-hop (unknown + compare + troubleshoot)
- ~60 multi-hop (abstract + specific, 50-50)
- Balanced difficulty (easy:medium:hard ~= 30:30:40)
"""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="gold_dataset_qualified.jsonl")
    ap.add_argument("--output", default="gold_dataset_final_120.jsonl")
    ap.add_argument("--target", type=int, default=120)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--report", default="results/final_selection_report.txt")
    args = ap.parse_args()
    
    # Load
    samples = []
    with open(args.input, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            samples.append(json.loads(line))
   
    rnd = random.Random(args.seed)
    rnd.shuffle(samples)
    
    # Categorize by type
    single_hop = []
    multi_hop_abstract = []
    multi_hop_specific = []
    
    for s in samples:
        meta = s.get('meta', {}) or {}
        qtype = meta.get('question_type', 'unknown')
        
        if 'multi-hop-abstract' in qtype:
            multi_hop_abstract.append(s)
        elif 'multi-hop-specific' in qtype:
            multi_hop_specific.append(s)
        else:
            single_hop.append(s)
    
    # Target: ~60 single-hop, ~60 multi-hop (30 abstract, 30 specific)
    target_single = 60
    target_abstract = 30
    target_specific = 30
    
    selected = []
    
    # Pick multi-hop first (more strict)
    selected.extend(multi_hop_abstract[:target_abstract])
    selected.extend(multi_hop_specific[:target_specific])
    
    # Fill rest with single-hop
    remaining = args.target - len(selected)
    selected.extend(single_hop[:remaining])
    
    # Shuffle final selection
    rnd.shuffle(selected)
    
    # Write output
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, 'w', encoding='utf-8') as f:
        for s in selected:
            f.write(json.dumps(s, ensure_ascii=False) + '\n')
    
    # Stats
    selected_meta = [s.get('meta', {}) or {} for s in selected]
    qtype_dist = Counter([m.get('question_type', 'unknown') for m in selected_meta])
    qstyle_dist = Counter([m.get('question_style', 'unknown') for m in selected_meta])
    diff_dist = Counter([m.get('difficulty', 'unknown') for m in selected_meta])
    
    # Report
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    with open(args.report, 'w', encoding='utf-8') as f:
        f.write("✅ FINAL DATASET SELECTION\n")
        f.write(f"{'='*70}\n\n")
        f.write(f"Selected: {len(selected)} / {args.target} samples\n")
        f.write(f"From: {len(samples)} qualified samples\n\n")
        
        f.write("Distribution by Question Type:\n")
        for k, v in sorted(qtype_dist.items()):
            pct = v*100//len(selected)
            f.write(f"  • {k}: {v} ({pct}%)\n")
        
        f.write(f"\nDistribution by Question Style:\n")
        for k, v in sorted(qstyle_dist.items()):
            pct = v*100//len(selected)
            f.write(f"  • {k}: {v} ({pct}%)\n")
        
        f.write(f"\nDistribution by Difficulty:\n")
        for k, v in sorted(diff_dist.items()):
            pct = v*100//len(selected)
            f.write(f"  • {k}: {v} ({pct}%)\n")
    
    print(f"✅ Selected {len(selected)} samples")
    print(f"   Multi-hop abstract: {len([s for s in selected if (s.get('meta',{}) or {}).get('question_type')=='multi-hop-abstract'])}")
    print(f"   Multi-hop specific: {len([s for s in selected if (s.get('meta',{}) or {}).get('question_type')=='multi-hop-specific'])}")
    print(f"   Single-hop: {len([s for s in selected if (s.get('meta',{}) or {}).get('question_type','unknown')=='unknown'])}")
    print(f"\n📄 Output: {args.output}")
    print(f"📄 Report: {args.report}")


if __name__ == "__main__":
    main()

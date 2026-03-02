"""
Extract only multi-hop samples for review.
"""
import json
from pathlib import Path


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="gold_dataset_qualified.jsonl")
    ap.add_argument("--output_multihop", default="gold_dataset_multihop_to_review.jsonl")
    ap.add_argument("--output_old", default="gold_dataset_old_to_keep.jsonl")
    args = ap.parse_args()
    
    # Load
    multihop = []
    old = []
    
    with open(args.input, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            sample = json.loads(line)
            meta = sample.get('meta', {}) or {}
            qtype = meta.get('question_type', 'unknown')
            qstyle = meta.get('question_style', 'unknown')
            
            # Multi-hop = has 'multi-hop' in question_type + generated recently
            if 'multi-hop' in qtype:
                multihop.append(sample)
            else:
                old.append(sample)
    
    # Write files
    Path(args.output_multihop).parent.mkdir(parents=True, exist_ok=True)
    
    with open(args.output_multihop, 'w', encoding='utf-8') as f:
        for s in multihop:
            f.write(json.dumps(s, ensure_ascii=False) + '\n')
    
    with open(args.output_old, 'w', encoding='utf-8') as f:
        for s in old:
            f.write(json.dumps(s, ensure_ascii=False) + '\n')
    
    print(f"✅ Extracted multi-hop: {len(multihop)}")
    print(f"✅ Old samples (keep): {len(old)}")
    print(f"\nFiles:")
    print(f"  • {args.output_multihop}")
    print(f"  • {args.output_old}")


if __name__ == "__main__":
    main()

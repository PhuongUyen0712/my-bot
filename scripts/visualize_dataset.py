"""
Final dataset visualization & statistics.
"""
import json
from collections import Counter
from pathlib import Path


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="gold_dataset_qualified.jsonl")
    ap.add_argument("--output", default="results/dataset_visualize.txt")
    args = ap.parse_args()
    
    # Load
    samples = []
    with open(args.input, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            samples.append(json.loads(line))
    
    # Analyze
    meta_list = [s.get('meta', {}) or {} for s in samples]
    
    qtype_dist = Counter([m.get('question_type', 'unknown') for m in meta_list])
    qstyle_dist = Counter([m.get('question_style', 'unknown') for m in meta_list])
    diff_dist = Counter([m.get('difficulty', 'unknown') for m in meta_list])
    
    # Output report
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    
    report = []
    report.append("════════════════════════════════════════════════════════════════")
    report.append("📊 FINAL DATASET STATISTICS")
    report.append("════════════════════════════════════════════════════════════════")
    report.append("")
    report.append(f"✅ Total Samples: {len(samples)}")
    report.append("")
    
    # Question Type
    report.append("📌 Question Type Distribution:")
    for k in sorted(qtype_dist.keys()):
        v = qtype_dist[k]
        pct = v * 100 // len(samples)
        bar = "█" * (pct // 5) + "░" * ((100 - pct) // 5)
        report.append(f"  • {k:25s}: {v:3d} ({pct:3d}%) {bar}")
    
    report.append("")
    
    # Question Style
    report.append("🎨 Question Style Distribution:")
    for k in sorted(qstyle_dist.keys()):
        v = qstyle_dist[k]
        pct = v * 100 // len(samples)
        bar = "█" * (pct // 5) + "░" * ((100 - pct) // 5)
        report.append(f"  • {k:25s}: {v:3d} ({pct:3d}%) {bar}")
    
    report.append("")
    
    # Difficulty
    report.append("⚠️  Difficulty Distribution:")
    for k in sorted(diff_dist.keys()):
        v = diff_dist[k]
        pct = v * 100 // len(samples)
        bar = "█" * (pct // 5) + "░" * ((100 - pct) // 5)
        report.append(f"  • {k:25s}: {v:3d} ({pct:3d}%) {bar}")
    
    report.append("")
    report.append("════════════════════════════════════════════════════════════════")
    report.append("")
    
    # Summary
    single_hop = len([s for s in samples if 'multi-hop' not in (s.get('meta',{}) or {}).get('question_type', '')])
    multi_hop = len(samples) - single_hop
    
    report.append(f"📝 Summary:")
    report.append(f"  • Single-hop:  {single_hop} ({single_hop*100//len(samples)}%)")
    report.append(f"  • Multi-hop:   {multi_hop} ({multi_hop*100//len(samples)}%)")
    if multi_hop > 0:
        abstract = qtype_dist.get('multi-hop-abstract', 0)
        specific = qtype_dist.get('multi-hop-specific', 0)
        report.append(f"    - Abstract:  {abstract} ({abstract*100//multi_hop}%)")
        report.append(f"    - Specific:  {specific} ({specific*100//multi_hop}%)")
    
    report.append("")
    
    # Files
    report.append("📂 Output Files:")
    report.append(f"  • Final dataset: gold_dataset_final.jsonl ({len(samples)} samples)")
    report.append(f"  • Stats: {args.output}")
    
    report_text = '\n'.join(report)
    
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(report_text)
    
    print(report_text)


if __name__ == "__main__":
    main()

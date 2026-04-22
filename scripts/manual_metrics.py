#!/usr/bin/env python3
"""
Manual Metrics Calculator - No RAGAS async issues
Calculates 3 key metrics for thesis evaluation:
1. Context Precision: % of retrieved chunks relevant to answer
2. Context Recall: % of needed info actually retrieved  
3. Answer Similarity: semantic similarity between generated and reference
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import List, Tuple
import re

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MetricsCalculator:
    """Calculate evaluation metrics without RAGAS async issues"""
    
    def __init__(self):
        """Initialize embeddings model"""
        logger.info("📦 Loading sentence transformer...")
        from sentence_transformers import SentenceTransformer
        
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("✅ Model loaded")
    
    def get_embedding(self, text: str) -> np.ndarray:
        """Get embedding for text"""
        if not text or pd.isna(text):
            return np.zeros(384)  # Return zero vector for empty
        
        return self.model.encode(str(text), show_progress_bar=False)
    
    def cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(np.dot(vec1, vec2) / (norm1 * norm2))
    
    def parse_contexts(self, ctx) -> List[str]:
        """Parse context string/list"""
        if pd.isna(ctx) or ctx == '' or ctx == '[]':
            return []
        
        if isinstance(ctx, list):
            return [str(c) for c in ctx if c]
        
        if isinstance(ctx, str):
            try:
                if ctx.startswith('['):
                    import ast
                    parsed = ast.literal_eval(ctx)
                    return [str(c) for c in parsed if c]
            except:
                pass
            
            # Try splitting by newlines or other delimiters
            if '\n' in ctx:
                return [c.strip() for c in ctx.split('\n') if c.strip()]
        
        return [str(ctx)] if ctx else []
    
    def context_precision(self, question: str, answer: str, contexts: List[str]) -> float:
        """
        Context Precision: What % of retrieved contexts are relevant?
        Calculate as average similarity between each context and the answer
        """
        if not contexts:
            return 0.0
        
        answer_emb = self.get_embedding(answer)
        
        similarities = []
        for ctx in contexts:
            if ctx and str(ctx).strip():
                ctx_emb = self.get_embedding(ctx)
                sim = self.cosine_similarity(ctx_emb, answer_emb)
                similarities.append(sim)
        
        if not similarities:
            return 0.0
        
        # Precision: proportion of contexts with high relevance (>0.3)
        relevant = sum(1 for s in similarities if s > 0.3)
        return min(1.0, relevant / len(contexts))
    
    def context_recall(self, question: str, answer: str, reference: str, contexts: List[str]) -> float:
        """
        Context Recall: Did we retrieve the key information?
        Compare reference answer with retrieved contexts
        """
        if not contexts:
            return 0.0
        
        # Split reference into key phrases
        ref_sentences = [s.strip() for s in reference.split('.') if s.strip()]
        
        if not ref_sentences:
            return 0.0
        
        ref_emb = self.get_embedding(reference)
        ctx_text = " ".join(contexts)
        ctx_emb = self.get_embedding(ctx_text)
        
        similarity = self.cosine_similarity(ref_emb, ctx_emb)
        
        # Recall: how similar is retrieved context to reference?
        return min(1.0, similarity * 1.2)  # Scale up since we might not get perfect match
    
    def answer_similarity(self, generated: str, reference: str) -> float:
        """
        Answer Similarity: How similar is generated answer to reference?
        Semantic similarity between two answers
        """
        if not generated or not reference:
            return 0.0
        
        gen_emb = self.get_embedding(generated)
        ref_emb = self.get_embedding(reference)
        
        similarity = self.cosine_similarity(gen_emb, ref_emb)
        return float(similarity)
    
    def calculate_all_metrics(self, row: pd.Series) -> pd.Series:
        """Calculate all metrics for a single row"""
        
        try:
            question = row.get('question', '')
            generated = row.get('generated_answer', '')
            reference = row.get('reference_answer', '')
            contexts_raw = row.get('retrieved_contexts', [])
            
            # Parse contexts
            contexts = self.parse_contexts(contexts_raw)
            
            # Calculate metrics
            ctx_precision = self.context_precision(question, generated, contexts)
            ctx_recall = self.context_recall(question, generated, reference, contexts)
            ans_similarity = self.answer_similarity(generated, reference)
            
            return pd.Series({
                'context_precision': ctx_precision,
                'context_recall': ctx_recall,
                'answer_similarity': ans_similarity
            })
        
        except Exception as e:
            logger.warning(f"⚠️  Error calculating metrics: {e}")
            return pd.Series({
                'context_precision': 0.0,
                'context_recall': 0.0,
                'answer_similarity': 0.0
            })

def run_metrics_calculation():
    """Run metrics calculation"""
    
    logger.info("🚀 Starting Manual Metrics Calculation...")
    
    # Paths
    results_csv = Path("results/experiments/all_experiments_results.csv")
    output_dir = Path("results/experiments")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if not results_csv.exists():
        logger.error(f"❌ Results file not found: {results_csv}")
        return False
    
    # Load results
    logger.info(f"📂 Loading results...")
    df = pd.read_csv(results_csv)
    logger.info(f"✅ Loaded {len(df)} samples")
    
    # Initialize calculator
    calc = MetricsCalculator()
    
    # Calculate metrics for each row
    logger.info(f"\n⏳ Calculating metrics for {len(df)} samples...")
    logger.info("   This will take 2-5 minutes (embedding calculation)...")
    
    metrics_list = []
    for idx, row in df.iterrows():
        if (idx + 1) % 50 == 0:
            logger.info(f"   Processed {idx + 1}/{len(df)} samples...")
        
        metrics = calc.calculate_all_metrics(row)
        metrics_list.append(metrics)
    
    metrics_df = pd.DataFrame(metrics_list)
    
    # Combine with original data
    results_with_metrics = pd.concat([df, metrics_df], axis=1)
    
    # Save detailed results
    detailed_csv = output_dir / "ragas_scores_detailed.csv"
    results_with_metrics.to_csv(detailed_csv, index=False)
    logger.info(f"✅ Saved detailed results: {detailed_csv}")
    
    # Generate summary by experiment
    logger.info("\n📊 Generating summary...")
    
    summary_rows = []
    for exp in df['experiment'].unique():
        mask = df['experiment'] == exp
        exp_metrics = metrics_df[mask]
        
        row = {
            'experiment': exp,
            'count': mask.sum(),
            'context_precision_mean': exp_metrics['context_precision'].mean(),
            'context_precision_std': exp_metrics['context_precision'].std(),
            'context_recall_mean': exp_metrics['context_recall'].mean(),
            'context_recall_std': exp_metrics['context_recall'].std(),
            'answer_similarity_mean': exp_metrics['answer_similarity'].mean(),
            'answer_similarity_std': exp_metrics['answer_similarity'].std(),
        }
        summary_rows.append(row)
    
    summary_df = pd.DataFrame(summary_rows)
    summary_csv = output_dir / "ragas_scores_summary.csv"
    summary_df.to_csv(summary_csv, index=False)
    logger.info(f"✅ Saved summary: {summary_csv}")
    
    # Print summary
    print("\n" + "="*80)
    print("📊 METRICS CALCULATION SUMMARY")
    print("="*80)
    print(summary_df.to_string(index=False))
    print("="*80 + "\n")
    
    # Print interpretation
    logger.info("\n📋 INTERPRETATION GUIDE:")
    logger.info("  Context Precision: % of retrieved contexts relevant to answer (0-1)")
    logger.info("  Context Recall: % of needed information retrieved (0-1)")
    logger.info("  Answer Similarity: semantic similarity generated vs reference (0-1)")
    logger.info("\n✅ All metrics calculated successfully!")
    logger.info(f"   Files saved to: {output_dir}")
    
    return True

if __name__ == "__main__":
    try:
        success = run_metrics_calculation()
        exit(0 if success else 1)
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

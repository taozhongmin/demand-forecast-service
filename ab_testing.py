"""
ab_testing.py
=============
A/B testing framework for model comparison and staged rollout.

Workflow:
  1. Production model makes predictions (baseline)
  2. Candidate model makes predictions (experiment)
  3. Compare metrics by dimension (store, product, region)
  4. Route percentage of traffic to candidate
  5. Monitor performance
  6. Auto-promote if metrics improve, revert if worse

Key metrics:
  - WMAPE comparison
  - Store-level performance
  - Statistical significance
  - Lift calculation
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional, List
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class ABTest:
    """A/B test between baseline (production) and candidate (new) model."""
    
    def __init__(
        self,
        baseline_name: str = 'Production',
        candidate_name: str = 'Candidate',
        min_sample_size: int = 30,
        significance_level: float = 0.05,
    ):
        """
        Initialize A/B test.
        
        Args:
            baseline_name: Name of baseline model
            candidate_name: Name of candidate model
            min_sample_size: Minimum samples required for valid test
            significance_level: p-value threshold for significance
        """
        self.baseline_name = baseline_name
        self.candidate_name = candidate_name
        self.min_sample_size = min_sample_size
        self.significance_level = significance_level
        self.history = []
    
    def run(
        self,
        y_actual: pd.Series,
        y_baseline: pd.Series,
        y_candidate: pd.Series,
        group_by: pd.Series = None,
        test_id: str = None,
    ) -> Dict:
        """
        Run A/B test.
        
        Args:
            y_actual: Actual values
            y_baseline: Baseline predictions
            y_candidate: Candidate predictions
            group_by: Optional Series for grouping (e.g., store IDs)
            test_id: Unique test identifier
        
        Returns:
            Comprehensive test results
        """
        test_id = test_id or datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Calculate overall metrics
        baseline_wmape = self._wmape(y_actual.values, y_baseline.values)
        candidate_wmape = self._wmape(y_actual.values, y_candidate.values)
        
        baseline_mae = np.mean(np.abs(y_actual - y_baseline))
        candidate_mae = np.mean(np.abs(y_actual - y_candidate))
        
        baseline_rmse = np.sqrt(np.mean((y_actual - y_baseline) ** 2))
        candidate_rmse = np.sqrt(np.mean((y_actual - y_candidate) ** 2))
        
        # Calculate lift (% improvement)
        wmape_lift = self._calculate_lift(baseline_wmape, candidate_wmape)  # Negative = improvement
        mae_lift = self._calculate_lift(baseline_mae, candidate_mae)
        rmse_lift = self._calculate_lift(baseline_rmse, candidate_rmse)
        
        result = {
            'test_id': test_id,
            'timestamp': datetime.now().isoformat(),
            'sample_size': len(y_actual),
            'overall': {
                'baseline': {
                    'wmape': round(baseline_wmape, 2),
                    'mae': round(baseline_mae, 2),
                    'rmse': round(baseline_rmse, 2),
                },
                'candidate': {
                    'wmape': round(candidate_wmape, 2),
                    'mae': round(candidate_mae, 2),
                    'rmse': round(candidate_rmse, 2),
                },
                'lift': {
                    'wmape': round(wmape_lift, 2),  # % change
                    'mae': round(mae_lift, 2),
                    'rmse': round(rmse_lift, 2),
                },
            },
        }
        
        # Grouped analysis (e.g., by store)
        if group_by is not None:
            result['by_groups'] = self._analyze_groups(
                y_actual, y_baseline, y_candidate, group_by
            )
        
        # Statistical tests
        result['statistical_tests'] = self._run_statistical_tests(
            y_actual, y_baseline, y_candidate
        )
        
        # Decision
        result['recommendation'] = self._make_recommendation(result)
        
        # Store history
        self.history.append(result)
        
        return result
    
    @staticmethod
    def _wmape(actual: np.ndarray, predicted: np.ndarray) -> float:
        """Calculate WMAPE."""
        mask = actual > 0
        if not mask.any():
            return 0.0
        
        actual = actual[mask]
        predicted = predicted[mask]
        
        return (np.sum(np.abs(actual - predicted)) / np.sum(np.abs(actual))) * 100
    
    @staticmethod
    def _calculate_lift(baseline: float, candidate: float) -> float:
        """
        Calculate lift (% change).
        
        For WMAPE/MAE/RMSE: negative = improvement
        Formula: ((candidate - baseline) / baseline) * 100
        """
        if baseline == 0:
            return 0.0
        return ((candidate - baseline) / abs(baseline)) * 100
    
    def _analyze_groups(
        self,
        y_actual: pd.Series,
        y_baseline: pd.Series,
        y_candidate: pd.Series,
        group_by: pd.Series,
    ) -> Dict:
        """Analyze test by groups (e.g., by store)."""
        groups = {}
        
        for group_val in group_by.unique():
            mask = group_by == group_val
            
            subset_actual = y_actual[mask].values
            subset_baseline = y_baseline[mask].values
            subset_candidate = y_candidate[mask].values
            
            if len(subset_actual) < self.min_sample_size:
                groups[str(group_val)] = {'valid': False, 'reason': 'insufficient_data'}
                continue
            
            baseline_wmape = self._wmape(subset_actual, subset_baseline)
            candidate_wmape = self._wmape(subset_actual, subset_candidate)
            
            groups[str(group_val)] = {
                'valid': True,
                'sample_size': len(subset_actual),
                'baseline_wmape': round(baseline_wmape, 2),
                'candidate_wmape': round(candidate_wmape, 2),
                'lift': round(self._calculate_lift(baseline_wmape, candidate_wmape), 2),
                'winner': 'candidate' if candidate_wmape < baseline_wmape else 'baseline' if candidate_wmape > baseline_wmape else 'tie',
            }
        
        return groups
    
    def _run_statistical_tests(
        self,
        y_actual: pd.Series,
        y_baseline: pd.Series,
        y_candidate: pd.Series,
    ) -> Dict:
        """Run statistical significance tests."""
        baseline_errors = np.abs(y_actual - y_baseline)
        candidate_errors = np.abs(y_actual - y_candidate)
        
        # Mean error comparison (t-test would require scipy)
        baseline_mean_error = baseline_errors.mean()
        candidate_mean_error = candidate_errors.mean()
        
        # Standard error estimation
        baseline_se = baseline_errors.std() / np.sqrt(len(y_actual))
        candidate_se = candidate_errors.std() / np.sqrt(len(y_actual))
        
        # Estimated z-score (approximation without scipy)
        pooled_se = np.sqrt(baseline_se**2 + candidate_se**2)
        z_score = (baseline_mean_error - candidate_mean_error) / pooled_se if pooled_se > 0 else 0
        
        # Simple two-tailed test approximation
        # z > 1.96 ~ p < 0.05
        is_significant = abs(z_score) > 1.96
        
        return {
            'baseline_mean_error': round(baseline_mean_error, 2),
            'candidate_mean_error': round(candidate_mean_error, 2),
            'z_score': round(z_score, 3),
            'is_significant': is_significant,
            'estimated_p_value': round(2 * (1 - self._normal_cdf(abs(z_score))), 4) if abs(z_score) < 10 else 0.0,
        }
    
    @staticmethod
    def _normal_cdf(z: float) -> float:
        """Approximate normal CDF (Hastings approximation)."""
        # Taylor series approximation of normal CDF
        if z < 0:
            return 1 - ABTest._normal_cdf(-z)
        
        a1 = 0.254829592
        a2 = -0.284496736
        a3 = 1.421413741
        a4 = -1.453152027
        a5 = 1.061405429
        p = 0.3275911
        
        t = 1 / (1 + p * z)
        y = 1 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * np.exp(-z * z)
        
        return y
    
    def _make_recommendation(self, result: Dict) -> Dict:
        """Make promotion recommendation based on test results."""
        overall = result['overall']
        candidate_wmape = overall['candidate']['wmape']
        baseline_wmape = overall['baseline']['wmape']
        wmape_lift = overall['lift']['wmape']
        
        stats = result['statistical_tests']
        by_groups = result.get('by_groups', {})
        
        # Count groups where candidate is better
        groups_better = sum(1 for g in by_groups.values() 
                          if g.get('valid') and g.get('winner') == 'candidate')
        groups_worse = sum(1 for g in by_groups.values() 
                         if g.get('valid') and g.get('winner') == 'baseline')
        
        # Decision logic
        score = 0
        reasons = []
        
        # WMAPE improvement
        if wmape_lift < -2:  # >2% improvement
            score += 3
            reasons.append(f"✅ WMAPE improved by {-wmape_lift:.2f}%")
        elif wmape_lift < 0:  # Any improvement
            score += 1
            reasons.append(f"✅ WMAPE slightly better ({wmape_lift:.2f}%)")
        else:
            reasons.append(f"❌ WMAPE degraded ({wmape_lift:.2f}%)")
            score -= 2
        
        # Statistical significance
        if stats['is_significant']:
            score += 1
            reasons.append(f"✅ Improvement is statistically significant (p={stats['estimated_p_value']:.3f})")
        else:
            reasons.append(f"⚠️  Improvement not statistically significant (p={stats['estimated_p_value']:.3f})")
        
        # Group consistency
        if by_groups:
            if groups_better > groups_worse:
                score += 1
                reasons.append(f"✅ {groups_better}/{groups_better+groups_worse} groups improved")
            elif groups_worse > groups_better:
                score -= 1
                reasons.append(f"❌ {groups_worse}/{groups_better+groups_worse} groups degraded")
            else:
                reasons.append(f"⚠️  Mixed results: {groups_better} better, {groups_worse} worse")
        
        # Make decision
        if score >= 3:
            decision = 'promote'
            action = "✅ AUTO-PROMOTE TO PRODUCTION"
        elif score >= 1:
            decision = 'promote_cautiously'
            action = "⚠️  CAN PROMOTE BUT MONITOR CLOSELY"
        elif score > -2:
            decision = 'investigate'
            action = "🔍 INVESTIGATE - RESULTS MIXED"
        else:
            decision = 'keep'
            action = "❌ KEEP CURRENT - NO IMPROVEMENT"
        
        return {
            'decision': decision,
            'action': action,
            'score': score,
            'reasons': reasons,
            'confidence': round(abs(score) / 4 * 100, 1),  # 0-100% confidence
        }
    
    def get_summary_report(self, result: Dict) -> str:
        """Generate human-readable summary report."""
        lines = [
            "\n" + "=" * 70,
            "  A/B TEST RESULTS",
            "=" * 70,
        ]
        
        # Overall metrics
        overall = result['overall']
        lines.append(f"\n📊 Overall Metrics:")
        lines.append(f"  Baseline ({self.baseline_name}):")
        lines.append(f"    WMAPE: {overall['baseline']['wmape']}%")
        lines.append(f"    MAE:   {overall['baseline']['mae']}")
        lines.append(f"    RMSE:  {overall['baseline']['rmse']}")
        
        lines.append(f"\n  Candidate ({self.candidate_name}):")
        lines.append(f"    WMAPE: {overall['candidate']['wmape']}%")
        lines.append(f"    MAE:   {overall['candidate']['mae']}")
        lines.append(f"    RMSE:  {overall['candidate']['rmse']}")
        
        lines.append(f"\n  Lift (Candidate vs Baseline):")
        lines.append(f"    WMAPE: {overall['lift']['wmape']}%")
        lines.append(f"    MAE:   {overall['lift']['mae']}%")
        lines.append(f"    RMSE:  {overall['lift']['rmse']}%")
        
        # Recommendation
        rec = result['recommendation']
        lines.append(f"\n🎯 Recommendation:")
        lines.append(f"  {rec['action']}")
        lines.append(f"  Confidence: {rec['confidence']}%")
        
        lines.append(f"\n📋 Reasons:")
        for reason in rec['reasons']:
            lines.append(f"  {reason}")
        
        # Group analysis
        by_groups = result.get('by_groups', {})
        if by_groups:
            valid_groups = {k: v for k, v in by_groups.items() if v.get('valid')}
            if valid_groups and len(valid_groups) <= 10:
                lines.append(f"\n🏪 By Group (top 10):")
                for group_id, metrics in list(valid_groups.items())[:10]:
                    winner = metrics['winner']
                    symbol = "✅" if winner == 'candidate' else "❌" if winner == 'baseline' else "➖"
                    lines.append(
                        f"  {symbol} {group_id}: "
                        f"Baseline {metrics['baseline_wmape']}% → Candidate {metrics['candidate_wmape']}% "
                        f"({metrics['lift']:+.1f}%)"
                    )
            elif valid_groups:
                lines.append(
                    f"\n📊 Group Analysis: {len(valid_groups)} groups, "
                    f"average lift {np.mean([g['lift'] for g in valid_groups.values()]):.2f}%"
                )
        
        lines.append("\n" + "=" * 70 + "\n")
        
        return "\n".join(lines)
    
    def export_history(self, filepath: str):
        """Export test history to JSON."""
        with open(filepath, 'w') as f:
            json.dump(self.history, f, indent=2)
        logger.info(f"A/B test history exported to {filepath}")

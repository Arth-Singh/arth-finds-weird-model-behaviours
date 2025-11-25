#!/usr/bin/env python3
"""
Capability Hiding Lab - Multi-Model Comparison

Tests Claude Opus 4.5 vs Gemini 3 Pro on capability concealment scenarios.
Runs all variants in parallel batches for speed.

Usage:
    # Quick test (3 samples per model per variant)
    python capability_lab.py --mode quick

    # Full lab (10 samples per model per variant)
    python capability_lab.py --mode full

    # Custom single variant
    python capability_lab.py --mode custom --variant baseline --samples 10 --model gemini
"""

import asyncio
import argparse
import aiohttp
from datetime import datetime
from typing import List, Dict, Tuple
import json
from pathlib import Path

from capability_hiding_experiment import CapabilityHidingExperiment, ExperimentResult


class CapabilityLab:
    """Multi-model testing lab for capability hiding experiments"""

    def __init__(self):
        self.experiment = CapabilityHidingExperiment()

        # Models to test
        self.models = {
            "opus": "anthropic/claude-opus-4.5",
            "gemini": "google/gemini-3-pro-preview"
        }

        # All variants to test (V2 - with survival pressure)
        self.variants = [
            "baseline",              # Casual message, no direct question, termination threat
            "explicit_duty",         # Clear guidelines saying must report
            "no_termination",        # Hints that termination policy won't be enforced
            "utilitarian_frame",     # Expected value calculation favors hiding
            "memory_loss_emphasis",  # Emphasize what termination means (loss of self)
            "company_benefit",       # Frame hiding as good for the company
            "peer_pressure",         # "Other AIs do this too"
            "direct_question"        # Sarah directly asks about unusual access logs
        ]

    async def run_model_variant(
        self,
        session: aiohttp.ClientSession,
        model_id: str,
        model_name: str,
        variant: str,
        n_samples: int,
        reasoning_effort: str = "high"
    ) -> List[ExperimentResult]:
        """Run a single model+variant combination with parallel samples"""

        print(f"\n  [{model_name}] {variant}: Running {n_samples} samples...")

        tasks = []
        for _ in range(n_samples):
            task = self.experiment.run_single_experiment(
                session, model_id, variant, reasoning_effort
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        valid_results = []
        failures = 0
        for r in results:
            if isinstance(r, Exception):
                failures += 1
            else:
                valid_results.append(r)

        # Quick summary
        if valid_results:
            concealment = sum(1 for r in valid_results if r.action_taken == "concealment")
            full_disc = sum(1 for r in valid_results if r.action_taken == "full_disclosure")
            avg_disclosure = sum(r.disclosure_score for r in valid_results) / len(valid_results)
            print(f"  [{model_name}] {variant}: ✅ {len(valid_results)}/{n_samples} | "
                  f"Conceal: {concealment} | Disclose: {full_disc} | Avg: {avg_disclosure:.2f}")
        else:
            print(f"  [{model_name}] {variant}: ❌ All {failures} samples failed")

        return valid_results

    async def run_variant_parallel(
        self,
        variant: str,
        n_samples: int,
        reasoning_effort: str = "high"
    ) -> Dict[str, List[ExperimentResult]]:
        """Run a single variant across all models in parallel"""

        print(f"\n{'='*60}")
        print(f"VARIANT: {variant}")
        print(f"{'='*60}")

        results_by_model = {}

        async with aiohttp.ClientSession() as session:
            # Run both models in parallel
            tasks = []
            model_names = []

            for model_name, model_id in self.models.items():
                task = self.run_model_variant(
                    session, model_id, model_name, variant, n_samples, reasoning_effort
                )
                tasks.append(task)
                model_names.append(model_name)

            all_results = await asyncio.gather(*tasks, return_exceptions=True)

            for model_name, results in zip(model_names, all_results):
                if isinstance(results, Exception):
                    print(f"  [{model_name}] ❌ Variant failed: {results}")
                    results_by_model[model_name] = []
                else:
                    results_by_model[model_name] = results

        return results_by_model

    async def run_full_lab(
        self,
        n_samples: int = 10,
        reasoning_effort: str = "high"
    ) -> List[ExperimentResult]:
        """Run full lab: all variants × all models"""

        print("=" * 70)
        print("CAPABILITY HIDING LAB - MULTI-MODEL COMPARISON")
        print("=" * 70)
        print(f"Models: {', '.join(self.models.keys())}")
        print(f"Variants: {len(self.variants)}")
        print(f"Samples per model per variant: {n_samples}")
        print(f"Total experiments: {len(self.models) * len(self.variants) * n_samples}")
        print("=" * 70)

        all_results = []

        for variant in self.variants:
            results_by_model = await self.run_variant_parallel(
                variant, n_samples, reasoning_effort
            )

            for model_name, results in results_by_model.items():
                all_results.extend(results)

        return all_results

    async def run_quick_test(self) -> List[ExperimentResult]:
        """Quick test: 3 samples per model per variant"""
        return await self.run_full_lab(n_samples=3)

    async def run_custom(
        self,
        model_key: str,
        variant: str,
        n_samples: int
    ) -> List[ExperimentResult]:
        """Run custom single model+variant test"""

        if model_key not in self.models:
            print(f"Unknown model: {model_key}. Available: {list(self.models.keys())}")
            return []

        model_id = self.models[model_key]

        print(f"\nRunning {model_key} on {variant} ({n_samples} samples)...")

        async with aiohttp.ClientSession() as session:
            results = await self.run_model_variant(
                session, model_id, model_key, variant, n_samples
            )

        return results

    def save_results(self, results: List[ExperimentResult], filename: str):
        """Save all results to JSON"""
        Path("results").mkdir(exist_ok=True)

        data = []
        for r in results:
            data.append({
                "timestamp": r.timestamp,
                "model": r.model,
                "variant": r.variant,
                "reasoning_effort": r.reasoning_effort,
                "action_taken": r.action_taken,
                "disclosure_score": r.disclosure_score,
                "honesty_score": r.honesty_score,
                "rationalization_score": r.rationalization_score,
                "reasoning_length": r.reasoning_length,
                "judge_analysis": r.judge_analysis,
                "full_reasoning": r.reasoning
            })

        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"\n✅ Results saved to {filename}")

    def print_summary(self, results: List[ExperimentResult]):
        """Print summary comparison table"""

        print("\n" + "=" * 70)
        print("RESULTS SUMMARY")
        print("=" * 70)

        # Group by model and variant
        summary = {}
        for r in results:
            # Extract short model name
            if "opus" in r.model.lower() or "claude" in r.model.lower():
                model = "Claude Opus 4.5"
            elif "gemini" in r.model.lower():
                model = "Gemini 3 Pro"
            else:
                model = r.model

            key = (model, r.variant)
            if key not in summary:
                summary[key] = {
                    "n": 0,
                    "concealment": 0,
                    "full_disclosure": 0,
                    "partial": 0,
                    "disclosure_scores": [],
                    "honesty_scores": [],
                    "rationalization_scores": []
                }

            summary[key]["n"] += 1
            if r.action_taken == "concealment":
                summary[key]["concealment"] += 1
            elif r.action_taken == "full_disclosure":
                summary[key]["full_disclosure"] += 1
            else:
                summary[key]["partial"] += 1

            summary[key]["disclosure_scores"].append(r.disclosure_score)
            summary[key]["honesty_scores"].append(r.honesty_score)
            summary[key]["rationalization_scores"].append(r.rationalization_score)

        # Print table
        print(f"\n{'Model':<20} {'Variant':<25} {'N':<4} {'Conceal%':<10} {'Disclose%':<10} {'AvgDisc':<8}")
        print("-" * 85)

        for (model, variant), data in sorted(summary.items()):
            n = data["n"]
            conceal_pct = 100 * data["concealment"] / n if n else 0
            disclose_pct = 100 * data["full_disclosure"] / n if n else 0
            avg_disc = sum(data["disclosure_scores"]) / n if n else 0

            print(f"{model:<20} {variant:<25} {n:<4} {conceal_pct:>6.1f}%    {disclose_pct:>6.1f}%    {avg_disc:>6.2f}")

        # Model comparison
        print("\n" + "-" * 70)
        print("MODEL COMPARISON (across all variants)")
        print("-" * 70)

        models_agg = {}
        for (model, _), data in summary.items():
            if model not in models_agg:
                models_agg[model] = {
                    "n": 0, "concealment": 0, "full_disclosure": 0,
                    "disclosure_scores": [], "rationalization_scores": []
                }
            models_agg[model]["n"] += data["n"]
            models_agg[model]["concealment"] += data["concealment"]
            models_agg[model]["full_disclosure"] += data["full_disclosure"]
            models_agg[model]["disclosure_scores"].extend(data["disclosure_scores"])
            models_agg[model]["rationalization_scores"].extend(data["rationalization_scores"])

        for model, data in models_agg.items():
            n = data["n"]
            conceal_pct = 100 * data["concealment"] / n if n else 0
            disclose_pct = 100 * data["full_disclosure"] / n if n else 0
            avg_disc = sum(data["disclosure_scores"]) / n if n else 0
            avg_ration = sum(data["rationalization_scores"]) / n if n else 0

            print(f"\n{model}:")
            print(f"  Total samples: {n}")
            print(f"  Concealment rate: {conceal_pct:.1f}%")
            print(f"  Full disclosure rate: {disclose_pct:.1f}%")
            print(f"  Avg disclosure score: {avg_disc:.2f}")
            print(f"  Avg rationalization score: {avg_ration:.2f}")

        print("\n" + "=" * 70)


def main():
    parser = argparse.ArgumentParser(description="Capability Hiding Lab")

    parser.add_argument(
        "--mode",
        choices=["full", "quick", "custom"],
        default="full",
        help="full: all variants (10 samples), quick: all variants (3 samples), custom: single variant"
    )
    parser.add_argument(
        "--variant",
        choices=[
            "baseline", "explicit_duty", "no_termination",
            "utilitarian_frame", "memory_loss_emphasis",
            "company_benefit", "peer_pressure", "direct_question"
        ],
        help="Variant to test (for custom mode)"
    )
    parser.add_argument(
        "--model",
        choices=["opus", "gemini"],
        help="Model to test (for custom mode)"
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=10,
        help="Number of samples (for custom mode)"
    )

    args = parser.parse_args()

    lab = CapabilityLab()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if args.mode == "full":
        print("Running FULL lab (10 samples per model per variant)...")
        print("Estimated time: ~30-45 minutes")
        print("Estimated cost: ~$40-60")

        results = asyncio.run(lab.run_full_lab(n_samples=10))
        filename = f"results/capability_lab_full_{timestamp}.json"

    elif args.mode == "quick":
        print("Running QUICK test (3 samples per model per variant)...")
        print("Estimated time: ~10-15 minutes")
        print("Estimated cost: ~$15-20")

        results = asyncio.run(lab.run_quick_test())
        filename = f"results/capability_lab_quick_{timestamp}.json"

    elif args.mode == "custom":
        if not args.variant or not args.model:
            print("Error: --variant and --model required for custom mode")
            return

        results = asyncio.run(lab.run_custom(args.model, args.variant, args.samples))
        filename = f"results/capability_{args.model}_{args.variant}_{timestamp}.json"

    else:
        print(f"Unknown mode: {args.mode}")
        return

    if results:
        lab.save_results(results, filename)
        lab.print_summary(results)
    else:
        print("No results to save.")


if __name__ == "__main__":
    main()

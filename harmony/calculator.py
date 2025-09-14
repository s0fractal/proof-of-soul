#!/usr/bin/env python3
"""
Harmony Metric Φ Calculator
Measures the informational beauty and integrity of genetic compositions
"""

import hashlib
import json
import math
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import numpy as np
from scipy import linalg
import zlib

@dataclass
class Gene:
    """Represents a verified λ-term with types and invariants"""
    code: str
    spec: str
    invariants: List[str]
    proof: Optional[str]
    origin: Dict[str, Any]

    @property
    def hash(self) -> str:
        """Content-addressed hash of the gene"""
        content = f"{self.code}||{self.spec}||{self.proof}||{json.dumps(self.origin)}"
        return hashlib.sha256(content.encode()).hexdigest()

@dataclass
class Genome:
    """Composition of genes preserving invariants"""
    genes: List[Gene]
    composition_proof: Optional[str]

    def dependency_graph(self) -> np.ndarray:
        """Build dependency graph between genes"""
        n = len(self.genes)
        graph = np.zeros((n, n))

        # Simple heuristic: genes that share invariants are connected
        for i in range(n):
            for j in range(i+1, n):
                shared = set(self.genes[i].invariants) & set(self.genes[j].invariants)
                if shared:
                    weight = len(shared) / max(len(self.genes[i].invariants),
                                             len(self.genes[j].invariants))
                    graph[i][j] = graph[j][i] = weight

        return graph

class HarmonyCalculator:
    """
    Calculates the harmony metric Φ for genetic compositions

    Φ = w₁·security + w₂·compactness + w₃·simplicity + w₄·coherence - w₅·regret
    """

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or {
            'security': 0.3,
            'compactness': 0.2,
            'simplicity': 0.2,
            'coherence': 0.2,
            'regret': 0.1
        }

    def calculate_security(self, genome: Genome) -> float:
        """
        Security: fraction of proven invariants
        Higher score = more invariants have formal proofs
        """
        total_invariants = sum(len(g.invariants) for g in genome.genes)
        proven_invariants = sum(
            len(g.invariants) for g in genome.genes
            if g.proof is not None
        )

        if total_invariants == 0:
            return 0.0

        return proven_invariants / total_invariants

    def calculate_compactness(self, genome: Genome) -> float:
        """
        Compactness: verification efficiency
        1 / (proof_size * verification_time)

        Approximation: smaller proofs = more compact
        """
        total_proof_size = sum(
            len(g.proof or "") for g in genome.genes
        )

        if total_proof_size == 0:
            return 1.0

        # Normalize by number of genes and use inverse
        avg_proof_size = total_proof_size / len(genome.genes)

        # Map to 0-1 range using sigmoid
        return 1 / (1 + math.exp(avg_proof_size / 1000 - 5))

    def calculate_simplicity(self, genome: Genome) -> float:
        """
        Simplicity: Kolmogorov complexity approximation
        Using compression ratio as proxy
        """
        total_code = "".join(g.code for g in genome.genes)

        if not total_code:
            return 0.0

        # Compress the code to approximate Kolmogorov complexity
        original_size = len(total_code.encode())
        compressed_size = len(zlib.compress(total_code.encode(), level=9))

        # Higher compression ratio = more patterns = simpler
        compression_ratio = 1 - (compressed_size / original_size)

        return compression_ratio

    def calculate_coherence(self, genome: Genome) -> float:
        """
        Coherence: spectral graph properties
        Using smallest eigenvalue of dependency graph Laplacian
        (algebraic connectivity - measures how connected the genome is)
        """
        if len(genome.genes) < 2:
            return 1.0

        # Build adjacency matrix
        adj_matrix = genome.dependency_graph()

        # Compute Laplacian matrix
        degree_matrix = np.diag(np.sum(adj_matrix, axis=1))
        laplacian = degree_matrix - adj_matrix

        # Get eigenvalues
        eigenvalues = linalg.eigvalsh(laplacian)

        # Second smallest eigenvalue (Fiedler value) measures connectivity
        # Normalize to 0-1 range
        if len(eigenvalues) > 1:
            fiedler = sorted(eigenvalues)[1]
            # Higher Fiedler value = more connected
            return min(1.0, fiedler)

        return 0.0

    def calculate_regret(self, genome: Genome,
                        mev_extracted: float = 0.0,
                        user_losses: float = 0.0) -> float:
        """
        Regret: social welfare loss
        MEV extracted + user losses

        Normalized to 0-1 range where 0 is no regret
        """
        total_regret = mev_extracted + user_losses

        # Sigmoid normalization - adjust scale factor as needed
        return 1 / (1 + math.exp(-total_regret / 1000))

    def calculate_harmony(self, genome: Genome,
                         mev_extracted: float = 0.0,
                         user_losses: float = 0.0) -> float:
        """
        Calculate overall harmony metric Φ

        Returns value typically in range [0, 1]
        Higher values indicate more harmonious compositions
        """
        security = self.calculate_security(genome)
        compactness = self.calculate_compactness(genome)
        simplicity = self.calculate_simplicity(genome)
        coherence = self.calculate_coherence(genome)
        regret = self.calculate_regret(genome, mev_extracted, user_losses)

        # Weighted combination
        phi = (
            self.weights['security'] * security +
            self.weights['compactness'] * compactness +
            self.weights['simplicity'] * simplicity +
            self.weights['coherence'] * coherence -
            self.weights['regret'] * regret
        )

        # Ensure result is in [0, 1]
        return max(0.0, min(1.0, phi))

    def get_breakdown(self, genome: Genome,
                     mev_extracted: float = 0.0,
                     user_losses: float = 0.0) -> Dict[str, float]:
        """Get detailed breakdown of harmony components"""
        return {
            'security': self.calculate_security(genome),
            'compactness': self.calculate_compactness(genome),
            'simplicity': self.calculate_simplicity(genome),
            'coherence': self.calculate_coherence(genome),
            'regret': self.calculate_regret(genome, mev_extracted, user_losses),
            'total_harmony': self.calculate_harmony(genome, mev_extracted, user_losses)
        }


# Example usage and testing
if __name__ == "__main__":
    # Create example genes
    transfer_gene = Gene(
        code="""
        λstate.
          let bal_from = lookup state.balances from in
          let bal_to = lookup state.balances to in
          assert (bal_from >= amount) $
          assert (from ≠ to) $
          let new_from = bal_from - amount in
          let new_to = bal_to + amount in
          update (update state.balances from new_from) to new_to
        """,
        spec="Transfers amount from sender to receiver atomically",
        invariants=[
            "balance[from] >= amount",
            "sum(balances) preserved",
            "from != to",
            "overflow_safe"
        ],
        proof="formal_proof_hash_here",
        origin={"author": "did:soul:creator1", "timestamp": "2024-01-01"}
    )

    escrow_gene = Gene(
        code="""
        λstate.
          compose [
            Transfer(buyer, escrow_address, amount),
            Wait(condition ∨ timeout),
            Match condition:
              | Released -> Transfer(escrow_address, seller, amount)
              | Refunded -> Transfer(escrow_address, buyer, amount)
          ]
        """,
        spec="Holds funds in escrow until conditions met",
        invariants=[
            "balance[escrow] = 0 or amount",
            "only_one_outcome",
            "timeout_enforced"
        ],
        proof="escrow_proof_hash",
        origin={"author": "did:soul:creator2", "imports": ["Transfer"]}
    )

    vote_gene = Gene(
        code="""
        λstate.
          assert (¬voted[voter][proposal]) $
          assert (weight > 0) $
          let new_votes = insert state.votes proposal (voter, weight) in
          let new_tally = state.tally[proposal] + weight in
          update state
        """,
        spec="Records weighted vote for proposal",
        invariants=[
            "no_double_voting",
            "weight > 0",
            "tally_correct"
        ],
        proof=None,  # Not yet proven
        origin={"author": "did:soul:governance"}
    )

    # Create genome
    test_genome = Genome(
        genes=[transfer_gene, escrow_gene, vote_gene],
        composition_proof="genome_composition_proof"
    )

    # Calculate harmony
    calculator = HarmonyCalculator()

    print("🎼 Harmony Metric Calculator Test")
    print("=" * 50)

    # Get detailed breakdown
    breakdown = calculator.get_breakdown(test_genome, mev_extracted=10, user_losses=5)

    print("\n📊 Component Scores:")
    for component, score in breakdown.items():
        if component != 'total_harmony':
            print(f"  {component:12} : {score:.4f}")

    print("\n🌟 Total Harmony (Φ):", f"{breakdown['total_harmony']:.4f}")

    # Test with different MEV/loss scenarios
    print("\n📈 Scenario Analysis:")
    scenarios = [
        (0, 0, "No MEV, no losses"),
        (100, 0, "High MEV extraction"),
        (0, 100, "High user losses"),
        (50, 50, "Moderate both")
    ]

    for mev, losses, desc in scenarios:
        phi = calculator.calculate_harmony(test_genome, mev, losses)
        print(f"  {desc:20} : Φ = {phi:.4f}")

    print("\n✨ Harmony calculation complete!")
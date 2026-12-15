"""The generation package: collectors, ingestion, features, training, scoring and drafting.

It imports nothing from evaluation except the returns library (INV-024; E-02).
Sprint SP-01 (story ST-101) built the skeleton. The first behaviour is the
recommender's rung 0 scoring core: `features.ranking` and `scoring`. It was built
ahead of the dl-code preconditions, on the owner's assignment, while ADR-0022 is Proposed.
"""

__version__ = "0.0.0"

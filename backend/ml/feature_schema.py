# Frozen feature schema for MutXplorer
# Created during Phase 2 Training Pipeline.
# DO NOT MODIFY without triggering a full re-train.

CODING_FEATURES = [
    'quality_score',
    'allele_frequency',
    'is_synonymous',
    'is_missense',
    'is_nonsense',
    'in_protein_domain',
    'sift_score',
    'polyphen_score',
    'conservation_score'
]

NON_CODING_FEATURES = [
    'quality_score',
    'allele_frequency',
    'gc_content',
    'kmer_1', 'kmer_2', 'kmer_3', # Frequencies of specific k-mers (simplified for schema)
    'in_enhancer',
    'tfbs_disrupted',
    'conservation_score'
]

# For this implementation, we will use a unified feature vector where missing features are 0.
# This allows a single model to handle both, or we can train two models.
# The User requested a "Hybrid Ensemble", which usually implies model architecture (RF+XGB), 
# but a single feature space is easier to manage if we zero-pad.
# However, for rigorous science, splitting models by region logic is better.
# To keep it simple and robust per instructions:
# We will define a SUPERSET of features.

ALL_FEATURES = list(set(CODING_FEATURES + NON_CODING_FEATURES))
ALL_FEATURES.sort()

def get_feature_names():
    return ALL_FEATURES

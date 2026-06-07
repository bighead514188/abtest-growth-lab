"""User assignment module for A/B experiment group allocation.

Handles single-layer assignment (one experiment per user) and orthogonal
multi-layer assignment (users participate in multiple experiments simultaneously
via independent hash namespaces).
"""
from app.services.hash_algos import assign_group_by_hash, assign_group_multi_layer


def stable_bucket(user_id: str, experiment_id: str, bucket_num: int = 10000,
                  algorithm: str = "md5") -> int:
    """Map a user-experiment pair to a stable bucket index.

    Deterministic: same (user_id, experiment_id, algorithm) always yields
    the same bucket, ensuring consistent group assignment.

    Args:
        user_id: Unique user identifier.
        experiment_id: Experiment identifier used as hash namespace.
        bucket_num: Total number of hash buckets (default 10000).
        algorithm: Hash algorithm (md5, sha1, jdb, murmur).

    Returns:
        Bucket index in [0, bucket_num).
    """
    from app.services.hash_algos import md5_hash, sha1_hash, jdb_hash, murmur_hash
    algos = {"md5": md5_hash, "sha1": sha1_hash, "jdb": jdb_hash, "murmur": murmur_hash}
    hash_func = algos.get(algorithm, md5_hash)
    h = hash_func(user_id, experiment_id)
    return h % bucket_num


def assign_group(user_id: str, experiment_id: str, treatment_ratio: float,
                 algorithm: str = "md5") -> str:
    """Assign a single user to control or treatment group.

    Uses hash-based bucketing: users whose hash bucket falls below
    treatment_ratio * bucket_num are assigned to treatment.

    Returns:
        "treatment" or "control".
    """
    return assign_group_by_hash(user_id, experiment_id, treatment_ratio, algorithm)


def assign_group_orthogonal(user_id: str, experiments: list[dict],
                             algorithm: str = "md5") -> dict[str, str]:
    """Assign a user across multiple experiments using orthogonal layering.

    Each experiment uses its layer_id as namespace, ensuring that assignments
    are independent — participation in one experiment does not bias
    participation in another.

    Returns:
        Dict mapping experiment_id -> group assignment.
    """
    return assign_group_multi_layer(user_id, experiments, algorithm)

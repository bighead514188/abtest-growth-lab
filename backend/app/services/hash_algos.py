"""Hash algorithms for deterministic user-to-group assignment.

Provides MD5, SHA1, JDB (Java hashCode derivative), and MurmurHash3 (32-bit)
implementations. Each algorithm maps (user_id, namespace) to a stable integer
hash, which is then bucketed for control/treatment assignment.

Supports single-layer (one experiment per user) and orthogonal multi-layer
(one user in multiple experiments simultaneously) assignment modes.
"""
import hashlib
import struct


def md5_hash(user_id: str, namespace: str) -> int:
    """MD5-based hash (default algorithm)."""
    raw = f"{user_id}_{namespace}".encode("utf-8")
    return int(hashlib.md5(raw).hexdigest(), 16)


def sha1_hash(user_id: str, namespace: str) -> int:
    """SHA-1 based hash."""
    raw = f"{user_id}_{namespace}".encode("utf-8")
    return int(hashlib.sha1(raw).hexdigest(), 16)


def jdb_hash(user_id: str, namespace: str) -> int:
    """JDB (Java hashCode derivative) hash.

    Implements the classic polynomial rolling hash:
        hash = s[0]*31^(n-1) + s[1]*31^(n-2) + ... + s[n-1]
    """
    raw = f"{user_id}_{namespace}"
    h = 0
    for ch in raw:
        h = 31 * h + ord(ch)
    return h & 0xFFFFFFFF


def murmur_hash(user_id: str, namespace: str, seed: int = 0x9747b28c) -> int:
    """MurmurHash3 (32-bit) implementation.

    A fast, non-cryptographic hash with good distribution properties,
    commonly used in A/B testing platforms for traffic splitting.
    """
    raw = f"{user_id}_{namespace}".encode("utf-8")
    data = raw
    nblocks = len(data) // 4
    h1 = seed

    c1 = 0xcc9e2d51
    c2 = 0x1b873593

    # Process body in 4-byte blocks
    for block in range(nblocks):
        k1 = struct.unpack_from("<I", data, block * 4)[0]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF

        h1 ^= k1
        h1 = ((h1 << 13) | (h1 >> 19)) & 0xFFFFFFFF
        h1 = (h1 * 5 + 0xe6546b64) & 0xFFFFFFFF

    # Process remaining bytes (tail)
    tail_offset = nblocks * 4
    k1 = 0
    tail_len = len(data) & 3
    if tail_len >= 3:
        k1 ^= data[tail_offset + 2] << 16
    if tail_len >= 2:
        k1 ^= data[tail_offset + 1] << 8
    if tail_len >= 1:
        k1 ^= data[tail_offset]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF
        h1 ^= k1

    # Finalization (avalanche)
    h1 ^= len(data)
    h1 ^= (h1 >> 16)
    h1 = (h1 * 0x85ebca6b) & 0xFFFFFFFF
    h1 ^= (h1 >> 13)
    h1 = (h1 * 0xc2b2ae35) & 0xFFFFFFFF
    h1 ^= (h1 >> 16)

    return h1


def hash_to_bucket(hash_value: int, bucket_num: int = 10000) -> int:
    """Normalize hash value to a bucket index in [0, bucket_num)."""
    return hash_value % bucket_num


def assign_group_by_hash(user_id: str, namespace: str, treatment_ratio: float,
                         algorithm: str = "md5", bucket_num: int = 10000) -> str:
    """Assign a single user to control or treatment using the specified algorithm.

    Args:
        user_id: Unique user identifier.
        namespace: Experiment or layer identifier for hash salting.
        treatment_ratio: Fraction of traffic allocated to treatment (0-1).
        algorithm: One of md5, sha1, jdb, murmur.
        bucket_num: Number of hash buckets.

    Returns:
        "treatment" if bucket < threshold, else "control".
    """
    algos = {
        "md5": md5_hash,
        "sha1": sha1_hash,
        "jdb": jdb_hash,
        "murmur": murmur_hash,
    }
    hash_func = algos.get(algorithm, md5_hash)
    h = hash_func(user_id, namespace)
    bucket = hash_to_bucket(h, bucket_num)
    threshold = int(treatment_ratio * bucket_num)
    return "treatment" if bucket < threshold else "control"


def assign_group_multi_layer(user_id: str, experiments: list[dict],
                              algorithm: str = "md5") -> dict[str, str]:
    """Assign user to groups across multiple experiments (orthogonal layering).

    Each experiment uses its layer_id (or experiment_id) as the namespace,
    ensuring independent assignments — the same user can be in control for
    one experiment and treatment for another simultaneously.

    Returns:
        Dict mapping experiment_id -> group assignment.
    """
    result = {}
    for exp in experiments:
        namespace = exp.get("layer_id") or exp.get("experiment_id", "")
        treatment_ratio = exp.get("treatment_ratio", 0.5)
        result[exp["experiment_id"]] = assign_group_by_hash(
            user_id, namespace, treatment_ratio, algorithm
        )
    return result

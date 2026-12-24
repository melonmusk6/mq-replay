"""Choose a registered topic from the direction of an embedding."""
import math


def choose(query, profiles, embed, threshold=0.60, gap=0.06):
    """Return a unique, sufficiently strong title or None if uncertain."""
    if not isinstance(query, str) or not query.strip() or not profiles:
        return None
    titles = list(profiles)
    texts = [profiles[t] for t in titles]
    if any(not isinstance(s, str) or not s.strip() for s in titles + texts):
        return None
    try:
        if not (-1 <= threshold <= 1 and 0 <= gap <= 2):
            return None
        vectors = embed([query, *texts])
        if not isinstance(vectors, (list, tuple)) or len(vectors) != len(titles) + 1:
            return None
        units = []
        for row in vectors:
            if not isinstance(row, (list, tuple)) or len(row) != len(vectors[0]):
                return None
            if any(type(x) not in (float, int) or not math.isfinite(x) for x in row):
                return None
            length = math.hypot(*row)
            if not length or not math.isfinite(length):
                return None
            units.append([x / length for x in row])
    except (OSError, ValueError, TypeError, ArithmeticError, LookupError):
        return None

    scores = [math.fsum(a*b for a, b in zip(units[0], row)) for row in units[1:]]
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    best = scores[order[0]]
    if best < threshold:
        return None
    if len(order) > 1:
        margin = best - scores[order[1]]
        if margin < gap or margin == 0:
            return None
    return titles[order[0]]

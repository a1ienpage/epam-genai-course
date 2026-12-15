def evaluate_context(case, references):
    relevant = set(case['relevant'])
    found = set(references)
    groups = case['evidence_groups']
    return {
        'precision': sum(ref in relevant for ref in references) / len(references) if references else 0.0,
        'coverage': sum(bool(found.intersection(group)) for group in groups) / len(groups) if groups else 0.0,
    }


def relative_gain(before, after):
    if before <= 0:
        raise ValueError('Relative improvement needs a positive baseline')
    return (after - before) / before

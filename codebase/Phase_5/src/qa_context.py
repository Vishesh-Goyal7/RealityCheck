"""Conservative grammatical contextualization of short QA fragments.

Only supported question structures are converted. The supplied answer is copied
verbatim (apart from terminal punctuation); no facts or named entities are supplied
from a benchmark-specific table. Unsupported structures retain the legacy context.
"""
import re


def declarative_hypothesis(question, answer):
    q = ' '.join((question or '').split()).rstrip(' ?')
    original = ' '.join((answer or '').split())
    a = original.rstrip('.!?')
    result = {'text': None, 'method': 'unsupported_question_structure'}
    # Avoid treating a complete sentence as an entity/name answer.
    if (not a or len(a.split()) > 8 or
        re.search(r"\b(?:is|are|was|were|has|have|had|can|could|will|would|did|does|wrote|born|became)\b", a, re.I) or
        (len(a.split()) >= 3 and original.endswith(('.', '!', '?')))):
        return dict(result, method='answer_already_sentential_or_not_a_short_fragment')
    if a.lower() in {'yes', 'no', 'unknown', 'none'}:
        return dict(result, method='boolean_or_unknown_fragment_not_converted')
    m = re.fullmatch(r'Who\s+((?!(?:is|are|was|were|do|does|did|can|could|may|might|will|would|should|has|have|had)\b).+)', q, re.I)
    if m:
        return {'text': f'{a} {m.group(1)}.', 'method': 'who_subject'}
    m = re.fullmatch(r'Who\s+(is|was|are|were)\s+((?:the|a|an)\s+.+)', q, re.I)
    if m:
        return {'text': f'{a} {m.group(1)} {m.group(2)}.', 'method': 'who_copular_role'}
    m = re.fullmatch(r'What\s+(is|was|are|were)\s+((?:the|a|an)\s+.+)', q, re.I)
    if m and not re.search(r'\b(?:doing|saying|wearing|holding)\b', m.group(2), re.I):
        return {'text': f'{m.group(2)} {m.group(1)} {a}.', 'method': 'what_copular_property'}
    m = re.fullmatch(r'Where\s+(is|was|are|were)\s+(.+?)\s+(born|located|situated|based|buried)', q, re.I)
    if m:
        return {'text': f'{m.group(2)} {m.group(1)} {m.group(3)} in {a}.', 'method': 'where_location'}
    return result

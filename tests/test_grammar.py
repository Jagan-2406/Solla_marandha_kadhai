# tests/test_grammar.py
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))
from grammar.engine import TamilGrammarEngine, UnsupportedVerbError


REGRESSION_TABLE = [
    # (verb, pres_I, past_I, fut_I, pres_he, past_she, fut_they, pres_it)
    ('குடி', 'குடிக்கிறேன்', 'குடித்தேன்', 'குடிப்பேன்', 'குடிக்கிறான்', 'குடித்தாள்', 'குடிப்பார்கள்', 'குடிக்கிறது'),
    ('படி', 'படிக்கிறேன்', 'படித்தேன்', 'படிப்பேன்', 'படிக்கிறான்', 'படித்தாள்', 'படிப்பார்கள்', 'படிக்கிறது'),
    ('பார்', 'பார்க்கிறேன்', 'பார்த்தேன்', 'பார்ப்பேன்', 'பார்க்கிறான்', 'பார்த்தாள்', 'பார்ப்பார்கள்', 'பார்க்கிறது'),
    ('சாப்பிடு', 'சாப்பிடுகிறேன்', 'சாப்பிட்டேன்', 'சாப்பிடுவேன்', 'சாப்பிடுகிறான்', 'சாப்பிட்டாள்', 'சாப்பிடுவார்கள்', 'சாப்பிடுகிறது'),
    ('எழுது', 'எழுதுகிறேன்', 'எழுதினேன்', 'எழுதுவேன்', 'எழுதுகிறான்', 'எழுதினாள்', 'எழுதுவார்கள்', 'எழுதுகிறது'),
    ('போ', 'போகிறேன்', 'போனேன்', 'போவேன்', 'போகிறான்', 'போனாள்', 'போவார்கள்', 'போகிறது'),
    ('வா', 'வருகிறேன்', 'வந்தேன்', 'வருவேன்', 'வருகிறான்', 'வந்தாள்', 'வருவார்கள்', 'வருகிறது'),
]


@pytest.mark.parametrize(
    'verb,pres_i,past_i,fut_i,pres_he,past_she,fut_they,pres_it',
    REGRESSION_TABLE,
)
def test_regression_table(verb, pres_i, past_i, fut_i, pres_he, past_she, fut_they, pres_it):
    engine = TamilGrammarEngine()
    assert engine.conjugate_verb(verb, 'present', 'first') == pres_i
    assert engine.conjugate_verb(verb, 'past', 'first') == past_i
    assert engine.conjugate_verb(verb, 'future', 'first') == fut_i
    assert engine.conjugate_verb(verb, 'present', 'male') == pres_he
    assert engine.conjugate_verb(verb, 'past', 'female') == past_she
    assert engine.conjugate_verb(verb, 'future', 'plural') == fut_they
    assert engine.conjugate_verb(verb, 'present', 'neutral') == pres_it


def test_statement_question_and_dialogue():
    engine = TamilGrammarEngine()
    assert engine.generate_statement('பால்', 'குடி', 'present', 'first') == 'நான் பால் குடிக்கிறேன்'
    assert engine.generate_question('பால்', 'குடி', 'present', 'first') == 'நான் பால் குடிக்கிறேனா?'
    assert engine.generate_question('பால்', 'குடி', 'future', 'plural') == 'அவர்கள் பால் குடிப்பார்களா?'
    assert engine.generate_question('நீர்', 'குடி', 'future', 'neutral') == 'அது நீர் குடிக்குமா?'
    assert engine.generate_question('பால்', 'குடி', 'past', 'neutral') == 'அது பால் குடித்ததா?'

    dialogue = engine.generate_dialogue('பால்', 'குடி', 'present', 'first')
    assert len(dialogue) == 2
    assert dialogue[0] == {'speaker': 'நண்பன்', 'line': 'நீ பால் குடிக்கிறாயா?'}
    assert dialogue[1] == {'speaker': 'நான்', 'line': 'ஆம், நான் பால் குடிக்கிறேன்'}


def test_unsupported_verb_raises_clear_error():
    engine = TamilGrammarEngine()
    with pytest.raises(UnsupportedVerbError, match='not supported yet'):
        engine.conjugate_verb('தெரியாதவினை', 'present', 'first')

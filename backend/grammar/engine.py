# backend/grammar/engine.py
# Rule-based Tamil Grammar Engine with verified verb-class stems, sandhi, and irregulars.


class UnsupportedVerbError(ValueError):
    """Raised when a verb root is not in the verified conjugation table."""
    pass


def _strong(verb):
    return {
        'class': 'strong',
        'present_stem': f'{verb}க்கிற',
        'past_stem': f'{verb}த்த',
        'future_stem': f'{verb}ப்ப',
        'neutral_present': f'{verb}க்கிறது',
        'neutral_past': f'{verb}த்தது',
        'neutral_future': f'{verb}க்கும்',
    }


def _weak_in(verb):
    base = verb[:-1] if verb.endswith('ு') else verb
    return {
        'class': 'weak_in',
        'present_stem': f'{verb}கிற',
        'past_stem': f'{base}ின',
        'future_stem': f'{verb}வ',
        'neutral_present': f'{verb}கிறது',
        'neutral_past': f'{base}ியது',
        'neutral_future': f'{base}ும்',
    }


def _weak_doubled_tu(verb):
    base = verb[:-2]  # e.g. சாப்பிடு -> சாப்பி
    return {
        'class': 'weak_doubled',
        'present_stem': f'{verb}கிற',
        'past_stem': f'{base}ட்ட',
        'future_stem': f'{verb}வ',
        'neutral_present': f'{verb}கிறது',
        'neutral_past': f'{base}ட்டது',
        'neutral_future': f'{verb[:-1]}ும்',
    }


def _weak_regular(verb, past_stem=None):
    p = past_stem or f'{verb}த'
    return {
        'class': 'weak_regular',
        'present_stem': f'{verb}கிற',
        'past_stem': p,
        'future_stem': f'{verb}வ',
        'neutral_present': f'{verb}கிறது',
        'neutral_past': f'{p}து',
        'neutral_future': f'{verb}ும்',
    }


SUPPORTED_VERBS = {
    # Core 7 regression-table verbs
    'குடி': _strong('குடி'),
    'படி': _strong('படி'),
    'பார்': _strong('பார்'),
    'சாப்பிடு': _weak_doubled_tu('சாப்பிடு'),
    'எழுது': _weak_in('எழுது'),
    'போ': {
        'class': 'irregular',
        'present_stem': 'போகிற',
        'past_stem': 'போன',
        'future_stem': 'போவ',
        'neutral_present': 'போகிறது',
        'neutral_past': 'போனது',
        'neutral_future': 'போகும்',
    },
    'வா': {
        'class': 'irregular',
        'present_stem': 'வருகிற',
        'past_stem': 'வந்த',
        'future_stem': 'வருவ',
        'neutral_present': 'வருகிறது',
        'neutral_past': 'வந்தது',
        'neutral_future': 'வரும்',
    },

    # Extended 35+ verified Tamil verbs for 40+ total seeded verbs
    'செய்': {
        'class': 'weak_regular',
        'present_stem': 'செய்கிற',
        'past_stem': 'செய்த',
        'future_stem': 'செய்வ',
        'neutral_present': 'செய்கிறது',
        'neutral_past': 'செய்தது',
        'neutral_future': 'செய்யும்',
    },
    'பாடு': _weak_in('பாடு'),
    'விளையாடு': _weak_in('விளையாடு'),
    'ஓடு': _weak_in('ஓடு'),
    'பேசு': _weak_in('பேசு'),
    'ஆடு': _weak_in('ஆடு'),
    'தேடு': _weak_in('தேடு'),
    'வாங்கு': _weak_in('வாங்கு'),
    'தூங்கு': _weak_in('தூங்கு'),
    'கழுவு': _weak_in('கழுவு'),
    'அனுப்பு': _weak_in('அனுப்பு'),
    'நீந்து': _weak_in('நீந்து'),
    'விரும்பு': _weak_in('விரும்பு'),
    'சொல்லு': _weak_in('சொல்லு'),
    'எண்ணு': _weak_in('எண்ணு'),
    'கட்டு': _weak_in('கட்டு'),
    'நம்பு': _weak_in('நம்பு'),
    'திருப்பு': _weak_in('திருப்பு'),
    'ஏறு': _weak_in('ஏறு'),
    'இறங்கு': _weak_in('இறங்கு'),

    # Strong verbs
    'எடு': _strong('எடு'),
    'கொடு': _strong('கொடு'),
    'சிரி': _strong('சிரி'),
    'நடி': _strong('நடி'),
    'வாசி': _strong('வாசி'),
    'சமை': _strong('சமை'),
    'துடை': _strong('துடை'),
    'பற': _strong('பற'),
    'நட': {
        'class': 'strong_walk',
        'present_stem': 'நடக்கிற',
        'past_stem': 'நடந்த',
        'future_stem': 'நடப்ப',
        'neutral_present': 'நடக்கிறது',
        'neutral_past': 'நடந்தது',
        'neutral_future': 'நடக்கும்',
    },
    'திற': {
        'class': 'strong_open',
        'present_stem': 'திறக்கிற',
        'past_stem': 'திறந்த',
        'future_stem': 'திறப்ப',
        'neutral_present': 'திறக்கிறது',
        'neutral_past': 'திறந்தது',
        'neutral_future': 'திறக்கும்',
    },
    'மற': {
        'class': 'strong_forget',
        'present_stem': 'மறக்கிற',
        'past_stem': 'மறந்த',
        'future_stem': 'மறப்ப',
        'neutral_present': 'மறக்கிறது',
        'neutral_past': 'மறந்தது',
        'neutral_future': 'மறக்கும்',
    },
    'நினை': _strong('நினை'),
    'கிடை': _strong('கிடை'),
    'கடி': _strong('கடி'),
    'குளி': _strong('குளி'),

    # Irregular / special verbs
    'காண்': {
        'class': 'irregular',
        'present_stem': 'காண்கிற',
        'past_stem': 'கண்ட',
        'future_stem': 'காண்ப',
        'neutral_present': 'காண்கிறது',
        'neutral_past': 'கண்டது',
        'neutral_future': 'காணும்',
    },
    'கேள்': {
        'class': 'irregular',
        'present_stem': 'கேட்கிற',
        'past_stem': 'கேட்ட',
        'future_stem': 'கேட்ப',
        'neutral_present': 'கேட்கிறது',
        'neutral_past': 'கேட்டது',
        'neutral_future': 'கேட்கும்',
    },
    'நில்': {
        'class': 'irregular',
        'present_stem': 'நிற்கிற',
        'past_stem': 'நின்ற',
        'future_stem': 'நிற்ப',
        'neutral_present': 'நிற்கிறது',
        'neutral_past': 'நின்றது',
        'neutral_future': 'நிற்கும்',
    },
    'சொல்': {
        'class': 'irregular',
        'present_stem': 'சொல்கிற',
        'past_stem': 'சொன்ன',
        'future_stem': 'சொல்வ',
        'neutral_present': 'சொல்கிறது',
        'neutral_past': 'சொன்னது',
        'neutral_future': 'சொல்லும்',
    },
    'தா': {
        'class': 'irregular',
        'present_stem': 'தருகிற',
        'past_stem': 'தந்த',
        'future_stem': 'தருவ',
        'neutral_present': 'தருகிறது',
        'neutral_past': 'தந்தது',
        'neutral_future': 'தரும்',
    },
    'விடு': _weak_doubled_tu('விடு'),
    'படு': _weak_doubled_tu('படு'),
    'அழு': {
        'class': 'irregular',
        'present_stem': 'அழுகிற',
        'past_stem': 'அழுத',
        'future_stem': 'அழுவ',
        'neutral_present': 'அழுகிறது',
        'neutral_past': 'அழுதது',
        'neutral_future': 'அழும்',
    },
    'உட்கார்': {
        'class': 'irregular',
        'present_stem': 'உட்காருகிற',
        'past_stem': 'உட்கார்ந்த',
        'future_stem': 'உட்காருவ',
        'neutral_present': 'உட்காருகிறது',
        'neutral_past': 'உட்கார்ந்தது',
        'neutral_future': 'உட்காரும்',
    },
}


class TamilGrammarEngine:
    SUBJECTS = {
        'first': 'நான்',
        'male': 'அவன்',
        'female': 'அவள்',
        'neutral': 'அது',
        'plural': 'அவர்கள்',
    }

    ENDINGS = {
        'first': 'ேன்',
        'male': 'ான்',
        'female': 'ாள்',
        'plural': 'ார்கள்',
    }

    VALID_TENSES = ('present', 'past', 'future')
    VALID_GENDERS = ('first', 'male', 'female', 'neutral', 'plural')

    def get_supported_verbs(self):
        return sorted(SUPPORTED_VERBS.keys())

    def _get_verb_stems(self, verb):
        clean = (verb or '').strip()
        if not clean:
            raise UnsupportedVerbError("Verb is required.")
        if clean not in SUPPORTED_VERBS:
            raise UnsupportedVerbError(
                f"Verb '{clean}' is not supported yet. Supported verbs include: "
                + ", ".join(self.get_supported_verbs()[:12]) + "..."
            )
        return SUPPORTED_VERBS[clean]

    def conjugate_verb(self, verb, tense='present', gender='first'):
        if tense not in self.VALID_TENSES:
            raise ValueError(f"Invalid tense '{tense}'. Expected one of {self.VALID_TENSES}.")
        if gender not in self.VALID_GENDERS:
            raise ValueError(f"Invalid gender '{gender}'. Expected one of {self.VALID_GENDERS}.")

        stems = self._get_verb_stems(verb)
        if gender == 'neutral':
            return stems[f'neutral_{tense}']

        ending = self.ENDINGS[gender]
        return stems[f'{tense}_stem'] + ending

    def generate_statement(self, noun, verb, tense='present', gender='first'):
        clean_noun = (noun or '').strip()
        if not clean_noun:
            raise ValueError("Noun is required.")
        subject = self.SUBJECTS[gender]
        conjugated = self.conjugate_verb(verb, tense, gender)
        return f"{subject} {clean_noun} {conjugated}"

    def generate_question(self, noun, verb, tense='present', gender='first'):
        statement = self.generate_statement(noun, verb, tense, gender)
        if statement.endswith('து'):
            return statement[:-2] + 'தா?'
        if statement.endswith('ம்'):
            return statement[:-2] + 'மா?'
        if statement.endswith('்'):
            # Drop final virama (e.g. குடிக்கிறேன் -> குடிக்கிறேனா?, குடித்தார்கள் -> குடித்தார்களா?)
            return statement[:-1] + 'ா?'
        return statement + 'ா?'

    def generate_dialogue(self, noun, verb, tense='present', gender='first'):
        stmt = self.generate_statement(noun, verb, tense, gender)
        if gender == 'first':
            stems = self._get_verb_stems(verb)
            verb_qstn = stems[f'{tense}_stem'] + 'ாயா?'
            qstn = f"நீ {noun.strip()} {verb_qstn}"
        else:
            qstn = self.generate_question(noun, verb, tense, gender)
        return [
            {'speaker': 'நண்பன்', 'line': qstn},
            {'speaker': self.SUBJECTS[gender], 'line': f"ஆம், {stmt}"},
        ]

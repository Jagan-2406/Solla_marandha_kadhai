# backend/seed.py
# Idempotent database initializer and seeder for Solla Marantha Kadhai.

import os
import sys
from datetime import date

from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.dirname(__file__))
from services.db import init_schema, query_one, execute


NOUNS = [
    ('பால்', 'milk', 'noun', 'neutral', 'தாய்ப்பால்', 'தண்ணீர்', 'நான் தினமும் பால் குடிக்கிறேன்.', 'beginner'),
    ('சோறு', 'rice', 'noun', 'neutral', 'அரிசி,உணவு', '', 'அவன் சோறு சாப்பிட்டான்.', 'beginner'),
    ('தண்ணீர்', 'water', 'noun', 'neutral', 'நீர்,ஜலம்', '', 'அவள் தண்ணீர் குடிக்கிறாள்.', 'beginner'),
    ('புத்தகம்', 'book', 'noun', 'neutral', 'நூல்,ஏடு', '', 'நான் புத்தகம் படிக்கிறேன்.', 'beginner'),
    ('பள்ளி', 'school', 'noun', 'neutral', 'பாடசாலை', 'வீடு', 'அவள் பள்ளிக்கு போகிறாள்.', 'beginner'),
    ('வீடு', 'house', 'noun', 'neutral', 'இல்லம்,மனை', 'பள்ளி', 'இது என் வீடு.', 'beginner'),
    ('பாடம்', 'lesson', 'noun', 'neutral', 'படிப்பு', '', 'நான் பாடம் படிக்கிறேன்.', 'beginner'),
    ('பாடல்', 'song', 'noun', 'neutral', 'இசை,கீதம்', '', 'அவள் பாடல் பாடுகிறாள்.', 'beginner'),
    ('திரைப்படம்', 'movie', 'noun', 'neutral', 'படம்', '', 'நான் திரைப்படம் பார்க்கிறேன்.', 'intermediate'),
    ('விளையாட்டு', 'game', 'noun', 'neutral', 'ஆட்டம்', '', 'அவன் விளையாட்டு விளையாடுகிறான்.', 'beginner'),
    ('மரம்', 'tree', 'noun', 'neutral', 'விருட்சம்', '', 'அந்த மரம் பெரியது.', 'beginner'),
    ('காற்று', 'wind', 'noun', 'neutral', 'வாயு', '', 'காற்று வீசுகிறது.', 'beginner'),
    ('சந்தை', 'market', 'noun', 'neutral', 'கடை,பேட்டை', '', 'அம்மா சந்தைக்கு போகிறார்.', 'beginner'),
    ('வகுப்பு', 'class', 'noun', 'neutral', 'பாடம்', '', 'வகுப்பு தொடங்குகிறது.', 'intermediate'),
    ('நண்பன்', 'friend', 'noun', 'male', 'தோழன்', 'எதிரி', 'அவன் என் நண்பன்.', 'beginner'),
    ('தோழி', 'female friend', 'noun', 'female', 'நண்பி', 'எதிரி', 'அவள் என் தோழி.', 'beginner'),
    ('ஆசிரியர்', 'teacher', 'noun', 'plural', 'குரு', 'மாணவன்', 'ஆசிரியர் பாடம் நடத்துகிறார்.', 'beginner'),
    ('மாணவன்', 'student', 'noun', 'male', 'சீடன்', 'ஆசிரியர்', 'மாணவன் பள்ளிக்குச் சென்றான்.', 'beginner'),
    ('மருத்துவர்', 'doctor', 'noun', 'plural', 'வைத்தியர்', '', 'மருத்துவர் நோயாளியைப் பார்த்தார்.', 'beginner'),
    ('அம்மா', 'mother', 'noun', 'female', 'தாய்,அன்னை', 'அப்பா', 'அம்மா உணவு சமைக்கிறார்.', 'beginner'),
    ('அப்பா', 'father', 'noun', 'male', 'தந்தை', 'அம்மா', 'அப்பா அலுவலகம் போகிறார்.', 'beginner'),
    ('தம்பி', 'younger brother', 'noun', 'male', 'சகோதரன்', 'அண்ணன்', 'தம்பி பாடம் படிக்கிறான்.', 'beginner'),
    ('தங்கை', 'younger sister', 'noun', 'female', 'சகோதரி', 'அக்கா', 'தங்கை பாடல் பாடுகிறாள்.', 'beginner'),
    ('கடிதம்', 'letter', 'noun', 'neutral', 'மடல்', '', 'அவள் கடிதம் எழுதினாள்.', 'beginner'),
    ('பேனா', 'pen', 'noun', 'neutral', 'எழுதுகோல்', '', 'நான் பேனாவால் எழுதுகிறேன்.', 'beginner'),
    ('மேசை', 'table', 'noun', 'neutral', '', '', 'புத்தகம் மேசை மேல் உள்ளது.', 'beginner'),
    ('நாற்காலி', 'chair', 'noun', 'neutral', 'ஆசனம்', '', 'அவன் நாற்காலியில் உட்கார்ந்தான்.', 'beginner'),
    ('கதவு', 'door', 'noun', 'neutral', 'வாயில்', 'சன்னல்', 'நான் கதவைத் திறந்தேன்.', 'beginner'),
    ('சன்னல்', 'window', 'noun', 'neutral', 'ஜன்னல்', 'கதவு', 'சன்னல் வழியே காற்று வருகிறது.', 'beginner'),
    ('சாலை', 'road', 'noun', 'neutral', 'தெரு,பாதை', '', 'சாலை மிகவும் அகலமானது.', 'beginner'),
    ('பேருந்து', 'bus', 'noun', 'neutral', '', '', 'பேருந்து நிலையம் அருகில் உள்ளது.', 'beginner'),
    ('ரயில்', 'train', 'noun', 'neutral', 'தொடர்வண்டி', '', 'ரயில் சரியான நேரத்தில் வந்தது.', 'beginner'),
    ('விமானம்', 'airplane', 'noun', 'neutral', 'வானூர்தி', '', 'விமானம் வானில் பறக்கிறது.', 'intermediate'),
    ('வானம்', 'sky', 'noun', 'neutral', 'ஆகாயம்', 'பூமி', 'வானம் நீல நிறத்தில் உள்ளது.', 'beginner'),
    ('சூரியன்', 'sun', 'noun', 'neutral', 'கதிரவன்', 'நிலவு', 'சூரியன் கிழக்கில் உதிக்கிறது.', 'beginner'),
    ('நிலவு', 'moon', 'noun', 'neutral', 'சந்திரன்', 'சூரியன்', 'இரவில் நிலவு ஒளிர்கிறது.', 'beginner'),
    ('நட்சத்திரம்', 'star', 'noun', 'neutral', 'விண்மீன்', '', 'வானில் நட்சத்திரம் மின்னுகிறது.', 'intermediate'),
    ('மழை', 'rain', 'noun', 'neutral', 'மாரி', 'வெயில்', 'இன்று மழை பெய்கிறது.', 'beginner'),
    ('கடல்', 'sea', 'noun', 'neutral', 'சமுத்திரம்', 'மலை', 'சென்னை கடற்கரை அழகானது.', 'beginner'),
    ('மலை', 'mountain', 'noun', 'neutral', 'குன்று', 'கடல்', 'அந்த மலை உயரமானது.', 'beginner'),
    ('ஆறு', 'river', 'noun', 'neutral', 'நதி', '', 'காவிரி ஒரு பெரிய ஆறு.', 'beginner'),
    ('பூ', 'flower', 'noun', 'neutral', 'மலர்', '', 'தோட்டத்தில் பூ பூத்தது.', 'beginner'),
    ('காய்', 'vegetable', 'noun', 'neutral', 'காய்கறி', 'பழம்', 'சந்தையில் காய் வாங்கினேன்.', 'beginner'),
    ('பழம்', 'fruit', 'noun', 'neutral', 'கனி', 'காய்', 'மாம்பழம் மிகவும் இனிமையானது.', 'beginner'),
    ('உணவு', 'food', 'noun', 'neutral', 'சோறு,ஆகாரம்', '', 'நல்ல உணவு ஆரோக்கியம் தரும்.', 'beginner'),
    ('காபி', 'coffee', 'noun', 'neutral', 'குளம்பி', '', 'அப்பா காலை காபி குடிக்கிறார்.', 'beginner'),
    ('தேநீர்', 'tea', 'noun', 'neutral', 'சாயா', '', 'நான் தேநீர் அருந்துகிறேன்.', 'beginner'),
    ('பணம்', 'money', 'noun', 'neutral', 'காசு', '', 'பணம் சேமிக்க வேண்டும்.', 'beginner'),
    ('நேரம்', 'time', 'noun', 'neutral', 'காலம்', '', 'நேரம் மிகவும் பொன்னானது.', 'beginner'),
    ('நாள்', 'day', 'noun', 'neutral', 'தினம்', 'இரவு', 'இன்று நல்ல நாள்.', 'beginner'),
    ('இரவு', 'night', 'noun', 'neutral', 'ராத்திரி', 'பகல்', 'இரவு அமைதியாக உள்ளது.', 'beginner'),
    ('காலை', 'morning', 'noun', 'neutral', 'விடியல்', 'மாலை', 'காலை நடைப்பயிற்சி நல்லது.', 'beginner'),
    ('மாலை', 'evening', 'noun', 'neutral', 'சாயங்காலம்', 'காலை', 'மாலை வேளையில் விளையாடுவோம்.', 'beginner'),
    ('மொழி', 'language', 'noun', 'neutral', 'பாஷை', '', 'தமிழ் ஒரு செம்மொழி.', 'beginner'),
    ('கணினி', 'computer', 'noun', 'neutral', 'கணிப்பொறி', '', 'நான் கணினியில் வேலை செய்கிறேன்.', 'intermediate'),
    ('அலைபேசி', 'mobile phone', 'noun', 'neutral', 'கைபேசி', '', 'அலைபேசி மூலம் பேசினேன்.', 'intermediate'),
    ('அலுவலகம்', 'office', 'noun', 'neutral', 'காரியாலயம்', 'வீடு', 'அவர் அலுவலகம் சென்றார்.', 'intermediate'),
    ('மருத்துவமனை', 'hospital', 'noun', 'neutral', 'ஆஸ்பத்திரி', '', 'மருத்துவமனை அருகில் உள்ளது.', 'intermediate'),
    ('கல்லூரி', 'college', 'noun', 'neutral', '', 'பள்ளி', 'அவள் கல்லூரியில் படிக்கிறாள்.', 'intermediate'),
    ('நூலகம்', 'library', 'noun', 'neutral', 'படிப்பகம்', '', 'நூலகத்தில் பல நூல்கள் உள்ளன.', 'intermediate'),
    ('தமிழ்', 'Tamil', 'noun', 'neutral', 'செந்தமிழ்', '', 'நான் தமிழ் படிக்கிறேன்.', 'beginner'),
    ('கதை', 'story', 'noun', 'neutral', 'சரித்திரம்', '', 'தாத்தா கதை சொன்னார்.', 'beginner'),
]

VERBS = [
    ('குடி', 'drink', 'verb', 'neutral', 'அருந்து', '', 'நான் பால் குடிக்கிறேன்.', 'beginner'),
    ('சாப்பிடு', 'eat', 'verb', 'neutral', 'உண்', '', 'அவன் சோறு சாப்பிடுகிறான்.', 'beginner'),
    ('படி', 'study', 'verb', 'neutral', 'கற்றுக்கொள்', '', 'நான் பாடம் படிக்கிறேன்.', 'beginner'),
    ('எழுது', 'write', 'verb', 'neutral', '', '', 'அவள் கடிதம் எழுதுகிறாள்.', 'beginner'),
    ('பார்', 'see', 'verb', 'neutral', 'காண்', '', 'நான் திரைப்படம் பார்க்கிறேன்.', 'beginner'),
    ('போ', 'go', 'verb', 'neutral', 'செல்', 'வா', 'அவன் பள்ளிக்குப் போகிறான்.', 'beginner'),
    ('வா', 'come', 'verb', 'neutral', 'வருகை', 'போ', 'நண்பன் வீட்டிற்கு வருகிறான்.', 'beginner'),
    ('செய்', 'do', 'verb', 'neutral', 'ஆற்று', '', 'நான் வீட்டுப்பாடம் செய்கிறேன்.', 'beginner'),
    ('பாடு', 'sing', 'verb', 'neutral', '', '', 'அவள் பாடல் பாடுகிறாள்.', 'beginner'),
    ('விளையாடு', 'play', 'verb', 'neutral', 'ஆடு', '', 'அவன் விளையாட்டு விளையாடுகிறான்.', 'beginner'),
    ('ஓடு', 'run', 'verb', 'neutral', '', 'நில்', 'நான் வேகமாக ஓடுகிறேன்.', 'beginner'),
    ('பேசு', 'speak', 'verb', 'neutral', 'உரை', '', 'அவன் தமிழில் பேசுகிறான்.', 'beginner'),
    ('காண்', 'behold', 'verb', 'neutral', 'பார்', '', 'அவன் நிலவைக் கண்டான்.', 'intermediate'),
    ('கேள்', 'ask / listen', 'verb', 'neutral', 'வினவு', 'சொல்', 'நான் ஆசிரியரிடம் கேட்டேன்.', 'beginner'),
    ('நில்', 'stand / stop', 'verb', 'neutral', '', 'ஓடு', 'அவன் வாசலில் நின்றான்.', 'beginner'),
    ('சொல்', 'say / tell', 'verb', 'neutral', 'கூறு', 'கேள்', 'அம்மா கதை சொன்னார்.', 'beginner'),
    ('தா', 'give', 'verb', 'neutral', 'கொடு', 'எடு', 'அவன் புத்தகம் தந்தான்.', 'beginner'),
    ('கொடு', 'give', 'verb', 'neutral', 'தா', 'வாங்கு', 'நான் பேனா கொடுத்தேன்.', 'beginner'),
    ('எடு', 'take', 'verb', 'neutral', 'கொள்', 'கொடு', 'அவள் புத்தகம் எடுத்தாள்.', 'beginner'),
    ('வாங்கு', 'buy', 'verb', 'neutral', 'கொள்முதல்', 'கொடு', 'நான் பழம் வாங்கினேன்.', 'beginner'),
    ('தூங்கு', 'sleep', 'verb', 'neutral', 'உறங்கு', '', 'குழந்தை நன்றாகத் தூங்குகிறது.', 'beginner'),
    ('சிரி', 'laugh / smile', 'verb', 'neutral', 'நகை', 'அழு', 'அவள் அழகாகச் சிரிக்கிறாள்.', 'beginner'),
    ('அழு', 'cry', 'verb', 'neutral', '', 'சிரி', 'குழந்தை அழுதது.', 'beginner'),
    ('நட', 'walk', 'verb', 'neutral', 'செல்', 'ஓடு', 'நான் காலையில் நடக்கிறேன்.', 'beginner'),
    ('உட்கார்', 'sit', 'verb', 'neutral', 'அமர்', 'நில்', 'அவன் நாற்காலியில் உட்கார்ந்தான்.', 'beginner'),
    ('திற', 'open', 'verb', 'neutral', '', 'மூடு', 'நான் கதவைத் திறந்தேன்.', 'beginner'),
    ('வாசி', 'read', 'verb', 'neutral', 'படி', '', 'அவர் செய்தித்தாள் வாசிக்கிறார்.', 'intermediate'),
    ('சமை', 'cook', 'verb', 'neutral', '', '', 'அம்மா உணவு சமைக்கிறார்.', 'beginner'),
    ('துடை', 'wipe / clean', 'verb', 'neutral', '', '', 'அவன் மேசையைத் துடைத்தான்.', 'beginner'),
    ('பற', 'fly', 'verb', 'neutral', '', '', 'பறவை வானில் பறக்கிறது.', 'beginner'),
    ('நடி', 'act', 'verb', 'neutral', '', '', 'அவன் நாடகத்தில் நடித்தான்.', 'intermediate'),
    ('மற', 'forget', 'verb', 'neutral', '', 'நினை', 'நான் அதை மறந்தேன்.', 'intermediate'),
    ('நினை', 'think / remember', 'verb', 'neutral', 'கருது', 'மற', 'நான் வீட்டை நினைக்கிறேன்.', 'intermediate'),
    ('கிடை', 'get / receive', 'verb', 'neutral', '', '', 'எனக்குப் பரிசு கிடைத்தது.', 'intermediate'),
    ('குளி', 'bathe', 'verb', 'neutral', 'நீராடு', '', 'அவன் காலையில் குளிக்கிறான்.', 'beginner'),
    ('ஆடு', 'dance', 'verb', 'neutral', 'நடனமாடு', '', 'அவள் மேடையில் ஆடினாள்.', 'beginner'),
    ('தேடு', 'search', 'verb', 'neutral', '', '', 'நான் சாவியைத் தேடுகிறேன்.', 'beginner'),
    ('கழுவு', 'wash', 'verb', 'neutral', '', '', 'அவள் கைகளைக் கழுவினாள்.', 'beginner'),
    ('அனுப்பு', 'send', 'verb', 'neutral', '', '', 'நான் கடிதம் அனுப்பினேன்.', 'intermediate'),
    ('நீந்து', 'swim', 'verb', 'neutral', '', '', 'மீன் நீரில் நீந்துகிறது.', 'intermediate'),
    ('விரும்பு', 'like / wish', 'verb', 'neutral', '', '', 'நான் தமிழ் படிக்க விரும்புகிறேன்.', 'intermediate'),
    ('கட்டு', 'build / tie', 'verb', 'neutral', '', '', 'அவர்கள் வீடு கட்டினார்கள்.', 'intermediate'),
    ('ஏறு', 'climb / board', 'verb', 'neutral', '', 'இறங்கு', 'நான் பேருந்தில் ஏறினேன்.', 'beginner'),
    ('இறங்கு', 'get down / descend', 'verb', 'neutral', '', 'ஏறு', 'அவன் நிலையத்தில் இறங்கினான்.', 'beginner'),
]

GRAMMAR_RULES = [
    ('present', 'first', 'கிறேன்', 'நான்'),
    ('present', 'male', 'கிறான்', 'அவன்'),
    ('present', 'female', 'கிறாள்', 'அவள்'),
    ('present', 'neutral', 'கிறது', 'அது'),
    ('present', 'plural', 'கிறார்கள்', 'அவர்கள்'),
    ('past', 'first', 'த்தேன்', 'நான்'),
    ('past', 'male', 'த்தான்', 'அவன்'),
    ('past', 'female', 'த்தாள்', 'அவள்'),
    ('past', 'neutral', 'த்தது', 'அது'),
    ('past', 'plural', 'த்தார்கள்', 'அவர்கள்'),
    ('future', 'first', 'ப்பேன்', 'நான்'),
    ('future', 'male', 'ப்பான்', 'அவன்'),
    ('future', 'female', 'ப்பாள்', 'அவள்'),
    ('future', 'neutral', 'க்கும்', 'அது'),
    ('future', 'plural', 'ப்பார்கள்', 'அவர்கள்'),
]

DIALOGUES = [
    ('school', 'Homework Check', 'ஆசிரியர்: வணக்கம் மாணவரே, வீட்டுப்பாடம் முடிந்ததா?', 'மாணவன்: ஆம் ஐயா, நான் எல்லாப் பாடங்களையும் முடித்தேன்.', 'Teacher: Hello student, is your homework finished?', 'Student: Yes sir, I finished all the lessons.', 'beginner'),
    ('school', 'Library Visit', 'நண்பன்: நீ நூலகத்திற்குப் போகிறாயா?', 'நான்: ஆம், நான் தமிழ் புத்தகம் எடுக்கப் போகிறேன்.', 'Friend: Are you going to the library?', 'Me: Yes, I am going to borrow a Tamil book.', 'beginner'),
    ('college', 'Project Discussion', 'தோழி: நம் கணினித் திட்டம் எவ்வளவு முடிந்துள்ளது?', 'நான்: பாதி வேலை முடிந்துவிட்டது; நாளை சமர்ப்பிக்கலாம்.', 'Friend: How much of our computer project is finished?', 'Me: Half the work is done; we can submit tomorrow.', 'intermediate'),
    ('office', 'Daily Standup', 'மேலாளர்: இன்றைய அறிக்கை தயாராக உள்ளதா?', 'ஊழியர்: ஆம் சார், இன்னும் பத்து நிமிடத்தில் அனுப்புகிறேன்.', 'Manager: Is today\'s report ready?', 'Employee: Yes sir, I will send it in ten minutes.', 'intermediate'),
    ('interview', 'Self Introduction', 'HR: உங்களைப் பற்றித் தமிழில் சொல்லுங்கள்.', 'விண்ணப்பதாரர்: வணக்கம்! என் பெயர் அருண். நான் மென்பொருள் பொறியாளர்.', 'HR: Tell us about yourself in Tamil.', 'Candidate: Hello! My name is Arun. I am a software engineer.', 'intermediate'),
    ('daily_life', 'Morning Tea', 'அம்மா: நீ காலை உணவு சாப்பிட்டாயா?', 'நான்: இன்னும் இல்லை அம்மா, இப்போது சாப்பிடுகிறேன்.', 'Mom: Did you eat breakfast?', 'Me: Not yet mom, I am eating now.', 'beginner'),
    ('daily_life', 'Market Shopping', 'கடைக்காரர்: என்ன வேண்டும் தம்பி?', 'நான்: ஒரு கிலோ மாம்பழம் கொடுங்கள்.', 'Shopkeeper: What do you need, brother?', 'Me: Please give me one kilo of mangoes.', 'beginner'),
]

BADGES = [
    ('First Sentence', 'Generated your very first Tamil sentence!', '🌟', 5),
    ('Daily Learner', 'Maintained a 3-day Tamil learning streak!', '🔥', 3),
    ('Quiz Starter', 'Completed your first Tamil quiz!', '🎯', 20),
    ('High Scorer', 'Reached 100+ learning points!', '🏆', 100),
    ('Tamil Scholar', 'Reached 500+ learning points!', '👑', 500),
]

VERIFIED_LITERATURE = [
    (
        'thirukkural',
        'Kural 1',
        'அகர முதல எழுத்தெல்லாம் ஆதி\nபகவன் முதற்றே உலகு.',
        'As all letters begin with the letter "A" (அ), so the world has the Eternal First (God) as its origin.',
        '',
        'Thirukkural by Thiruvalluvar (Chapter 1: Kadavul Vazhthu, Couplet 1 — public domain classical Tamil text)',
        '{kural,thiruvalluvar,classical,alphabet}'
    ),
    (
        'thirukkural',
        'Kural 391',
        'கற்க கசடறக் கற்பவை கற்றபின்\nநிற்க அதற்குத் தக.',
        'Learn thoroughly and faultlessly whatever is worth learning; after learning, live up to what you have learned.',
        '',
        'Thirukkural by Thiruvalluvar (Chapter 40: Kalvi / Learning, Couplet 391 — public domain classical Tamil text)',
        '{kural,education,kalvi,classical}'
    ),
    (
        'sangam',
        'Purananuru 192',
        'யாதும் ஊரே யாவரும் கேளிர்\nதீதும் நன்றும் பிறர்தர வாரா.',
        'Every town is our hometown; everyone is our kin. Neither good nor evil comes to us from others.',
        '',
        'Purananuru 192 by Kaniyan Pungundranar (Sangam Literature — public domain classical Tamil text)',
        '{sangam,purananuru,unity,classical}'
    ),
    (
        'proverb',
        'Proverb 1',
        'ஆழம் தெரியாமல் காலை விடாதே.',
        'Do not step in without knowing the depth (Think before you act).',
        '',
        'Traditional Tamil Proverb (Pazhamozhi)',
        '{proverb,wisdom,daily}'
    ),
    (
        'proverb',
        'Proverb 2',
        'சிறு துளி பெரு வெள்ளம்.',
        'Little drops make a mighty flood (Small consistent efforts bring big results).',
        '',
        'Traditional Tamil Proverb (Pazhamozhi)',
        '{proverb,perseverance,daily}'
    ),
]


def seed_database():
    init_schema()

    # 1. Seed Users (idempotent)
    users = [
        ('demo_learner', 'demo@sollamaranthakadhai.in', generate_password_hash('demo1234'), 'learner'),
        ('tamil_teacher', 'teacher@sollamaranthakadhai.in', generate_password_hash('teacher1234'), 'teacher'),
        ('guest_user', 'guest@local', generate_password_hash('guest1234'), 'guest'),
    ]
    for uname, email, pw_hash, role in users:
        if not query_one('SELECT id FROM users WHERE username = %s', (uname,)):
            execute(
                'INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, %s)',
                (uname, email, pw_hash, role)
            )

    demo_user = query_one('SELECT id FROM users WHERE username = %s', ('demo_learner',))
    teacher_user = query_one('SELECT id FROM users WHERE username = %s', ('tamil_teacher',))
    demo_uid = demo_user['id']
    teacher_uid = teacher_user['id']

    # Ensure user_points row exists for demo user
    if not query_one('SELECT id FROM user_points WHERE user_id = %s', (demo_uid,)):
        execute(
            'INSERT INTO user_points (user_id, total_points, streak_days, last_active) VALUES (%s, %s, %s, %s)',
            (demo_uid, 0, 1, str(date.today()))
        )

    # 2. Seed Vocabulary (60+ nouns, 40+ verbs)
    for item in NOUNS + VERBS:
        if not query_one('SELECT id FROM vocabulary WHERE tamil_word = %s', (item[0],)):
            execute(
                'INSERT INTO vocabulary (tamil_word, english_meaning, category, gender_class, synonyms, antonyms, example_sentence, difficulty) '
                'VALUES (%s, %s, %s, %s, %s, %s, %s, %s)',
                item
            )

    # 3. Seed Grammar Rules
    for tense, gender, suffix, subject in GRAMMAR_RULES:
        if not query_one('SELECT id FROM grammar_rules WHERE tense = %s AND gender = %s', (tense, gender)):
            execute(
                'INSERT INTO grammar_rules (tense, gender, suffix, subject) VALUES (%s, %s, %s, %s)',
                (tense, gender, suffix, subject)
            )

    # 4. Seed Dialogues
    for d in DIALOGUES:
        if not query_one('SELECT id FROM dialogue_templates WHERE scenario = %s AND title = %s', (d[0], d[1])):
            execute(
                'INSERT INTO dialogue_templates (scenario, title, speaker_a, speaker_b, english_a, english_b, difficulty) '
                'VALUES (%s, %s, %s, %s, %s, %s, %s)',
                d
            )

    # 5. Seed Badges
    for name, desc, icon, threshold in BADGES:
        if not query_one('SELECT id FROM badges WHERE name = %s', (name,)):
            execute(
                'INSERT INTO badges (name, description, icon, threshold) VALUES (%s, %s, %s, %s)',
                (name, desc, icon, threshold)
            )

    # 6. Seed Verified Literature
    for lit in VERIFIED_LITERATURE:
        if not query_one('SELECT id FROM literature_items WHERE collection = %s AND reference = %s', (lit[0], lit[1])):
            execute(
                'INSERT INTO literature_items (collection, reference, original, meaning, grammar_notes, source_attribution, tags) '
                'VALUES (%s, %s, %s, %s, %s, %s, %s)',
                lit
            )

    # 7. Seed Teacher Assignment
    if not query_one('SELECT id FROM teacher_assignments WHERE title = %s', ('Present Tense SOV Practice',)):
        execute(
            'INSERT INTO teacher_assignments (teacher_id, title, prompt, target_level) VALUES (%s, %s, %s, %s)',
            (
                teacher_uid,
                'Present Tense SOV Practice',
                'Write 2 Tamil sentences using நான் (I) and அவன் (He) in the present tense.',
                'beginner'
            )
        )


if __name__ == '__main__':
    seed_database()
    print('Database seeded successfully.')

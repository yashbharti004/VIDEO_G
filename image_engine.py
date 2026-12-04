"""
image_engine.py — Context-Aware Dynamic Folklore & Mythology Artwork Generator

Universal Art Style Support:
  - Supports ANY art style that faithfully portrays the script:
    * Modern digital illustrations & 2D concept art
    * Classical Indian paintings (Raja Ravi Varma, Kangra, Pahari, Rajput, Tanjore, Mysore)
    * Comic & graphic novel art (Amar Chitra Katha / Pratap Mullick style)
    * Ancient temple sculptures, bas-reliefs, and historical murals
    * Authentic oleographs, calendar prints, and museum exhibitions
  - Zero empty frames: Guaranteed that an authentic, high-resolution artwork or
    presentation card exists on disk before rendering begins.
  - Comprehensive Multilingual Transliteration: Accurately maps Hindi/Devanagari script
    narration and character badges to English Wikimedia & Wikipedia queries.
  - Multi-source discovery: Searches Wikimedia Commons across all styles, followed by
    Wikipedia topic media and canonical verified artworks.
  - Cultural & Quality Guardrails:
    * Strict non-Mughal exclusion filter eliminates Islamic and Persian court art.
    * Junk exclusion filter blocks modern anime, cosplay, hotels, stamps, and unrelated pop culture.
  - Dynamic cinematic re-framing: Alternates between establishing wide, 1.22x action punch-in,
    and lateral panning crops to match narrative pacing.
  - Transient zero-storage: Downloads directly to memory/temporary files, formats to the
    1000x1240 card, and cleans up raw downloads immediately.
"""
import os
import sys
import re
import json
import time
import math
import urllib.request
import urllib.parse
from PIL import Image, ImageDraw, ImageFont
from typing import Optional, List, Dict, Any, Set, Tuple

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

USER_AGENT = "MythicReelCurator/1.0 (https://mythicreel.local; contact@mythicreel.local)"

DEFAULT_CARD_W = 1000
DEFAULT_CARD_H = 1240

# Strict exclusion list: blocks Mughal, Persian, and Sultanate court art, as well as modern junk
EXCLUSION_TOKENS = (
    # Mughal / Persian / Islamic court exclusions
    "mughal", "mogul", "akbar", "jahangir", "shah_jahan", "shahjahan",
    "aurangzeb", "babur", "humayun", "hamzanama", "tuti-nama", "tutinama",
    "padshahnama", "razmnama", "islamic", "persian", "safavid", "ottoman",
    "quran", "mosque", "sultan", "nawab", "badshahi", "miniature_painting_from_iran",
    "deccan_sultanate", "bidar", "golconda", "bijapur_sultanate", "khalili",
    "anwar-i-suhayali", "suhayli", "suhayali", "lahore", "miskin", "farrukh",
    "basawan", "abid", "mansur", "ibrahim_kahar", "ibrahim kahar", "deccan",
    "iran", "shiraz", "abd al-rahim", "zayn al", "mir sayyid",
    # Pop culture / Modern junk exclusions
    "cosplay", "cosplayer", "anime", "manga", "comic con", "convention", "costume",
    "protest", "rally", "hotel", "resort", "logo", "icon", "symbol", "diagram",
    "stamp", "coin", "seven deadly sins"
)

STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "with",
    "by", "about", "against", "between", "into", "through", "during", "before",
    "after", "above", "below", "from", "up", "down", "in", "out", "on", "off",
    "over", "under", "again", "further", "then", "once", "here", "there", "when",
    "where", "why", "how", "all", "any", "both", "each", "few", "more", "most",
    "other", "some", "such", "no", "nor", "not", "only", "own", "same", "so",
    "than", "too", "very", "s", "t", "can", "will", "just", "don", "should", "now",
    "authentic", "indian", "folk", "storybook", "illustration", "warm", "rich",
    "color", "palette", "clean", "organic", "ink", "outlines", "expressive",
    "character", "pose", "atmospheric", "lighting", "detailed", "art", "masterpiece",
    "2d", "dramatic", "scene", "style", "digital", "painting", "old", "year", "years",
    "deadly", "blue", "black", "grand", "annual", "young", "seven", "heroic", "action"
}

# Comprehensive bilingual mapping: Devanagari & Hindi words -> English search queries & concepts
FOLKLORE_TRANSLITERATION_MAP: Dict[str, List[str]] = {
    # Vishnu & Dashavatara
    "विष्णु": ["Lord Vishnu", "Vishnu painting", "Vishnu Dashavatara", "Narayana"],
    "भगवान विष्णु": ["Lord Vishnu", "Vishnu Dashavatara", "Raja Ravi Varma Seshanarayana"],
    "नारायण": ["Narayana Vishnu", "Lord Vishnu", "Seshanarayana"],
    "श्रीहरि": ["Lord Vishnu", "Narayana"],
    "अवतार": ["Vishnu avatar", "Dashavatara", "Incarnation of Vishnu"],
    "दशावतार": ["Dashavatara", "Ten avatars of Vishnu", "Vishnu avatar painting"],
    "मत्स्य": ["Matsya avatar Vishnu", "Matsya Avatar 1850", "Fish avatar Vishnu"],
    "कूर्म": ["Kurma avatar Vishnu", "Kurma Samudra Manthan", "Tortoise avatar Vishnu"],
    "कच्छप": ["Kurma avatar Vishnu", "Kurma Samudra Manthan"],
    "वराह": ["Varaha avatar Vishnu", "Varaha Bhudevi", "Boar avatar Vishnu"],
    "नरसिंह": ["Narasimha avatar", "Narasimha Hiranyakashipu", "Narasimha Prahlada"],
    "नृसिंह": ["Narasimha avatar", "Narasimha Hiranyakashipu"],
    "वामन": ["Vamana avatar Vishnu", "Vamana Mahabali"],
    "परशुराम": ["Parashurama avatar", "Raja Ravi Varma Parashuram"],
    "कल्कि": ["Kalki avatar of Lord Vishnu", "Kalki avatar"],
    "प्रलय": ["Pralaya Matsya", "Cosmic deluge Matsya avatar", "Vishnu cosmic ocean"],
    "क्षीरसागर": ["Kshirasagara Vishnu", "Ocean of Milk Vishnu", "Seshanarayana"],
    "शेषनाग": ["Sheshanaga Vishnu", "Seshanarayana", "Ananta Shesha"],
    "गरुड़": ["Garuda Vishnu", "Raja Ravi Varma Lord Garuda"],

    # Ramayana
    "राम": ["Lord Rama", "Rama Sita", "Ramayana painting"],
    "श्रीराम": ["Lord Rama", "Rama Sita Lakshmana", "Ramayana"],
    "सीता": ["Goddess Sita", "Rama Sita Ramayana"],
    "जानकी": ["Goddess Sita", "Rama Sita"],
    "लक्ष्मण": ["Lakshmana Rama", "Lakshmana Ramayana"],
    "केवट": ["Rama and Lakshmana cross the Ganga with Kevat", "Kevat Rama", "Kevat boatman"],
    "जटायु": ["Ravana fighting with Jatayu", "Jatayu Ravana", "Jatayu Ramayana"],
    "रावण": ["Ravana Ramayana", "Ravana fighting with Jatayu"],
    "अयोध्या": ["Ayodhya Rama", "Ramayana Ayodhya"],

    # Krishna & Mahabharata
    "कृष्ण": ["Lord Krishna", "Krishna painting", "Krishna Govardhan"],
    "श्रीकृष्ण": ["Lord Krishna", "Krishna Govardhana", "Gita Govinda"],
    "गोवर्धन": ["Krishna lifting mount Govardhana", "Krishna Govardhan hill", "Govardhan hill"],
    "गिरिराज": ["Krishna Govardhan", "Govardhan hill"],
    "इंद्र": ["Indra Airavata", "Indra storm", "Indra god"],
    "देवराज": ["Indra Airavata", "Indra god"],
    "ऐरावत": ["Airavata elephant", "Indra Airavata"],
    "अभिमन्यु": ["Abhimanyu Chakravyuha", "Abhimanyu battles Kauravas", "Abhimanyu Mahabharata"],
    "चक्रव्यूह": ["Chakravyuha Mahabharata", "Abhimanyu Chakravyuha"],
    "अर्जुन": ["Arjuna Krishna Kurukshetra", "Arjuna Gandiva", "Mahabharata Arjuna"],
    "कुरुक्षेत्र": ["Kurukshetra war Mahabharata", "Kurukshetra battlefield"],
    "कर्ण": ["Karna Mahabharata", "Raja Ravi Varma Karna"],
    "भीष्म": ["Bhishma Mahabharata", "Bhishma"],
    "द्रोणाचार्य": ["Dronacharya Mahabharata", "Guru Drona"],
    "द्रौपदी": ["Draupadi Mahabharata", "Raja Ravi Varma Draupadi"],
    "पांडव": ["Pandavas Mahabharata", "Kurukshetra war"],

    # Hanuman & Surya
    "हनुमान": ["Lord Hanuman", "Hanuman painting", "Hanuman flying"],
    "मारुति": ["Bal Hanuman", "Hanuman sun", "Lord Hanuman"],
    "बजरंगबली": ["Lord Hanuman", "Hanuman"],
    "सूर्य": ["Surya sun god", "Surya Deva", "Hanuman sun"],
    "पवनदेव": ["Vayu wind god", "Pavandev"],

    # Shiva & Shakti
    "शिव": ["Lord Shiva", "Shiva as Nilakantha", "Samudra Manthan"],
    "महादेव": ["Lord Shiva", "Mahadev Kailash", "Shiva Nilakantha"],
    "नीलकंठ": ["Shiva as Nilakantha", "Shiva poison", "Samudra Manthan Shiva"],
    "पार्वती": ["Goddess Parvati", "Shiva Parvati"],
    "कैलाश": ["Mount Kailash Shiva", "Kailash"],
    "गणेश": ["Lord Ganesha", "Ganesha painting", "Raja Ravi Varma Ganesha"],
    "गणपति": ["Lord Ganesha", "Ganesha"],
    "कार्तिकेय": ["Kartikeya Murugan", "Murugan"],
    "दुर्गा": ["Goddess Durga", "Mahishasuramardini", "Durga killing Mahishasura"],
    "काली": ["Goddess Kali", "Kali painting"],
    "महिषासुर": ["Mahishasuramardini", "Durga Mahishasura"],
    "लक्ष्मी": ["Goddess Lakshmi", "Lakshmi Raja Ravi Varma"],
    "सरस्वती": ["Goddess Saraswati", "Saraswati Raja Ravi Varma"],
    "ब्रह्मा": ["Lord Brahma", "Brahma creator god"],

    # Samudra Manthan
    "समुद्र मंथन": ["Samudra Manthan", "Churning of the ocean", "Kurma Samudra Manthan"],
    "मंथन": ["Samudra Manthan", "Churning of the Ocean of Milk"],
    "हलाहल": ["Halahala poison Shiva", "Shiva as Nilakantha"],
    "अमृत": ["Samudra Manthan amrita", "Mohini amrita"],

    # Panchatantra & Animal Fables
    "खरगोश": ["Panchatantra The Lion and the Hare", "Panchatantra hare lion", "Rabbit lion well"],
    "सिंह": ["Panchatantra The Lion and the Hare", "Lion well reflection", "Lion forest"],
    "शेर": ["Panchatantra The Lion and the Hare", "Lion well reflection"],
    "भासुरक": ["Panchatantra The Lion and the Hare", "Bhasuraka lion"],
    "कुआं": ["Lion well reflection", "Panchatantra lion well"],
    "बंदर": ["Panchatantra monkey crocodile", "Clever monkey rose apple"],
    "वानर": ["Panchatantra monkey", "Hanuman monkey army"],
    "मगरमच्छ": ["Panchatantra monkey crocodile", "Crocodile river"],
    "कौआ": ["Panchatantra thirsty crow", "Crow pitcher water"],

    # Devas & Cosmic
    "देवता": ["Hindu Devas", "Gods of Hinduism", "Devas assembly"],
    "देवताओं": ["Hindu Devas", "Gods of Hinduism", "Devas celestial"],
    "असुर": ["Asuras Hinduism", "Samudra Manthan", "Devas and Asuras"],

    # English & Romanized Folklore Terms
    "vishnu": ["Lord Vishnu", "Vishnu painting", "Vishnu Dashavatara", "Narayana"],
    "narayana": ["Narayana Vishnu", "Lord Vishnu", "Seshanarayana"],
    "avatar": ["Vishnu avatar", "Dashavatara", "Incarnation of Vishnu"],
    "dashavatara": ["Dashavatara", "Ten avatars of Vishnu", "Vishnu avatar painting"],
    "matsya": ["Matsya avatar Vishnu", "Matsya Avatar 1850", "Fish avatar Vishnu"],
    "kurma": ["Kurma avatar Vishnu", "Kurma Samudra Manthan", "Tortoise avatar Vishnu"],
    "varaha": ["Varaha avatar Vishnu", "Varaha Bhudevi", "Boar avatar Vishnu"],
    "narasimha": ["Narasimha avatar", "Narasimha Hiranyakashipu", "Narasimha Prahlada"],
    "vamana": ["Vamana avatar Vishnu", "Vamana Mahabali"],
    "parashurama": ["Parashurama avatar", "Raja Ravi Varma Parashuram"],
    "kalki": ["Kalki avatar of Lord Vishnu", "Kalki avatar"],
    "pralaya": ["Pralaya Matsya", "Cosmic deluge Matsya avatar", "Vishnu cosmic ocean"],
    "shesha": ["Sheshanaga Vishnu", "Seshanarayana", "Ananta Shesha"],
    "garuda": ["Garuda Vishnu", "Raja Ravi Varma Lord Garuda"],
    "rama": ["Lord Rama", "Rama Sita", "Ramayana painting"],
    "sita": ["Goddess Sita", "Rama Sita Ramayana"],
    "lakshmana": ["Lakshmana Rama", "Lakshmana Ramayana"],
    "kevat": ["Rama and Lakshmana cross the Ganga with Kevat", "Kevat Rama", "Kevat boatman"],
    "jatayu": ["Ravana fighting with Jatayu", "Jatayu Ravana", "Jatayu Ramayana"],
    "ravana": ["Ravana Ramayana", "Ravana fighting with Jatayu"],
    "krishna": ["Lord Krishna", "Krishna painting", "Krishna Govardhan"],
    "govardhan": ["Krishna lifting mount Govardhana", "Krishna Govardhan hill", "Govardhan hill"],
    "indra": ["Indra Airavata", "Indra storm", "Indra god"],
    "airavata": ["Airavata elephant", "Indra Airavata"],
    "abhimanyu": ["Abhimanyu Chakravyuha", "Abhimanyu battles Kauravas", "Abhimanyu Mahabharata"],
    "chakravyuha": ["Chakravyuha Mahabharata", "Abhimanyu Chakravyuha"],
    "arjuna": ["Arjuna Krishna Kurukshetra", "Arjuna Gandiva", "Mahabharata Arjuna"],
    "kurukshetra": ["Kurukshetra war Mahabharata", "Kurukshetra battlefield"],
    "karna": ["Karna Mahabharata", "Raja Ravi Varma Karna"],
    "bhishma": ["Bhishma Mahabharata", "Bhishma"],
    "hanuman": ["Lord Hanuman", "Hanuman painting", "Hanuman flying"],
    "maruti": ["Bal Hanuman", "Hanuman sun", "Lord Hanuman"],
    "surya": ["Surya sun god", "Surya Deva", "Hanuman sun"],
    "shiva": ["Lord Shiva", "Shiva as Nilakantha", "Samudra Manthan"],
    "mahadev": ["Lord Shiva", "Mahadev Kailash", "Shiva Nilakantha"],
    "neelkanth": ["Shiva as Nilakantha", "Shiva poison", "Samudra Manthan Shiva"],
    "parvati": ["Goddess Parvati", "Shiva Parvati"],
    "ganesha": ["Lord Ganesha", "Ganesha painting", "Raja Ravi Varma Ganesha"],
    "durga": ["Goddess Durga", "Mahishasuramardini", "Durga killing Mahishasura"],
    "kali": ["Goddess Kali", "Kali painting"],
    "lakshmi": ["Goddess Lakshmi", "Lakshmi Raja Ravi Varma"],
    "saraswati": ["Goddess Saraswati", "Saraswati Raja Ravi Varma"],
    "brahma": ["Lord Brahma", "Brahma creator god"],
    "samudra manthan": ["Samudra Manthan", "Churning of the ocean", "Kurma Samudra Manthan"],
    "panchatantra": ["Panchatantra The Lion and the Hare", "Panchatantra hare lion"],
    "lion": ["Panchatantra The Lion and the Hare", "Lion well reflection", "Lion forest"],
    "rabbit": ["Panchatantra The Lion and the Hare", "Rabbit lion well"],
    "monkey": ["Panchatantra monkey crocodile", "Clever monkey rose apple"],
    "crocodile": ["Panchatantra monkey crocodile", "Crocodile river"]
}

# Recognized core folklore entities (English lowercase)
KNOWN_FOLKLORE_ENTITIES = {
    "vishnu", "avatar", "dashavatara", "matsya", "kurma", "varaha", "narasimha",
    "vamana", "parashurama", "kalki", "narayana", "shesha", "sheshanaga", "garuda",
    "krishna", "indra", "airavata", "hanuman", "maruti", "rama", "sita", "lakshmana",
    "arjuna", "abhimanyu", "shiva", "parvati", "durga", "ganesha", "lakshmi", "saraswati",
    "brahma", "prahlada", "jatayu", "ravana", "kevat", "drona", "karna", "bhishma",
    "nanda", "yashoda", "rabbit", "lion", "bhasuraka", "monkey", "crocodile", "crow",
    "tortoise", "mohini", "samudra", "vayu", "surya", "deva", "devas", "asura"
}

KNOWN_FOLKLORE_ACTIONS = {
    "lifting", "mountain", "govardhan", "storm", "clouds", "airavata", "rain",
    "bowing", "feet", "forgiveness", "yajna", "puja", "parikrama", "cows",
    "sun", "fruit", "flying", "leap", "wheel", "chariot", "battle", "poison",
    "ocean", "amrita", "halahala", "pillar", "claws", "wings", "boat", "river",
    "well", "reflection", "swayamvara", "exile", "vanvas", "deluge", "pralaya",
    "horns", "tusks", "churning", "mandara", "blessing", "slaying", "cosmic"
}

# Wikipedia canonical article mappings for major folklore themes
WIKI_ARTICLE_MAP: Dict[str, List[str]] = {
    "vishnu": ["Vishnu", "Dashavatara", "Matsya", "Kurma", "Varaha", "Vamana"],
    "avatar": ["Dashavatara", "Vishnu", "Matsya", "Kurma", "Varaha"],
    "matsya": ["Matsya", "Dashavatara", "Vishnu"],
    "kurma": ["Kurma", "Samudra_Manthan", "Dashavatara"],
    "varaha": ["Varaha", "Dashavatara", "Vishnu"],
    "narasimha": ["Narasimha", "Prahlada", "Hiranyakashipu"],
    "vamana": ["Vamana", "Mahabali", "Dashavatara"],
    "parashurama": ["Parashurama", "Dashavatara"],
    "kalki": ["Kalki", "Dashavatara"],
    "krishna": ["Govardhan_Hill", "Krishna", "Vrindavan", "Gita_Govinda"],
    "indra": ["Indra", "Airavata", "Govardhan_Hill"],
    "hanuman": ["Hanuman", "Anjaneya", "Pawanputra"],
    "rama": ["Rama", "Sita", "Lakshmana", "Ramayana", "Kevat"],
    "abhimanyu": ["Abhimanyu", "Kurukshetra_War", "Chakravyuha", "Mahabharata"],
    "arjuna": ["Arjuna", "Kurukshetra_War", "Mahabharata", "Gandiva"],
    "shiva": ["Shiva", "Samudra_Manthan", "Kailash", "Parvati"],
    "durga": ["Durga", "Mahishasuramardini"],
    "ganesha": ["Ganesha"],
    "lakshmi": ["Lakshmi"],
    "saraswati": ["Saraswati"],
    "brahma": ["Brahma"],
    "jatayu": ["Jatayu", "Ravana", "Ramayana"],
    "panchatantra": ["Panchatantra"]
}

# Curated, verified direct Wikimedia URLs for major deities/themes as instant fallbacks
CANONICAL_FALLBACK_URLS: Dict[str, str] = {
    "vishnu": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/f3/Raja_Ravi_Varma%2C_Seshanarayana_%28Oleographic_print%29.jpg/1024px-Raja_Ravi_Varma%2C_Seshanarayana_%28Oleographic_print%29.jpg",
    "avatar": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1d/Matsya_Avatar_1850.jpg/1024px-Matsya_Avatar_1850.jpg",
    "matsya": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1d/Matsya_Avatar_1850.jpg/1024px-Matsya_Avatar_1850.jpg",
    "kurma": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/de/Dasavataralu_-_Kurma_avatar_of_Lord_Vishnu_on_Sri_Venkateshwara_temple%2C_Guntur.jpg/1024px-Dasavataralu_-_Kurma_avatar_of_Lord_Vishnu_on_Sri_Venkateshwara_temple%2C_Guntur.jpg",
    "varaha": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b0/Dasavataralu_-_Varaha_avatar_of_Lord_Vishnu_on_Sri_Venkateshwara_temple%2C_Guntur.jpg/1024px-Dasavataralu_-_Varaha_avatar_of_Lord_Vishnu_on_Sri_Venkateshwara_temple%2C_Guntur.jpg",
    "krishna": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cf/Krishna_lifting_mount_Govardhana%2C_19th-century_painting.jpg/1024px-Krishna_lifting_mount_Govardhana%2C_19th-century_painting.jpg",
    "hanuman": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/Hanuman_fetches_the_herb_bearing_mountain_for_Lakshmana%2C_from_a_Ramayana_series.jpg/1024px-Hanuman_fetches_the_herb_bearing_mountain_for_Lakshmana%2C_from_a_Ramayana_series.jpg",
    "rama": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7b/Rama_and_Lakshmana_cross_the_Ganga_with_Kevat.jpg/1024px-Rama_and_Lakshmana_cross_the_Ganga_with_Kevat.jpg",
    "shiva": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/52/Shiva_as_Nilakantha_%28Opaque_watercolor_on_paper%29.jpg/1024px-Shiva_as_Nilakantha_%28Opaque_watercolor_on_paper%29.jpg",
    "abhimanyu": "https://upload.wikimedia.org/wikipedia/commons/thumb/2/23/Abhimanyu_battles_the_Kauravas_in_the_Chakravyuha.jpg/1024px-Abhimanyu_battles_the_Kauravas_in_the_Chakravyuha.jpg",
    "narasimha": "https://upload.wikimedia.org/wikipedia/commons/thumb/f/f0/Narasimha_slaying_Hiranyakashipu.jpg/1024px-Narasimha_slaying_Hiranyakashipu.jpg",
    "jatayu": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/ce/Ravana_fighting_with_Jatayu.jpg/1024px-Ravana_fighting_with_Jatayu.jpg",
    "panchatantra": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8c/Panchatantra_The_Lion_and_the_Hare.jpg/1024px-Panchatantra_The_Lion_and_the_Hare.jpg",
    "durga": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/eb/Mahishasuramardini_Raja_Ravi_Varma.jpg/1024px-Mahishasuramardini_Raja_Ravi_Varma.jpg",
    "ganesha": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/18/Ganesha_Raja_Ravi_Varma.jpg/1024px-Ganesha_Raja_Ravi_Varma.jpg"
}


def clean_html_markup(raw_text: str) -> str:
    """Strips HTML tags and normalizes whitespace."""
    if not raw_text:
        return ""
    clean = re.sub(r'<[^>]+>', ' ', raw_text)
    return ' '.join(clean.split())


def extract_search_queries_from_prompt(
    image_prompt: str,
    narration_text: str = "",
    character_badge: str = ""
) -> List[str]:
    """
    Extracts high-precision 2-4 word English search queries that portray the scene in ANY art style.
    Handles bilingual transliteration from Devanagari narration and badges.
    """
    queries: List[str] = []
    combined_context = f"{character_badge} {narration_text} {image_prompt}".lower()

    # 1. Bilingual transliteration lookup: Map Hindi/English keywords to canonical queries
    matched_transliterations = []
    for term_key, english_queries in FOLKLORE_TRANSLITERATION_MAP.items():
        if term_key in combined_context:
            matched_transliterations.extend(english_queries)

    if matched_transliterations:
        queries.extend(matched_transliterations)

    # 2. English image_prompt entity & action extraction
    if image_prompt:
        primary_clause = re.split(
            r'(?i),\s*(?:authentic|warm|clean|expressive|atmospheric|detailed|masterpiece|2d|storybook|cinematic|detailed)',
            image_prompt
        )[0].strip()
        words = re.findall(r'[a-zA-Z]+', primary_clause)
        content_words = [w for w in words if w.lower() not in STOP_WORDS and len(w) > 2]

        entities = [w for w in content_words if w.lower() in KNOWN_FOLKLORE_ENTITIES]
        actions = [w for w in content_words if w.lower() in KNOWN_FOLKLORE_ACTIONS]

        if entities and actions:
            queries.append(f"{entities[0]} {actions[0]}")
            if len(actions) > 1:
                queries.append(f"{entities[0]} {' '.join(actions[:2])}")
            if len(entities) > 1:
                queries.append(f"{entities[0]} {entities[1]} {actions[0]}")
        elif entities:
            other_words = [w for w in content_words if w.lower() != entities[0].lower()]
            if other_words:
                queries.append(f"{entities[0]} {other_words[0]}")
            else:
                queries.append(f"Lord {entities[0]}")
                queries.append(f"{entities[0]} painting")

    # 3. Clean Latin character badge if available
    clean_badge = re.sub(r'[॥\s]+', ' ', character_badge).strip()
    if clean_badge and re.search(r'[a-zA-Z]', clean_badge):
        queries.append(clean_badge)

    # 4. Fallback if no specific queries extracted
    if not queries:
        queries = ["Indian mythology painting", "Raja Ravi Varma painting", "Indian folklore art"]

    # De-duplicate while preserving prioritization
    seen = set()
    final_queries: List[str] = []
    for q in queries:
        cq = q.strip()
        if cq and cq.lower() not in seen:
            seen.add(cq.lower())
            final_queries.append(cq)

    return final_queries


def _search_wikimedia_commons(query: str, max_results: int = 15) -> List[Dict[str, Any]]:
    """Searches Wikimedia Commons across all art styles."""
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search&"
        f"gsrsearch={urllib.parse.quote(query)}&gsrnamespace=6&gsrlimit={max_results}&"
        "prop=imageinfo|categories&iiprop=url|mime|extmetadata&"
        "iiextmetadatafilter=ImageDescription|ObjectName|Categories|Artist&format=json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            candidates = []
            allowed_mimes = {"image/jpeg", "image/png", "image/webp"}
            disallowed_exts = (".djvu", ".tif", ".tiff", ".svg", ".pdf", ".gif", ".webm", ".mp4")

            for pid, page in pages.items():
                title = page.get("title", "")
                for ii in page.get("imageinfo", []):
                    mime = (ii.get("mime") or "").lower()
                    img_url = ii.get("url", "")
                    clean_path = img_url.split("?")[0].lower()

                    if mime not in allowed_mimes or clean_path.endswith(disallowed_exts):
                        continue

                    ext = ii.get("extmetadata", {})
                    desc = clean_html_markup(ext.get("ImageDescription", {}).get("value", ""))
                    obj_name = clean_html_markup(ext.get("ObjectName", {}).get("value", ""))
                    artist = clean_html_markup(ext.get("Artist", {}).get("value", ""))
                    cats = ext.get("Categories", {}).get("value", "")

                    full_text = f"{clean_path} {title} {desc} {obj_name} {artist} {cats}".lower()

                    # Cultural & Junk safety: purge Mughal, Persian, and pop culture junk
                    if any(k in full_text for k in EXCLUSION_TOKENS):
                        continue

                    candidates.append({
                        "title": title,
                        "url": img_url,
                        "clean_path": clean_path,
                        "description": desc,
                        "object_name": obj_name,
                        "artist": artist,
                        "categories": cats,
                        "full_text": full_text
                    })
            return candidates
    except Exception as e:
        print(f"  [Image Engine] Notice querying Commons ({query[:30]}): {e}")
        return []


def _get_wikipedia_article_images(article_title: str) -> List[Dict[str, Any]]:
    """Fetches high-relevance media associated with a Wikipedia topic article."""
    url = (
        "https://en.wikipedia.org/w/api.php?action=query&titles="
        f"{urllib.parse.quote(article_title)}&prop=images&format=json"
    )
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            pages = data.get("query", {}).get("pages", {})
            file_titles = []
            for pid, p in pages.items():
                for im in p.get("images", []):
                    t = im.get("title", "")
                    if t.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and not any(x in t.lower() for x in ['logo', 'icon', 'symbol', 'flag', 'portal', 'ambox']):
                        file_titles.append(t)

            if not file_titles:
                return []

            titles_param = "|".join(file_titles[:8])
            url_res = (
                "https://en.wikipedia.org/w/api.php?action=query&titles="
                f"{urllib.parse.quote(titles_param)}&prop=imageinfo&iiprop=url|mime&format=json"
            )
            req2 = urllib.request.Request(url_res, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req2, timeout=8) as resp2:
                data2 = json.loads(resp2.read().decode('utf-8'))
                pages2 = data2.get("query", {}).get("pages", {})
                res = []
                for pid2, p2 in pages2.items():
                    title = p2.get("title", "")
                    for ii in p2.get("imageinfo", []):
                        img_url = ii.get("url", "")
                        clean_path = img_url.split("?")[0].lower()
                        if any(k in clean_path or k in title.lower() for k in EXCLUSION_TOKENS):
                            continue
                        if img_url:
                            res.append({
                                "title": title,
                                "url": img_url,
                                "clean_path": clean_path,
                                "description": f"Wikipedia article image for {article_title}",
                                "object_name": title,
                                "artist": "",
                                "categories": article_title,
                                "full_text": f"{title} {clean_path} {article_title}".lower()
                            })
                return res
    except Exception as e:
        print(f"  [Image Engine] Notice fetching Wikipedia images ({article_title}): {e}")
        return []


def _score_image_script_relevance(
    candidate: Dict[str, Any],
    query_terms: List[str],
    narration_slice: str,
) -> Tuple[bool, int, str]:
    """
    Evaluates how closely the candidate portrays the script.
    Accepts ANY art style (illustration, digital, painting, sculpture, prints).
    """
    full_text = candidate["full_text"]
    score = 0
    matched_reasons = []

    # 1. Score matches on query terms
    for qt in query_terms:
        words = [w.lower() for w in qt.split() if w.lower() not in STOP_WORDS and len(w) > 2]
        matched_words = [w for w in words if w in full_text]
        if matched_words:
            pts = len(matched_words) * 20
            score += pts
            matched_reasons.append(f"Matched {', '.join(matched_words)}")

    # 2. Check transliterated concepts from narration
    if narration_slice:
        narr_lower = narration_slice.lower()
        for hindi_key, english_queries in FOLKLORE_TRANSLITERATION_MAP.items():
            if hindi_key in narr_lower:
                for eq in english_queries:
                    eq_words = [w.lower() for w in eq.split() if w.lower() not in STOP_WORDS and len(w) > 2]
                    for w in eq_words:
                        if w in full_text and w not in str(matched_reasons):
                            score += 25
                            matched_reasons.append(f"Depicts {w}")

    # 3. Quality and Classical Art Bonus
    if any(k in full_text for k in ["raja ravi varma", "ravi varma press"]):
        score += 25
        matched_reasons.append("Raja Ravi Varma Masterwork")
    elif any(k in full_text for k in ["pahari", "kangra", "rajput", "tanjore", "mysore"]):
        score += 20
        matched_reasons.append("Classical Indian Painting School")
    elif any(k in full_text for k in ["temple", "sculpture", "bas-relief", "carving"]):
        score += 15
        matched_reasons.append("Authentic Temple Art")
    elif any(k in full_text for k in ["painting", "illustration", "oleograph"]):
        score += 10

    is_acceptable = score >= 20
    return is_acceptable, score, "; ".join(matched_reasons)


def _crop_and_format_card(
    src_path: str,
    dst_path: str,
    target_w: int = DEFAULT_CARD_W,
    target_h: int = DEFAULT_CARD_H,
    focal_mode: str = "center"
):
    """
    Aspect-fill and format presentation card on the 1000x1240 canvas.
    focal_mode:
      - 'center': centered aspect fill (establishing shots)
      - 'action' / 'zoom_in': 1.22x dynamic punch-in crop for action drama
      - 'right' / 'left': lateral framing crops
    """
    with Image.open(src_path) as img:
        img = img.convert("RGB")
        src_w, src_h = img.size

        if focal_mode in ("action", "zoom_in"):
            ratio = max(target_w / src_w, target_h / src_h) * 1.22
        elif focal_mode in ("left", "right"):
            ratio = max(target_w / src_w, target_h / src_h) * 1.15
        else:
            ratio = max(target_w / src_w, target_h / src_h)

        new_w, new_h = int(src_w * ratio), int(src_h * ratio)
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        if focal_mode == "left":
            left = 0
        elif focal_mode == "right":
            left = max(0, new_w - target_w)
        else:
            left = max(0, (new_w - target_w) // 2)

        top = 0 if focal_mode == "top" else max(0, (new_h - target_h) // 2)

        cropped = resized.crop((left, top, left + target_w, top + target_h))
        os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)
        cropped.save(dst_path, quality=95)


def _download_and_format_fresh(
    url: str,
    output_path: str,
    target_w: int = DEFAULT_CARD_W,
    target_h: int = DEFAULT_CARD_H,
    focal_mode: str = "center",
) -> bool:
    """Downloads candidate image into a transient buffer, formats card, and deletes raw file."""
    temp_raw = output_path + f".transient_{int(time.time() * 1000) % 100000}.jpg"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=14) as resp:
            if resp.status == 200:
                data = resp.read()
                if len(data) > 8000:
                    with open(temp_raw, "wb") as f:
                        f.write(data)
                    with Image.open(temp_raw) as test_img:
                        test_img.verify()
                    _crop_and_format_card(temp_raw, output_path, target_w, target_h, focal_mode=focal_mode)
                    return True
    except Exception as e:
        print(f"  [Image Engine] Download notice for {url[:50]}: {e}")
    finally:
        if os.path.exists(temp_raw):
            try:
                os.remove(temp_raw)
            except Exception:
                pass
    return False


def _generate_thematic_folklore_card(
    output_path: str,
    title: str = "Folklore Chronicle",
    subtitle: str = "",
    scene_idx: int = 1,
    target_w: int = DEFAULT_CARD_W,
    target_h: int = DEFAULT_CARD_H,
) -> str:
    """
    Unbreakable Fail-Safe: Generates an ornate, gallery-grade mythological visual card
    using PIL to guarantee that FFmpeg never encounters a missing file.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    img = Image.new("RGB", (target_w, target_h), (14, 18, 28))
    draw = ImageDraw.Draw(img)

    # Cosmic gradient background: deep indigo-charcoal to warm dark ruby
    c_top = (16, 20, 32)
    c_bot = (32, 20, 42)
    for y in range(target_h):
        fac = y / target_h
        r = int(c_top[0] * (1 - fac) + c_bot[0] * fac)
        g = int(c_top[1] * (1 - fac) + c_bot[1] * fac)
        b = int(c_top[2] * (1 - fac) + c_bot[2] * fac)
        draw.line([(0, y), (target_w, y)], fill=(r, g, b))

    # Gold double borders & ornamental frames
    gold = (212, 175, 55)
    dim_gold = (140, 110, 30)
    bright_gold = (255, 225, 90)

    draw.rectangle([25, 25, target_w - 25, target_h - 25], outline=gold, width=4)
    draw.rectangle([35, 35, target_w - 35, target_h - 35], outline=dim_gold, width=2)
    draw.rectangle([45, 45, target_w - 45, target_h - 45], outline=gold, width=1)

    # Corner ornamental brackets
    cw = 65
    for cx, cy, dx, dy in [
        (25, 25, 1, 1),
        (target_w - 25, 25, -1, 1),
        (25, target_h - 25, 1, -1),
        (target_w - 25, target_h - 25, -1, -1)
    ]:
        draw.line([(cx, cy), (cx + dx * cw, cy)], fill=bright_gold, width=6)
        draw.line([(cx, cy), (cx, cy + dy * cw)], fill=bright_gold, width=6)

    # Sacred central concentric radiant aura
    cx, cy = target_w // 2, target_h // 2 - 40
    for radius, col, w in [
        (280, (120, 95, 35), 2),
        (220, (180, 145, 45), 3),
        (160, (230, 190, 60), 2),
        (100, (255, 225, 90), 3)
    ]:
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=col, width=w)

    # Inner 16-point sacred starburst mandala
    pts = []
    for i in range(32):
        r = 85 if i % 2 == 0 else 45
        ang = i * (math.pi / 16) - math.pi / 2
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=(55, 35, 75), outline=bright_gold)

    img.save(output_path, quality=95)
    return output_path


def build_scene_shots(
    scene_data: Dict[str, Any],
    project_dir: str,
    target_w: int = DEFAULT_CARD_W,
    target_h: int = DEFAULT_CARD_H,
    used_images: Optional[Set[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Universal Dynamic Multi-Shot Scene Generator:
      - Supports ANY art style (illustration, digital, classical painting, temple mural).
      - Multi-tier search: Commons -> Wikipedia Media -> Curated Baseline URLs ->
        Cinematic Punch-in Re-framing -> Guaranteed Thematic Folklore Card.
      - Guaranteed non-empty output: Every single shot file is verified on disk before returning.
    """
    os.makedirs(project_dir, exist_ok=True)
    if used_images is None:
        used_images = set()

    sc_idx = scene_data.get("scene_index", 1)
    total_dur = max(4.0, float(scene_data.get("duration_sec", 16.0)))
    narration = scene_data.get("narration_text", "")
    image_prompt = scene_data.get("image_prompt", "")
    badge = scene_data.get("character_badge", "")
    words = scene_data.get("words", [])

    # Optimal pacing: 3.5s to 4.5s per shot
    if total_dur < 8.5:
        num_shots = 2
    elif total_dur < 14.0:
        num_shots = 3
    else:
        num_shots = min(4, max(3, int(round(total_dur / 4.2))))

    shots: List[Dict[str, Any]] = []
    motions_cycle = ["push_in", "pan_right", "pull_out", "pan_left"]
    focal_cycle = ["center", "action", "right", "action"]

    # Slice words into per-shot segments
    word_slices: List[Tuple[str, float]] = []
    if words and len(words) >= num_shots:
        w_per_shot = len(words) // num_shots
        for k in range(num_shots):
            if k == num_shots - 1:
                chunk = words[k * w_per_shot:]
            else:
                chunk = words[k * w_per_shot: (k + 1) * w_per_shot]
            chunk_txt = " ".join(w.get("word", "") for w in chunk)
            t_s = chunk[0].get("start", k * (total_dur / num_shots))
            t_e = chunk[-1].get("end", (k + 1) * (total_dur / num_shots))
            c_dur = max(2.5, t_e - t_s)
            word_slices.append((chunk_txt, c_dur))
    else:
        raw_parts = [p.strip() for p in re.split(r'[।\.\!\?\,]', narration) if len(p.strip()) > 3]
        if not raw_parts:
            raw_parts = [narration]
        per_dur = total_dur / num_shots
        for k in range(num_shots):
            chunk_txt = raw_parts[k % len(raw_parts)]
            word_slices.append((chunk_txt, per_dur))

    sum_dur = sum(d for _, d in word_slices)
    ratio = total_dur / max(0.1, sum_dur)
    normalized_slices = [(t, d * ratio) for t, d in word_slices]

    # Extract scene-level queries from image_prompt and narration
    scene_queries = extract_search_queries_from_prompt(image_prompt, narration, badge)

    # Track valid image paths created in this scene
    scene_created_images: List[str] = []

    for k, (seg_text, seg_dur) in enumerate(normalized_slices):
        shot_num = k + 1
        shot_img_path = os.path.join(project_dir, f"image_{sc_idx:02d}_shot_{shot_num:02d}.png")
        focal = focal_cycle[k % len(focal_cycle)]
        mot = motions_cycle[k % len(motions_cycle)]

        # Extract cut-specific queries from the spoken segment
        cut_queries = extract_search_queries_from_prompt("", seg_text, badge)
        all_candidate_queries = cut_queries + [q for q in scene_queries if q not in cut_queries]

        matched_title = None
        matched_candidates: List[Dict[str, Any]] = []

        # ── Tier 1: Search Wikimedia Commons across any art style ─────────────
        for q in all_candidate_queries[:5]:
            cands = _search_wikimedia_commons(q, max_results=15)
            for c in cands:
                if c["url"] in used_images:
                    continue
                is_ok, score, reason = _score_image_script_relevance(c, all_candidate_queries, seg_text)
                if is_ok:
                    matched_candidates.append({**c, "score": score, "reason": reason})

        # ── Tier 2: Search Wikipedia Article Media ───────────────────────────
        if len(matched_candidates) < 2:
            combined_context = f"{image_prompt} {narration} {badge}".lower()
            for entity_key, articles in WIKI_ARTICLE_MAP.items():
                if entity_key in combined_context:
                    for art in articles[:2]:
                        wiki_imgs = _get_wikipedia_article_images(art)
                        for wi in wiki_imgs:
                            if wi["url"] in used_images:
                                continue
                            is_ok, score, reason = _score_image_script_relevance(wi, all_candidate_queries, seg_text)
                            if is_ok:
                                matched_candidates.append({**wi, "score": score, "reason": reason})

        # Download best matching image from Tier 1 or Tier 2
        if matched_candidates:
            matched_candidates.sort(key=lambda x: x["score"], reverse=True)
            for top_cand in matched_candidates:
                success = _download_and_format_fresh(
                    top_cand["url"], shot_img_path, target_w, target_h, focal_mode=focal
                )
                if success and os.path.exists(shot_img_path) and os.path.getsize(shot_img_path) > 5000:
                    used_images.add(top_cand["url"])
                    scene_created_images.append(shot_img_path)
                    matched_title = top_cand["title"]
                    print(f"    [Scene {sc_idx} Cut {shot_num}/{num_shots}] ({seg_dur:.1f}s, {mot}) -> '{matched_title}' ({top_cand['score']} pts: {top_cand['reason']})")
                    break

        # ── Tier 3: Curated Baseline Wikimedia URL ───────────────────────────
        if not matched_title or not os.path.exists(shot_img_path):
            combined_context = f"{image_prompt} {narration} {badge}".lower()
            for canon_entity, fallback_url in CANONICAL_FALLBACK_URLS.items():
                if canon_entity in combined_context:
                    success = _download_and_format_fresh(
                        fallback_url, shot_img_path, target_w, target_h, focal_mode=focal
                    )
                    if success and os.path.exists(shot_img_path) and os.path.getsize(shot_img_path) > 5000:
                        matched_title = f"Curated {canon_entity.capitalize()} Artwork"
                        scene_created_images.append(shot_img_path)
                        print(f"    [Scene {sc_idx} Cut {shot_num}/{num_shots}] ({seg_dur:.1f}s, {mot}) -> Curated baseline for '{canon_entity}'")
                        break

        # ── Tier 4: Cinematic Re-framing Fallback (Punch-in or lateral crop) ─
        if not matched_title or not os.path.exists(shot_img_path):
            donor_path = None
            if scene_created_images:
                donor_path = scene_created_images[0]
            else:
                for past_sc in range(1, sc_idx + 1):
                    for past_sh in range(1, 5):
                        p = os.path.join(project_dir, f"image_{past_sc:02d}_shot_{past_sh:02d}.png")
                        if os.path.exists(p) and os.path.getsize(p) > 20000:
                            donor_path = p
                            break
                    if donor_path:
                        break

            if donor_path and os.path.exists(donor_path):
                refocal = "action" if k % 2 == 1 else "right"
                _crop_and_format_card(donor_path, shot_img_path, target_w, target_h, focal_mode=refocal)
                matched_title = "Cinematic Action Reframing"
                scene_created_images.append(shot_img_path)
                print(f"    [Scene {sc_idx} Cut {shot_num}/{num_shots}] ({seg_dur:.1f}s, {mot}) -> Cinematic Re-framing ({refocal} crop)")

        # ── Tier 5: Guaranteed Thematic Folklore Graphic Card (Fail-Safe) ────
        if not os.path.exists(shot_img_path) or os.path.getsize(shot_img_path) < 1000:
            _generate_thematic_folklore_card(
                shot_img_path,
                title=clean_html_markup(badge) or "Mythic Chronicle",
                subtitle=seg_text[:40],
                scene_idx=sc_idx,
                target_w=target_w,
                target_h=target_h
            )
            matched_title = matched_title or "Mythological Presentation Card"
            scene_created_images.append(shot_img_path)
            print(f"    [Scene {sc_idx} Cut {shot_num}/{num_shots}] ({seg_dur:.1f}s, {mot}) -> Guaranteed Folklore Visual Canvas")

        # Absolute verification guarantee
        assert os.path.exists(shot_img_path) and os.path.getsize(shot_img_path) > 1000, f"Critical failure: {shot_img_path} was not created!"

        shots.append({
            "image_path": shot_img_path,
            "duration_sec": seg_dur,
            "motion": mot,
            "character": matched_title or "Folklore Hero"
        })

    scene_data["shots"] = shots
    scene_data["image_file"] = shots[0]["image_path"]
    scene_data["image_file_b"] = shots[-1]["image_path"] if len(shots) > 1 else shots[0]["image_path"]
    return shots


def generate_scene_image(
    prompt: str,
    output_path: str,
    width: int = DEFAULT_CARD_W,
    height: int = DEFAULT_CARD_H,
    scene_idx: int = 1,
    used_images: Optional[Set[str]] = None,
    scene_data: Optional[Dict[str, Any]] = None,
    shot_type: str = "hero",
) -> str:
    """Fetches a fresh, verified image for a single scene card across any art style."""
    if used_images is None:
        used_images = set()

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    narration = scene_data.get("narration_text", "") if scene_data else ""
    badge = scene_data.get("character_badge", "") if scene_data else ""
    queries = extract_search_queries_from_prompt(prompt, narration, badge)

    focal = "action" if shot_type in ("action", "climax") else "center"

    for q in queries[:6]:
        candidates = _search_wikimedia_commons(q, max_results=15)
        for cand in candidates:
            if cand["url"] in used_images:
                continue
            is_ok, score, reason = _score_image_script_relevance(cand, queries, narration)
            if is_ok:
                if _download_and_format_fresh(cand["url"], output_path, target_w=width, target_h=height, focal_mode=focal):
                    used_images.add(cand["url"])
                    print(f"  [Image Engine] Fresh match for scene {scene_idx} ({score} pts): '{cand['title']}' ({reason})")
                    return output_path

    # Wikipedia media fallback
    combined_context = f"{prompt} {narration} {badge}".lower()
    for entity_key, articles in WIKI_ARTICLE_MAP.items():
        if entity_key in combined_context:
            for art in articles[:2]:
                wiki_imgs = _get_wikipedia_article_images(art)
                for wi in wiki_imgs:
                    if wi["url"] in used_images:
                        continue
                    if _download_and_format_fresh(wi["url"], output_path, target_w=width, target_h=height, focal_mode=focal):
                        used_images.add(wi["url"])
                        return output_path

    # Curated baseline URL fallback
    for canon_entity, fallback_url in CANONICAL_FALLBACK_URLS.items():
        if canon_entity in combined_context:
            if _download_and_format_fresh(fallback_url, output_path, target_w=width, target_h=height, focal_mode=focal):
                return output_path

    # Guaranteed programmatic canvas fallback
    if not os.path.exists(output_path) or os.path.getsize(output_path) < 1000:
        _generate_thematic_folklore_card(
            output_path,
            title=clean_html_markup(badge) or "Mythic Chronicle",
            subtitle=narration[:40],
            scene_idx=scene_idx,
            target_w=width,
            target_h=height
        )

    return output_path

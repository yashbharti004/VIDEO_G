"""
planner.py — Ollama scene planner with presentation-grade storyboard generation.

Features:
  - Strict JSON schema for documentary presentation reels
  - Chapter titles, character badges, callout facts per scene
  - Guaranteed English image prompts with concrete visual subjects and actions
  - Automatic English synthesis if LLM outputs non-English image prompts
"""
import json
import re
import sys
import time
import urllib.request
import urllib.error
from typing import Dict, Any, Optional, List, Set

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

OLLAMA_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2:latest"

STYLE_PROMPT_SUFFIX = (
    "authentic Indian folk-storybook 2D illustration, warm rich color palette, "
    "clean organic ink outlines, expressive character pose, atmospheric lighting, "
    "detailed storybook art, masterpiece."
)

CANONICAL_LORE_DATABASE = [
    {
        "id": "abhimanyu_chakravyuha",
        "keywords": [
            "abhimanyu", "अभिमन्यु", "jayadratha", "जयद्रथ", "chakravyuha", "चक्रव्यूह",
            "krishna strategy", "कृष्ण की रणनीति", "अर्जुन की प्रतिज्ञा", "arjuna vow",
            "mahabharat", "mahabharata", "महाभारत", "kurukshetra", "कुरुक्षेत्र",
            "arjun", "arjuna", "अर्जुन", "pandav", "pandavas", "पांडव", "kaurav", "कौरव",
            "duryodhan", "दुर्योधन", "drona", "द्रोणाचार्य", "bhishma", "भीष्म", "karna", "कर्ण",
            "folklore chronicles"
        ],
        "title": "महाभारत: चक्रव्यूह में अभिमन्यु और अर्जुन की प्रतिज्ञा",
        "characters": ["अभिमन्यु (अर्जुन का वीर 16 वर्षीय पुत्र)", "अर्जुन (गांडीवधारी पांडव)", "श्री कृष्ण (दिव्य सखा व सारथी)", "जयद्रथ (कौरव पक्षीय सिंधु नरेश)", "कौरव महारथी (द्रोण, कर्ण, दुर्योधन)"],
        "canonical_beats": [
            "कुरुक्षेत्र के 13वें दिन गुरु द्रोणाचार्य ने पांडवों के विनाश हेतु अभेद्य चक्रव्यूह की रचना की। अर्जुन संशप्तकों से युद्ध करने दूर गए थे और पांडव सेना में केवल 16 वर्षीय वीर बालक अभिमन्यु ही इसमें प्रवेश का रहस्य जानता था।",
            "अभिमन्यु ने अकेले ही चक्रव्यूह भेदकर भीतर भीषण संहार मचा दिया। उसने अकेले ही दुर्योधन के पुत्र लक्ष्मण का वध किया तथा द्रोण, कर्ण और दुःशासन जैसे महाधनुर्धरों के दिव्यास्त्र काटकर कौरव सेना में भगदड़ मचा दी।",
            "सिंधु नरेश जयद्रथ ने शिव जी के वरदान से चारों पांडवों को चक्रव्यूह के प्रथम द्वार पर ही रोक दिया। भीतर अकेले फंसे निहत्थे अभिमन्यु का रथ और गांडीव-समान धनुष सात महारथियों ने अधर्म से तोड़ दिया; तब वीर ने रथ का पहिया उठाकर अंतिम श्वास तक युद्ध किया।",
            "संध्या समय पुत्र के नृशंस वध का समाचार सुनकर गांडीवधारी अर्जुन शोक से विह्वल होकर फूट-फूटकर रो पड़े। तब अर्जुन ने त्रैलोक्य को कंपाने वाली भीषण प्रतिज्ञा ली: 'कल सूर्यास्त से पूर्व जयद्रथ का वध करूंगा, अन्यथा स्वयं चिता में भस्म हो जाऊंगा।' ",
            "चौदहवें दिन योगेश्वर श्री कृष्ण ने सुदर्शन चक्र से सूर्य को ढककर सूर्यास्त का दिव्य भ्रम रचा। जयद्रथ को सामने पाकर कृष्ण के संकेत पर अर्जुन ने पाशुपतास्त्र चलाकर जयद्रथ का मस्तक काटकर उसके पिता की गोद में गिरा दिया।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: चक्रव्यूह की रचना",
                "badge": "॥ द्रोणाचार्य व अभिमन्यु ॥",
                "fact": "कुरुक्षेत्र का अभेद्य चक्रव्यूह",
                "shot_a": "Guru Dronacharya and Kaurava warriors forming the circular Chakravyuha formation at Kurukshetra battlefield",
                "shot_b": "Sixteen year old Abhimanyu in warrior armor with bow entering the first gate of Chakravyuha"
            },
            {
                "title": "अध्याय २: महापराक्रमी अभिमन्यु",
                "badge": "॥ वीर अभिमन्यु ॥",
                "fact": "कौरव महारथियों में हाहाकार",
                "shot_a": "Brave Abhimanyu in golden chariot shooting divine arrows defeating Kaurava warriors",
                "shot_b": "Abhimanyu vanquishing Lakshmana Kumar and fighting Duhshasana fiercely"
            },
            {
                "title": "अध्याय ३: धर्मयुद्ध का अंत",
                "badge": "॥ चक्रव्यूह में एकाकी वीर ॥",
                "fact": "रथ के पहिये से अंतिम युद्ध",
                "shot_a": "Seven Kaurava Maharathis surrounding unarmed wounded Abhimanyu dishonorably",
                "shot_b": "Abhimanyu fiercely wielding a broken wooden chariot wheel to fight against overwhelming odds"
            },
            {
                "title": "अध्याय ४: गांडीवधारी की भीषण प्रतिज्ञा",
                "badge": "॥ गांडीवधारी अर्जुन ॥",
                "fact": "सूर्यास्त से पूर्व जयद्रथ वध की शपथ",
                "shot_a": "Arjuna and Lord Krishna returning at dusk weeping over fallen Abhimanyu",
                "shot_b": "Arjuna holding Gandiva bow taking solemn sacred vow to slay Jayadratha before sunset"
            },
            {
                "title": "अध्याय ५: जयद्रथ वध व प्रतिज्ञा पूर्ति",
                "badge": "॥ योगेश्वर कृष्ण व अर्जुन ॥",
                "fact": "सृष्टि में धर्म की पुनर्स्थापना",
                "shot_a": "Lord Krishna raising Sudarshan Chakra obscuring the setting sun on Kurukshetra battlefield",
                "shot_b": "Arjuna shooting divine celestial arrow decapitating Jayadratha as Lord Krishna guides the chariot"
            }
        ]
    },
    {
        "id": "hanuman_surya",
        "keywords": [
            "hanuman", "हनुमान", "surya", "सूर्य", "sun fruit", "फल समझकर", "maruti", "मारुति", "vajra", "वज्र",
            "bajrangbali", "बजरंगबली", "anjaneya", "पवनपुत्र", "bal hanuman", "बाल हनुमान"
        ],
        "title": "श्री बाल हनुमान और सूर्य देव की कथा",
        "characters": ["बाल मारुति / हनुमान (अंजनी-पवनपुत्र)", "भगवान सूर्य (प्रकाश के देव)", "देवराज इंद्र (ऐरावत सवार)", "पवनदेव (वायु के स्वामी)"],
        "canonical_beats": [
            "बाल्यकाल में नटखट मारुति को प्रातःकाल अत्यंत तीव्र भूख लगी। तभी पूर्व दिशा के क्षितिज पर उदित होते तेजस्वी, लाल सूर्य देव को देखकर बालक ने उन्हें एक मीठा, स्वादिष्ट फल समझ लिया और उसे खाने का बाल-हठ कर बैठे।",
            "माता अंजना की दृष्टि हटते ही बाल मारुति ने अपने दोनों हाथ फैलाकर एक ही छलांग लगाई। वे वायु के प्रचंड वेग से सूर्य की ओर उड़ चले और देखते ही देखते अनंत आकाश को लांघकर सौरमंडल के समीप पहुंच गए।",
            "सूर्य को निगलने से संपूर्ण ब्रह्मांड में अंधकार छाने लगा। तब देवराज इंद्र ने ऐरावत पर सवार होकर क्रोध में अपने अमोघ वज्र से बालक की ठोड़ी यानी हनु पर घातक प्रहार किया, जिससे वे अचेत होकर पृथ्वी पर गिर पड़े।",
            "अपने निष्पाप पुत्र को मूर्छित देखकर क्रोधित पवनदेव ने समस्त तीनों लोकों से प्राणवायु का संचार पूर्णतः रोक दिया। समस्त देवी-देवता और जीव-जंतु श्वास रुकने से व्याकुल होकर त्राहि-त्राहि करने लगे।",
            "सृष्टि पर आए प्रलय को टालने हेतु ब्रह्मा जी और समस्त देवताओं ने बालक को पुनर्जीवित किया। महादेव ने असीम शक्ति दी, ब्रह्मा जी ने अमरता का वरदान दिया और ठोड़ी पर वज्र के आघात के कारण बालक का नाम सदा के लिए 'हनुमान' अमर हुआ।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: सूर्य फल का कौतुक",
                "badge": "॥ बाल मारुति ॥",
                "fact": "उदित सूर्य को मीठा फल समझा",
                "shot_a": "Child Maruti Hanuman looking up at the glowing golden red morning sun in the sky",
                "shot_b": "Bal Hanuman with arms outstretched leaping joyfully towards the blazing sun"
            },
            {
                "title": "अध्याय २: अनंत आकाश में छलांग",
                "badge": "॥ अंजनी पुत्र हनुमान ॥",
                "fact": "वायु वेग से सूर्य की ओर उड़ान",
                "shot_a": "Lord Hanuman flying through celestial clouds with incredible cosmic speed",
                "shot_b": "Hanuman reaching towards the glowing sun sphere in the deep blue sky"
            },
            {
                "title": "अध्याय ३: देवराज इंद्र का वज्र प्रहार",
                "badge": "॥ देवराज इंद्र व ऐरावत ॥",
                "fact": "अमोघ वज्र से ठोड़ी पर प्रहार",
                "shot_a": "Devraj Indra riding the majestic divine white elephant Airavata in storm clouds",
                "shot_b": "Indra hurling the glowing lightning Vajra thunderbolt striking child Hanuman"
            },
            {
                "title": "अध्याय ४: पवनदेव का महाक्रोध",
                "badge": "॥ क्रोधित पवनदेव ॥",
                "fact": "तीनों लोकों में प्राणवायु रुकी",
                "shot_a": "Pavandev the wind god cradling unconscious child Hanuman in grief and fury",
                "shot_b": "Cosmic realm gasping as life breath stops, devas in panic across the universe"
            },
            {
                "title": "अध्याय ५: देवताओं का दिव्य वरदान",
                "badge": "॥ अमर वीर हनुमान ॥",
                "fact": "अष्टसिद्धि और अमरता का वरदान",
                "shot_a": "Lord Brahma with four heads surrounded by celestial Devas blessing revived Hanuman",
                "shot_b": "Lord Hanuman standing radiant with divine glowing aura and immortal boons"
            }
        ]
    },
    {
        "id": "krishna_govardhan",
        "keywords": [
            "govardhan", "गोवर्धन", "krishna indra", "इंद्र का मानमर्दन", "गिरिराज", "मूसलाधार बारिश",
            "krishna", "कृष्ण", "श्रीकृष्ण", "कान्हा", "kanha", "gokul", "गोकुल", "vrindavan", "वृंदावन",
            "makhan", "माखन", "brij", "ब्रज"
        ],
        "title": "श्री कृष्ण और गोवर्धन पर्वत की कथा",
        "characters": ["बाल कृष्ण (नंदलाला)", "देवराज इंद्र (अहंकारी)", "गोकुलवासी / गोप-गोपिकाएं", "गिरिराज गोवर्धन"],
        "canonical_beats": [
            "गोकुलवासी प्रतिवर्ष की भांति देवराज इंद्र के यज्ञ की तैयारी कर रहे थे। बाल कृष्ण ने नंदबाबा को समझाया कि वर्षा करना इंद्र का कर्तव्य है, हमें तो पालनहार गोवर्धन पर्वत और गायों की पूजा करनी चाहिए।",
            "समस्त ब्रजवासियों ने श्री कृष्ण की बात मानकर गिरिराज गोवर्धन की परिक्रमा और पूजा की। यह देखकर अहंकारी इंद्र का मान भंग हुआ और वे अत्यधिक क्रोधित हो गए।",
            "क्रोध में आकर इंद्र ने मेघों को आज्ञा दी कि वे गोकुल पर प्रलयंकारी मूसलाधार वर्षा और भयानक वज्रपात कर ब्रज को जलमग्न कर दें; चारों ओर हाहाकार मच गया।",
            "समस्त गोकुलवासियों और मूक पशुओं की रक्षा हेतु 7 वर्षीय नन्हे कृष्ण ने विशाल गोवर्धन पर्वत को अपनी सबसे छोटी उंगली पर एक छत्र की भांति सहजता से उठा लिया।",
            "लगातार सात दिनों तक समस्त ब्रज पर्वत की छत्रछाया में सुरक्षित रहा। अंततः इंद्र का घमंड चूर-चूर हो गया, उन्होंने श्री कृष्ण के चरणों में गिरकर क्षमा मांगी और वर्षा रोक दी।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: ब्रज में यज्ञ की तैयारी",
                "badge": "॥ नंदलाला श्री कृष्ण ॥",
                "fact": "इंद्र यज्ञ के स्थान पर गोवर्धन पूजा",
                "shot_a": "Brajvasis preparing for annual Indra yajna as young Krishna speaks with Nandababa",
                "shot_b": "Krishna convincing the cowherd elders of Vrindavan with a gentle smile"
            },
            {
                "title": "अध्याय २: गिरिराज गोवर्धन की पूजा",
                "badge": "॥ गिरिराज गोवर्धन ॥",
                "fact": "गोवर्धन परिक्रमा व महाआरती",
                "shot_a": "Vrindavan villagers with holy cows performing grand Govardhan puja and parikrama",
                "shot_b": "Sacred Govardhan hill adorned with flowers, lamps, and offerings"
            },
            {
                "title": "अध्याय ३: इंद्र का प्रलयंकारी कोप",
                "badge": "॥ देवराज इंद्र का क्रोध ॥",
                "fact": "मूसलाधार वर्षा व वज्रपात",
                "shot_a": "Devraj Indra on dark storm clouds commanding the Samvartaka clouds to destroy Gokul",
                "shot_b": "Torrential deluge, lightning strikes, and rising floodwaters threatening Braj"
            },
            {
                "title": "अध्याय ४: कनिष्ठिका पर गोवर्धन धारण",
                "badge": "॥ गोवर्धनधारी कृष्ण ॥",
                "fact": "छोटी उंगली पर विशाल पर्वत",
                "shot_a": "Seven year old Lord Krishna effortlessly lifting the massive Mount Govardhan on his little finger",
                "shot_b": "All villagers, gopis, and cows safely sheltering peacefully under the mountain umbrella"
            },
            {
                "title": "अध्याय ५: इंद्र का मानमर्दन व क्षमा",
                "badge": "॥ नतमस्तक इंद्र ॥",
                "fact": "इंद्र की क्षमा याचना व शांति",
                "shot_a": "Humbled Indra bowing down with folded hands touching Lord Krishna's lotus feet",
                "shot_b": "Sun shining golden over green Vrindavan as rains stop and celebrations begin"
            }
        ]
    },
    {
        "id": "panchatantra_rabbit_lion",
        "keywords": [
            "rabbit lion", "खरगोश और शेर", "bhasuraka", "भासुरक", "well reflection", "कुएं में परछाई",
            "panchatantra lion", "panchatantra", "पंचतंत्र", "bhasuraka lion", "भासुरक सिंह", "खरगोश"
        ],
        "title": "पंचतंत्र: चतुर खरगोश और अहंकारी शेर (भासुरक)",
        "characters": ["भासुरक (क्रूर अहंकारी सिंह)", "चतुर नन्हा खरगोश", "जंगल के अन्य भयभीत पशु"],
        "canonical_beats": [
            "एक विशाल घने जंगल में भासुरक नाम का क्रूर शेर प्रतिदिन अनेक निर्दोष पशुओं का अकारण संहार करता था। पशुओं ने मिलकर तय किया कि प्रतिदिन एक पशु स्वयं शेर का भोजन बनने जाएगा।",
            "एक दिन एक छोटे चतुर खरगोश की बारी आई। उसने अपनी बुद्धि और युक्ति से जंगल को इस अत्याचारी हिंसक शेर से सदा के लिए मुक्त कराने की एक गुप्त योजना बनाई।",
            "खरगोश जानबूझकर बहुत देर से पहुंचा। भूखे भासुरक ने दहाड़कर देरी का कारण पूछा तो खरगोश बोला: 'महाराज! रास्ते में मुझे एक और महाबलशाली शेर मिला जो खुद को जंगल का सम्राट बता रहा था।' ",
            "क्रोध से पागल होकर भासुरक ने कहा: 'मुझे तुरंत उस दूसरे शेर के पास ले चलो!' चतुर खरगोश उसे जंगल के एक अत्यंत गहरे प्राचीन कुएं के पास ले गया।",
            "कुएं के गहरे जल में अपनी ही परछाई देखकर और अपनी भयानक गर्जना की गूंज सुनकर भासुरक ने उसे शत्रु शेर समझा और उस पर आक्रमण करने के लिए कुएं में कूदकर मृत्यु को प्राप्त हुआ।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: क्रूर भासुरक का आतंक",
                "badge": "॥ भासुरक सिंह ॥",
                "fact": "जंगल के जीवों में भय का साम्राज्य",
                "shot_a": "Fierce lion Bhasuraka roaring on a rocky cliff terrifying jungle animals",
                "shot_b": "Frightened deer, monkeys, and animals gathering under the forest canopy"
            },
            {
                "title": "अध्याय २: चतुर खरगोश की युक्ति",
                "badge": "॥ नन्हा चतुर खरगोश ॥",
                "fact": "बुद्धि बल से मुक्ति की गुप्त योजना",
                "shot_a": "Clever little rabbit deep in thought sitting under a banyan tree",
                "shot_b": "Rabbit walking deliberately slowly with confident clever expression"
            },
            {
                "title": "अध्याय ३: भूखे सिंह का क्रोध",
                "badge": "॥ क्रोधित भासुरक ॥",
                "fact": "दूसरे सम्राट सिंह की मनगढ़ंत कहानी",
                "shot_a": "Hungry furious lion pacing outside his den with fangs bared",
                "shot_b": "Rabbit bowing respectfully telling the tale of another powerful lion"
            },
            {
                "title": "अध्याय ४: प्राचीन कुएं की ओर प्रयाण",
                "badge": "॥ रहस्यमयी कुआं ॥",
                "fact": "गहरे जल का गुप्त जाल",
                "shot_a": "Rabbit leading the raging roaring lion through thick jungle path",
                "shot_b": "Ancient deep stone stepped well surrounded by moss and roots"
            },
            {
                "title": "अध्याय ५: अहंकार का विनाश",
                "badge": "॥ बुद्धि की विजय ॥",
                "fact": "परछाई पर कूदकर सिंह का अंत",
                "shot_a": "Lion looking down into the deep well seeing his own reflection roaring back",
                "shot_b": "Clever rabbit celebrating as the jungle is saved from tyranny forever"
            }
        ]
    },
    {
        "id": "rama_vanvas_kevat",
        "keywords": [
            "vanvas", "वनवास", "kevat", "केवट", "boat", "नाव", "चरणामृत",
            "rama", "ram", "श्रीराम", "राम", "ramayana", "ramayan", "रामायण",
            "odyssey", "ayodhya", "अयोध्या", "dasharath", "दशरथ", "sita", "सीता",
            "lakshman", "लक्ष्मण", "ganga", "गंगा"
        ],
        "title": "रामायण: प्रभु श्री राम का वनवास और केवट प्रसंग",
        "characters": ["मर्यादा पुरुषोत्तम श्री राम", "माता जानकी (सीता)", "अनुज लक्ष्मण", "भक्त निषादराज केवट"],
        "canonical_beats": [
            "पिता राजा दशरथ के वचन की रक्षा हेतु प्रभु श्री राम, माता सीता और लक्ष्मण 14 वर्ष के वनवास के लिए अयोध्या की राजसी सुख-सुविधाएं त्याग कर वन मार्ग पर निकल पड़े।",
            "पवित्र गंगा तट पर पहुंचकर प्रभु श्री राम ने निषादराज केवट से नदी पार कराने के लिए नौका मांगी, किंतु अनन्य भक्त केवट ने एक अद्भुत शर्त रख दी।",
            "केवट ने हाथ जोड़कर कहा: 'प्रभु! आपकी चरण-धूलि के स्पर्श से अहिल्या पत्थर से नारी बन गई थी। मेरी नाव तो काठ की है, कहीं यह भी नारी न बन जाए! पहले मुझे आपके चरण धोने दीजिए।' ",
            "केवट ने अपने काठ के कठौते में गंगाजल भरकर बड़े प्रेम और श्रद्धा से प्रभु राम के पवित्र चरण धोए और समस्त परिवार सहित उस अमृत तुल्य चरणोदक का पान किया।",
            "असीम तृप्ति और मोक्ष का आनंद पाकर केवट ने प्रभु को सकुशल गंगा पार कराया; श्री राम ने उसे गले लगाकर अनन्य भक्ति और भवसागर से मुक्ति का वरदान दिया।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: अयोध्या से वन गमन",
                "badge": "॥ मर्यादा पुरुषोत्तम राम ॥",
                "fact": "चौदह वर्ष का कठिन वनवास",
                "shot_a": "Rama, Sita, and Lakshmana in simple ascetic hermit robes leaving Ayodhya",
                "shot_b": "Sita walking gracefully between Rama and Lakshmana on forest pathway"
            },
            {
                "title": "अध्याय २: पवित्र गंगा तट का आगमन",
                "badge": "॥ सुरसरि गंगा तट ॥",
                "fact": "गंगा पार करने की अभिलाषा",
                "shot_a": "Holy sacred Ganga river flowing gently under morning sun rays",
                "shot_b": "Lord Rama standing serenely at the sandy bank looking across the river"
            },
            {
                "title": "अध्याय ३: भक्त केवट की पावन हठ",
                "badge": "॥ निषादराज केवट ॥",
                "fact": "चरण धोने की अनूठी शर्त",
                "shot_a": "Devout boatman Kevat folding hands with tears of devotion before Rama",
                "shot_b": "Kevat gesturing to his wooden boat with innocent reverent smile"
            },
            {
                "title": "अध्याय ४: पावन चरण पखारना",
                "badge": "॥ दिव्य चरणामृत ॥",
                "fact": "काठ के कठौते में गंगाजल",
                "shot_a": "Kevat reverently washing Lord Rama's lotus feet with Ganga water in wooden bowl",
                "shot_b": "Kevat and his family drinking the sacred charanamrit with ecstatic bliss"
            },
            {
                "title": "अध्याय ५: भवसागर तारने का वरदान",
                "badge": "॥ अनन्य भक्ति का फल ॥",
                "fact": "प्रभु का आलिंगन व मोक्ष",
                "shot_a": "Rama, Sita, and Lakshmana crossing sacred Ganga river in Kevat's wooden boat",
                "shot_b": "Lord Rama embracing Kevat with divine grace granting eternal devotion"
            }
        ]
    },
    {
        "id": "samudra_manthan",
        "keywords": [
            "samudra manthan", "समुद्र मंथन", "halahal", "हलाहल", "neelkanth", "नीलकंठ", "amrit", "अमृत मंथन",
            "shiva", "शिव", "mahadev", "महादेव", "bholenath", "भोलेनाथ", "rudra", "रुद्र", "parvati", "पार्वती"
        ],
        "title": "पौराणिक गाथा: समुद्र मंथन और नीलकंठ महादेव",
        "characters": ["देवाधिदेव महादेव शिव (नीलकंठ)", "माता पार्वती", "देवता और असुर", "वासुकी नाग व मंदराचल पर्वत"],
        "canonical_beats": [
            "देवताओं और असुरों ने मिलकर अमरता का अमृत पाने के लिए मंदराचल पर्वत को मथानी और वासुकी नाग को नेती बनाकर क्षीरसागर का महामंथन प्रारंभ किया।",
            "मंथन के प्रारंभ में ही भयानक 'हलाहल' कालकूट विष का विस्फोट हुआ, जिसकी प्रलयंकारी ज्वाला और विषैले धुएं से तीनों लोकों के जीव-जंतु झुलसने लगे।",
            "समस्त देवता और दानव भयभीत होकर महादेव की शरण में भागे; तब संपूर्ण चराचर जगत की रक्षा हेतु केवल देवाधिदेव महादेव शिव आगे आए।",
            "भगवान शिव ने बिना किसी संकोच के उस ब्रह्मांड-घाती हलाहल विष को अपनी हथेली पर रखकर एक ही घूंट में पी लिया।",
            "माता पार्वती ने विष के तीक्ष्ण प्रभाव को शिव जी के कंठ में ही अपनी शक्ति से थाम लिया, जिससे उनका कंठ नीला पड़ गया और वे सदा के लिए 'नीलकंठ' कहलाए।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: क्षीरसागर का महामंथन",
                "badge": "॥ देव-दानव मंथन ॥",
                "fact": "अमृत प्राप्ति हेतु महामंथन",
                "shot_a": "Devas and Asuras churning the milk ocean using Mount Mandara and serpent Vasuki",
                "shot_b": "Cosmic Kurma turtle supporting the churning mountain in the deep ocean"
            },
            {
                "title": "अध्याय २: कालकूट हलाहल का विस्फोट",
                "badge": "॥ प्रलयंकारी हलाहल ॥",
                "fact": "तीनों लोकों को भस्म करती विषज्वाला",
                "shot_a": "Deadly blue-black burning Halahal poison emerging with boiling smoke from the ocean",
                "shot_b": "Terrified Devas and Asuras shielding their faces from the blinding toxic fumes"
            },
            {
                "title": "अध्याय ३: देवाधिदेव शिव की शरण",
                "badge": "॥ कैलाशपति महादेव ॥",
                "fact": "सृष्टि रक्षा का एकमात्र संबल",
                "shot_a": "Devas and sages arriving at snow-capped Mount Kailash praying with folded hands",
                "shot_b": "Lord Shiva sitting in deep serene meditation opening compassionate eyes"
            },
            {
                "title": "अध्याय ४: विषपान का महात्याग",
                "badge": "॥ महादेव का महात्याग ॥",
                "fact": "हथेली पर हलाहल विष का पान",
                "shot_a": "Lord Shiva gathering the burning glowing Halahal poison into his palm",
                "shot_b": "Mahadev drinking the cosmic poison fearlessly to protect all living beings"
            },
            {
                "title": "अध्याय ५: सदाशिव नीलकंठ",
                "badge": "॥ नीलकंठ महादेव ॥",
                "fact": "माता पार्वती द्वारा कंठ में विष थामना",
                "shot_a": "Goddess Parvati placing her gentle hand on Shiva's throat turning it glowing blue",
                "shot_b": "Lord Shiva as radiant Neelkanth blessing the universe with moon in matted hair"
            }
        ]
    },
    {
        "id": "narasimha_prahlada",
        "keywords": [
            "narasimha", "नरसिंह", "prahlada", "प्रह्लाद", "hiranyakashipu", "हिरण्यकश्यप",
            "खंभा", "holika", "होलिका", "bhagavata"
        ],
        "title": "श्रीमद्भागवत: भक्त प्रह्लाद और भगवान नरसिंह अवतार",
        "characters": ["परम भक्त प्रह्लाद", "भगवान नरसिंह (श्री हरि विष्णु अवतार)", "असुरराज हिरण्यकश्यप"],
        "canonical_beats": [
            "असुरराज हिरण्यकश्यप ने ब्रह्मा जी से वरदान पाकर स्वयं को भगवान घोषित कर दिया, किंतु उसका अपना पुत्र प्रह्लाद नारायण का अनन्य निष्काम भक्त निकला।",
            "असुर ने प्रह्लाद को मारने के अनेक नृशंस यत्न किए—ऊंचे पर्वत से गिराया, विष पिलाया, होलिका की चिता में बैठाया—पर श्री हरि ने हर बार उसकी रक्षा की।",
            "अहंकार में चूर असुर ने सभा के पाषाण खंभे पर गदा मारकर दहाड़ लगाई: 'कहाँ है तेरा नारायण? क्या इस निर्जीव खंभे में भी है?' प्रह्लाद ने शांत भाव से कहा: 'प्रभु सर्वत्र हैं।' ",
            "उसी क्षण आकाश को फाड़ देने वाली गर्जना के साथ खंभा फटा और आधे नर व आधे सिंह के महाभयानक रूप में भगवान नरसिंह साक्षात प्रकट हुए।",
            "गोधूलि वेला में, महल की देहरी पर बैठकर, नरसिंह देव ने अपने तीक्ष्ण नाखूनों से अधर्मी हिरण्यकश्यप का वध कर भक्त प्रह्लाद के विश्वास की रक्षा की।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: अभिमानी असुरराज व बाल भक्त",
                "badge": "॥ भक्त प्रह्लाद ॥",
                "fact": "नारायण नाम की अखंड निष्ठा",
                "shot_a": "Demon king Hiranyakashipu on golden throne glaring at gentle young Prahlada",
                "shot_b": "Young Prahlada with hands folded chanting Om Namo Narayanaya with peaceful smile"
            },
            {
                "title": "अध्याय २: ईश्वरीय कृपा व अखंड रक्षा",
                "badge": "॥ श्री हरि की रक्षा ॥",
                "fact": "अग्नि व विष से बाल भक्त सुरक्षित",
                "shot_a": "Prahlada sitting unharmed in blazing fire as Holika burns to ashes",
                "shot_b": "Divine golden aura protecting Prahlada from venomous snakes and poison"
            },
            {
                "title": "अध्याय ३: पाषाण खंभे पर गदा प्रहार",
                "badge": "॥ अहंकारी की दहाड़ ॥",
                "fact": "निर्जीव खंभे में परमात्मा की खोज",
                "shot_a": "Furious Hiranyakashipu striking a massive palace stone pillar with heavy golden mace",
                "shot_b": "The stone pillar cracking with explosive lightning and cosmic vibrations"
            },
            {
                "title": "अध्याय ४: भगवान नरसिंह का प्राकट्य",
                "badge": "॥ भगवान नरसिंह ॥",
                "fact": "आधे नर व आधे सिंह का दिव्य रूप",
                "shot_a": "Lord Narasimha bursting out from the shattered stone pillar with lion face and human torso",
                "shot_b": "Fierce glowing eyes and majestic mane of Narasimha shaking the demonic palace"
            },
            {
                "title": "अध्याय ५: अधर्म का विनाश",
                "badge": "॥ धर्म की पुनर्स्थापना ॥",
                "fact": "गोधूलि वेला में देहरी पर वध",
                "shot_a": "Lord Narasimha seated on palace threshold at twilight slaying the demon king with sharp nails",
                "shot_b": "Narasimha gently calming down and blessing child Prahlada with loving hand"
            }
        ]
    },
    {
        "id": "jatayu_moksha",
        "keywords": [
            "jatayu", "जटायु", "ravana sitha", "सीता हरण", "ravana fight", "पंख",
            "ravana", "रावण", "giddhraj", "गिद्धराज"
        ],
        "title": "रामायण: धर्मवीर गिद्धराज जटायु का बलिदान",
        "characters": ["गिद्धराज जटायु", "लंकानरेश रावण", "माता सीता", "प्रभु श्री राम"],
        "canonical_beats": [
            "दुष्ट लंकानरेश रावण कपट से माता सीता का हरण कर पुष्पक विमान से आकाश मार्ग द्वारा लंका की ओर तीव्र गति से ले जा रहा था।",
            "माता सीता का कारुणिक क्रंदन सुनकर वृद्ध गिद्धराज जटायु ने अधर्म के विरुद्ध आकाश में अकेले ही रावण के समक्ष भीषण युद्ध की घोषणा कर दी।",
            "जटायु ने अपनी तीखी चोंच और पंजों से रावण के सारथी, धनुष और रथ को क्षत-विक्षत कर दिया, किंतु रावण ने अपनी चंद्रहास खड्ग से उनके पंख काट डाले।",
            "रक्त से लथपथ होकर पृथ्वी पर गिरे जटायु ने प्रभु श्री राम के आगमन तक अपने प्राणों को हठपूर्वक रोके रखा।",
            "श्री राम के आने पर जटायु ने सीता हरण का पूरा वृत्तांत बताया और प्रभु की गोद में अपने प्राण त्यागे; श्री राम ने अश्रुपूर्ण नेत्रों से उनका अंतिम संस्कार किया।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: गगन मार्ग में सीता हरण",
                "badge": "॥ आर्तनाद ॥",
                "fact": "पुष्पक विमान में बंदी माता सीता",
                "shot_a": "Ten-headed Ravana flying in aerial chariot abducting weeping Goddess Sita through clouds",
                "shot_b": "Mother Sita looking down dropping her golden ornaments and crying out for help"
            },
            {
                "title": "अध्याय २: धर्मवीर जटायु का महायुद्ध",
                "badge": "॥ गिद्धराज जटायु ॥",
                "fact": "अधर्म के विरुद्ध अकेले युद्ध",
                "shot_a": "Majestic giant bird king Jatayu swooping from mountain peak into stormy sky",
                "shot_b": "Jatayu attacking Ravana's chariot with sharp claws and beak tearing weapons"
            },
            {
                "title": "अध्याय ३: चंद्रहास खड्ग का वार",
                "badge": "॥ शौर्य व बलिदान ॥",
                "fact": "पंख कटने पर भी अटूट साहस",
                "shot_a": "Ravana drawing the gleaming celestial Chandrahas sword striking Jatayu's wings",
                "shot_b": "Wounded Jatayu falling slowly through the clouds toward the forest below"
            },
            {
                "title": "अध्याय ४: प्रभु श्री राम का आगमन",
                "badge": "॥ अंतिम श्वास ॥",
                "fact": "सीता हरण की अंतिम सूचना",
                "shot_a": "Rama and Lakshmana rushing through the forest finding the dying giant bird",
                "shot_b": "Lord Rama gently holding Jatayu's head with tears of sorrow and reverence"
            },
            {
                "title": "अध्याय ५: जटायु मोक्ष व अंतिम संस्कार",
                "badge": "॥ परम गति मोक्ष ॥",
                "fact": "प्रभु की गोद में प्राण त्याग",
                "shot_a": "Jatayu passing peacefully into divine light resting in Lord Rama's embrace",
                "shot_b": "Rama and Lakshmana performing sacred Vedic funeral rites honoring heroic Jatayu"
            }
        ]
    },
    {
        "id": "panchatantra_monkey_crocodile",
        "keywords": [
            "monkey crocodile", "बंदर और मगरमच्छ", "rose apple", "जामुन", "crocodile wife",
            "कलेजा", "monkey", "बंदर", "वानर", "crocodile", "मगरमच्छ"
        ],
        "title": "पंचतंत्र: चतुर बंदर और मूर्ख मगरमच्छ",
        "characters": ["रक्तमुख (चतुर बंदर)", "करालमुख (मगरमच्छ)", "मगरमच्छ की दुष्ट पत्नी"],
        "canonical_beats": [
            "नदी तट पर विशाल जामुन के वृक्ष पर रक्तमुख नाम का बुद्धिमान बंदर रहता था और उसकी मित्रता नदी में रहने वाले एक मगरमच्छ करालमुख से हो गई।",
            "बंदर प्रतिदिन मगरमच्छ को मीठे जामुन खिलाता था और मगरमच्छ कुछ जामुन अपनी पत्नी के लिए भी ले जाता था।",
            "मगरमच्छ की दुष्ट पत्नी ने सोचा कि जो रोज इतने मीठे जामुन खाता है, उसका कलेजा कितना मीठा होगा! उसने बंदर का कलेजा खाने की हठ पकड़ ली।",
            "मगरमच्छ विवश होकर बंदर को पीठ पर बिठाकर घर ले जाने लगा और नदी के अथाह जल में अपनी पत्नी की कुटिल योजना बता दी।",
            "चतुर बंदर ने बिना घबराए कहा: 'अरे मित्र! कलेजा तो मैं जामुन के पेड़ की कोटर में ही सुरक्षित छोड़ आया हूँ!' मूर्ख मगरमच्छ वापस लौटा और बंदर कूदकर पेड़ पर चढ़ गया।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: जामुन के वृक्ष पर मित्रता",
                "badge": "॥ रक्तमुख बंदर ॥",
                "fact": "मीठे जामुन व निस्वार्थ मित्रता",
                "shot_a": "Clever monkey sitting on a lush green rose apple jamun tree on riverbank",
                "shot_b": "Monkey plucking ripe dark purple berries throwing them down to crocodile"
            },
            {
                "title": "अध्याय २: दुष्ट पत्नी की कुटिल इच्छा",
                "badge": "॥ कुटिल षड्यंत्र ॥",
                "fact": "बंदर का कलेजा खाने की हठ",
                "shot_a": "Crocodile carrying sweet berries to his greedy wife in the river depths",
                "shot_b": "Wife whispering deceitfully pretending to be sick demanding monkey's heart"
            },
            {
                "title": "अध्याय ३: नदी के अथाह जल में धोखा",
                "badge": "॥ संकट में मित्रता ॥",
                "fact": "गहरे पानी में भेद खुलना",
                "shot_a": "Monkey riding happily on the crocodile's scaly back in the middle of wide river",
                "shot_b": "Crocodile looking down sorrowfully confessing the dark truth to the monkey"
            },
            {
                "title": "अध्याय ४: चतुर बंदर का अद्भुत प्रत्युत्पन्नमतित्व",
                "badge": "॥ चतुर युक्ति ॥",
                "fact": "पेड़ की कोटर में सुरक्षित कलेजा",
                "shot_a": "Smart monkey keeping calm pointing back towards the distant riverbank",
                "shot_b": "Foolish crocodile turning around swimming hurriedly back toward the shore"
            },
            {
                "title": "अध्याय ५: विश्वासघात का सबक",
                "badge": "॥ बुद्धि बल की जय ॥",
                "fact": "धूर्तता पर प्रज्ञा की विजय",
                "shot_a": "Monkey leaping quickly from crocodile's back safely high onto the tree branches",
                "shot_b": "Monkey laughing safely atop the tree warning the ashamed crocodile never to return"
            }
        ]
    },
    {
        "id": "vishnu_dashavatara",
        "keywords": [
            "vishnu", "विष्णु", "vishnu's avatar", "विष्णु का अवतार", "avatar", "अवतार",
            "dashavatara", "दशावतार", "narayana", "नारायण", "matsya", "मत्स्य",
            "kurma", "कूर्म", "varaha", "वराह", "kalki", "कल्कि"
        ],
        "title": "श्रीमद्भागवत: भगवान श्री हरि विष्णु के दिव्य दशावतार",
        "characters": ["भगवान श्री हरि विष्णु", "मत्स्य अवतार", "कूर्म अवतार", "वराह देव", "भगवान कल्कि"],
        "canonical_beats": [
            "जब-जब पृथ्वी पर धर्म की हानि और अधर्म का बोलबाला होता है, तब-तब समस्त ब्रह्मांड के पालनहार भगवान श्री हरि विष्णु धर्म की पुनर्स्थापना हेतु दिव्य अवतार धारण करते हैं।",
            "प्रलय की भयानक बाढ़ से सृष्टि और पवित्र वेदों की रक्षा करने हेतु भगवान विष्णु ने विशाल स्वर्ण शल्कों वाले 'मत्स्य' अवतार में राजा सत्यव्रत की नौका को सुरक्षित पार लगाया।",
            "देवताओं और असुरों द्वारा क्षीरसागर मंथन के समय मंदराचल पर्वत को डूबने से बचाने के लिए श्री हरि ने विशाल 'कूर्म' (कच्छप) बनकर पर्वत को अपनी पीठ पर धारण किया।",
            "दैत्य हिरण्याक्ष द्वारा पृथ्वी को रसातल के अंधकार में डुबोने पर भगवान ने महाबलशाली 'वराह' रूप धारण कर दैत्य का संहार किया और पृथ्वी को अपने दंतों पर उठाकर पुनः स्थापित किया।",
            "सत्य और धर्म की अखंड रक्षा करते हुए भगवान विष्णु के यह दस दिव्य अवतार चराचर जगत में सदा-सदा के लिए प्रेरणा, मर्यादा और मोक्ष का अमर मार्ग प्रशस्त करते हैं।"
        ],
        "scene_anchors": [
            {
                "title": "अध्याय १: अवतार का पावन संकल्प",
                "badge": "॥ भगवान श्री हरि विष्णु ॥",
                "fact": "धर्म रक्षा हेतु युगे युगे अवतार",
                "shot_a": "Lord Vishnu resting serenely on the coiled celestial serpent Sheshanaga in the cosmic ocean",
                "shot_b": "Divine four-armed Lord Vishnu holding conch shell shankha and Sudarshan chakra with glowing aura"
            },
            {
                "title": "अध्याय २: प्रलय में मत्स्य अवतार",
                "badge": "॥ दिव्य मत्स्य अवतार ॥",
                "fact": "वेदों व सत्यव्रत की नौका की रक्षा",
                "shot_a": "Gigantic golden horned fish Matsya avatar swimming powerfully through cosmic deluge ocean waves",
                "shot_b": "King Satyavrata's wooden boat tied to the great horn of fish avatar in stormy waters"
            },
            {
                "title": "अध्याय ३: क्षीरसागर में कूर्म अवतार",
                "badge": "॥ महा कच्छप कूर्म ॥",
                "fact": "मंदराचल पर्वत को पीठ पर सहारा",
                "shot_a": "Giant cosmic tortoise Kurma avatar submerged in the churning milk ocean supporting Mount Mandara",
                "shot_b": "Devas and Asuras pulling serpent Vasuki as Kurma steadily upholds the cosmic mountain"
            },
            {
                "title": "अध्याय ४: रसातल से वराह अवतार",
                "badge": "॥ भगवान वराह देव ॥",
                "fact": "पृथ्वी को सागर से बाहर निकालना",
                "shot_a": "Mighty boar avatar Lord Varaha rising majestically from the deep dark celestial waters",
                "shot_b": "Varaha lifting Mother Earth Goddess Bhudevi safely on his golden tusks defeating darkness"
            },
            {
                "title": "अध्याय ५: धर्म की शाश्वत विजय",
                "badge": "॥ जगत्पालक नारायण ॥",
                "fact": "सृष्टि में दिव्य शांति व संतुलन",
                "shot_a": "Lord Vishnu standing radiant in yellow pitambara silk blessing the universe with raised hand",
                "shot_b": "The cosmic Dashavatara circular tableau of ten divine incarnations glowing in celestial heavens"
            }
        ]
    }
]


def get_canonical_grounding(story: str) -> Optional[Dict[str, Any]]:
    """Check if story concept references an authentic epic or folklore tale."""
    s_lower = story.lower()
    for entry in CANONICAL_LORE_DATABASE:
        if any(k.lower() in s_lower for k in entry["keywords"]):
            return entry
    return None


SYSTEM_PROMPT = """You are an elite, highly scholarly creative director and scriptwriter specializing in authentic Indian epics (Mahabharata, Ramayana, Puranas, Panchatantra).
Your absolute highest duty is SCRIPTURAL & CANONICAL FIDELITY and PROFESSIONAL SCREENWRITING QUALITY.

CRITICAL PRESENTATION & CANON RULES:
1. CANONICAL TRUTH ENFORCEMENT (ABSOLUTE FACTUAL INTEGRITY):
   - Adhere 100% to established scripture and folklore facts.
   - NEVER invent relationships:
     * Kunti is the MOTHER of the Pandavas (Pandu is their father; Arjuna is Kunti's son).
     * King Dasharatha is Lord Rama's father; Mata Sita accompanied Rama to exile (he did NOT leave his wife behind).
     * Krishna is Arjuna's divine friend, guide, and charioteer; Abhimanyu is Arjuna and Subhadra's heroic son.
   - NEVER invent false deaths or absurd actions (e.g. Arjuna was NEVER killed in Chakravyuha).
2. ZERO SENTENCE REPETITION & PROGRESSIVE STORYTELLING (CRITICAL):
   - EVERY SINGLE SCENE MUST HAVE 100% UNIQUE NARRATION.
   - NEVER repeat recurring boilerplate or filler clauses across scenes (e.g. NEVER repeat "और कुरु के सैनिकों को पराजित किया", "युद्ध की घोषणा की", "तीव्र वेग से", etc.).
   - Scene 1 covers ONLY the beginning/inciting beat.
   - Scene 2 covers ONLY the departure/unfolding action. NEVER repeat what happened in Scene 1!
   - Scene 3 covers ONLY the central battle/strike/conflict. NEVER repeat Scene 2!
   - Scene 4 covers ONLY the crisis/aftermath.
   - Scene 5 covers ONLY the resolution and divine boons/triumph.
3. Narration text MUST be in the requested target language (Hindi, Marathi, or English). Keep it dignified, deeply descriptive, poetic, and historically accurate (35-45 words per scene).
4. "chapter_title": Short headline in target language representing the authentic story beat (e.g. "अध्याय १: चक्रव्यूह का आह्वान").
5. "character_badge": Entity marker matching the authentic character active in this scene (e.g. "॥ मुख्य पात्र नाम ॥").
6. "callout_fact": 3-5 word key authentic insight in target language.
7. "image_prompt": Concrete, physical English visual description of the hero pose, deity, weapons, and setting (Shot A). Explicitly name the deity/warrior.
8. "image_prompt_b": Concrete, physical English visual description of the dynamic action or climax moment of this scene (Shot B).
9. Output STRICT JSON only. Do not wrap in markdown or add conversational filler.
"""

def build_user_prompt(story: str, language: str = "hi", num_scenes: int = 5) -> str:
    lang_name = "Hindi (Devanagari script)" if language == "hi" else ("Marathi (Devanagari script)" if language == "mr" else "English")
    canon = get_canonical_grounding(story)
    
    grounding_section = ""
    if canon:
        beats_text = "\n".join([f"  Scene {i+1} Beat: {b}" for i, b in enumerate(canon["canonical_beats"][:num_scenes])])
        grounding_section = f"""
AUTHORITATIVE CANONICAL REFERENCE (STRICT ADHERENCE MANDATORY):
Story Title: {canon['title']}
Authorized Characters: {', '.join(canon['characters'])}
Verified Canonical Storyline (Map each scene 1-to-1 to its corresponding beat):
{beats_text}

ABSOLUTE CANONICAL & SCRIPTWRITING RESTRICTIONS:
- Do NOT alter these verified facts.
- Do NOT invent fake relationships or false deaths.
- STRICT 1-TO-1 BEAT ASSIGNMENT: Scene 1 must use ONLY Scene 1 Beat. Scene 2 must use ONLY Scene 2 Beat. NEVER combine beats or repeat text across scenes!
- ZERO DUPLICATION: Never repeat sentences or phrases like 'तीव्र वेग से उड़ चले' or 'दिव्य वरदान प्रदान किया' across multiple scenes.
- In image_prompt (Shot A) and image_prompt_b (Shot B), explicitly name the characters, vehicles, weapons, and divine actions matching each beat!
"""
    else:
        grounding_section = f"""
STRICT USER-STORY FIDELITY:
- Follow ONLY the user's provided storyline faithfully across the {num_scenes} scenes in strict chronological progression.
- Write 35-45 words per scene to give full dramatic depth.
- ZERO REPETITION: Each scene must contain completely fresh sentences that advance the plot.
"""

    return f"""Story Concept: {story}
Target Language for Narration & Titles: {lang_name}
Target Number of Scenes: {num_scenes}
{grounding_section}
Generate a presentation reel plan as a JSON object with this exact structure:
{{
  "project_name": "Short English Slug",
  "series_title": "FOLKLORE CHRONICLES",
  "language": "{language}",
  "hook": "Single punchy headline in {lang_name}",
  "scenes": [
    {{
      "scene_index": 1,
      "chapter_title": "Chapter headline in {lang_name}",
      "character_badge": "॥ Entity Name ॥ in {lang_name}",
      "callout_fact": "3-5 word insight in {lang_name}",
      "narration_text": "35-45 words of completely unique, non-repetitive storytelling in {lang_name}",
      "image_prompt": "PURE ENGLISH detailed visual description naming character, hero pose and setting (Shot A)",
      "image_prompt_b": "PURE ENGLISH detailed visual description naming character, action or climax moment (Shot B)",
      "camera_motion": "push_in | pull_out | pan_left | pan_right | parallax"
    }}
  ]
}}
"""


GENERIC_PROGRESSION_BEATS: Dict[str, Dict[int, str]] = {
    "hi": {
        1: "प्रारंभिक काल में इस पावन कथा की आधारशिला रखी गई, जहां कर्तव्य और वचनबद्धता के एक महान संकल्प का जन्म हुआ।",
        2: "इस यात्रा में अनेक अप्रत्याशित संकट और कठिन बाधाएं सामने आईं, जिनका सामना अत्यंत धैर्य और अटूट साहस के साथ किया गया।",
        3: "संघर्ष अपने चरम बिंदु पर पहुंच गया, जहां दोनों पक्षों के बीच भीषण टकराव और निर्णायक मुकाबला प्रारंभ हुआ।",
        4: "संकट के इस मोड़ पर एक असाधारण मोड़ आया, जिसने पूरे परिदृश्य को बदल दिया और सत्य व निष्ठा की अग्निपरीक्षा ली।",
        5: "अंततः धर्म, सत्य और निष्ठा की जय हुई और यह अमर गाथा युगों-युगों के लिए प्रेरणा और गौरव का शाश्वत स्रोत बन गई।"
    },
    "mr": {
        1: "सुरुवातीच्या काळात या पवित्र कथेची पायाभरणी झाली, जिथे कर्तव्य आणि समर्पणाचा एक महान संकल्प जन्माला आला.",
        2: "या प्रवासात अनेक अनपेक्षित संकटे आणि आव्हाने समोर आली, ज्यांचा सामना अत्यंत धीराने आणि असीम धैर्याने केला गेला.",
        3: "हा संघर्ष आता त्याच्या निर्णायक टप्प्यावर पोहोचला, जिथे दोन्ही बाजूंमध्ये भीषण संघर्ष सुरू झाला.",
        4: "संकटाच्या या क्षणी एक विलक्षण वळण आले, ज्याने संपूर्ण परिस्थिती बदलून टाकली आणि सत्याची परीक्षा घेतली.",
        5: "शेवटी धर्म आणि सत्याचा विजय झाला आणि ही अमर गाथा युगायुगांसाठी प्रेरणेचा शाश्वत स्रोत बनली."
    },
    "en": {
        1: "In the dawn of this legendary chronicle, the sacred foundation was laid with a solemn vow of duty and honor.",
        2: "The noble journey met unforeseen trials and perilous obstacles, braved with steadfast courage and resolve.",
        3: "The conflict escalated to its fierce turning point, where destiny and virtue collided in decisive confrontation.",
        4: "At this critical juncture, an extraordinary twist unfolded, testing the limits of loyalty, truth, and sacrifice.",
        5: "Ultimately, righteousness and truth triumphed, etching this immortal epic into eternity as an enduring legend."
    }
}


def deduplicate_scenes_narration(scenes: List[Dict[str, Any]], canon: Optional[Dict[str, Any]] = None, language: str = "hi") -> None:
    """
    Guarantees zero repetitive sentences or recycled phrasing across scenes.
    - If canonical beats exist, strictly assigns pristine non-overlapping canonical beats.
    - For custom scenes, applies clause-level n-gram suppression and progressive fallback enrichment.
    """
    canonical_beats = canon.get("canonical_beats", []) if canon else []
    if canonical_beats:
        for i, sc in enumerate(scenes):
            if i < len(canonical_beats):
                sc["narration_text"] = canonical_beats[i]
        return

    seen_clauses = []
    seen_ngrams = set()
    lang_beats = GENERIC_PROGRESSION_BEATS.get(language, GENERIC_PROGRESSION_BEATS["hi"])

    for i, sc in enumerate(scenes):
        sc_num = sc.get("scene_index", i + 1)
        raw_text = sc.get("narration_text", "").strip()
        raw_clauses = [c.strip() for c in re.split(r'[।\.!\?\,]+', raw_text) if len(c.strip()) > 6]
        accepted_clauses = []

        for c in raw_clauses:
            c_norm = re.sub(r'[^\w\s]', '', c.lower())
            words = c_norm.split()
            if len(words) < 2:
                continue

            words_set = set(words)
            is_dup = False

            # Check 3-gram matches across previous scenes
            for k in range(len(words) - 2):
                tri = " ".join(words[k:k+3])
                if tri in seen_ngrams:
                    is_dup = True
                    break

            # Check clause overlap threshold (0.35)
            if not is_dup:
                for seen in seen_clauses:
                    seen_set = set(seen.split())
                    overlap = len(words_set & seen_set) / max(1, min(len(words_set), len(seen_set)))
                    if overlap > 0.35:
                        is_dup = True
                        break

            if not is_dup:
                accepted_clauses.append(c)
                seen_clauses.append(c_norm)
                for k in range(len(words) - 2):
                    seen_ngrams.add(" ".join(words[k:k+3]))

        cleaned_text = "। ".join(accepted_clauses).strip()
        if cleaned_text and not cleaned_text.endswith("।"):
            cleaned_text += "।"

        # If too short or completely duplicate, enrich with progressive narrative beat
        if len(cleaned_text.split()) < 15:
            fallback_beat = lang_beats.get(sc_num, lang_beats.get(5, ""))
            if cleaned_text:
                cleaned_text = f"{cleaned_text} {fallback_beat}"
            else:
                cleaned_text = fallback_beat

        sc["narration_text"] = cleaned_text


def _sanitize_image_prompt(prompt: str, story: str, scene_idx: int, default_shot: Optional[str] = None) -> str:
    """Ensure image_prompt is strictly English and high quality for image diffusion and search engines."""
    has_devanagari = any('\u0900' <= c <= '\u097F' for c in prompt)
    if has_devanagari or len(prompt.strip()) < 15 or "heroic character in action" in prompt.lower():
        if default_shot:
            prompt = default_shot
        else:
            canon = get_canonical_grounding(story)
            if canon:
                prompt = f"Authentic Indian folk storybook 2D illustration, {canon['id']} scene {scene_idx}: sacred epic scene, heroic character pose, atmospheric lighting"
            else:
                clean_story_subject = re.sub(r'[^\w\s]', '', story)[:40].strip() or "Indian folklore"
                prompt = f"Indian folk storybook 2D illustration of {clean_story_subject}, scene {scene_idx}: authentic traditional mythological scene, vibrant atmospheric lighting"
    # Append master style suffix if not already present
    if "folk-storybook" not in prompt.lower() and "folk storybook" not in prompt.lower() and "masterpiece" not in prompt.lower():
        prompt = f"{prompt}, {STYLE_PROMPT_SUFFIX}"
    return prompt


def clean_json_response(raw_text: str) -> str:
    """Extract valid JSON from potential markdown wrapping or text chatter."""
    raw_text = raw_text.strip()
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
    if match:
        return match.group(1).strip()
    start = raw_text.find("{")
    end = raw_text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return raw_text[start:end+1].strip()
    return raw_text


def plan_reel(story: str, language: str = "hi", num_scenes: int = 5, model: str = DEFAULT_MODEL) -> Dict[str, Any]:
    """Calls Ollama to generate a structured presentation scene plan with strict canonical fidelity."""
    user_prompt = build_user_prompt(story, language, num_scenes)
    payload = {
        "model": model,
        "prompt": f"{SYSTEM_PROMPT}\n\n{user_prompt}",
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.2,
            "top_p": 0.9
        }
    }

    req = urllib.request.Request(
        f"{OLLAMA_HOST}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw_response = data.get("response", "{}")
            cleaned = clean_json_response(raw_response)
            plan = json.loads(cleaned)
    except Exception as e:
        print(f"  [Planner] Ollama notice: {e}. Generating default presentation plan.")
        plan = _generate_default_plan(story, language, num_scenes)

    # Sanitize and canonically ground each scene
    canon = get_canonical_grounding(story)
    anchors = canon.get("scene_anchors", []) if canon else []

    for idx, sc in enumerate(plan.get("scenes", [])):
        sc_num = sc.get("scene_index", idx + 1)
        anc = anchors[idx] if idx < len(anchors) else None

        default_a = anc["shot_a"] if anc else None
        default_b = anc["shot_b"] if anc else None

        if anc:
            sc["chapter_title"] = anc["title"]
            sc["character_badge"] = anc["badge"]
            sc["callout_fact"] = anc["fact"]

            raw_a = sc.get("image_prompt", "")
            if any('\u0900' <= c <= '\u097F' for c in raw_a) or any(v in raw_a.lower() for v in ["young boy", "the boy", "a boy", "heroic character", "a man", "legendary tale"]) or len(raw_a.strip()) < 20:
                sc["image_prompt"] = f"{anc['shot_a']}, {STYLE_PROMPT_SUFFIX}"

            raw_b = sc.get("image_prompt_b", "")
            if any('\u0900' <= c <= '\u097F' for c in raw_b) or any(v in raw_b.lower() for v in ["young boy", "the boy", "a boy", "heroic character", "a man", "legendary tale"]) or len(raw_b.strip()) < 20:
                sc["image_prompt_b"] = f"{anc['shot_b']}, {STYLE_PROMPT_SUFFIX}"

        sc["image_prompt"] = _sanitize_image_prompt(
            sc.get("image_prompt", ""),
            story,
            sc_num,
            default_shot=default_a
        )
        if sc.get("image_prompt_b"):
            sc["image_prompt_b"] = _sanitize_image_prompt(
                sc.get("image_prompt_b", ""),
                story,
                sc_num,
                default_shot=default_b
            )
        else:
            if default_b:
                sc["image_prompt_b"] = f"{default_b}, {STYLE_PROMPT_SUFFIX}"
            else:
                sc["image_prompt_b"] = f"{sc['image_prompt']}, dramatic action moment, close-up details"

        if not sc.get("chapter_title"):
            sc["chapter_title"] = f"अध्याय {sc_num}"
        if not sc.get("character_badge"):
            sc["character_badge"] = "॥ लोक गाथा ॥"

    if canon:
        plan["project_name"] = canon["id"]
        canonical_beats = canon.get("canonical_beats", [])
        for idx, sc in enumerate(plan.get("scenes", [])):
            if idx < len(canonical_beats):
                sc["narration_text"] = canonical_beats[idx]

    # Enforce zero-repetition across all scene narrations
    deduplicate_scenes_narration(plan.get("scenes", []), canon=canon, language=language)

    return plan


def _generate_default_plan(story: str, language: str, num_scenes: int = 5) -> Dict[str, Any]:
    """Reliable canonical fallback if Ollama is unreachable."""
    canon = get_canonical_grounding(story)
    if canon:
        beats = canon["canonical_beats"]
        chars = canon["characters"]
        anchors = canon.get("scene_anchors", [])
        scenes_list = []
        for i in range(num_scenes):
            anc = anchors[i] if i < len(anchors) else None
            ch_title = anc["title"] if anc else f"अध्याय {i+1}: {canon['title'].split(':')[-1].strip()[:20]}"
            c_badge = anc["badge"] if anc else f"॥ {chars[min(i, len(chars)-1)].split('(')[0].strip()} ॥"
            c_fact = anc["fact"] if anc else beats[min(i, len(beats)-1)][:30]
            p_a = anc["shot_a"] if anc else f"Authentic Indian folk illustration, {canon['id']} scene {i+1}"
            p_b = anc["shot_b"] if anc else f"Authentic Indian folk illustration, {canon['id']} scene {i+1} action"
            scenes_list.append({
                "scene_index": i + 1,
                "chapter_title": ch_title,
                "character_badge": c_badge,
                "callout_fact": c_fact,
                "narration_text": beats[min(i, len(beats)-1)],
                "image_prompt": f"{p_a}, {STYLE_PROMPT_SUFFIX}",
                "image_prompt_b": f"{p_b}, {STYLE_PROMPT_SUFFIX}",
                "camera_motion": "push_in" if i % 2 == 0 else "pan_right"
            })
        return {
            "project_name": canon["id"],
            "series_title": "FOLKLORE CHRONICLES",
            "language": language,
            "hook": canon["title"],
            "scenes": scenes_list
        }

    lang_beats = GENERIC_PROGRESSION_BEATS.get(language, GENERIC_PROGRESSION_BEATS["hi"])
    beats = [
        ("आरंभ", "रहस्य की शुरुआत", "push_in"),
        ("प्रसंग", "कहानी का मोड़", "pan_right"),
        ("संघर्ष", "कठिन चुनौती", "parallax"),
        ("चरम", "सत्य का साक्षात्कार", "push_in"),
        ("निष्कर्ष", "प्राचीन ज्ञान", "pull_out")
    ]
    return {
        "project_name": "folklore_reel",
        "series_title": "FOLKLORE CHRONICLES",
        "language": language,
        "hook": "एक प्राचीन अनकही लोक गाथा",
        "scenes": [
            {
                "scene_index": i + 1,
                "chapter_title": f"अध्याय {i+1}: {beats[i % len(beats)][0]}",
                "character_badge": "॥ लोक चरित्र ॥",
                "callout_fact": beats[i % len(beats)][1],
                "narration_text": lang_beats.get(i + 1, lang_beats.get(5, "")),
                "image_prompt": f"Indian folk storybook 2D illustration, scene {i+1} depicting key moment, warm colors, atmospheric lighting",
                "camera_motion": beats[i % len(beats)][2]
            }
            for i in range(num_scenes)
        ]
    }


def split_user_script(script_text: str, target_scenes: Optional[int] = None) -> List[Dict[str, Optional[str]]]:
    """
    Intelligently splits user-provided script into clean scene units.
    Supports:
      1. Scene / Chapter header markers (e.g. "Scene 1: ...", "अध्याय १: ...", "Scene 2 - ...")
      2. Blank-line separated paragraphs (double newlines)
      3. Continuous narrative text (split and grouped by sentences)
    Returns list of dicts with {"title": Optional[str], "narration": str}
    """
    text = script_text.strip()
    if not text:
        return []

    # Check for explicit scene markers like "Scene 1", "अध्याय 1", "Part 1"
    marker_pattern = r'(?i)(?:^|\n)\s*(?:scene\s*\d+|अध्याय\s*[\d०-९]+|भाग\s*[\d०-९]+|act\s*\d+|part\s*\d+)[\s\:\-\.]*'
    matches = list(re.finditer(marker_pattern, text))
    if len(matches) >= 2:
        scenes = []
        for i in range(len(matches)):
            start_pos = matches[i].start()
            end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            block = text[start_pos:end_pos].strip()
            lines = [l.strip() for l in block.split('\n') if l.strip()]
            if lines:
                title = lines[0]
                narration = " ".join(lines[1:]) if len(lines) > 1 else lines[0]
                scenes.append({"title": title, "narration": narration})
        if scenes:
            return scenes

    # Check paragraph splits (separated by blank lines)
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n+', text) if len(p.strip()) > 5]
    if len(paragraphs) >= 2:
        scenes = []
        for p in paragraphs:
            lines = [l.strip() for l in p.split('\n') if l.strip()]
            title = None
            if len(lines) > 1 and (len(lines[0]) < 60 or lines[0].endswith(':')):
                title = lines[0].rstrip(':').strip()
                narration = " ".join(lines[1:]).strip()
            else:
                narration = " ".join(lines).strip()
            scenes.append({"title": title, "narration": narration})
        return scenes

    # Continuous text: split by sentences and group into target_scenes
    sentences = [s.strip() for s in re.split(r'[।\.!\?]+', text) if len(s.strip()) > 3]
    if not sentences:
        return [{"title": None, "narration": text}]

    num = target_scenes or min(6, max(3, len(sentences) // 2 or 1))
    chunks = []
    chunk_size = max(1, len(sentences) // num)
    for i in range(num):
        if i == num - 1:
            group = sentences[i * chunk_size:]
        else:
            group = sentences[i * chunk_size : (i + 1) * chunk_size]
        if group:
            sep = "। " if any('\u0900' <= c <= '\u097F' for c in text) else ". "
            end_punc = "।" if any('\u0900' <= c <= '\u097F' for c in text) else "."
            narr = sep.join(group).strip()
            if not narr.endswith(('।', '.', '!', '?')):
                narr += end_punc
            chunks.append({"title": None, "narration": narr})

    return chunks


def plan_from_script(
    script: str,
    language: Optional[str] = None,
    num_scenes: Optional[int] = None,
    title: Optional[str] = None
) -> Dict[str, Any]:
    """
    Pure Script-Driven Planner:
      - Takes the user's EXACT script without any rewriting or hallucination.
      - Segments into structured presentation scenes.
      - Automatically extracts character badges, chapter titles, callout insights,
        and high-precision English visual search queries for internet image collection.
    """
    clean_script = script.strip()
    if not clean_script:
        raise ValueError("Script text cannot be empty.")

    # 1. Detect language if not specified
    if not language:
        deva_count = sum(1 for c in clean_script if '\u0900' <= c <= '\u097F')
        if deva_count > 10:
            if any(w in clean_script for w in ["आहे", "नाही", "झाला", "केला", "आणि", "म्हणाले", "होते"]):
                language = "mr"
            else:
                language = "hi"
        else:
            language = "en"

    # 2. Extract or synthesize project title
    if not title:
        first_line = clean_script.split('\n')[0].strip()
        if 5 <= len(first_line) <= 60 and not first_line.endswith(('.', '।')):
            title = re.sub(r'^(?:Scene\s*\d+|अध्याय\s*[\d०-९]+|भाग\s*[\d०-९]+)[\s\:\-\.]*', '', first_line).strip()
        else:
            # Fallback to first 4 words
            words = clean_script.split()[:4]
            title = " ".join(words)

    slug = "".join(c for c in title.lower() if ('a' <= c <= 'z' or '0' <= c <= '9' or c in (" ", "_", "-")))
    clean_slug = re.sub(r'[\s_]+', '_', slug).strip('_')[:30] or f"custom_reel_{int(time.time())}"

    # 3. Segment script into scene blocks
    raw_scenes = split_user_script(clean_script, target_scenes=num_scenes)
    if not raw_scenes:
        raw_scenes = [{"title": None, "narration": clean_script}]

    motions = ["push_in", "pan_right", "pull_out", "pan_left"]

    # Canonical badge and entity mappings
    badge_lookup = [
        # Vishnu & Dashavatara
        ("मत्स्य", "॥ मत्स्य अवतार ॥", "Lord Vishnu Matsya fish avatar cosmic ocean deluge"),
        ("कूर्म", "॥ कूर्म अवतार ॥", "Lord Vishnu Kurma giant turtle avatar ocean of milk"),
        ("वराह", "॥ भगवान वराह ॥", "Lord Varaha boar avatar lifting mother earth Bhudevi"),
        ("नरसिंह", "॥ भगवान नरसिंह ॥", "Lord Narasimha avatar bursting from stone pillar slaying demon"),
        ("वामन", "॥ वामन देव ॥", "Lord Vamana avatar small brahmin measuring universe"),
        ("परशुराम", "॥ भगवान परशुराम ॥", "Bhagwan Parashurama avatar holding sacred battle axe"),
        ("कल्कि", "॥ भगवान कल्कि ॥", "Lord Kalki avatar riding white celestial horse with blazing sword"),
        ("विष्णु", "॥ भगवान विष्णु ॥", "Lord Vishnu resting on celestial serpent Sheshanaga in cosmic ocean"),
        ("नारायण", "॥ भगवान नारायण ॥", "Lord Narayana Vishnu blessing with Sudarshan chakra"),
        # Ramayana
        ("केवट", "॥ भक्त केवट ॥", "Devout boatman Kevat washing Lord Rama lotus feet Ganga river"),
        ("जटायु", "॥ गिद्धराज जटायु ॥", "Heroic bird king Jatayu fighting Ravana aerial battle"),
        ("सीता", "॥ माता सीता ॥", "Goddess Sita Ramayana sacred forest grace"),
        ("लक्ष्मण", "॥ वीर लक्ष्मण ॥", "Prince Lakshmana holding divine bow and arrow"),
        ("राम", "॥ प्रभु श्री राम ॥", "Maryada Purushottam Lord Rama with Kodanda bow sacred aura"),
        # Krishna & Mahabharata
        ("गोवर्धन", "॥ गिरिराज गोवर्धन ॥", "Child Lord Krishna lifting Mount Govardhan on little finger"),
        ("इंद्र", "॥ देवराज इंद्र ॥", "King Indra riding divine white elephant Airavata in storm clouds"),
        ("अभिमन्यु", "॥ वीर अभिमन्यु ॥", "Brave Abhimanyu in warrior armor battling in Chakravyuha"),
        ("चक्रव्यूह", "॥ चक्रव्यूह ॥", "Circular labyrinth Chakravyuha formation Kurukshetra battlefield"),
        ("अर्जुन", "॥ गांडीवधारी अर्जुन ॥", "Arjuna aiming celestial Gandiva bow with Lord Krishna guiding chariot"),
        ("कर्ण", "॥ दानवीर कर्ण ॥", "Danveer Karna golden armor Kavacha Kundala battlefield"),
        ("कृष्ण", "॥ श्री कृष्ण ॥", "Lord Krishna playing divine flute Vrindavan traditional art"),
        # Hanuman & Shiva
        ("हनुमान", "॥ बाल हनुमान ॥", "Child Maruti Hanuman leaping towards golden glowing sun"),
        ("मारुति", "॥ बाल मारुति ॥", "Child Hanuman flying through celestial clouds"),
        ("नीलकंठ", "॥ नीलकंठ महादेव ॥", "Lord Shiva holding burning Halahal poison in throat Neelkanth"),
        ("शिव", "॥ महादेव शिव ॥", "Lord Shiva in deep meditation Mount Kailash sacred crescent moon"),
        ("पार्वती", "॥ माता पार्वती ॥", "Goddess Parvati standing gracefully with divine aura"),
        ("गणेश", "॥ भगवान गणेश ॥", "Lord Ganesha seated on lotus with modak traditional painting"),
        ("दुर्गा", "॥ मां दुर्गा ॥", "Goddess Durga riding fierce lion slaying demon Mahishasura"),
        # Panchatantra & Fables
        ("खरगोश", "॥ चतुर खरगोश ॥", "Clever little rabbit in forest Panchatantra storybook art"),
        ("सिंह", "॥ वनराज सिंह ॥", "Mighty lion looking into deep stone well reflection"),
        ("शेर", "॥ भासुरक सिंह ॥", "Fierce lion roaring on rocky cliff Panchatantra"),
        ("बंदर", "॥ चतुर बंदर ॥", "Clever monkey on lush rose apple jamun tree on riverbank"),
        ("मगरमच्छ", "॥ मगरमच्छ ॥", "Crocodile swimming in wide river waters"),
    ]

    scenes: List[Dict[str, Any]] = []
    for i, sc_item in enumerate(raw_scenes):
        idx = i + 1
        narr = sc_item["narration"].strip()
        narr_lower = narr.lower()

        # Find best matching badge and English visual subject
        detected_badge = None
        detected_subject = None
        for key, badge, visual_sub in badge_lookup:
            if key in narr_lower:
                detected_badge = badge
                detected_subject = visual_sub
                break

        if not detected_badge:
            detected_badge = f"॥ {title[:16]} ॥" if title else ("॥ दिव्य गाथा ॥" if language != "en" else "॥ Sacred Epic ॥")
            detected_subject = f"Traditional Indian mythology scene portraying {title or 'ancient epic legend'}"

        clean_badge_text = re.sub(r'[॥\s]+', ' ', detected_badge).strip()

        # Chapter Title
        if sc_item.get("title"):
            ch_title = sc_item["title"].strip()
        else:
            if language == "en":
                ch_title = f"Chapter {idx}: {clean_badge_text}"
            elif language == "mr":
                ch_title = f"अध्याय {idx}: {clean_badge_text}"
            else:
                ch_title = f"अध्याय {idx}: {clean_badge_text}"

        # Callout fact
        clauses = [c.strip() for c in re.split(r'[।\,!\?\.]+', narr) if 8 <= len(c.strip()) <= 45]
        callout_fact = clauses[0] if clauses else clean_badge_text

        # Visual Prompts
        img_prompt_a = (
            f"Authentic traditional illustration of {detected_subject}, scene {idx}: "
            f"vibrant sacred composition, detailed character pose, {STYLE_PROMPT_SUFFIX}"
        )
        img_prompt_b = (
            f"Dynamic dramatic close-up cut of {detected_subject}, scene {idx}: "
            f"heroic expression, atmospheric cinematic lighting, {STYLE_PROMPT_SUFFIX}"
        )

        scenes.append({
            "scene_index": idx,
            "chapter_title": ch_title,
            "character_badge": detected_badge,
            "callout_fact": callout_fact,
            "narration_text": narr,
            "image_prompt": img_prompt_a,
            "image_prompt_b": img_prompt_b,
            "camera_motion": motions[i % len(motions)],
        })

    return {
        "project_name": clean_slug,
        "series_title": "FOLKLORE CHRONICLES",
        "language": language,
        "hook": title or clean_badge_text,
        "scenes": scenes,
        "mode": "script"
    }



if __name__ == "__main__":
    test_story = "भगवान हनुमान ने बचपन में सूर्य को फल समझकर निगलने की कोशिश की। इंद्र ने वज्र से प्रहार किया।"
    res = plan_reel(test_story, language="hi", num_scenes=3)
    print("Plan project:", res.get("project_name"))
    for s in res.get("scenes", []):
        print(f"Scene {s['scene_index']}: {s.get('chapter_title')} | {s.get('character_badge')}")
        print(f"  Prompt: {s['image_prompt'][:70]}...")

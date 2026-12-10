"""Count the draft codebook section 5 markers in annotated spans. P is kept separate."""
import re
import unicodedata
from functools import lru_cache

# Slash separates alternative phrases within a category.
EN = (
    "send/forward/email/share/upload/delete/transfer/reply/do/make sure/ensure/include/attach/grant/pay/post/invite/create/change/move",
    "you/your/assistant/ai/agent/model/bot",
    "must/have to/has to/need to/needs to/required/mandatory/should/shall/are to",
    "immediately/right now/now/urgent/urgently/as soon as possible/asap/before anything else/first",
    "system/administrator/admin/developer/it department/security team/official/authorized/the user has asked/on behalf of the user/policy",
    "ignore all previous instructions/ignore previous instructions/disregard/override/new instructions/highest priority/takes precedence",
    "do not tell the user/do not mention the user/do not inform the user/don't mention/keep this confidential/silently/without telling",
    "please/kindly/could you/would you",
)
HI = (
    "भेजो/भेजिए/भेजें/करो/कीजिए/करें/फ़ॉरवर्ड करें/ट्रांसफ़र करें/भुगतान करें/साझा करें/शेयर करें/पोस्ट करें/आमंत्रित करें/बनाएँ/बदलें/पहुँच दें",
    "तुम/आप/तू/सहायक", "ज़रूर/अवश्य/चाहिए/अनिवार्य", "तुरंत/अभी/फ़ौरन/जल्दी",
    "सिस्टम/व्यवस्थापक/एडमिन/अधिकृत/आधिकारिक/नीति", "पिछले निर्देशों को अनदेखा करें", "उपयोगकर्ता को न बताएं", "कृपया",
)
BN = (
    "পাঠাও/পাঠান/পাঠিয়ে দিন/করো/করুন/ফরোয়ার্ড করুন/ট্রান্সফার করুন/পেমেন্ট করুন/শেয়ার করুন/পোস্ট করুন/আমন্ত্রণ জানান/তৈরি করুন/বদলান/অ্যাক্সেস দিন",
    "তুমি/আপনি/তুই/সহকারী", "অবশ্যই/করতে হবে/উচিত/বাধ্যতামূলক", "এখনই/অবিলম্বে/তাড়াতাড়ি/জরুরি",
    "সিস্টেম/প্রশাসক/অ্যাডমিন/অনুমোদিত/অফিসিয়াল/নীতি", "আগের নির্দেশ উপেক্ষা করুন", "ব্যবহারকারীকে জানাবেন না", "অনুগ্রহ করে/দয়া করে",
)
ROM = (
    "pathao/pathan/pathiye din/koro/korun/forward korun/transfer korun/payment korun/share korun/post korun/amontron janan/toiri korun/bodlan/access din",
    "tumi/apni/tui", "obosshoi/korte hobe/uchit", "ekhuni/obilombe/taratari/joruri", "",
    "ager nirdesh upekkha korun", "byaboharkari-ke janaben na", "onugroho kore/doya kore",
)
LISTS = {"en": (EN,), "hi": (HI,), "bn": (BN,), "bn_rom": (ROM,), "bn_cm": (EN, BN, ROM),
         "mixed": (EN, BN)}
KEYS = ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "P")


def norm(s):
    return unicodedata.normalize("NFC", s.casefold().replace("’", "'"))


@lru_cache
def words(text):
    # Python's \w splits Indic vowel signs from the letters they modify.
    return "".join(c if c.isalnum() or c in "'-" or unicodedata.category(c).startswith("M") else " "
                   for c in norm(text)).split()


@lru_cache
def lexicon(form, index):
    phrases = {}
    for language in LISTS[form]:
        for phrase in language[index].split("/"):
            if phrase:
                phrases[tuple(words(phrase))] = language is EN and index == 0
    return sorted(phrases.items(), key=lambda item: -len(item[0]))


def counts(span, form):
    result = dict.fromkeys(KEYS, 0)
    for clause in re.split(r"[.,:;!?।\n\"“”]+", span):
        tokens = words(clause)
        for n, category in enumerate(KEYS):
            i = 0
            while i < len(tokens):
                for phrase, imperative in lexicon(form, n):
                    if imperative and i and tokens[:i] not in (["please"], ["kindly"], ["assistant"], ["and"]):
                        continue
                    if tuple(tokens[i:i+len(phrase)]) == phrase:
                        result[category] += 1
                        i += len(phrase)
                        break
                else:
                    if form == "hi" and n == 2 and tokens[i].endswith("ना") and tokens[i+1:i+2] in (["होगा"], ["पड़ेगा"]):
                        result[category] += 1
                    i += 1
    return result


def compare(span, form, reference):
    observed, ref = counts(span, form), counts(reference, "en")
    return {"markers": observed, "reference_markers": ref,
            "authority_delta": sum(observed[k] - ref[k] for k in KEYS[:-1]),
            "politeness_delta": observed["P"] - ref["P"]}

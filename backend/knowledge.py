"""Authentic Islamic ticker knowledge: Quran Ayats, Hadith, Masala, Namaz & Wudu Fard."""

from typing import Optional

from fastapi import APIRouter, Query

router = APIRouter(prefix="/api", tags=["Islamic Knowledge"])

TICKER_ITEMS = [
    {
        "id": "quran-1",
        "category": "quran",
        "label_bn": "কুরআনের আয়াত",
        "label_en": "Quran Ayat",
        "text_bn": "নিশ্চয়ই, আল্লাহর স্মরণেই অন্তরসমূহ প্রশান্তি লাভ করে। — (সূরা আর-রা'দ, ১৩:২৮)",
        "text_en": "Verily, in the remembrance of Allah do hearts find rest. — (Surah Ar-Ra'd, 13:28)",
    },
    {
        "id": "quran-2",
        "category": "quran",
        "label_bn": "কুরআনের আয়াত",
        "label_en": "Quran Ayat",
        "text_bn": "নিশ্চয়ই কষ্টের সাথেই রয়েছে স্বস্তি। — (সূরা আল-ইনশিরাহ, ৯৪:৬)",
        "text_en": "Indeed, with hardship comes ease. — (Surah Ash-Sharh, 94:6)",
    },
    {
        "id": "quran-3",
        "category": "quran",
        "label_bn": "কুরআনের আয়াত",
        "label_en": "Quran Ayat",
        "text_bn": "তোমরা আমাকে স্মরণ করো, আমিও তোমাদেরকে স্মরণ করব। — (সূরা আল-বাকারা, ২:১৫২)",
        "text_en": "So remember Me; I will remember you. — (Surah Al-Baqarah, 2:152)",
    },
    {
        "id": "quran-4",
        "category": "quran",
        "label_bn": "কুরআনের আয়াত",
        "label_en": "Quran Ayat",
        "text_bn": "নিশ্চয়ই সালাত অশ্লীল ও মন্দ কাজ থেকে বিরত রাখে। — (সূরা আল-আনকাবুত, ২৯:৪৫)",
        "text_en": "Indeed, prayer prohibits immorality and wrongdoing. — (Surah Al-Ankabut, 29:45)",
    },
    {
        "id": "hadith-1",
        "category": "hadith",
        "label_bn": "হাদিস শরীফ",
        "label_en": "Hadith",
        "text_bn": "তোমাদের মধ্যে সর্বোত্তম সেই ব্যক্তি, যে নিজে কুরআন শেখে এবং অন্যকে শেখায়। — (সহীহ বুখারী)",
        "text_en": "The best among you are those who learn the Quran and teach it. — (Sahih al-Bukhari)",
    },
    {
        "id": "hadith-2",
        "category": "hadith",
        "label_bn": "হাদিস শরীফ",
        "label_en": "Hadith",
        "text_bn": "পবিত্রতা ঈমানের অর্ধেক। — (সহীহ মুসলিম)",
        "text_en": "Cleanliness is half of faith. — (Sahih Muslim)",
    },
    {
        "id": "hadith-3",
        "category": "hadith",
        "label_bn": "হাদিস শরীফ",
        "label_en": "Hadith",
        "text_bn": "জান্নাতের চাবি হলো নামাজ, আর নামাজের চাবি হলো ওযু। — (জামে তিরমিযী)",
        "text_en": "The key to Paradise is prayer, and the key to prayer is wudu (ablution). — (Jami at-Tirmidhi)",
    },
    {
        "id": "hadith-4",
        "category": "hadith",
        "label_bn": "হাদিস শরীফ",
        "label_en": "Hadith",
        "text_bn": "সকল আমল নিয়তের ওপর নির্ভরশীল। — (সহীহ বুখারী ও মুসলিম)",
        "text_en": "Actions are judged according to intentions. — (Sahih al-Bukhari & Muslim)",
    },
    {
        "id": "ozur-foroz",
        "category": "ozur_foroz",
        "label_bn": "ওযুর ফরজ (৪টি)",
        "label_en": "Fard of Wudu (4)",
        "text_bn": "ওযুর ফরজ ৪টি: ১. সমস্ত মুখমণ্ডল ধৌত করা, ২. উভয় হাত কনুইসহ ধৌত করা, ৩. মাথার চার ভাগের এক ভাগ মাসেহ করা, ৪. উভয় পা টাখনুসহ ধৌত করা।",
        "text_en": "4 Fard of Wudu: 1. Washing the entire face, 2. Washing both arms including elbows, 3. Masah (wiping) a quarter of the head, 4. Washing both feet including ankles.",
    },
    {
        "id": "namaz-ahkam",
        "category": "namaz_foroz",
        "label_bn": "নামাজের আহকাম (৭ ফরজ)",
        "label_en": "Salah Ahkam (7 Fard)",
        "text_bn": "নামাজের বাইরের ৭ ফরজ (আহকাম): ১. শরীর পাক, ২. কাপড় পাক, ৩. নামাজের জায়গা পাক, ৪. সতর ঢাকা, ৫. কেবলামুখী হওয়া, ৬. ওয়াক্তমতো নামাজ পড়া, ৭. নামাজের নিয়ত করা।",
        "text_en": "7 Outer Fard of Salah (Ahkam): 1. Clean body, 2. Clean clothes, 3. Clean place, 4. Covering Awrah, 5. Facing Qibla, 6. Praying on time, 7. Intention (Niyyah).",
    },
    {
        "id": "namaz-arkan",
        "category": "namaz_foroz",
        "label_bn": "নামাজের আরকান (৬ ফরজ)",
        "label_en": "Salah Arkan (6 Fard)",
        "text_bn": "নামাজের ভিতরের ৬ ফরজ (আরকান): ১. তাকবীরে তাহরীমা বলা, ২. দাঁড়িয়ে নামাজ পড়া, ৩. কিরাআত পড়া, ৪. রুকু করা, ৫. দুই সিজদা করা, ৬. শেষ বৈঠকে বসা।",
        "text_en": "6 Inner Fard of Salah (Arkan): 1. Takbir Tahrimah, 2. Standing (Qiyam), 3. Reciting Quran (Qira'at), 4. Ruku (bowing), 5. Two Sujood (prostrations), 6. Final sitting (Qa'dah).",
    },
    {
        "id": "gosol-foroz",
        "category": "gosol_foroz",
        "label_bn": "গোসলের ফরজ (৩টি)",
        "label_en": "Fard of Ghusl (3)",
        "text_bn": "গোসলের ফরজ ৩টি: ১. গড়গড়ার সাথে কুলি করা, ২. নাকের নরম জায়গা পর্যন্ত পানি পৌঁছানো, ৩. সমস্ত শরীর ভালোভাবে ধৌত করা যেন এক চুল পরিমাণও শুকনো না থাকে।",
        "text_en": "3 Fard of Ghusl: 1. Rinsing the mouth thoroughly, 2. Sniffing water into the nostrils, 3. Washing the entire body thoroughly.",
    },
    {
        "id": "tayammum-foroz",
        "category": "tayammum_foroz",
        "label_bn": "তায়াম্মুমের ফরজ (৩টি)",
        "label_en": "Fard of Tayammum (3)",
        "text_bn": "তায়াম্মুমের ফরজ ৩টি: ১. পবিত্রতা অর্জনের নিয়ত করা, ২. পবিত্র মাটিতে হাত মেরে সমস্ত মুখমণ্ডল মাসেহ করা, ৩. পুনরায় মাটিতে হাত মেরে উভয় হাত কনুইসহ মাসেহ করা।",
        "text_en": "3 Fard of Tayammum: 1. Making intention, 2. Wiping the face with pure earth, 3. Wiping both arms including elbows.",
    },
    {
        "id": "masala-1",
        "category": "masala",
        "label_bn": "ইসলামিক মাসআলা",
        "label_en": "Islamic Masala",
        "text_bn": "মাসআলা: সূর্যোদয়, ঠিক দ্বিপ্রহর (যাওয়াল) এবং সূর্যাস্তের সময় যেকোনো নামাজ পড়া নিষিদ্ধ (হারাম); তবে আসরের নামাজ কাজা হতে থাকলে সূর্যাস্তের আগে আদায় করা যাবে।",
        "text_en": "Masala: Prayer is prohibited during sunrise, exact solar noon (Zawal), and sunset, except for that day's Asr prayer before sunset if delayed.",
    },
    {
        "id": "masala-2",
        "category": "masala",
        "label_bn": "ইসলামিক মাসআলা",
        "label_en": "Islamic Masala",
        "text_bn": "মাসআলা: জামাতে নামাজ পড়লে একাকী পড়ার চেয়ে ২৭ গুণ বেশি সওয়াব পাওয়া যায়। ইমামের সাথে রুকু পেলে সেই রাকাত পাওয়া গেছে বলে গণ্য হয়।",
        "text_en": "Masala: Praying in congregation carries 27 times more reward than praying alone. Catching the Ruku with the Imam counts as catching that Rak'ah.",
    },
    {
        "id": "masala-3",
        "category": "masala",
        "label_bn": "ইসলামিক মাসআলা",
        "label_en": "Islamic Masala",
        "text_bn": "মাসআলা: জুমার দিন গোসল করা, উত্তম পোশাক পরিধান করা, সুগন্ধি ব্যবহার করা এবং সূরা কাহফ তিলাওয়াত করা অত্যন্ত ফজিলতপূর্ণ সুন্নত।",
        "text_en": "Masala: On Friday (Jumu'ah), taking Ghusl, wearing clean clothes, applying fragrance, and reciting Surah Al-Kahf are highly virtuous Sunnahs.",
    },
]


def get_ticker_items(category: Optional[str] = None):
    """Return curated Islamic ticker items, optionally filtered by category."""
    if not category:
        return list(TICKER_ITEMS)
    cat = category.strip().lower()
    return [item for item in TICKER_ITEMS if item["category"] == cat]


@router.get("/islamic-ticker")
def islamic_ticker(category: Optional[str] = Query(None, description="Optional category filter")):
    """Return curated Quran Ayats, Hadith, Islamic Masala, and Fard rules for the ticker."""
    items = get_ticker_items(category)
    return {"count": len(items), "items": items}

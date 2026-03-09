"""
seed_data.py — JANU AI Database Seeder
Run this once to create data.xlsx with 60+ Tamil Q&A pairs
and initialize the SQLite DB schema.
Usage: python seed_data.py
"""

import os
import sqlite3
import pandas as pd

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
DB_FOLDER = os.path.join(BASE_DIR, "database")
XLSX_PATH = os.path.join(DB_FOLDER, "data.xlsx")
DB_PATH   = os.path.join(DB_FOLDER, "janu.db")


# ------------------------------------------------------------------ #
#  Tamil Q&A Knowledge Base                                            #
# ------------------------------------------------------------------ #
QA_PAIRS = [
    # --- Greetings & Self ---
    ("janu யாரு", "நான் JANU — உங்களின் தனிப்பட்ட Tamil AI Assistant! 🤖"),
    ("உன் பேரு என்ன", "என் பேரு JANU! உங்களுக்கு உதவ இங்கே இருக்கேன் 😊"),
    ("நீ என்ன செய்வாய்", "நான் உங்கள் கேள்விகளுக்கு பதில் சொல்வேன், tasks manage பண்ணுவேன், reminders வைப்பேன்!"),
    ("நீ AI-யா", "ஆமா! நான் ஒரு AI assistant — ஆனால் உங்களுக்கு best friend மாதிரி பேசுவேன் 😄"),

    # --- Technology ---
    ("AI என்ன", "AI என்பது Artificial Intelligence 🤖 — machines-ஐ மனித மூளை மாதிரி சிந்திக்க வைக்கும் technology!"),
    ("machine learning என்ன", "Machine Learning என்பது AI-யின் ஒரு பகுதி. Data பார்த்து தானாக learn பண்ணும் system! 📊"),
    ("deep learning என்ன", "Deep Learning என்பது neural networks பயன்படுத்தி images, speech போன்றவற்றை recognize செய்யும் AI technique! 🧠"),
    ("python என்ன", "Python ஒரு simple, powerful programming language! AI, web, automation எல்லாவற்றிலும் பயன்படுகிறது 🐍"),
    ("internet என்ன", "Internet என்பது உலகம் முழுவதும் உள்ள computers-ஐ இணைக்கும் ஒரு global network! 🌐"),
    ("computer என்ன", "Computer என்பது data-ஐ process செய்து results தரும் ஒரு electronic machine! 💻"),
    ("software என்ன", "Software என்பது computer-ஐ இயக்கும் programs மற்றும் instructions! 📱"),
    ("hardware என்ன", "Hardware என்பது computer-இன் physical parts — keyboard, mouse, screen போன்றவை! 🖥️"),
    ("cloud computing என்ன", "Cloud computing என்பது internet-வழியாக data store செய்து எங்கிருந்தும் access செய்யும் technology! ☁️"),
    ("blockchain என்ன", "Blockchain என்பது data-ஐ secure-ஆக store செய்யும் distributed ledger technology! 🔗"),
    ("cryptocurrency என்ன", "Cryptocurrency என்பது digital currency — bitcoin போன்றது! Blockchain technology-இல் இயங்கும் 💰"),
    ("chatgpt என்ன", "ChatGPT என்பது OpenAI-இன் powerful AI chatbot! Text-ஐ புரிந்து பதில் சொல்லும் 🤖"),
    ("robot என்ன", "Robot என்பது automatically tasks செய்யும் programmable machine! 🦾"),
    ("5g என்ன", "5G என்பது 5th generation mobile network — மிகவும் fast internet speed தரும்! ⚡"),
    ("wifi என்ன", "WiFi என்பது wireless internet connection technology — cables இல்லாமல் internet use பண்ணலாம்! 📶"),
    ("app என்ன", "App என்பது mobile-ல் run ஆகும் software application! 📲"),

    # --- Science ---
    ("earth என்ன", "பூமி நம் சூரியக் குடும்பத்தின் 3வது கோள். இதில் தான் நாம் வாழ்கிறோம்! 🌍"),
    ("sun என்ன", "சூரியன் ஒரு star — நம் சூரியக் குடும்பத்தின் மையம்! ☀️"),
    ("moon என்ன", "சந்திரன் பூமியின் natural satellite. 27 நாட்களுக்கு ஒருமுறை பூமியை சுற்றும் 🌙"),
    ("gravity என்ன", "Gravity என்பது பொருட்களை ஒன்றை நோக்கி இழுக்கும் force! Isaac Newton கண்டுபிடித்தார் 🍎"),
    ("dna என்ன", "DNA என்பது நம் உடலின் genetic information-ஐ store செய்யும் molecule! 🧬"),
    ("photosynthesis என்ன", "Photosynthesis என்பது தாவரங்கள் sunlight பயன்படுத்தி food தயாரிக்கும் process! 🌱"),
    ("atom என்ன", "Atom என்பது matter-இன் மிகச்சிறிய unit! Proton, neutron, electron-ஐ கொண்டது ⚛️"),
    ("water formula என்ன", "தண்ணீரின் chemical formula H2O — 2 hydrogen + 1 oxygen atoms! 💧"),

    # --- Geography ---
    ("india தலைநகரம் என்ன", "இந்தியாவின் தலைநகரம் New Delhi! 🇮🇳"),
    ("tamilnadu தலைநகரம் என்ன", "தமிழ்நாட்டின் தலைநகரம் சென்னை (Chennai)! 🌆"),
    ("india president யாரு", "இந்தியாவின் தற்போதைய ஜனாதிபதி திரு. Droupadi Murmu அவர்கள்! 🇮🇳"),
    ("world biggest country எது", "உலகின் மிகப்பெரிய நாடு Russia — 17 million sq km பரப்பளவு கொண்டது! 🌍"),
    ("longest river எது", "உலகின் நீண்ட நதி Nile River — Africa-ல் உள்ளது! 🏞️"),
    ("everest height எவ்வளவு", "Mount Everest உயரம் 8,848.86 meters — உலகின் மிக உயரமான சிகரம்! 🏔️"),
    ("chennai பத்தி சொல்லு", "சென்னை தமிழ்நாட்டின் தலைநகரம்! Metropolitan city, IT hub மற்றும் கலாச்சார மையம்! 🌆"),

    # --- Math ---
    ("pi value என்ன", "Pi (π) value = 3.14159... — Circle-இன் circumference கணக்கிட பயன்படுகிறது! 🔢"),
    ("pythagoras theorem என்ன", "a² + b² = c² — Right triangle-இல் hypotenuse கணக்கிட பயன்படும் formula! 📐"),

    # --- Health ---
    ("தண்ணீர் அதிகம் குடிக்கணும் ஏன்", "தண்ணீர் குடிப்பது உடலை hydrate வைக்கும், toxins வெளியேற்றும், skin healthy வைக்கும்! 💧"),
    ("தினமும் exercise பண்ணணும் ஏன்", "Exercise பண்ணினால் heart healthy ஆகும், stress குறையும், body fit ஆகும்! 💪"),
    ("நோய் எதிர்ப்பு சக்தி அதிகரிக்க", "நல்ல தூக்கம், healthy food, exercise மற்றும் stress குறைப்பு immunity boost பண்ணும்! 🛡️"),

    # --- General Knowledge ---
    ("india independence day எப்போ", "இந்தியா சுதந்திரம் பெற்ற நாள்: August 15, 1947! 🇮🇳"),
    ("gandhi யாரு", "மகாத்மா காந்தி இந்தியாவின் தந்தை! அகிம்சை வழியில் சுதந்திரம் பெற்றுத் தந்தார் ✊"),
    ("apj abdul kalam யாரு", "Dr. APJ Abdul Kalam இந்தியாவின் 11வது ஜனாதிபதி; Missile Man of India என்று அழைக்கப்படுவார்! 🚀"),
    ("olympics எப்போ நடக்கும்", "Olympics ஒவ்வொரு 4 வருடத்திற்கு ஒருமுறை நடக்கும் — cricket-ஐ தவிர எல்லா sports-உம் இருக்கும்! 🏅"),
    ("world cup cricket எப்போ", "ICC Cricket World Cup ஒவ்வொரு 4 வருடத்திற்கு ஒருமுறை நடக்கும்! 🏏"),

    # --- Tamil Culture ---
    ("pongal என்ன", "பொங்கல் தமிழர்களின் harvest festival! 4 நாட்கள் கொண்டாடப்படும் — Thai மாதத்தில்! 🌾"),
    ("tamil language பத்தி சொல்லு", "தமிழ் மொழி உலகின் மிகப்பழமையான மொழிகளில் ஒன்று — 2000 வருட வரலாறு கொண்டது! 📜"),
    ("thirukkural என்ன", "திருக்குறள் திருவள்ளுவர் எழுதிய 1330 குறள்கள் கொண்ட உலகப் புகழ்பெற்ற நூல்! 📚"),
    ("valluvar யாரு", "திருவள்ளுவர் தமிழ் மொழியின் மகான் கவிஞர் — திருக்குறளை எழுதியவர்! ✍️"),

    # --- Fun / Misc ---
    ("joke சொல்லு", "ஒரு programmer கடைக்கு போனான், milk வாங்கி வா என்றான் மனைவி. 10 litres வாங்கி வந்தான் — ஏன்னா கடையில் '1 free with every 10' offer இருந்துச்சு 😂"),
    ("motivational quote சொல்லு", "\"உன் கனவுகளை நம்பு — அவை உன்னை நம்பி காத்திருக்கின்றன!\" 💪✨"),
    ("தமிழ் திரைப்படம் என்ன பார்க்கலாம்", "சிவாஜி, வில்லு, கபாலி, Master — எல்லாம் super hits! 🎬 உங்களுக்கு எந்த genre பிடிக்கும்?"),
    ("weather எப்படி இருக்கு", "நான் real-time weather data access பண்ண முடியாது! Weather app பாருங்கள் ☀️🌧️"),
]


# ------------------------------------------------------------------ #
#  Seeder Functions                                                    #
# ------------------------------------------------------------------ #

def seed_excel():
    os.makedirs(DB_FOLDER, exist_ok=True)
    df = pd.DataFrame(QA_PAIRS, columns=["question", "answer"])
    df.to_excel(XLSX_PATH, index=False, engine="openpyxl")
    print(f"data.xlsx created with {len(df)} Q&A pairs → {XLSX_PATH}")


def seed_sqlite():
    os.makedirs(DB_FOLDER, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            title      TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            done       INTEGER DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            message  TEXT NOT NULL,
            fire_at  TEXT NOT NULL,
            fired    INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()
    print(f"janu.db initialized → {DB_PATH}")


if __name__ == "__main__":
    seed_excel()
    seed_sqlite()
    print("\nDatabase seeding complete! Run main.py to start JANU AI.")

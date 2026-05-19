import os
import json
import random
import re
import glob
import time
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage, AIMessage

# 1. Konfigurasi Model & Database
print("Menghubungkan ke OpenAI (GPT-4o)...")
try:
    with open("api_key.txt", "r") as f:
        api_key = f.read().strip()
    if not api_key or api_key == "TARUH_API_KEY_ANDA_DISINI":
        print("\n[ERROR] Tolong buka file 'api_key.txt' dan masukkan OpenAI API Key Anda di dalamnya.")
        exit(1)
    os.environ["OPENAI_API_KEY"] = api_key
except FileNotFoundError:
    print("\n[ERROR] File 'api_key.txt' tidak ditemukan. Saya telah membuatkannya untuk Anda.")
    with open("api_key.txt", "w") as f:
        f.write("TARUH_API_KEY_ANDA_DISINI")
    print("Silakan buka file 'api_key.txt' dan masukkan OpenAI API Key Anda di dalamnya.")
    exit(1)
    
llm = ChatOpenAI(model="gpt-4o", streaming=True)
embedding_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

vector_db = Chroma(
    persist_directory="./db", 
    embedding_function=embedding_model,
    collection_metadata={"hnsw:space": "cosine"}
)

# --- FITUR: STATE MANAGEMENT (TEMPORARY DATABASE) ---
def distribusi_standard_array(player_class):
    c = player_class.lower()
    if "barbarian" in c: return {"STR": 15, "CON": 14, "DEX": 13, "WIS": 12, "CHA": 10, "INT": 8}
    if "bard" in c: return {"CHA": 15, "DEX": 14, "CON": 13, "INT": 12, "WIS": 10, "STR": 8}
    if "cleric" in c: return {"WIS": 15, "CON": 14, "STR": 13, "DEX": 12, "CHA": 10, "INT": 8}
    if "druid" in c: return {"WIS": 15, "CON": 14, "DEX": 13, "INT": 12, "CHA": 10, "STR": 8}
    if "fighter" in c: return {"STR": 15, "CON": 14, "DEX": 13, "WIS": 12, "INT": 10, "CHA": 8}
    if "monk" in c: return {"DEX": 15, "WIS": 14, "CON": 13, "STR": 12, "INT": 10, "CHA": 8}
    if "paladin" in c: return {"STR": 15, "CHA": 14, "CON": 13, "WIS": 12, "DEX": 10, "INT": 8}
    if "ranger" in c: return {"DEX": 15, "WIS": 14, "CON": 13, "STR": 12, "INT": 10, "CHA": 8}
    if "rogue" in c: return {"DEX": 15, "INT": 14, "CON": 13, "CHA": 12, "WIS": 10, "STR": 8}
    if "sorcerer" in c: return {"CHA": 15, "CON": 14, "DEX": 13, "WIS": 12, "INT": 10, "STR": 8}
    if "warlock" in c: return {"CHA": 15, "CON": 14, "DEX": 13, "WIS": 12, "INT": 10, "STR": 8}
    if "wizard" in c: return {"INT": 15, "CON": 14, "DEX": 13, "WIS": 12, "CHA": 10, "STR": 8}
    return {"STR": 13, "DEX": 14, "CON": 15, "INT": 12, "WIS": 10, "CHA": 8}

def hitung_hp_awal(player_class, con_modifier):
    c = player_class.lower()
    if "barbarian" in c: return 12 + con_modifier
    if any(cls in c for cls in ["fighter", "paladin", "ranger"]): return 10 + con_modifier
    if any(cls in c for cls in ["sorcerer", "wizard"]): return 6 + con_modifier
    return 8 + con_modifier

def hitung_ac_awal(player_class, modifiers):
    c = player_class.lower()
    dex_mod = modifiers.get("DEX", 0)
    
    # Unarmored Defense
    if "barbarian" in c: return 10 + dex_mod + modifiers.get("CON", 0)
    if "monk" in c: return 10 + dex_mod + modifiers.get("WIS", 0)
    
    # Heavy Armor (Chain Mail)
    if any(cls in c for cls in ["fighter", "paladin"]): return 16
    
    # Medium Armor (Scale Mail)
    if any(cls in c for cls in ["cleric"]): return 14 + min(2, dex_mod)
        
    # Light Armor (Leather Armor)
    if any(cls in c for cls in ["rogue", "ranger", "warlock", "bard", "druid"]): return 11 + dex_mod
        
    # Unarmored (Wizard, Sorcerer)
    return 10 + dex_mod

def kustomisasi_stats_manual(player_class):
    print("\n[SISTEM]: Memasuki tahap kustomisasi Ability Scores.")
    print("Ketik '1' untuk Alokasi Otomatis (Berdasarkan Rekomendasi Class).")
    print("Ketik '2' untuk Alokasi Manual (Menempatkan Standard Array sendiri).")
    
    while True:
        pilihan = input("Pilihan Anda (1/2): ").strip()
        if pilihan == '1':
            print("[SISTEM]: Menggunakan alokasi otomatis...")
            return distribusi_standard_array(player_class)
        elif pilihan == '2':
            stats = {"STR": 0, "DEX": 0, "CON": 0, "INT": 0, "WIS": 0, "CHA": 0}
            array = [15, 14, 13, 12, 10, 8]
            tersedia = ["STR", "DEX", "CON", "INT", "WIS", "CHA"]
            
            print("\n[SISTEM]: Alokasikan Standard Array [15, 14, 13, 12, 10, 8] ke stat Anda.")
            for nilai in array:
                while True:
                    print(f"Stat yang tersedia: {', '.join(tersedia)}")
                    pilihan_stat = input(f"Masukkan angka {nilai} ke stat mana? ").strip().upper()
                    if pilihan_stat in tersedia:
                        stats[pilihan_stat] = nilai
                        tersedia.remove(pilihan_stat)
                        break
                    else:
                        print("Input tidak valid atau stat sudah diisi. Masukkan singkatan yang benar (contoh: STR).")
            return stats
        else:
            print("Pilihan tidak valid. Ketik 1 atau 2.")

def parse_json_from_llm(text):
    """Ekstrak JSON yang valid dari output teks LLM."""
    if hasattr(text, 'content'):
        text = text.content
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return None

def generate_player_state(player_class):
    """Meminta Llama 3 membuat stat dan inventory awal berdasarkan dokumen RAG."""
    rag_query = f"{player_class} class features hit points equipment armor unarmored defense"
    rag_docs = vector_db.similarity_search(rag_query, k=5)
    class_context = "\n\n".join([d.page_content for d in rag_docs])
    
    prompt = f"""
    BERDASARKAN ATURAN RESMI D&D BERIKUT INI:
    {class_context}
    
    Generate starting D&D 5e equipment and gold for a Level 1 {player_class}.
    TUGAS UTAMA:
    - Isi array 'inventory' persis seperti perlengkapan awal yang tertulis di teks Equipment.
    - Stats, HP, dan AC tidak perlu dihitung secara akurat karena akan di-override sistem.
    
    Format the response as pure JSON with NO markdown tags like ```json.
    Structure MUST exactly match:
    {{
      "class": "{player_class}",
      "level": 1,
      "inventory": ["item1", "item2"],
      "gold": 10,
      "conditions": []
    }}
    """
    response = llm.invoke(prompt)
    state = parse_json_from_llm(response)
    # --- PYTHON NATIVE OVERRIDE ---
    # Membajak kalkulasi Stats, HP, dan Modifiers secara paksa tanpa mempedulikan LLM
    if state:
        state["stats"] = kustomisasi_stats_manual(player_class)
        state["modifiers"] = {}
        for stat, value in state["stats"].items():
            state["modifiers"][stat] = (int(value) - 10) // 2
            
        con_mod = state["modifiers"].get("CON", 0)
        max_hp = hitung_hp_awal(player_class, con_mod)
        state["hp"] = {"current": max_hp, "max": max_hp}
        state["ac"] = hitung_ac_awal(player_class, state["modifiers"])
            
    if not state:
        # Fallback in case the LLM fails to output valid JSON
        state = {
            "class": player_class, "level": 1, 
            "stats": kustomisasi_stats_manual(player_class),
            "inventory": ["Starting Equipment"], "gold": 10, "conditions": []
        }
        state["modifiers"] = {}
        for stat, value in state["stats"].items():
            state["modifiers"][stat] = (int(value) - 10) // 2
        con_mod = state["modifiers"].get("CON", 0)
        max_hp = hitung_hp_awal(player_class, con_mod)
        state["hp"] = {"current": max_hp, "max": max_hp}
        state["ac"] = hitung_ac_awal(player_class, state["modifiers"])

    return state

def update_player_state(current_state, user_action, dm_response):
    """Mengecek jika ada perubahan pada stat/equipment setelah giliran ini."""
    prompt = f"""
    Analyze the recent interaction to see if the player's status or inventory changed.
    CURRENT STATE: {json.dumps(current_state)}
    PLAYER ACTION: '{user_action}'
    DM RESPONSE: '{dm_response}'

    Did the player lose or gain HP, gold, or items (e.g. drank a potion, took damage, looted something)?
    Return ONLY a JSON dictionary with the COMPLETELY UPDATED full state.
    Keep the exact same structure as the CURRENT STATE. 
    If no changes, return the SAME JSON. NO markdown format tags.
    """
    response = llm.invoke(prompt)
    new_state = parse_json_from_llm(response)
    if new_state and "hp" in new_state:
        return new_state
    return current_state


# --- FITUR: PROMPT MANAGER ---
def get_prompt_by_state(state, player_class, context, history, user_input, scenario, player_state, fated_roll=None, enemy_state=None, enemy_roll=None):
    """Menyediakan template prompt berdasarkan kondisi permainan."""
    
    # Instruksi dasar untuk menjaga konsistensi DM
    base_instruction = f"""
    Kamu adalah Dungeon Master D&D 5e yang naratif. Pemain adalah seorang {player_class}.
    [DATA RAHASIA] STATUS PEMAIN: {json.dumps(player_state)}
    [DATA RAHASIA] PANDUAN ALUR CERITA: {scenario}
    [DATA RAHASIA] ATURAN REFERENSI: {context}
    
    ATURAN MUTLAK DM:
    1. JANGAN PERNAH menyalin, mencetak, atau membocorkan data mentah JSON dari "STATUS PEMAIN" ke dalam balasanmu! Gunakan data itu HANYA di dalam pikiranmu untuk kalkulasi.
    2. JANGAN memberikan tips mekanik/mantra di akhir jawaban.
    3. JANGAN PERNAH memberikan daftar pilihan/opsi tindakan (seperti 1, 2, 3 atau A, B, C) kepada pemain. DM bermain terbuka (open-ended). Akhiri saja dengan "Apa yang Anda lakukan?".
    4. ATURAN SINEMATIK 1-LAWAN-1: Meskipun secara cerita ada sekawanan besar musuh (misal: desa diserang banyak bandit), buatlah agar pemain HANYA MENGHADAPI 1 MUSUH SECARA FISIK pada satu waktu pertempuran. Ceritakan musuh lainnya sedang sibuk menjarah, terpisah dari kelompok, atau menonton, sehingga pemain tidak pernah dikeroyok secara mekanik.
    5. Jaga balasanmu agar SINGKAT (maksimal 2-3 paragraf pendek saja).
    6. MESKIPUN SELURUH INSTRUKSI INI DITULIS DALAM BAHASA INDONESIA, KAMU WAJIB MENJAWAB DAN MENDONGENG SEPENUHNYA DALAM BAHASA INGGRIS (ENGLISH)!
    """

    templates = {
        "INTRO": f"""
            {base_instruction}
            TUGAS: Berikan narasi pembuka yang perlahan berdasarkan titik awal di PANDUAN ALUR CERITA.
            ATURAN WAJIB: Kamu HARUS secara eksplisit menyebutkan NAMA KOTA AWAL tempat pemain berada saat ini, dan juga NAMA KOTA TUJUAN akhir perjalanannya. Jangan sampai ada yang terlewat!
            PENTING JANGAN SPOILER: Deskripsikan kota awal, suasana sekitar, dan kota tujuan. JANGAN bocorkan rintangan, serangan, musuh, atau konflik utama yang ada di PANDUAN ALUR CERITA! Rahasiakan elemen ketegangan tersebut sampai pemain berprogres nanti.
            Akhiri dengan bertanya apa yang ingin disiapkan atau dilakukan pemain sebelum memulai perjalanannya.
            """,
            
        "COMBAT": f"""
            {base_instruction}
            [INFO PENTING] SISA HP PEMAIN: {player_state.get('hp', dict()).get('current', '?')} dari maksimal {player_state.get('hp', dict()).get('max', '?')}
            STATUS MUSUH: {json.dumps(enemy_state) if enemy_state else 'Tidak ada data pasti'} (Gunakan HP dan AC ini sebagai batas mutlak matinya musuh)
            MODE: PERTEMPURAN BERGILIRAN (TURN-BASED COMBAT).
            
            ATURAN SIKLUS GILIRAN (SANGAT PENTING): 
            Baca INPUT PEMAIN baik-baik. Ada dua kemungkinan skenario:
            
            KEMUNGKINAN A (Pemain melancarkan serangan):
            Jika input pemain adalah sebuah serangan fisik/mantra, kamu HARUS mengeksekusi 2 hal ini secara berurutan dalam SATU balasanmu:
            1. RESOLUSI PEMAIN: Deskripsikan hasil serangan pemain. DADU SERANGAN PEMAIN SAAT INI = {fated_roll}. KAMU WAJIB MENULISKAN ANGKA DADU INI SECARA EKSPLISIT DI DALAM CERITAMU (contoh: "You rolled a {fated_roll}!"). JIKA angka dadu pemain ini (ditambah modifier serangan yang relevan) KURANG DARI AC Musuh ({enemy_state.get('ac', 10) if enemy_state else 10}), MAKA SERANGAN PEMAIN MELESET (0 damage)! Jika berhasil mengenai, sebutkan ANGKA DAMAGE pasti yang diterima musuh.
            2. SERANGAN BALIK MUSUH: Di paragraf selanjutnya, MUSUH HARUS LANGSUNG MENYERANG BALIK PEMAIN! DADU SERANGAN MUSUH = {enemy_roll}. KAMU WAJIB MENULISKAN ANGKA DADU MUSUH INI SECARA EKSPLISIT DI DALAM CERITAMU (contoh: "The enemy rolled a {enemy_roll}!"). JIKA angka dadu musuh ini (ditambah modifier) KURANG DARI AC Pemain ({player_state.get('ac', 10)}), MAKA SERANGAN MUSUH MELESET (0 damage)! Jika mengenai, sebutkan ANGKA DAMAGE yang diderita pemain. 
            
            KEMUNGKINAN B (Musuh menang inisiatif ATAU Pemain hanya bertahan/minum potion):
            Jika input pemain murni aksi non-serangan, ATAU terdapat instruksi sistem "MUSUH MENANG dan menyerang lebih dulu", MAKA:
            1. JANGAN mengeksekusi serangan dari pemain!
            2. Narasikan saja musuh menyerang pemain. DADU SERANGAN MUSUH = {enemy_roll}. KAMU WAJIB MENULISKAN ANGKA DADU MUSUH INI SECARA EKSPLISIT DI DALAM CERITAMU. JIKA angka dadu musuh ini KURANG DARI AC Pemain ({player_state.get('ac', 10)}), MAKA SERANGAN MUSUH MELESET (0 damage)! Berikan angka damage-nya jika kena. Cukup lakukan SATU serangan dari musuh.
            
            ATURAN KEMATIAN MUTLAK (SANGAT PENTING): 
            Musuh saat ini memiliki sisa HP: {enemy_state.get('hp') if enemy_state else '?'}.
            Jika kamu memutuskan serangan pemain mengenai musuh dan menghasilkan damage yang SAMA ATAU LEBIH BESAR dari sisa HP tersebut, maka musuh LANGSUNG MATI! 
            Jika musuh mati, JANGAN lakukan SERANGAN BALIK MUSUH! Langsung narasikan kematian mematikan tersebut secara epik. JIKA SISA HP MASIH BERSISA, musuh HANYA TERLUKA dan WAJIB MENYERANG BALIK!
            
            ATURAN KEMATIAN PEMAIN (SANGAT PENTING):
            Jika serangan musuh menghasilkan damage yang SAMA ATAU LEBIH BESAR dari sisa HP pemain ({player_state.get('hp', dict()).get('current', '?')}), maka PEMAIN TEWAS!
            Jika pemain tewas, narasikan adegan kematian tragis yang dramatis dan akhiri dengan ucapan GAME OVER. Jangan tanya aksi pemain selanjutnya!
            Akhiri selalu dengan menanyakan aksi pemain selanjutnya.
            
            RIWAYAT: {history}
            INPUT PEMAIN: {user_input}
            """,
            
        "EXPLORING": f"""
            {base_instruction}
            MODE: EKSPLORASI. Fokus pada detail lingkungan, panca indra, dan misteri.
            PENTING - DADU EKSPLORASI: Jika pemain melakukan aksi yang butuh roll (Perception/Stealth/dll), JANGAN suruh pemain melempar dadu! Angka dadu d20 pemain otomatis bernilai {fated_roll}. Sebutkan angka {fated_roll} ini ditambah modifier yang relevan di dalam ceritamu, lalu tentukan aksinya gagal atau sukses!
            RIWAYAT: {history}
            INPUT PEMAIN: {user_input}
            """,
            

        "CHECK_STATUS": f"""
            {base_instruction}
            MODE: STAT & ABILITY CHECK (OOC). 
            TUGAS: Tulis teks mentah/bullet points mengenai: Class, Level, HP, AC, dan daftar Ability Scores pemain lengkap dengan Modifier-nya ((Nilai-10)/2) berdasarkan data "STATUS PEMAIN SAAT INI" di atas.
            PENTING: JANGAN BERMAIN PERAN (NO ROLEPLAY)! JANGAN MENDONGENG! JANGAN beri salam! Langsung balas dengan list status pemain tersebut karena aksi ini di luar jalan cerita.
            INPUT PEMAIN: {user_input}
            """,

        "INVENTORY": f"""
            {base_instruction}
            MODE: INVENTORY CHECK (OOC).
            TUGAS: Sebutkan barang-barang bawaan dan status Gold pemain berdasarkan data "STATUS PEMAIN SAAT INI" di atas.
            PENTING: JANGAN BERMAIN PERAN (NO ROLEPLAY)! JANGAN MENDONGENG! Gunakan format baris teks biasa (bullet points) sesingkat mungkin.
            INPUT PEMAIN: {user_input}
            """,

        "SOCIAL": f"""
            {base_instruction}
            MODE: SOSIAL/DIALOG. Fokus pada karakter NPC dan roleplay.
            PENTING - SUARA NPC: Berikan setiap NPC kepribadian, nada bicara, dan gaya bahasa yang unik. JANGAN pernah mengulang frasa, salam, atau teks dialog yang sama dari riwayat sebelumnya. Pastikan dialog tidak repetitif.
            PENTING - AUTOMATED DICE ROLL: Jika pemain mencoba meyakinkan, berbohong, atau mengintimidasi NPC, JANGAN suruh pemain roll Charisma! Gunakan "FATED D20 ROLL" otomatis berikut ini: [{fated_roll}]. Tambahkan modifier Charisma pemain ke angka {fated_roll} tersebut dan langsung tentukan apakah NPC takluk atau tidak dalam responsmu!
            RIWAYAT: {history}
            INPUT PEMAIN: {user_input}
            """
    }
    return templates.get(state, templates["EXPLORING"])

def deteksi_state(user_input):
    """Mendeteksi intensi pemain (Combat, Explore, Social, Status, atau Inventory)."""
    check_prompt = f"""
    Categorize this D&D action: '{user_input}'. 
    Options: 
    - COMBAT (fighting, attacking)
    - EXPLORING (looking around, moving)
    - SOCIAL (talking to NPCs)
    - CHECK_STATUS (ONLY for explicit OOC questions like 'what is my hp?', 'show my stats'. DO NOT use this for narrative statements like 'I am dead' or 'I died')
    - INVENTORY (asking about items, gold, bag, or equipment)
    Answer with ONLY one word.
    """
    res = llm.invoke(check_prompt)
    teks = res if isinstance(res, str) else res.content
    return teks.strip().upper()

# 2. Fungsi Pendukung
def get_random_level_1_villain():
    rag_query = "monster creature stat block Challenge 1/8 1/4 1/2 1"
    rag_docs = vector_db.similarity_search(rag_query, k=5)
    konteks_monster = "\n\n".join([d.page_content for d in rag_docs])
    
    prompt = f"""
    Berdasarkan referensi data D&D 5e dari RAG di bawah ini, pilih SATU nama monster yang paling masuk akal untuk menyerang sebuah desa (cocok untuk melawan pemain Level 1).
    Jawab HANYA DENGAN NAMA MONSTER SAJA (tanpa tanda kutip, tanpa titik, tanpa penjelasan). Contoh jawaban yang benar: Bandit

    DATABASE RAG:
    {konteks_monster}
    """
    res = llm.invoke(prompt)
    teks = res if isinstance(res, str) else res.content
    villain_name = teks.strip()
    villain_name_clean = re.sub(r'[^A-Za-z0-9\s-]', '', villain_name).strip()
    return villain_name_clean if villain_name_clean else "Bandit"

def get_enemy_stats(villain_name):
    print(f"\n[SYSTEM]: Mengekstrak stat buku aturan D&D asli untuk musuh '{villain_name}'...")
    rag_docs = vector_db.similarity_search(f"{villain_name} armor class hit points stat block", k=2)
    konteks = "\n\n".join([d.page_content for d in rag_docs])
    
    prompt = f"""
    Based on the following D&D 5e source material, extract the Armor Class (AC) and Hit Points (HP) for '{villain_name}'.
    Return ONLY a valid JSON object in this exact format, with no markdown tags and no explanations:
    {{"hp": 11, "ac": 12}}
    
    SOURCE MATERIAL:
    {konteks}
    """
    response = llm.invoke(prompt)
    response_teks = response if isinstance(response, str) else response.content
    try:
        start_idx = response_teks.find('{')
        end_idx = response_teks.rfind('}')
        if start_idx != -1 and end_idx != -1:
            stats = json.loads(response_teks[start_idx:end_idx+1])
            stats["max_hp"] = stats.get("hp", 10)
            return stats
    except:
        pass
    return {"hp": 10, "max_hp": 10, "ac": 10}

def extract_damage(dm_response):
    prompt = f"""
    Analyze the following D&D narrative and extract the exact amount of damage TAKEN by the player and the enemy in this specific turn.
    Return ONLY a valid JSON object using these exact keys.
    If no damage was taken by a party, or if the attack missed, set the value to 0.
    
    Format:
    {{"damage_taken_by_player": 0, "damage_taken_by_enemy": 0}}
    
    NARRATIVE:
    {dm_response}
    """
    response = llm.invoke(prompt)
    response_teks = response if isinstance(response, str) else response.content
    try:
        start_idx = response_teks.find('{')
        end_idx = response_teks.rfind('}')
        if start_idx != -1 and end_idx != -1:
            return json.loads(response_teks[start_idx:end_idx+1])
    except:
        pass
        
    import re
    p_dmg_match = re.search(r'"damage_taken_by_player"\s*:\s*(\d+)', response_teks)
    e_dmg_match = re.search(r'"damage_taken_by_enemy"\s*:\s*(\d+)', response_teks)
    
    p_dmg = int(p_dmg_match.group(1)) if p_dmg_match else 0
    e_dmg = int(e_dmg_match.group(1)) if e_dmg_match else 0
    
    if p_dmg > 0 or e_dmg > 0:
        return {"damage_taken_by_player": p_dmg, "damage_taken_by_enemy": e_dmg}
        
    return {"damage_taken_by_player": 0, "damage_taken_by_enemy": 0}

def simpan_riwayat(chat_history, skenario, player_class, final_state=None, custom_filename=None):
    if not os.path.exists("logs"): os.makedirs("logs")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if custom_filename:
        filename = custom_filename
    else:
        filename = f"logs/chat_session_{timestamp}.json"
    
    percakapan_data = []
    for msg in chat_history:
        peran = "Pemain" if isinstance(msg, HumanMessage) else "DM"
        msg_data = {"peran": peran, "teks": msg.content}
        if isinstance(msg, AIMessage) and hasattr(msg, "additional_kwargs") and "response_time" in msg.additional_kwargs:
            msg_data["waktu_respon_detik"] = msg.additional_kwargs["response_time"]
        percakapan_data.append(msg_data)

    data_to_save = {
        "waktu": timestamp,
        "model_ai": "GPT-4o",
        "class_pemain": player_class,
        "status_terakhir": final_state,
        "skenario_awal": skenario,
        "percakapan": percakapan_data
    }
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data_to_save, f, indent=4, ensure_ascii=False)

# 3. Fungsi Utama
def chat_dm_lokal():
    chat_history = []
    player_state = {}
    is_in_combat = False
    
    print("\nDM (GPT 4o): Welcome, traveler. Before we begin, tell me... what is your class?")
    user_response = input("\nAnda: ")
    res = llm.invoke(f"Extract class from: '{user_response}'. Answer only the class name.")
    teks = res if isinstance(res, str) else res.content
    user_class = teks.strip()
    
    print(f"\n[SYSTEM]: Generating character sheet for '{user_class}'...")
    player_state = generate_player_state(user_class)
    print("\n[SISTEM]: Character generated!")
    print(f"Class: Level 1 {player_state.get('class', 'Unknown')}")
    print(f"HP: {player_state.get('hp', {}).get('max', '?')}  |  AC: {player_state.get('ac', '?')}")
    print("[Ability Scores]")
    for stat, value in player_state.get('stats', {}).items():
        try:
            mod = (int(value) - 10) // 2
            sign = "+" if mod >= 0 else ""
            print(f"  - {stat}: {value} ({sign}{mod})")
        except:
            print(f"  - {stat}: {value}")
    print("-------------------------------------------------")
    
    kota = ["Neverwinter", "Phandalin", "Waterdeep", "Baldur's Gate", "Silverymoon"]
    start_location, end_location = random.sample(kota, 2)
    villain_name = get_random_level_1_villain()
    enemy_state = get_enemy_stats(villain_name)
    enemy_state["name"] = villain_name
    villain = f"serangan liar dari {villain_name}"
    
    skenario_dasar = f"GARIS BESAR CERITA: Pemain memulai petualangan dari {start_location} dengan tujuan akhir menuju {end_location}. Namun, di tengah perjalanan, rute pemain mengharuskan mereka melewati sebuah desa kecil yang saat ini sedang diserang oleh {villain}. Pemain harus berhadapan dengan konflik ini terlebih dahulu."
    
    print(f"\n[SYSTEM]: Menyiapkan introduksi untuk petualangan...")

    # --- TAHAP INTRO ---
    intro_docs = vector_db.similarity_search(start_location, k=1)
    intro_konteks = intro_docs[0].page_content if intro_docs else ""
    intro_prompt = get_prompt_by_state("INTRO", user_class, intro_konteks, "", "", skenario_dasar, player_state, random.randint(1, 20), enemy_state, random.randint(1, 20))
    print("\nDM (INTRO): ", end="", flush=True)
    intro_story = ""
    start_time = time.time()
    first_token_received = False
    elapsed_time = 0.0
    for chunk in llm.stream(intro_prompt):
        teks = chunk if isinstance(chunk, str) else chunk.content
        if not first_token_received:
            elapsed_time = round(time.time() - start_time, 2)
            first_token_received = True
        print(teks, end="", flush=True)
        intro_story += teks
    print(f"\n[SISTEM]: Waktu respon LLM (TTFT): {elapsed_time} detik") # Baris baru setelah tulisan selesai
    chat_history.append(AIMessage(content=intro_story, additional_kwargs={"response_time": elapsed_time}))

    # --- LOOP UTAMA ---
    try:
        while True:
            user_input = input("\nAnda: ")
            
            if user_input.lower() == 'keluar': break
                
            state_intent = deteksi_state(user_input)
            
            # --- BYPASS LLM UNTUK OOC CHECK ---
            if state_intent == "CHECK_STATUS":
                print("\n[OOC]: Membaca Status...")
                print(f"Class: Level 1 {player_state.get('class', 'Unknown')}")
                print(f"HP: {player_state.get('hp', {}).get('max', '?')}  |  AC: {player_state.get('ac', '?')}")
                print("[Ability Scores]")
                for stat, value in player_state.get('stats', {}).items():
                    mod = player_state.get('modifiers', {}).get(stat, 0)
                    sign = "+" if mod >= 0 else ""
                    print(f"  - {stat}: {value} ({sign}{mod})")
                print("-------------------------------------------------")
                continue
                
            if state_intent == "INVENTORY":
                print("\n[OOC]: Membaca Inventory...")
                for item in player_state.get('inventory', []):
                    print(f"  - {item}")
                print(f"Gold: {player_state.get('gold', '0')} gp")
                print("-------------------------------------------------")
                continue

            if state_intent == "COMBAT" and not is_in_combat:
                is_in_combat = True
                print("\n[SISTEM]: ⚔️ MEMASUKI MODE PERTEMPURAN! ⚔️")
                player_init = random.randint(1, 20) + player_state.get('modifiers', {}).get('DEX', 0)
                enemy_init = random.randint(1, 20)
                print(f"[SISTEM]: Lemparan Inisiatif -> Pemain: {player_init} vs Musuh: {enemy_init}")
                
                if enemy_init > player_init:
                    print("[SISTEM]: Musuh bergerak lebih cepat dan menyerang duluan!")
                    user_input = f"SISTEM MUTLAK: Pertempuran baru saja dimulai. Lemparan inisiatif menunjukkan MUSUH MENANG dan menyerang lebih dulu. Abaikan aksi pemain ('{user_input}') sejenak. Ceritakan musuh melancarkan serangannya terlebih dahulu, dan tanyakan bagaimana pemain merespons serangan tersebut!"
                else:
                    print("[SISTEM]: Anda bergerak lebih cepat! Serangan Anda masuk duluan.")
                    user_input = f"SISTEM MUTLAK: Pertempuran baru saja dimulai dan PEMAIN MENANG INISIATIF. Aksi pemain saat ini: '{user_input}'. JIKA aksi ini murni persiapan/bertahan/berbicara (BUKAN serangan fisik/mantra), maka narasikan persiapan tersebut dan JANGAN biarkan musuh menyerang balik di giliran pertama ini! JIKA aksi ini adalah serangan, jalankan aturan siklus COMBAT secara normal."
            elif state_intent != "COMBAT" and is_in_combat:
                is_in_combat = False # Pemain kabur atau melakukan hal lain, keluar dari combat
                print("\n[SISTEM]: Keluar dari mode pertempuran.")

            # RAG Retrieval
            k_value = 2
            docs_and_scores = vector_db.similarity_search_with_relevance_scores(user_input, k=k_value)
            konteks_aturan = "\n\n".join([d.page_content for d, s in docs_and_scores if s >= 0.4])
            
            formatted_history = "\n".join([f"{'Pemain' if isinstance(m, HumanMessage) else 'DM'}: {m.content}" for m in chat_history[-6:]])
            
            fated_d20 = random.randint(1, 20)
            enemy_d20 = random.randint(1, 20)
            final_prompt = get_prompt_by_state(state_intent, user_class, konteks_aturan, formatted_history, user_input, skenario_dasar, player_state, fated_d20, enemy_state, enemy_d20)
            
            print(f"\nDM ({state_intent}): ", end="", flush=True)
            response = ""
            start_time = time.time()
            first_token_received = False
            elapsed_time = 0.0
            for chunk in llm.stream(final_prompt):
                teks = chunk if isinstance(chunk, str) else chunk.content
                if not first_token_received:
                    elapsed_time = round(time.time() - start_time, 2)
                    first_token_received = True
                print(teks, end="", flush=True)
                response += teks
            print(f"\n[SISTEM]: Waktu respon awal LLM (TTFT): {elapsed_time} detik") # Baris baru setelah tulisan selesai

            if state_intent == "COMBAT" and is_in_combat:
                damage_data = extract_damage(response)
                p_dmg = damage_data.get("damage_taken_by_player", 0)
                e_dmg = damage_data.get("damage_taken_by_enemy", 0)
                
                # Kurangi HP
                if "hp" in player_state and isinstance(player_state["hp"], dict):
                    player_state["hp"]["current"] = max(0, player_state["hp"].get("current", 10) - p_dmg)
                if enemy_state and "hp" in enemy_state:
                    enemy_state["hp"] = max(0, enemy_state.get("hp", 10) - e_dmg)
                
                # Cetak Bar
                p_hp = player_state.get("hp", {}).get("current", "?")
                p_max = player_state.get("hp", {}).get("max", "?")
                e_hp = enemy_state.get("hp", "?") if enemy_state else "?"
                e_name = enemy_state.get("name", "Musuh") if enemy_state else "Musuh"
                
                print(f"\n[SISTEM]: 🩸 STATUS DARAH -> Pemain: {p_hp}/{p_max} HP  |  {e_name}: {e_hp} HP")
                
                # Cek Kematian
                if p_hp != "?" and p_hp <= 0:
                    print("\n[GAME OVER]: Karakter Anda telah tewas dalam pertempuran. Perjalanan berakhir di sini.")
                    break
                if e_hp != "?" and e_hp <= 0:
                    print(f"\n[SISTEM]: {e_name} telah mati! Anda memenangkan pertempuran.")
                    is_in_combat = False

            if state_intent not in ["CHECK_STATUS", "INVENTORY"]:
                chat_history.append(HumanMessage(content=user_input))
                chat_history.append(AIMessage(content=response, additional_kwargs={"response_time": elapsed_time}))
            
            # Status update dibelakang layar telah dihapus agar tidak membingungkan DM

    finally:
        if chat_history:
            simpan_riwayat(chat_history, skenario_dasar, user_class, player_state)
            print("\n[SISTEM]: Sesi berakhir dan status karakter disimpan.")

if __name__ == "__main__":
    chat_dm_lokal()
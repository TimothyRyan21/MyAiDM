import streamlit as st
import json
import random
import time
from langchain_core.messages import HumanMessage, AIMessage

# Konfigurasi Halaman harus dipanggil paling awal
st.set_page_config(page_title="AI Dungeon Master", layout="wide")

# === INISIALISASI SESSION STATE UNTUK BACKEND AI ===
if "backend_model" not in st.session_state:
    st.session_state.backend_model = None

# === LAYAR PEMILIHAN MODEL (BLOCKING) ===
if st.session_state.backend_model is None:
    st.title("🐉 AI Dungeon Master")
    st.markdown("### Selamat Datang, Traveler!")
    st.write("Sebelum memulai petualangan Anda, silakan pilih 'Otak' Dungeon Master yang akan memandu cerita Anda.")
    
    st.info("💡 **Catatan**: Jika memilih Llama 3, pastikan aplikasi Ollama Anda sudah menyala di latar belakang.")
    
    model_choice = st.radio(
        "Pilih Model Backend AI:", 
        ["GPT-4o (Sangat Ringan & Stabil)", "Llama 3 (Butuh Ollama Lokal)"]
    )
    
    if st.button("Konfirmasi & Kunci Model", type="primary"):
        st.session_state.backend_model = model_choice
        st.rerun()
        
    st.stop() # Hentikan rendering di sini sampai model dipilih!

# === IMPOR BACKEND SETELAH MODEL DIPILIH ===
if "GPT-4o" in st.session_state.backend_model:
    from chat_gpt4o import (
        llm, vector_db, get_prompt_by_state, deteksi_state, 
        get_random_level_1_villain, get_enemy_stats, extract_damage,
        hitung_hp_awal, hitung_ac_awal, distribusi_standard_array,
        simpan_riwayat
    )
else:
    from chat_llama import (
        llm, vector_db, get_prompt_by_state, deteksi_state, 
        get_random_level_1_villain, get_enemy_stats, extract_damage,
        hitung_hp_awal, hitung_ac_awal, distribusi_standard_array,
        simpan_riwayat
    )

st.sidebar.success(f"🧠 Model Aktif: **{st.session_state.backend_model.split(' ')[0]}**")
st.sidebar.divider()

# === INISIALISASI SESSION STATE ===
if "class_chosen" not in st.session_state:
    st.session_state.class_chosen = False
if "extracted_class" not in st.session_state:
    st.session_state.extracted_class = None
if "init_chat" not in st.session_state:
    st.session_state.init_chat = [AIMessage(content="Welcome, traveler. Before we begin our journey through the Sword Coast, tell me... what is your class?")]

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "player_state" not in st.session_state:
    st.session_state.player_state = None
if "enemy_state" not in st.session_state:
    st.session_state.enemy_state = None
if "is_in_combat" not in st.session_state:
    st.session_state.is_in_combat = False
if "game_started" not in st.session_state:
    st.session_state.game_started = False
if "skenario_dasar" not in st.session_state:
    st.session_state.skenario_dasar = ""
if "log_filename" not in st.session_state:
    st.session_state.log_filename = ""

# Wrapper pembuat karakter agar tidak memicu input() di terminal
def generate_streamlit_player(player_class, stats):
    modifiers = {stat: (int(val) - 10) // 2 for stat, val in stats.items()}
    con_mod = modifiers.get("CON", 0)
    max_hp = hitung_hp_awal(player_class, con_mod)
    ac = hitung_ac_awal(player_class, modifiers)
    
    return {
        "class": player_class,
        "level": 1,
        "stats": stats,
        "modifiers": modifiers,
        "hp": {"current": max_hp, "max": max_hp},
        "ac": ac,
        "inventory": ["Adventurer's Pack", "Basic Weapon"],
        "gold": 10
    }

st.title("🐉 AI Dungeon Master")

# === BILAH SAMPING (SIDEBAR) ===
with st.sidebar:
    st.header("Character Sheet")
    
    if not st.session_state.class_chosen:
        st.info("💡 Silakan mengobrol dengan DM di layar utama terlebih dahulu untuk menentukan Class Anda.")
        
    elif not st.session_state.game_started:
        st.success(f"Class Terdeteksi: **{st.session_state.extracted_class}**")
        selected_class = st.session_state.extracted_class
        
        alokasi_metode = st.radio("Metode Alokasi Stat:", ["Otomatis (Rekomendasi)", "Manual (Standard Array)"])
        
        final_stats = {}
        valid_manual = True
        if alokasi_metode == "Manual (Standard Array)":
            st.markdown("**Alokasikan angka [15, 14, 13, 12, 10, 8]:**")
            cols = st.columns(2)
            s_15 = cols[0].selectbox("Nilai 15:", ["STR", "DEX", "CON", "INT", "WIS", "CHA"], index=0)
            s_14 = cols[1].selectbox("Nilai 14:", ["STR", "DEX", "CON", "INT", "WIS", "CHA"], index=1)
            s_13 = cols[0].selectbox("Nilai 13:", ["STR", "DEX", "CON", "INT", "WIS", "CHA"], index=2)
            s_12 = cols[1].selectbox("Nilai 12:", ["STR", "DEX", "CON", "INT", "WIS", "CHA"], index=3)
            s_10 = cols[0].selectbox("Nilai 10:", ["STR", "DEX", "CON", "INT", "WIS", "CHA"], index=4)
            s_8 = cols[1].selectbox("Nilai 8:", ["STR", "DEX", "CON", "INT", "WIS", "CHA"], index=5)
            
            pilihan_stats = [s_15, s_14, s_13, s_12, s_10, s_8]
            if len(set(pilihan_stats)) < 6:
                st.error("Semua stat harus saling berbeda!")
                valid_manual = False
            else:
                final_stats = {s_15: 15, s_14: 14, s_13: 13, s_12: 12, s_10: 10, s_8: 8}
        
        if st.button("Mulai Petualangan", type="primary", disabled=not valid_manual):
            with st.spinner("DM sedang menyiapkan dunia dan mengocok dadu nasib..."):
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                st.session_state.log_filename = f"logs/chat_session_{timestamp}.json"
                
                if alokasi_metode == "Otomatis (Rekomendasi)":
                    final_stats = distribusi_standard_array(selected_class)
                
                st.session_state.player_state = generate_streamlit_player(selected_class, final_stats)
                
                kota = ["Neverwinter", "Phandalin", "Waterdeep", "Baldur's Gate", "Silverymoon"]
                start_location, end_location = random.sample(kota, 2)
                
                villain_name = get_random_level_1_villain()
                st.session_state.enemy_state = get_enemy_stats(villain_name)
                st.session_state.enemy_state["name"] = villain_name
                
                villain = f"serangan liar dari sekawanan {villain_name}"
                st.session_state.skenario_dasar = f"GARIS BESAR CERITA: Pemain memulai petualangan dari {start_location} dengan tujuan akhir menuju {end_location}. Namun, rute pemain mengharuskan mereka melewati sebuah desa kecil yang saat ini sedang diserang oleh {villain}. Pemain harus berhadapan dengan konflik ini terlebih dahulu."
                
                intro_docs = vector_db.similarity_search(start_location, k=1)
                konteks = intro_docs[0].page_content if intro_docs else ""
                
                intro_prompt = get_prompt_by_state(
                    "INTRO", selected_class, konteks, "", "", 
                    st.session_state.skenario_dasar, st.session_state.player_state, 
                    random.randint(1, 20), st.session_state.enemy_state
                )
                
                response = llm.invoke(intro_prompt)
                response_teks = response if isinstance(response, str) else response.content
                
                # Masukkan Intro RP ke dalam chat history sesungguhnya
                st.session_state.chat_history.append(AIMessage(content=f"A {selected_class}! A fine choice for the perils ahead."))
                st.session_state.chat_history.append(AIMessage(content=response_teks))
                
                # Auto-Save Pertama
                simpan_riwayat(
                    st.session_state.chat_history, 
                    st.session_state.skenario_dasar, 
                    st.session_state.player_state['class'], 
                    st.session_state.player_state,
                    custom_filename=st.session_state.log_filename
                )
                
                st.session_state.game_started = True
                st.rerun()
                
    else:
        # Menampilkan Data Karakter
        p_state = st.session_state.player_state
        st.subheader(f"Level 1 {p_state['class']}")
        
        # HP Bar Pemain
        p_hp = p_state['hp']['current']
        p_max = p_state['hp']['max']
        st.progress(p_hp / p_max if p_max > 0 else 0)
        st.write(f"**HP:** {p_hp} / {p_max} | **AC:** {p_state['ac']}")
        
        st.markdown("---")
        st.write("**Ability Scores:**")
        cols = st.columns(2)
        idx = 0
        for stat, val in p_state['stats'].items():
            mod = p_state['modifiers'][stat]
            sign = "+" if mod >= 0 else ""
            cols[idx % 2].write(f"**{stat}**: {val} ({sign}{mod})")
            idx += 1
            
        # Tampilan Musuh jika Combat
        if st.session_state.is_in_combat and st.session_state.enemy_state:
            st.markdown("---")
            st.error(f"⚔️ **MUSUH: {st.session_state.enemy_state['name'].upper()}**")
            e_hp = st.session_state.enemy_state['hp']
            e_max = st.session_state.enemy_state.get('max_hp', e_hp)
            st.write(f"**HP Musuh:** {e_hp} / {e_max}")
            
            if st.button("Lari dari Pertempuran!"):
                st.session_state.is_in_combat = False
                st.rerun()

# === JENDELA CHAT UTAMA ===

# FASE 1 & 2: INISIALISASI (Belum Masuk Gameplay Utama)
if not st.session_state.game_started:
    for msg in st.session_state.init_chat:
        role = "user" if isinstance(msg, HumanMessage) else "assistant"
        with st.chat_message(role):
            st.markdown(msg.content)
            
    if st.session_state.class_chosen:
        st.info("Sistem: Class Anda telah terdeteksi. Silakan alokasikan angka Stat Anda di panel kiri (Sidebar) untuk memulai petualangan sesungguhnya.")
    
    # Input hanya aktif di Fase 1
    if not st.session_state.class_chosen:
        user_input = st.chat_input("Jawab DM: Apa Class Anda?")
        if user_input:
            st.session_state.init_chat.append(HumanMessage(content=user_input))
            
            with st.chat_message("user"):
                st.markdown(user_input)
                
            with st.spinner("DM sedang menerawang Class Anda..."):
                extract_prompt = f"User said: '{user_input}'. What D&D 5e class did they choose? Answer with only the class name (e.g., 'Barbarian', 'Ranger', etc.)."
                user_class = llm.invoke(extract_prompt)
                user_class = user_class if isinstance(user_class, str) else user_class.content
                st.session_state.extracted_class = user_class.strip().capitalize()
                st.session_state.class_chosen = True
                st.rerun()

# FASE 3: GAMEPLAY UTAMA
else:
    for msg in st.session_state.chat_history:
        role = "user" if isinstance(msg, HumanMessage) else "assistant"
        with st.chat_message(role):
            st.markdown(msg.content)

    user_input = st.chat_input("Apa yang ingin Anda lakukan?")
    
    if user_input:
        with st.chat_message("user"):
            st.markdown(user_input)
            
        with st.chat_message("assistant"):
            with st.spinner("Mengetik..."):
                state_intent = deteksi_state(user_input)
                llm_input = user_input
                
                # Handle Inisiasi Pertempuran Baru
                if state_intent == "COMBAT" and not st.session_state.is_in_combat:
                    st.session_state.is_in_combat = True
                    
                    # Reset HP musuh jika musuh sebelumnya sudah mati (Encounter baru)
                    if st.session_state.enemy_state["hp"] <= 0:
                        st.session_state.enemy_state["hp"] = st.session_state.enemy_state.get("max_hp", 10)
                        
                    player_init = random.randint(1, 20) + st.session_state.player_state['modifiers'].get('DEX', 0)
                    enemy_init = random.randint(1, 20)
                    st.toast(f"Inisiatif -> Anda: {player_init} | Musuh: {enemy_init}")
                    
                    if enemy_init > player_init:
                        llm_input = f"SISTEM MUTLAK: Pertempuran baru saja dimulai. Lemparan inisiatif: Pemain ({player_init}) vs Musuh ({enemy_init}). MUSUH MENANG dan menyerang lebih dulu. Abaikan aksi pemain ('{user_input}') sejenak. Ceritakan hasil inisiatif tersebut, biarkan musuh melancarkan serangannya terlebih dahulu, dan tanyakan bagaimana pemain merespons serangan tersebut! Jangan mengeksekusi serangan pemain."
                    else:
                        llm_input = f"SISTEM MUTLAK: Pertempuran baru saja dimulai. Lemparan inisiatif: Pemain ({player_init}) vs Musuh ({enemy_init}). PEMAIN MENANG inisiatif. Lanjutkan dengan mengeksekusi aksi pemain ini: '{user_input}'"

                # Keluar Combat Naratif
                elif state_intent != "COMBAT" and st.session_state.is_in_combat:
                    st.session_state.is_in_combat = False
                
                # Bangun Prompt
                docs = vector_db.similarity_search(llm_input, k=2)
                konteks_aturan = "\n\n".join([d.page_content for d in docs])
                formatted_history = "\n".join([f"{'Pemain' if isinstance(m, HumanMessage) else 'DM'}: {m.content}" for m in st.session_state.chat_history[-4:]])
                
                fated_d20 = random.randint(1, 20)
                enemy_d20 = random.randint(1, 20)
                final_prompt = get_prompt_by_state(
                    state_intent, st.session_state.player_state['class'], konteks_aturan, 
                    formatted_history, llm_input, st.session_state.skenario_dasar, 
                    st.session_state.player_state, fated_d20, st.session_state.enemy_state, enemy_d20
                )
                
                # Streaming Respons dengan optimasi native & Kalkulasi Waktu
                start_time = time.time()
                full_response = st.write_stream(llm.stream(final_prompt))
                elapsed_time = round(time.time() - start_time, 2)
                
                # Kalkulasi Damage Belakang Layar
                if state_intent == "COMBAT" and st.session_state.is_in_combat:
                    damage_data = extract_damage(full_response)
                    p_dmg = damage_data.get("damage_taken_by_player", 0)
                    e_dmg = damage_data.get("damage_taken_by_enemy", 0)
                    
                    if p_dmg > 0:
                        st.toast(f"Anda terkena {p_dmg} damage!", icon="🩸")
                    if e_dmg > 0:
                        st.toast(f"Musuh terkena {e_dmg} damage!", icon="💥")
                    
                    st.session_state.player_state["hp"]["current"] = max(0, st.session_state.player_state["hp"]["current"] - p_dmg)
                    st.session_state.enemy_state["hp"] = max(0, st.session_state.enemy_state["hp"] - e_dmg)
                    
                    if st.session_state.player_state["hp"]["current"] <= 0:
                        st.error("☠️ GAME OVER: Karakter Anda telah tewas dalam pertempuran.")
                        st.session_state.is_in_combat = False
                    if st.session_state.enemy_state["hp"] <= 0:
                        st.success(f"🎉 {st.session_state.enemy_state['name']} berhasil dikalahkan!")
                        st.session_state.is_in_combat = False
                
                # Deteksi Pemulihan HP (Resting) di Luar Pertempuran
                elif not st.session_state.is_in_combat:
                    import re
                    if re.search(r'(?:regain|restore|recover).*?hit points|full strength|fully restored', full_response, re.IGNORECASE):
                        st.session_state.player_state["hp"]["current"] = st.session_state.player_state["hp"]["max"]
                        st.toast("HP Pulih sepenuhnya setelah beristirahat!", icon="⛺")

                # Simpan ke riwayat
                st.session_state.chat_history.append(HumanMessage(content=user_input))
                st.session_state.chat_history.append(AIMessage(content=full_response, additional_kwargs={"response_time": elapsed_time}))
                
                # Auto-Save di Latar Belakang
                simpan_riwayat(
                    st.session_state.chat_history, 
                    st.session_state.skenario_dasar, 
                    st.session_state.player_state['class'], 
                    st.session_state.player_state,
                    custom_filename=st.session_state.log_filename
                )
                
                st.rerun()

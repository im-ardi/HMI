import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import time
from datetime import datetime, timedelta

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="Monitor Oven KRN1000",
    page_icon="🔥",
    layout="wide"
)

# --- KONFIGURASI THINGSPEAK ---
# Masukkan Channel ID kamu (Bisa dilihat di judul Channel ThingSpeak, misal: 234819)
CHANNEL_ID = st.sidebar.text_input("ThingSpeak Channel ID", value="MASUKKAN_ID_DISINI") 
READ_API_KEY = "069GNMY7GP7ZB0ZS" # Read API Key kamu

# --- FUNGSI AMBIL DATA ---
def get_thingspeak_data():
    """Mengambil data JSON dari ThingSpeak dan mengubahnya jadi DataFrame"""
    # Ambil 50 data terakhir
    url = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json?api_key={READ_API_KEY}&results=50"
    
    try:
        response = requests.get(url)
        data = response.json()
        
        if 'feeds' not in data:
            st.error("Gagal mengambil data. Pastikan Channel ID benar.")
            return None

        df = pd.DataFrame(data['feeds'])
        
        # Konversi waktu dari string ke datetime
        df['created_at'] = pd.to_datetime(df['created_at'])
        
        # Konversi zona waktu UTC ke WIB (UTC+7)
        df['created_at'] = df['created_at'].dt.tz_convert('Asia/Jakarta')

        # Pastikan kolom data bertipe float (angka), bukan string
        for i in range(1, 9):
            col_name = f'field{i}'
            df[col_name] = pd.to_numeric(df[col_name], errors='coerce')
            
        return df
    except Exception as e:
        st.error(f"Error koneksi: {e}")
        return None

# --- UI DASHBOARD ---
st.title("🔥 Dashboard Monitoring Suhu Oven")
st.markdown("Monitoring Real-time KRN1000 (Channel 1-8)")

# Tombol Refresh Manual (Streamlit otomatis refresh jika ada interaksi, 
# tapi kita tambah tombol agar user yakin)
if st.button('Refresh Data Sekarang'):
    st.rerun()

# Placeholder untuk konten agar bisa di-update otomatis (jika pakai loop)
placeholder = st.empty()

# --- LOGIKA TAMPILAN ---
# Cek apakah Channel ID sudah diisi
if CHANNEL_ID == "MASUKKAN_ID_DISINI" or CHANNEL_ID == "":
    st.warning("⚠️ Silakan masukkan **Channel ID** ThingSpeak di menu sebelah kiri (Sidebar).")
else:
    df = get_thingspeak_data()

    if df is not None and not df.empty:
        # Ambil data paling terakhir (terbaru)
        latest_data = df.iloc[-1]
        last_update = latest_data['created_at'].strftime('%H:%M:%S WIB')
        
        st.write(f"🕒 **Update Terakhir:** {last_update}")
        st.markdown("---")

        # --- BAGIAN 1: KARTU METRIK (ANGKA BESAR) ---
        # Kita buat 2 baris, masing-masing 4 kolom
        
        # Baris 1 (CH 1-4)
        cols1 = st.columns(4)
        for i in range(4):
            ch_num = i + 1
            temp = latest_data[f'field{ch_num}']
            
            with cols1[i]:
                # Logika Warna & Status BURN
                if temp > 200:
                    st.error(f"CH-{ch_num}: BURN 🔥")
                    st.metric(label=f"Suhu CH-{ch_num}", value=f"{temp} °C", delta="BAHAYA", delta_color="inverse")
                else:
                    st.metric(label=f"Suhu CH-{ch_num}", value=f"{temp} °C")
        
        st.write("") # Spasi
        
        # Baris 2 (CH 5-8)
        cols2 = st.columns(4)
        for i in range(4):
            ch_num = i + 5
            temp = latest_data[f'field{ch_num}']
            
            with cols2[i]:
                 # Logika Warna & Status BURN
                if temp > 200:
                    st.error(f"CH-{ch_num}: BURN 🔥")
                    st.metric(label=f"Suhu CH-{ch_num}", value=f"{temp} °C", delta="BAHAYA", delta_color="inverse")
                else:
                    st.metric(label=f"Suhu CH-{ch_num}", value=f"{temp} °C")

        st.markdown("---")

        # --- BAGIAN 2: GRAFIK HISTORY ---
        st.subheader("📈 Grafik Riwayat Suhu (50 Data Terakhir)")
        
        # Multiselect untuk memilih channel mana yang mau ditampilkan di grafik
        options = [f'field{i}' for i in range(1, 9)]
        labels = [f'Channel {i}' for i in range(1, 9)]
        
        selected_channels = st.multiselect(
            "Pilih Channel untuk ditampilkan:", 
            options, 
            default=options, # Default pilih semua
            format_func=lambda x: f"Channel {x.replace('field', '')}"
        )
        
        if selected_channels:
            # Menggunakan Plotly Express untuk grafik interaktif
            fig = px.line(df, x='created_at', y=selected_channels, 
                          labels={'value': 'Suhu (°C)', 'created_at': 'Waktu', 'variable': 'Channel'},
                          title="Tren Suhu Oven")
            
            # Tambahkan garis batas merah di angka 200
            fig.add_hline(y=200, line_dash="dash", line_color="red", annotation_text="Batas Aman (200°C)")
            
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Menunggu data masuk ke ThingSpeak...")

# Auto-refresh logic sederhana (opsional)
# Uncomment baris di bawah jika ingin halaman reload otomatis setiap 20 detik
# time.sleep(20)
# st.rerun()
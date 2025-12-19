import streamlit as st
import psycopg2
import pandas as pd
import time

st.set_page_config(page_title="Araç Satış Sistemi", layout="wide")

def baglanti_kur():
    return psycopg2.connect(
        host="localhost",
        database="aracsatim",
        user="postgres",
        password="12345", 
        port="5432"
    )

if 'giris_yapildi' not in st.session_state:
    st.session_state['giris_yapildi'] = False
if 'kullanici_adi' not in st.session_state:
    st.session_state['kullanici_adi'] = ""
if 'kullanici_id' not in st.session_state:
    st.session_state['kullanici_id'] = None
if 'duzenlenecek_ilan_id' not in st.session_state:
    st.session_state['duzenlenecek_ilan_id'] = None

@st.dialog("📋 İlan Detayları")
def detay_goster(ilan_id):
    try:
        conn = baglanti_kur()
        cur = conn.cursor()
        
        query_ana = """
        SELECT 
            i.baslik, m.marka_adi, i.model_adi, i.fiyat, i.yil, i.kilometre, 
            i.renk, i.yakit, i.vites_turu, i.aciklama, i.arac_turu,
            k.ad || ' ' || k.soyad, k.telefon,
            il.il_adi || ' / ' || a.ilce_adi || ' / ' || a.mahalle_adi,
            Ilan_Yayinda_Suresi(i.ilan_id)
        FROM Ilanlar i
        JOIN Markalar m ON i.marka_id = m.marka_id
        JOIN Kullanicilar k ON i.kullanici_id = k.kullanici_id
        JOIN Adresler a ON i.adres_id = a.adres_id
        JOIN Iller il ON a.il_id = il.il_id
        WHERE i.ilan_id = %s
        """
        cur.execute(query_ana, (ilan_id,))
        ana_veri = cur.fetchone()
        
        if ana_veri:
            arac_turu = ana_veri[10]
            
            st.header(f"{ana_veri[1]} {ana_veri[2]}") 
            st.subheader(f"{ana_veri[3]:,.0f} TL")
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**📍 Konum:** {ana_veri[13]}")
                st.markdown(f"**👤 Satıcı:** {ana_veri[11]}")
                st.markdown(f"**📞 Telefon:** {ana_veri[12]}")
                st.markdown(f"**⏳ Yayında:** {ana_veri[14]} gündür")
            with col2:
                st.markdown(f"**📅 Yıl:** {ana_veri[4]}")
                st.markdown(f"**🏎️ KM:** {ana_veri[5]:,} km")
                st.markdown(f"**⛽ Yakıt:** {ana_veri[7]}")
                st.markdown(f"**🕹️ Vites:** {ana_veri[8]}")
            
            st.divider()
            st.markdown("### 📝 Açıklama")
            st.info(ana_veri[9])
            
            st.divider()
            
            st.markdown("### ✨ Donanım Özellikleri")
            cur.execute("""
                SELECT o.ozellik_adi 
                FROM Ilan_Ozellik_Iliskisi io 
                JOIN Ozellikler o ON io.ozellik_id = o.ozellik_id 
                WHERE io.ilan_id = %s
            """, (ilan_id,))
            ozellikler = cur.fetchall()
            
            if ozellikler:
                ozellik_listesi = [oz[0] for oz in ozellikler]
                st.pills("Donanımlar", ozellik_listesi, selection_mode="multi")
            else:
                st.caption("Belirtilmiş ekstra donanım yok.")

            st.divider()

            st.markdown(f"### ⚙️ {arac_turu} Teknik Detayları")
            
            detay_query = ""
            if arac_turu == "Otomobil":
                detay_query = "SELECT kasa_tipi FROM Otomobil_Detay WHERE ilan_id = %s"
                etiketler = ["Kasa Tipi"]
            elif arac_turu == "SUV":
                detay_query = "SELECT kasa_tipi, cekis_sistemi, arazi_modu FROM SUV_Detay WHERE ilan_id = %s"
                etiketler = ["Kasa Tipi", "Çekiş Sistemi", "Arazi Modu"]
            elif arac_turu == "Motosiklet":
                detay_query = "SELECT motor_hacmi_cc, sogutma_sistemi FROM Motosiklet_Detay WHERE ilan_id = %s"
                etiketler = ["Motor Hacmi (cc)", "Soğutma"]
            elif arac_turu == "Cekici":
                detay_query = "SELECT motor_hp, lastik_durumu FROM Cekici_Detay WHERE ilan_id = %s"
                etiketler = ["Motor Gücü (HP)", "Lastik Durumu"]
            elif arac_turu == "Otobus":
                detay_query = "SELECT koltuk_sayisi, lastik_durumu FROM Otobus_Detay WHERE ilan_id = %s"
                etiketler = ["Koltuk Sayısı", "Lastik Durumu"]
            elif arac_turu == "Elektrikli":
                detay_query = "SELECT menzil_km, kasa_tipi FROM Elektrikli_Arac_Detay WHERE ilan_id = %s"
                etiketler = ["Menzil (km)", "Kasa Tipi"]

            if detay_query:
                cur.execute(detay_query, (ilan_id,))
                detay_veri = cur.fetchone()
                if detay_veri:
                    cols = st.columns(len(detay_veri))
                    for i, deger in enumerate(detay_veri):
                        if isinstance(deger, bool):
                            deger = "Var" if deger else "Yok"
                        cols[i].metric(etiketler[i], str(deger))
                else:
                    st.warning("Teknik detay girilmemiş.")
        
        conn.close()
    except Exception as e:
        st.error(f"Detay yüklenirken hata: {e}")

def login_ekrani():
    st.markdown("<h1 style='text-align: center; color: #d63384;'>🚗 Araç Satış Sistemi</h1>", unsafe_allow_html=True)
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab1, tab2 = st.tabs(["🔑 Giriş Yap", "📝 Kayıt Ol"])
        with tab1:
            eposta = st.text_input("E-Posta Adresi", key="login_eposta")
            sifre = st.text_input("Şifre", type="password", key="login_sifre")
            giris_btn = st.button("Giriş Yap", type="primary", key="btn_giris")
            if giris_btn:
                try:
                    conn = baglanti_kur()
                    cur = conn.cursor()
                    cur.execute("SELECT kullanici_id, ad, soyad FROM Kullanicilar WHERE eposta=%s AND sifre=%s", (eposta, sifre))
                    user = cur.fetchone()
                    conn.close()
                    if user:
                        st.session_state['giris_yapildi'] = True
                        st.session_state['kullanici_id'] = user[0]
                        st.session_state['kullanici_adi'] = f"{user[1]} {user[2]}"
                        st.success(f"Hoşgeldiniz {user[1]} Bey/Hanım!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Hatalı E-Posta veya Şifre!")
                except Exception as e:
                    st.error(f"Bağlantı Hatası: {e}")

        with tab2:
            st.subheader("Yeni Hesap Oluştur")
            hesap_turu = st.radio("Hesap Türü Seçiniz", ["Bireysel Üyelik", "Galeri (Kurumsal)"], horizontal=True, key="rd_hesap_turu")
            c1, c2 = st.columns(2)
            with c1:
                yeni_ad = st.text_input("Ad", key="kayit_ad")
                yeni_eposta = st.text_input("E-Posta", key="kayit_eposta")
                yeni_tel = st.text_input("Telefon", key="kayit_tel")
            with c2:
                yeni_soyad = st.text_input("Soyad", key="kayit_soyad")
                yeni_sifre = st.text_input("Şifre", type="password", key="kayit_sifre")
            firma_adi = ""
            vergi_no = ""
            if hesap_turu == "Galeri (Kurumsal)":
                st.info("🏢 Kurumsal Bilgiler")
                kc1, kc2 = st.columns(2)
                with kc1:
                    firma_adi = st.text_input("Firma Adı", key="kayit_firma")
                with kc2:
                    vergi_no = st.text_input("Vergi No", key="kayit_vergi")
            st.markdown("---")
            st.caption("📍 Adres Bilgileri")
            try:
                conn = baglanti_kur()
                df_iller = pd.read_sql("SELECT * FROM Iller ORDER BY il_adi", conn)
                conn.close()
                il_listesi = df_iller['il_adi'].tolist()
            except:
                il_listesi = []
            ac1, ac2 = st.columns(2)
            with ac1:
                secilen_il = st.selectbox("İl", il_listesi, key="kayit_il")
                yeni_mahalle = st.text_input("Mahalle", key="kayit_mahalle")
            with ac2:
                yeni_ilce = st.text_input("İlçe", key="kayit_ilce")
                yeni_baslik = st.text_input("Adres Başlığı (Örn: Ev, Ofis)", key="kayit_baslik")
            yeni_acik_adres = st.text_area("Açık Adres", key="kayit_acik_adres")
            if st.button("Kayıt Ol", use_container_width=True, key="btn_kayit_ol"):
                if yeni_ad and yeni_eposta and yeni_sifre and yeni_ilce:
                    try:
                        conn = baglanti_kur()
                        cur = conn.cursor()
                        il_id = int(df_iller[df_iller['il_adi'] == secilen_il]['il_id'].values[0])
                        cur.execute("""
                            INSERT INTO Adresler (il_id, ilce_adi, mahalle_adi, acik_adres, adres_basligi)
                            VALUES (%s, %s, %s, %s, %s) RETURNING adres_id
                        """, (il_id, yeni_ilce, yeni_mahalle, yeni_acik_adres, yeni_baslik))
                        yeni_adres_id = cur.fetchone()[0]
                        rol_id = 3 if hesap_turu == "Galeri (Kurumsal)" else 2
                        cur.execute("""
                            INSERT INTO Kullanicilar (rol_id, adres_id, ad, soyad, eposta, sifre, telefon)
                            VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING kullanici_id
                        """, (rol_id, yeni_adres_id, yeni_ad, yeni_soyad, yeni_eposta, yeni_sifre, yeni_tel))
                        yeni_kullanici_id = cur.fetchone()[0]
                        if rol_id == 3:
                            cur.execute("""
                                INSERT INTO Kurumsal_Bilgiler (kullanici_id, firma_adi, vergi_no, firma_adres, firma_tel)
                                VALUES (%s, %s, %s, %s, %s)
                            """, (yeni_kullanici_id, firma_adi, vergi_no, yeni_acik_adres, yeni_tel))
                        conn.commit()
                        conn.close()
                        st.balloons()
                        st.success("✅ Kayıt Başarılı! Giriş Yap sekmesine geçebilirsiniz.")
                    except Exception as e:
                        st.error(f"Kayıt Hatası: {e}")
                else:
                    st.warning("Lütfen zorunlu alanları doldurunuz.")

def ana_uygulama():
    c1, c2 = st.columns([5, 1])
    with c1:
        st.title(f"👋 Hoşgeldin, {st.session_state['kullanici_adi']}")
    with c2:
        if st.button("Çıkış Yap", key="btn_cikis"):
            st.session_state['giris_yapildi'] = False
            st.rerun()
    st.divider()

    tab_vitrin, tab_ekle, tab_ilanlarim = st.tabs(["🏠 Vitrin (İlanlar)", "➕ İlan Ekle", "📂 İlanlarım (Yönet)"])

    with tab_vitrin:
        st.sidebar.header("🔍 Filtreleme Paneli")
        try:
            conn = baglanti_kur()
            df_markalar = pd.read_sql("SELECT marka_adi FROM Markalar", conn)
            marka_listesi = ["Tümü"] + df_markalar['marka_adi'].tolist()
            conn.close()
        except:
            marka_listesi = ["Tümü"]

        tur_listesi = ["Tümü", "Otomobil", "SUV", "Motosiklet", "Cekici", "Otobus", "Elektrikli"]
        secilen_tur = st.sidebar.selectbox("Araç Türü", tur_listesi, key="sb_tur")
        secilen_marka = st.sidebar.selectbox("Marka Seçiniz", marka_listesi, key="sb_marka")
        max_fiyat = st.sidebar.slider("Maksimum Fiyat", 0, 10000000, 5000000, step=50000, key="sl_fiyat")
        vites_secimi = st.sidebar.radio("Vites Türü", ["Hepsi", "Otomatik", "Manuel"], key="rd_vites")

        conn = baglanti_kur()
        query = """
        SELECT 
            i.ilan_id, i.arac_turu, m.marka_adi, i.model_adi, i.baslik, i.fiyat,
            i.yil, i.kilometre, i.renk, i.vites_turu, il.il_adi,
            Arac_Ozellik_Sayisi(i.ilan_id) as ozellik_sayisi
        FROM Ilanlar i
        JOIN Markalar m ON i.marka_id = m.marka_id
        JOIN Adresler a ON i.adres_id = a.adres_id
        JOIN Iller il ON a.il_id = il.il_id
        WHERE i.fiyat <= %s
        """
        params = [max_fiyat]
        if secilen_tur != "Tümü":
            query += " AND i.arac_turu = %s"
            params.append(secilen_tur)
        if secilen_marka != "Tümü":
            query += " AND m.marka_adi = %s"
            params.append(secilen_marka)
        if vites_secimi != "Hepsi":
            query += " AND i.vites_turu = %s"
            params.append(vites_secimi)
        query += " ORDER BY i.fiyat DESC"
        
        df = pd.read_sql(query, conn, params=params)
        conn.close()

        st.subheader(f"📋 Güncel İlan Listesi ({len(df)} Adet)")
        
        if len(df) == 0:
            st.warning("Kriterlere uygun ilan bulunamadı.")
        else:
            for index, row in df.iterrows():
                with st.container(border=True):
                    c1, c2, c3, c4 = st.columns([3, 2, 2, 1.5])
                    
                    c1.markdown(f"### {row['marka_adi']} {row['model_adi']}")
                    c1.caption(row['baslik'])
                    
                    c2.text(f"📍 {row['il_adi']}")
                    c2.text(f"📅 {row['yil']} Model | {row['kilometre']:,} KM")
                    c2.text(f"⚙️ {row['vites_turu']} | {row['arac_turu']}")
                    
                    c3.markdown(f"#### {row['fiyat']:,.0f} TL")
                    c3.caption(f"✨ {row['ozellik_sayisi']} Adet Özellik")

                    if c4.button("🔎 İncele", key=f"incele_{row['ilan_id']}", use_container_width=True):
                        detay_goster(row['ilan_id'])

    with tab_ekle:
        st.info("Lütfen önce satmak istediğiniz araç türünü seçiniz:")
        yeni_arac_turu = st.selectbox("Araç Türü Seçiniz", tur_listesi[1:], key="dis_ilan_tur")
        st.markdown(f"### 📝 {yeni_arac_turu} İlan Formu")
        with st.form("ilan_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                yeni_baslik = st.text_input("İlan Başlığı")
                yeni_marka_ilan = st.selectbox("Marka", marka_listesi[1:])
                yeni_model = st.text_input("Model Adı")
                yeni_yil = st.number_input("Yıl", 2000, 2025, 2023)
            with col2:
                yeni_fiyat = st.number_input("Fiyat (TL)", min_value=1000)
                yeni_km = st.number_input("Kilometre", min_value=0)
                yeni_renk = st.text_input("Renk")
                yeni_yakit = st.selectbox("Yakıt", ["Benzin", "Dizel", "Elektrik", "Hibrit"])
                yeni_vites = st.selectbox("Vites", ["Otomatik", "Manuel"])
            yeni_aciklama = st.text_area("Açıklama")
            st.markdown("---")
            try:
                conn = baglanti_kur()
                df_ozellikler = pd.read_sql("SELECT * FROM Ozellikler", conn)
                conn.close()
                ozellik_listesi = df_ozellikler['ozellik_adi'].tolist()
            except:
                ozellik_listesi = []
            secilen_ozellikler = st.multiselect("Donanım Özellikleri", ozellik_listesi)
            st.markdown("---")
            detay_kasa = None
            detay_cekis = None
            detay_arazi = False
            detay_motor_cc = None
            detay_sogutma = None
            detay_motor_hp = None
            detay_lastik = None
            detay_koltuk = None
            detay_menzil = None
            c_detay1, c_detay2 = st.columns(2)
            if yeni_arac_turu == "Otomobil":
                with c_detay1: detay_kasa = st.selectbox("Kasa Tipi", ["Sedan", "Hatchback", "Station", "Coupe"])
            elif yeni_arac_turu == "SUV":
                with c_detay1:
                    detay_kasa = st.selectbox("Kasa Tipi", ["SUV", "Crossover", "Pick-up"])
                    detay_cekis = st.selectbox("Çekiş Sistemi", ["4x2", "4x4"])
                with c_detay2: detay_arazi = st.checkbox("Arazi Modu Var mı?")
            elif yeni_arac_turu == "Motosiklet":
                with c_detay1: detay_motor_cc = st.number_input("Motor Hacmi (cc)", min_value=50)
                with c_detay2: detay_sogutma = st.selectbox("Soğutma Sistemi", ["Hava", "Su", "Yağ"])
            elif yeni_arac_turu == "Cekici":
                with c_detay1: detay_motor_hp = st.number_input("Motor Gücü (HP)", min_value=100)
                with c_detay2: detay_lastik = st.text_input("Lastik Durumu (Örn: %80)")
            elif yeni_arac_turu == "Otobus":
                with c_detay1: detay_koltuk = st.number_input("Koltuk Sayısı", min_value=10)
                with c_detay2: detay_lastik = st.text_input("Lastik Durumu")
            elif yeni_arac_turu == "Elektrikli":
                with c_detay1: detay_menzil = st.number_input("Menzil (km)", min_value=100)
                with c_detay2: detay_kasa = st.selectbox("Kasa Tipi", ["Sedan", "SUV", "Hatchback"])
            submit = st.form_submit_button("İlanı Yayınla", type="primary")
            if submit:
                try:
                    conn = baglanti_kur()
                    cur = conn.cursor()
                    cur.execute("SELECT marka_id FROM Markalar WHERE marka_adi = %s", (yeni_marka_ilan,))
                    m_id = cur.fetchone()[0]
                    aktif_kullanici = st.session_state['kullanici_id']
                    cur.execute("SELECT adres_id FROM Kullanicilar WHERE kullanici_id = %s", (aktif_kullanici,))
                    kullanici_adres_id = cur.fetchone()[0]
                    insert_main = """
                    INSERT INTO Ilanlar (marka_id, kullanici_id, adres_id, baslik, arac_turu, model_adi, yil, fiyat, yakit, vites_turu, kilometre, renk, aciklama)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING ilan_id
                    """
                    cur.execute(insert_main, (m_id, aktif_kullanici, kullanici_adres_id, yeni_baslik, yeni_arac_turu, yeni_model, yeni_yil, yeni_fiyat, yeni_yakit, yeni_vites, yeni_km, yeni_renk, yeni_aciklama))
                    yeni_ilan_id = cur.fetchone()[0]
                    if yeni_arac_turu == "Otomobil": cur.execute("INSERT INTO Otomobil_Detay (ilan_id, kasa_tipi) VALUES (%s, %s)", (yeni_ilan_id, detay_kasa))
                    elif yeni_arac_turu == "SUV": cur.execute("INSERT INTO SUV_Detay (ilan_id, cekis_sistemi, arazi_modu, kasa_tipi) VALUES (%s, %s, %s, %s)", (yeni_ilan_id, detay_cekis, detay_arazi, detay_kasa))
                    elif yeni_arac_turu == "Motosiklet": cur.execute("INSERT INTO Motosiklet_Detay (ilan_id, motor_hacmi_cc, sogutma_sistemi) VALUES (%s, %s, %s)", (yeni_ilan_id, detay_motor_cc, detay_sogutma))
                    elif yeni_arac_turu == "Cekici": cur.execute("INSERT INTO Cekici_Detay (ilan_id, motor_hp, lastik_durumu) VALUES (%s, %s, %s)", (yeni_ilan_id, detay_motor_hp, detay_lastik))
                    elif yeni_arac_turu == "Otobus": cur.execute("INSERT INTO Otobus_Detay (ilan_id, koltuk_sayisi, lastik_durumu) VALUES (%s, %s, %s)", (yeni_ilan_id, detay_koltuk, detay_lastik))
                    elif yeni_arac_turu == "Elektrikli": cur.execute("INSERT INTO Elektrikli_Arac_Detay (ilan_id, menzil_km, kasa_tipi) VALUES (%s, %s, %s)", (yeni_ilan_id, detay_menzil, detay_kasa))
                    if secilen_ozellikler:
                        for ozellik_adi in secilen_ozellikler:
                            o_id = int(df_ozellikler[df_ozellikler['ozellik_adi'] == ozellik_adi]['ozellik_id'].values[0])
                            cur.execute("INSERT INTO Ilan_Ozellik_Iliskisi (ilan_id, ozellik_id) VALUES (%s, %s)", (yeni_ilan_id, o_id))
                    conn.commit()
                    conn.close()
                    st.success(f"✅ İlan başarıyla eklendi! İlan No: {yeni_ilan_id}")
                    time.sleep(1)
                    st.rerun()
                except Exception as e:
                    st.error(f"Hata: {e}")

    with tab_ilanlarim:
        st.subheader("📂 Benim İlanlarım")
        try:
            conn = baglanti_kur()
            cur = conn.cursor()
            cur.execute("SELECT Kullanici_Portfoy_Degeri(%s)", (st.session_state['kullanici_id'],))
            portfoy_degeri = cur.fetchone()[0] or 0
            conn.close()
            st.metric(label="💰 Toplam Portföy Değeriniz", value=f"{portfoy_degeri:,.0f} TL")
            st.divider()
        except Exception as e:
            st.error(f"Portföy hesabı hatası: {e}")

        if st.session_state['duzenlenecek_ilan_id'] is not None:
            edit_id = st.session_state['duzenlenecek_ilan_id']
            st.info(f"✏️ Şuan Düzenliyorsunuz: İlan #{edit_id}")
            try:
                conn = baglanti_kur()
                cur = conn.cursor()
                cur.execute("SELECT baslik, fiyat, aciklama, kilometre, renk FROM Ilanlar WHERE ilan_id = %s", (edit_id,))
                mevcut_veri = cur.fetchone()
                conn.close()
                with st.form("edit_form"):
                    e_baslik = st.text_input("Başlık", value=mevcut_veri[0])
                    e_fiyat = st.number_input("Fiyat (TL)", value=float(mevcut_veri[1]))
                    e_km = st.number_input("Kilometre", value=int(mevcut_veri[3]))
                    e_renk = st.text_input("Renk", value=mevcut_veri[4])
                    e_aciklama = st.text_area("Açıklama", value=mevcut_veri[2])
                    st.warning("⚠️ Dikkat: Fiyatı %50'den fazla düşürürseniz sistem güvenlik nedeniyle engeller!")
                    if st.form_submit_button("💾 Değişiklikleri Kaydet", type="primary"):
                        try:
                            conn = baglanti_kur()
                            cur = conn.cursor()
                            update_sql = "UPDATE Ilanlar SET baslik=%s, fiyat=%s, aciklama=%s, kilometre=%s, renk=%s WHERE ilan_id=%s"
                            cur.execute(update_sql, (e_baslik, e_fiyat, e_aciklama, e_km, e_renk, edit_id))
                            conn.commit()
                            conn.close()
                            st.success("✅ İlan Başarıyla Güncellendi!")
                            st.session_state['duzenlenecek_ilan_id'] = None
                            time.sleep(1)
                            st.rerun()
                        except Exception as e:
                            st.error(f"⛔ GÜNCELLEME BAŞARISIZ! \nVeritabanı Hatası: {e}")
            except Exception as e:
                st.error(f"Veri çekme hatası: {e}")
            if st.button("❌ Vazgeç / İptal"):
                st.session_state['duzenlenecek_ilan_id'] = None
                st.rerun()
        else:
            try:
                conn = baglanti_kur()
                query_ilanlarim = """
                SELECT i.ilan_id, m.marka_adi || ' ' || i.model_adi as arac, i.baslik, i.fiyat
                FROM Ilanlar i
                JOIN Markalar m ON i.marka_id = m.marka_id
                WHERE i.kullanici_id = %s
                ORDER BY i.ilan_id DESC
                """
                df_ilanlarim = pd.read_sql(query_ilanlarim, conn, params=[st.session_state['kullanici_id']])
                conn.close()
                if len(df_ilanlarim) == 0:
                    st.warning("Henüz ilanınız yok.")
                else:
                    for index, row in df_ilanlarim.iterrows():
                        with st.container(border=True):
                            c1, c2, c3, c4, c5 = st.columns([0.5, 3, 1.5, 1, 1])
                            c1.write(f"#{row['ilan_id']}")
                            c2.write(f"**{row['arac']}**\n{row['baslik']}")
                            c3.write(f"{row['fiyat']:,.0f} TL")
                            if c4.button("✏️ Düzenle", key=f"edit_{row['ilan_id']}"):
                                st.session_state['duzenlenecek_ilan_id'] = row['ilan_id']
                                st.rerun()
                            if c5.button("🗑️ Sil", key=f"del_{row['ilan_id']}"):
                                try:
                                    conn = baglanti_kur()
                                    cur = conn.cursor()
                                    cur.execute("DELETE FROM Ilanlar WHERE ilan_id = %s", (row['ilan_id'],))
                                    conn.commit()
                                    conn.close()
                                    st.success("Silindi!")
                                    time.sleep(0.5)
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Hata: {e}")
            except Exception as e:
                st.error(f"Hata: {e}")

if st.session_state['giris_yapildi']:
    ana_uygulama()
else:
    login_ekrani()

    # python -m streamlit run app.py
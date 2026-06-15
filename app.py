import os
from flask import Flask, render_template, request, redirect, flash, session, url_for, jsonify
import requests
import math

app = Flask(__name__)

# TUKAR KEPADA INI:
# Menggunakan os.environ supaya kunci rahsia tidak terdedah dalam GitHub
app.secret_key = os.environ.get('SECRET_KEY', 'kunci_rahsia_aicores_anda')

# Menggunakan os.environ supaya anda boleh tukar URL Sheet tanpa edit kod
WEB_APP_URL = os.environ.get('WEB_APP_URL', 'https://script.google.com/macros/s/AKfycbxdEQPc06WSF1J4jvjaUmGEYqbI6Yapvh-w0LBEfdtCxeMQXYW4nyq36lpjb3WWnWijXQ/exec')

# ==============================================================================
# 1.0 LALUAN / ROUTES PAPARAN HALAMAN UTAMA & PROFIL
# ==============================================================================

@app.route('/')
def home():
    sudah_login = session.get('logged_in', False)
    username = session.get('username', '')
    role = session.get('role', '')
    return render_template('home.html', sudah_login=sudah_login, username=username, role=role)

@app.route('/login-page')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')  # Borang pendaftaran Kaunselor

@app.route('/register-klien')
def register_klien_page():
    return render_template('register_klien.html')  # Borang pendaftaran Klien

@app.route('/profil-page')
def profil_page():
    if 'logged_in' not in session:
        flash('Sila log masuk terlebih dahulu!')
        return redirect('/login-page')
    
    user_role = session.get('role', '')
    username = session.get('username', '')
    user_data = session.get('user_data', {})
    
    if user_role == 'counselor':
        return render_template('profil.html', username=username, role=user_role, counselor=user_data)
    
    if user_role == 'client':
        return render_template('profil_klien.html', username=username, role=user_role, client=user_data)
    
    return redirect(url_for('home'))

# ==============================================================================
# 2.0 LALUAN PADANAN PINTAR (DWI-ARAH: CLIENT -> KAUNSELOR / COUNSELOR -> CLIENT)
# ==============================================================================

@app.route('/klien-page')
def klien_page():
    # 2.1 Sekatan Keselamatan Am
    if 'logged_in' not in session:
        flash('Sila log masuk terlebih dahulu!')
        return redirect('/login-page')
    
    user_role = session.get('role')
    user_data = session.get('user_data', {})

    # ==========================================================================
    # SITUASI A: JIKA LOG MASUK SEBAGAI KLIEN -> CARI & PAPAR KAUNSELOR SEPADAN
    # ==========================================================================
    if user_role == 'client':
        # Ambil kriteria padanan milik Klien aktif
        k_jantina = str(user_data.get('jantina', '')).lower().strip()
        k_bidang = [x.strip().lower() for x in str(user_data.get('bidang_kepakaran', '')).split(',')]
        k_bahasa = [x.strip().lower() for x in str(user_data.get('bahasa', '')).split(',')]
        k_sesi = [x.strip().lower() for x in str(user_data.get('sesi', '')).split(',')]
        
        try:
            k_dep = float(user_data.get('skor_kemurungan', 0))
            k_anx = float(user_data.get('skor_kebimbangan', 0))
            k_str = float(user_data.get('skor_tekanan', 0))
        except ValueError:
            k_dep, k_anx, k_str = 0.0, 0.0, 0.0

        payload = {"action": "login", "role": "counselor"}
        senarai_kaunselor_sepadan = []

        try:
            response = requests.post(WEB_APP_URL, json=payload)
            result = response.json()
            
            if result.get('status') == 'success':
                all_counselors = result.get('data', result.get('users', []))
                
                for c in all_counselors:
                    c_clean = {str(key).lower().strip(): str(val).strip() for key, val in c.items()}
                    
                    c_jantina = c_clean.get('jantina', '').lower().strip()
                    c_pakar_list = [x.strip().lower() for x in c_clean.get('bidang_kepakaran', '').split(',')]
                    c_bahasa_list = [x.strip().lower() for x in c_clean.get('bahasa', '').split(',')]
                    c_sesi_list = [x.strip().lower() for x in c_clean.get('sesi', '').split(',')]
                    
                    # Rule-Based Filtering (Klien menapis profil Kaunselor)
                    match_jantina = (k_jantina == c_jantina)
                    match_bidang = any(b in k_bidang for b in c_pakar_list)
                    match_bahasa = any(l in k_bahasa for l in c_bahasa_list)
                    match_sesi = any(s in k_sesi for s in c_sesi_list)
                    
                    if match_jantina and match_bidang and match_bahasa and match_sesi:
                        try:
                            c_dep = float(c_clean.get('skor_kemurungan', 0))
                            c_anx = float(c_clean.get('skor_kebimbangan', 0))
                            c_str = float(c_clean.get('skor_tekanan', 0))
                        except ValueError:
                            c_dep, c_anx, c_str = 0.0, 0.0, 0.0

                        # Kira Euclidean Distance & Tukar ke Peratusan (%) Keserasian
                        jarak = math.sqrt((k_dep - c_dep)**2 + (k_anx - c_anx)**2 + (k_str - c_str)**2)
                        peratus_padanan = max(0, 100 - (jarak / 72.746 * 100))
                        
                        kaunselor_objek = {
                            "id": c_clean.get('id', '-'),
                            "name": c.get('Nama') or c.get('nama') or 'Kaunselor Profesional',
                            "gender": c.get('Jantina') or c.get('jantina') or '-',
                            "match_percentage": round(peratus_padanan, 1),
                            "issue": c.get('Bidang_Kepakaran') or c.get('bidang_kepakaran') or '-',
                            "bahasa": c.get('Bahasa') or c.get('bahasa') or '-',
                            "sesi": c.get('Sesi') or c.get('sesi') or '-',
                            "distance_score": jarak
                        }
                        senarai_kaunselor_sepadan.append(kaunselor_objek)
                
                # Susun dari jarak terdekat (Paling sepadan di atas sekali)
                senarai_kaunselor_sepadan = sorted(senarai_kaunselor_sepadan, key=lambda x: x['distance_score'])
                
        except Exception as e:
            print(f"[DEBUG] Ralat penapisan senarai kaunselor: {e}")
            flash('Ralat sistem semasa memproses padanan kaunselor.')
            
        return render_template('kaunselor.html', counselors=senarai_kaunselor_sepadan)

    # ==========================================================================
    # SITUASI B: JIKA LOG MASUK SEBAGAI KAUNSELOR -> CARI & PAPAR KLIEN SEPADAN
    # ==========================================================================
    elif user_role == 'counselor':
        c_jantina = str(user_data.get('jantina', '')).lower().strip()
        c_pakar = [x.strip().lower() for x in str(user_data.get('bidang_kepakaran', '')).split(',')]
        c_bahasa = [x.strip().lower() for x in str(user_data.get('bahasa', '')).split(',')]
        c_sesi = [x.strip().lower() for x in str(user_data.get('sesi', '')).split(',')]
        
        try:
            c_dep = float(user_data.get('skor_kemurungan', 0))
            c_anx = float(user_data.get('skor_kebimbangan', 0))
            c_str = float(user_data.get('skor_tekanan', 0))
        except ValueError:
            c_dep, c_anx, c_str = 0.0, 0.0, 0.0

        payload = {"action": "login", "role": "client"}
        senarai_klien_sepadan = []
        
        try:
            response = requests.post(WEB_APP_URL, json=payload)
            result = response.json()
            
            if result.get('status') == 'success':
                all_clients = result.get('data', result.get('users', []))
                
                for k in all_clients:
                    k_clean = {str(key).lower().strip(): str(val).strip() for key, val in k.items()}
                    
                    k_jantina = k_clean.get('jantina', '').lower().strip()
                    k_bidang_list = [x.strip().lower() for x in k_clean.get('bidang_kepakaran', '').split(',')]
                    k_bahasa_list = [x.strip().lower() for x in k_clean.get('bahasa', '').split(',')]
                    k_sesi_list = [x.strip().lower() for x in k_clean.get('sesi', '').split(',')]
                    
                    # Rule-Based Filtering (Kaunselor menapis profil Klien)
                    match_jantina = (c_jantina == k_jantina)
                    match_bidang = any(b in c_pakar for b in k_bidang_list) or any(p in k_bidang_list for p in c_pakar)
                    match_bahasa = any(l in c_bahasa for l in k_bahasa_list)
                    match_sesi = any(s in c_sesi for s in k_sesi_list)
                    
                    if match_jantina and match_bidang and match_bahasa and match_sesi:
                        try:
                            k_dep = float(k_clean.get('skor_kemurungan', 0))
                            k_anx = float(k_clean.get('skor_kebimbangan', 0))
                            k_str = float(k_clean.get('skor_tekanan', 0))
                        except ValueError:
                            k_dep, k_anx, k_str = 0.0, 0.0, 0.0

                        # Kira Euclidean Distance & Tukar ke Peratusan (%) Keserasian
                        jarak = math.sqrt((c_dep - k_dep)**2 + (c_anx - k_anx)**2 + (c_str - k_str)**2)
                        peratus_padanan = max(0, 100 - (jarak / 72.746 * 100))

                        klien_objek = {
                            "id": k_clean.get('id', '-'),
                            "name": k.get('Nama') or k.get('nama') or 'Klien Tanpa Nama',
                            "gender": k.get('Jantina') or k.get('jantina') or '-',
                            "match_percentage": round(peratus_padanan, 1),
                            "issue": k.get('Bidang_Kepakaran') or k.get('bidang_kepakaran') or '-',
                            "bahasa": k.get('Bahasa') or k.get('bahasa') or '-',
                            "sesi": k.get('Sesi') or k.get('sesi') or '-',
                            "depression": str(int(k_dep)) if k_dep.is_integer() else str(k_dep),
                            "anxiety": str(int(k_anx)) if k_anx.is_integer() else str(k_anx),
                            "stress": str(int(k_str)) if k_str.is_integer() else str(k_str),
                            "distance_score": jarak
                        }
                        senarai_klien_sepadan.append(klien_objek)
                
                # Susun dari jarak terdekat
                senarai_klien_sepadan = sorted(senarai_klien_sepadan, key=lambda x: x['distance_score'])
                
        except Exception as e:
            print(f"[DEBUG] Ralat penapisan senarai klien: {e}")
            flash('Ralat sistem semasa memproses padanan klien.')

        return render_template('client.html', clients=senarai_klien_sepadan)

    return redirect('/')

# ==============================================================================
# 3.0 PROSES LOG MASUK (LOGIN SUBMIT)
# ==============================================================================

@app.route('/login-submit', methods=['POST'])
def login_submit():
    username_input = request.form.get('username', '').strip()
    password_input = request.form.get('password', '').strip()
    role_input = request.form.get('user_role') 

    payload = {
        "action": "login",
        "role": role_input
    }

    try:
        response = requests.post(WEB_APP_URL, json=payload)
        result = response.json()
        
        if result.get('status') == 'success':
            all_users = result.get('data', result.get('users', []))
            
            if not all_users:
                flash('Pangkalan data kosong atau ralat konfigurasi Sheet!')
                return redirect('/login-page')
                
            user_found = False
            matched_user_data = {}
            
            for user in all_users:
                user_clean = {str(k).lower().strip(): str(v).strip() for k, v in user.items()}
                
                db_username = user_clean.get('username', '')
                db_password = user_clean.get('password', '')
                
                if db_password.endswith('.0'): db_password = db_password[:-2]
                if db_username.endswith('.0'): db_username = db_username[:-2]

                if db_username.lower() == username_input.lower() and db_password == password_input:
                    user_found = True
                    
                    for k, v in user.items():
                        cleaned_val = str(v).strip()
                        if cleaned_val.endswith('.0'):
                            cleaned_val = cleaned_val[:-2]
                            
                        matched_user_data[k] = cleaned_val             
                        matched_user_data[k.lower().strip()] = cleaned_val  
                    break
            
            if user_found:
                session['logged_in'] = True
                session['username'] = username_input
                session['role'] = role_input
                session['user_data'] = matched_user_data 
                
                #flash('Log masuk berjaya!')
                return redirect('/profil-page')
            else:
                flash('Nama pengguna atau kata laluan salah bagi peranan yang dipilih!')
        else:
            flash(f"Ralat sistem pangkalan data: {result.get('message')}")
            
    except Exception as e:
        print(f"[DEBUG] Ralat sambungan API: {e}")
        flash('Gagal menyambung ke pangkalan data Google Sheet.')

    return redirect('/login-page')

# ==============================================================================
# 4.0 PROSES DAFTAR KAUNSELOR (REGISTER SUBMIT)
# ==============================================================================

@app.route('/register-submit', methods=['POST'])
def register_submit():
    try:
        fullname = request.form.get('fullname')
        gender = request.form.get('gender')
        dob = request.form.get('dob')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        
        specialties = ", ".join(request.form.getlist('specialty'))
        style = request.form.get('style')
        sessions = ", ".join(request.form.getlist('session_type'))
        languages = ", ".join(request.form.getlist('language'))
        
        depression = request.form.get('depression')
        anxiety = request.form.get('anxiety')
        stress = request.form.get('stress')

        row_data = [
            "", fullname, gender, dob, email, username, password, 
            specialties, style, sessions, languages, 
            depression, anxiety, stress
        ]

        payload = {
            "action": "register",
            "role": "counselor",
            "rowData": row_data
        }

        response = requests.post(WEB_APP_URL, json=payload)
        result = response.json()

        if result.get('status') == 'success':
            flash('Pendaftaran Kaunselor Berjaya! Sila log masuk.')
            return redirect('/login-page')
        else:
            flash(f"Gagal mendaftar: {result.get('message')}")
            return redirect('/register')

    except Exception as e:
        print(f"Ralat register-submit: {e}")
        flash('Ralat sistem semasa pendaftaran.')
        return redirect('/register')

# ==============================================================================
# 4.1 PROSES DAFTAR KLIEN (REGISTER CLIENT SUBMIT)
# ==============================================================================

@app.route('/register-client-submit', methods=['POST'])
def register_client_submit():
    try:
        fullname = request.form.get('fullname')
        gender = request.form.get('gender')
        dob = request.form.get('dob')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        
        issues = ", ".join(request.form.getlist('issue'))
        sessions = ", ".join(request.form.getlist('session_type'))
        languages = ", ".join(request.form.getlist('language'))
        
        depression = request.form.get('depression')
        anxiety = request.form.get('anxiety')
        stress = request.form.get('stress')

        row_data = [
            "", fullname, gender, dob, email, username, password, 
            issues, sessions, languages, 
            depression, anxiety, stress
        ]

        payload = {
            "action": "register",
            "role": "client",  
            "rowData": row_data
        }

        response = requests.post(WEB_APP_URL, json=payload)
        result = response.json()

        if result.get('status') == 'success':
            flash('Pendaftaran Klien Berjaya! Sila log masuk.')
            return redirect('/login-page')
        else:
            flash(f"Gagal mendaftar: {result.get('message')}")
            return redirect('/register-klien')

    except Exception as e:
        print(f"Ralat register-client-submit: {e}")
        flash('Ralat sistem semasa pendaftaran klien.')
        return redirect('/register-klien')

# ==============================================================================
# 5.0 LALUAN API: SIMPAN KAUNSELOR KE GOOGLE SHEETS API
# ==============================================================================
@app.route('/simpan-kaunselor', methods=['POST'])
def simpan_kaunselor():
    if 'logged_in' not in session or session.get('role') != 'client':
        return jsonify({'status': 'error', 'message': 'Akses dinafikan. Sila log masuk semula.'}), 403

    data = request.get_json()
    nama_kaunselor = data.get('nama_kaunselor')
    username_klien = session.get('username') 

    if not nama_kaunselor:
        return jsonify({'status': 'error', 'message': 'Nama kaunselor tidak dihantar.'}), 400

    payload = {
        "action": "simpan_kaunselor",
        "username_klien": username_klien,
        "nama_kaunselor": nama_kaunselor
    }

    try:
        response = requests.post(WEB_APP_URL, json=payload)
        result = response.json()
        
        if result.get('status') == 'success':
            return jsonify({'status': 'success', 'message': 'Kaunselor berjaya disimpan!'})
        else:
            return jsonify({'status': 'error', 'message': result.get('message', 'Ralat Apps Script.')}), 500
            
    except Exception as e:
        print(f"[DEBUG] Ralat API simpan-kaunselor: {e}")
        return jsonify({'status': 'error', 'message': 'Gagal menyambung ke pangkalan data.'}), 500

# ==============================================================================
# 6.0 PROSES LOG KELUAR (LOGOUT)
# ==============================================================================

@app.route('/logout')
def logout():
    # 1. Buang atau bersihkan data sesi (session) pengguna
    session.clear() 
    
    # 3. KEKAL/PULANG ke halaman utama (root)
    return redirect(url_for('home')) # Pastikan 'home' ini adalah nama fungsi bagi route '/'

# ==============================================================================
# 7.0 LALUAN AMBIL SENARAI KAUNSELOR TERSIMPAN (KEMASKINI DENGAN LOG DEBUG PINTAR)
# ==============================================================================
@app.route('/ambil-kaunselor-tersimpan', methods=['GET'])
def ambil_kaunselor_tersimpan():
    if 'username' not in session or session.get('role') != 'client':
        return jsonify({'status': 'error', 'message': 'Akses dinafikan. Sila log masuk semula.'})

    username_klien = session['username']

    try:
        # Tarik data Client dan Counselor
        response_client = requests.post(WEB_APP_URL, json={'action': 'login', 'role': 'client'})
        data_client = response_client.json().get('data', [])

        response_counselor = requests.post(WEB_APP_URL, json={'action': 'login', 'role': 'counselor'})
        data_counselor = response_counselor.json().get('data', [])

        # =====================================================================
        # BAHAGIAN LOG DEBUG (Semak ejaan lajur di Terminal Flask anda)
        # =====================================================================
        print("\n" + "="*60)
        print("SISTEM DEBUG: STRUKTUR DATA DARI GOOGLE SHEETS")
        print("="*60)
        if data_client:
            print("▶ Contoh Data Lajur Sheet 'Client' yang dibaca oleh Python:")
            print(data_client[0])
        if data_counselor:
            print("\n▶ Contoh Data Lajur Sheet 'Counsellor' yang dibaca oleh Python:")
            print(data_counselor[0])
        print("="*60 + "\n")
        # =====================================================================

        saved_names_str = ""
        for client in data_client:
            # Menggunakan .get() yang menyokong variasi nama lajur Client (Sebab huruf besar/kecil/spasi)
            current_db_user = client.get('username') or client.get('Username') or client.get('Nama Pengguna', '')
            
            if str(current_db_user).lower().strip() == username_klien.lower().strip():
                # Membaca lajur simpanan dengan variasi ejaan tajuk lajur (Header)
                saved_names_str = client.get('Simpan_Kaunselor') or client.get('simpan_kaunselor') or client.get('Simpan Kaunselor', '')
                break

        # Jika kosong atau tiada nama langsung tersimpan
        if not saved_names_str or str(saved_names_str).strip() == "":
            return jsonify({'status': 'success', 'data': []})

        # Pecahkan rentetan string koma kepada list array nama
        saved_names_list = [name.strip() for name in str(saved_names_str).split(',') if name.strip()]

        saved_counselors_profiles = []
        for name in saved_names_list:
            for counselor in data_counselor:
                # Membaca nama dengan variasi tajuk lajur Sheet Counselor
                counselor_name_in_db = (
                    counselor.get('Nama Penuh') or 
                    counselor.get('Nama Kaunselor') or 
                    counselor.get('Nama') or 
                    counselor.get('nama') or 
                    counselor.get('name', '')
                )
                
                if str(counselor_name_in_db).strip() == name:
                    # Ambil maklumat profil penuh dengan menggunakan fallback variasi nama lajur
                    saved_counselors_profiles.append({
                        'id': counselor.get('ID Kaunselor') or counselor.get('id') or counselor.get('ID', '-'),
                        'name': counselor_name_in_db,
                        'gender': counselor.get('Jantina') or counselor.get('gender') or counselor.get('Gender', '-'),
                        'issue': counselor.get('Bidang_Kepakaran') or counselor.get('Kepakaran Isu') or counselor.get('bidang_kepakaran') or counselor.get('issue', '-'),
                        'bahasa': counselor.get('Bahasa') or counselor.get('Bahasa Pengantaraan') or counselor.get('bahasa') or counselor.get('language', '-'),
                        'sesi': counselor.get('Sesi') or counselor.get('Pilihan Sesi') or counselor.get('sesi') or counselor.get('session_type', '-')
                    })
                    break

        return jsonify({'status': 'success', 'data': saved_counselors_profiles})

    except Exception as e:
        print("Ralat pada route ambil-kaunselor-tersimpan:", str(e))
        return jsonify({'status': 'error', 'message': f'Ralat sistem backend: {str(e)}'})

# ==============================================================================
# 8.0 LALUAN API: SIMPAN MAKLUM BALAS KLIEN KE GOOGLE SHEETS
# ==============================================================================
@app.route('/simpan-maklum-balas', methods=['POST'])
def simpan_maklum_balas():
    # 1. Sekatan Keselamatan: Pastikan pengguna sudah log masuk
    if 'logged_in' not in session:
        return jsonify({'status': 'error', 'message': 'Sila log masuk terlebih dahulu.'}), 401

    # 2. Ambil data JSON yang dihantar oleh JavaScript (HTML)
    data = request.get_json()
    mesej_maklum_balas = data.get('maklum_balas')
    username_pengguna = session.get('username')
    role_pengguna = session.get('role')

    # 3. Semak jika teks kosong
    if not mesej_maklum_balas or str(mesej_maklum_balas).strip() == "":
        return jsonify({'status': 'error', 'message': 'Teks maklum balas tidak boleh kosong!'}), 400

    # 4. Sediakan data untuk dihantar ke Google Apps Script (Google Sheets)
    payload = {
        "action": "simpan_maklum_balas",       # Pastikan perkataan ini sepadan dengan kod di Google Apps Script anda
        "username": username_pengguna,
        "role": role_pengguna,
        "maklum_balas": mesej_maklum_balas
    }

    try:
        # 5. Hantar data ke Google Sheets melalui WEB_APP_URL yang anda dah tetapkan di atas
        response = requests.post(WEB_APP_URL, json=payload)
        result = response.json()
        
        if result.get('status') == 'success':
            return jsonify({'status': 'success', 'message': 'Maklum balas berjaya dihantar!'})
        else:
            return jsonify({'status': 'error', 'message': result.get('message', 'Ralat sistem Google Sheets.')}), 500
            
    except Exception as e:
        print(f"[DEBUG] Ralat API simpan-maklum-balas: {e}")
        return jsonify({'status': 'error', 'message': 'Gagal menyambung ke pangkalan data Google Sheet.'}), 500

if __name__ == '__main__':
    app.run(debug=True)
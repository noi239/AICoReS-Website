import flet as ft
import requests
import os
import threading
import time

URL_API = "https://script.google.com/macros/s/AKfycbyHYYkAAab_Bhah3xRpuqclJE6v2sk619azS3l0z6sHEkIbNUnlgijtDQQ3N-a9IYKt3Q/exec?action=getClients"

def main(page: ft.Page):
    PRIMARY_COLOR = "#27ae60"
    BG_COLOR = "#F5F7F6"
    TEXT_COLOR = "#1E3D2F"
    
    page.title = "AICoReS"
    page.window_width = 380
    page.window_height = 700
    page.window_resizable = False
    page.bgcolor = BG_COLOR
    page.padding = 0
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    
    error_text = ft.Text("", color="red", size=12)

    def logout(e):
        page.clean()
        txt_username.value = ""
        txt_password.value = ""
        error_text.value = ""
        login_button.disabled = False
        build_login_ui()

    def show_dashboard(user):
        print(f"[DEBUG] Membina Dashboard untuk: {user.get('Nama')}")
        try:
            page.clean()
            page.bgcolor = BG_COLOR
            
            # DIBAIKI: Menggunakan string biasa "logout" (Kebal ralat atribut)
            dash_header = ft.Container(
                content=ft.Row([
                    ft.Column([
                        ft.Text("AICoReS Dashboard", size=14, color="#E0E0E0"),
                        ft.Text(f"Hai, {user.get('Nama', 'Pengguna')} 👋", size=20, weight="bold", color="white"),
                    ], expand=True),
                    ft.IconButton(
                        icon="logout", # Ganti ft.icons.LOGOUT kepada "logout"
                        icon_color="white", 
                        on_click=logout
                    )
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                bgcolor=PRIMARY_COLOR,
                padding=20,
                height=100,
                width=380,
            )
            
            stats_card = ft.Container(
                content=ft.Column([
                    ft.Text("Status Akaun", size=14, color="#7D8A83", weight="bold"),
                    ft.Row([
                        ft.Icon("verified_user", color=PRIMARY_COLOR, size=30),
                        ft.Column([
                            ft.Text("Aktif / Disahkan", size=16, weight="bold", color=TEXT_COLOR),
                            ft.Text(f"ID: {user.get('ID', '-')}", size=12, color="#7D8A83"),
                        ])
                    ], spacing=10)
                ]),
                padding=20,
                bgcolor="white",
                border_radius=15,
                shadow=ft.BoxShadow(blur_radius=10, color="#05000000"),
                width=340,
                margin=ft.margin.Margin(0, 10, 0, 10)
            )

            menu_section = ft.Container(
                content=ft.Column([
                    ft.Text("Menu Utama", size=16, weight="bold", color=TEXT_COLOR),
                    ft.Container(
                        content=ft.Row([
                            ft.Icon("person_search", color=PRIMARY_COLOR),
                            ft.Text("Padanan Kaunselor", weight="bold")
                        ]),
                        padding=15, bgcolor="white", border_radius=10
                    ),
                    ft.Container(
                        content=ft.Row([
                            ft.Icon("calendar_month", color=PRIMARY_COLOR),
                            ft.Text("Jadual Temujanji", weight="bold")
                        ]),
                        padding=15, bgcolor="white", border_radius=10
                    ),
                ], spacing=10),
                width=340,
                margin=ft.margin.Margin(0, 10, 0, 0)
            )
            
            page.add(ft.Column([dash_header, stats_card, menu_section], horizontal_alignment=ft.CrossAxisAlignment.CENTER))
            page.update()
            print("[DEBUG] Dashboard berjaya dipaparkan!")
        except Exception as ex:
            print(f"[RALAT DASHBOARD] Gagal membina UI: {ex}")

    def check_login(e):
        if not txt_username.value or not txt_password.value:
            error_text.value = "Sila isi semua ruangan."
            page.update()
            return

        login_button.disabled = True
        error_text.value = "Sedang menyemak..."
        page.update()

        def run_login():
            time.sleep(0.2) 
            try:
                print("[DEBUG] Menghubungi API Google Sheets...")
                response = requests.get(URL_API, timeout=10)
                data = response.json()
                print(f"[DEBUG] Data diterima dari server. Jumlah rekod: {len(data)}")
                
                user_found = next((item for item in data if 
                                   str(item.get('Username')).strip() == str(txt_username.value).strip() and 
                                   str(item.get('Password')).strip() == str(txt_password.value).strip()), None)
                
                if user_found:
                    print("[DEBUG] Pengguna ditemui! Beralih ke dashboard...")
                    show_dashboard(user_found)
                else:
                    print("[DEBUG] Login GAGAL: Username atau Password tidak padan.")
                    error_text.value = "Username atau Password salah."
                    login_button.disabled = False
                    page.update()
                    
            except Exception as ex:
                print(f"[RALAT RANGKAIAN] Gagal proses login: {ex}")
                error_text.value = "Masalah sambungan server / ralat data."
                login_button.disabled = False
                page.update()

        threading.Thread(target=run_login, daemon=True).start()

    # --- UI LOGIN ---
    header_section = ft.Container(
        content=ft.Column([
            ft.Image(src="AICoReS_LOGO.png", width=90, height=90),
            ft.Text("AICoReS", size=24, weight="bold", color="white"),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        bgcolor=PRIMARY_COLOR,
        padding=30,
        height=220,
        width=380,
    )

    txt_username = ft.TextField(label="Nama Pengguna", prefix_icon="person", border_radius=10, bgcolor="white", height=50)
    txt_password = ft.TextField(label="Kata Laluan", prefix_icon="lock", password=True, can_reveal_password=True, border_radius=10, bgcolor="white", height=50)
    login_button = ft.FilledButton("Log Masuk", on_click=check_login, style=ft.ButtonStyle(bgcolor=PRIMARY_COLOR, color="white"))

    form_section = ft.Container(
        content=ft.Column([
            ft.Text("Log Masuk", size=20, weight="bold", color=TEXT_COLOR),
            txt_username,
            txt_password,
            error_text,
            login_button,
        ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        padding=25,
        margin=ft.margin.Margin(20, -50, 20, 20),
        bgcolor="white",
        border_radius=20,
        shadow=ft.BoxShadow(blur_radius=10, color="#10000000"),
        width=340,
    )

    def build_login_ui():
        page.add(ft.Column([header_section, form_section], horizontal_alignment=ft.CrossAxisAlignment.CENTER))
        page.update()

    build_login_ui()

if __name__ == "__main__":
    assets_path = os.path.join(os.getcwd(), "assets")
    ft.run(main, assets_dir=assets_path)
# ===== IMPORT LIBRARY =====
from http.server import BaseHTTPRequestHandler, HTTPServer   # untuk membuat web server sederhana
import json                                                  # untuk parsing JSON
import requests                                              # untuk request ke Supabase
import urllib.parse                                          # untuk parsing form data (optional)


# ===== KONFIGURASI SUPABASE =====
# PENTING: Gunakan URL project yang muncul di Dashboard Supabase (Settings > API)
PROJECT_URL = "https://imqtpcvzhoyrhpocridn.supabase.co"      
TABLE = "mahasiswa"                                          # nama tabel di database
SUPABASE_URL = f"{PROJECT_URL}/rest/v1/{TABLE}"               # endpoint REST Supabase

# PENTING: Gunakan 'anon' 'public' key dari Supabase Dashboard (Settings > API).
# Pastikan kunci diawali dengan 'eyJ...'
API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImltcXRwY3Z6aG95cmhwb2NyaWRuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzkzMTkzNDUsImV4cCI6MjA5NDg5NTM0NX0.FiVcvK8-RPJ0F7pz2hhoZNjLAt8WpvK_r18s9jwoI5Q"

# Fungsi helper untuk membuat header dinamis (menggunakan token user jika ada)
def get_headers(token=None):
    h = {
        "apikey": API_KEY,
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }
    # Jika ada token dari user (login), gunakan token tersebut. Jika tidak, gunakan API_KEY (anon)
    if token:
        h["Authorization"] = f"Bearer {token}"
    else:
        h["Authorization"] = f"Bearer {API_KEY}"
    return h

# ===== FUNGSI AMAN UNTUK PARSING JSON =====
def safe_json(response):
    try:
        # cek apakah response ada isinya
        if response.text and response.text.strip():
            data = response.json()
            if isinstance(data, dict) and response.status_code >= 400:
                return {"error": data.get("message", "Terjadi kesalahan"), "status": response.status_code}
            return data                                      # parse JSON jika ada isi
        else:
            # jika kosong, tetap return success
            return {
                "status": response.status_code,
                "message": "success (no content)"
            }
    except Exception as e:
        # jika gagal parsing JSON
        return {
            "status": response.status_code,
            "error": str(e),
            "raw": response.text
        }


# ===== CLASS HANDLER SERVER =====
class APIHandler(BaseHTTPRequestHandler):

    # Fungsi untuk menangani pre-flight request (CORS)
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    # fungsi untuk mengirim response JSON ke client
    def send_json(self, data, status=200):
        self.send_response(status)                           # set status code
        self.send_header("Content-type", "application/json") # header JSON
        # Tambahkan header CORS agar bisa diakses dari browser
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()                                   # akhiri header
        self.wfile.write(json.dumps(data).encode())          # kirim data ke client

    # Ambil token dari header Authorization request
    def get_auth_token(self):
        auth_header = self.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            return auth_header.split(' ')[1]
        return None

    # ===== HANDLE GET =====
    def do_GET(self):
        try:
            path = self.path.rstrip('/')
            print(f"GET: {path}")

            # endpoint GET /mahasiswa
            if path == "/mahasiswa":
                token = self.get_auth_token()
                r = requests.get(SUPABASE_URL, headers=get_headers(token))
                result = safe_json(r)                             # parsing aman
                self.send_json(result, r.status_code)             # kirim ke client

            else:
                self.send_json({"error": "endpoint tidak ditemukan"}, 404)

        except Exception as e:
            self.send_json({"error": str(e)}, 500)


    # ===== HANDLE POST =====
    def do_POST(self):
        try:
            print("POST:", self.path)
            # Bersihkan path dari trailing slash agar lebih fleksibel
            path = self.path.rstrip('/')
            print(f"Menerima request POST di path: {path}")

            # endpoint POST /signup untuk registrasi user baru
            if path == "/signup":
                length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(length)
                data = json.loads(body)

                # Endpoint Auth Supabase: /auth/v1/signup
                signup_url = f"{PROJECT_URL}/auth/v1/signup"
                auth_headers = {
                    "apikey": API_KEY,
                    "Content-Type": "application/json"
                }
                r = requests.post(signup_url, headers=auth_headers, json=data)
                result = safe_json(r)
                self.send_json(result, r.status_code)
                return

            # endpoint POST /login
            elif path == "/login":
                length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(length)
                data = json.loads(body)

                login_url = f"{PROJECT_URL}/auth/v1/token?grant_type=password"
                auth_headers = {"apikey": API_KEY, "Content-Type": "application/json"}
                
                r = requests.post(login_url, headers=auth_headers, json=data)
                
                # Debugging: Cetak error jika login gagal
                if r.status_code != 200:
                    print(f"LOGIN ERROR: {r.status_code} - {r.text}")

                result = safe_json(r)
                self.send_json(result, r.status_code)
                return

            elif path == "/mahasiswa":

                # ambil panjang body
                length = int(self.headers.get('Content-Length', 0))

                # baca body request
                body = self.rfile.read(length)

                # ===== parsing body =====
                if "application/json" in self.headers.get("Content-Type", ""):
                    data = json.loads(body)                   # jika JSON
                else:
                    data = urllib.parse.parse_qs(body.decode())  # jika form
                    data = {k: v[0] for k, v in data.items()}

                # mapping ke payload database
                payload = {
                    "nama": data.get("nama"),
                    "nim": data.get("nim"),
                    "jurusan": data.get("jurusan")
                }

                print("PAYLOAD:", payload)

                # kirim ke Supabase
                token = self.get_auth_token()
                r = requests.post(SUPABASE_URL, headers=get_headers(token), data=json.dumps(payload))

                if r.status_code not in [200, 201]:
                    print(f"❌ DATABASE ERROR ({r.status_code}): {r.text}")
                else:
                    print(f"✅ BERHASIL: Data {payload.get('nama')} tersimpan.")

                result = safe_json(r)   # parsing aman

                self.send_json(result, r.status_code)

            else:
                self.send_json({"error": f"Endpoint {path} tidak ditemukan di server"}, 404)

        except Exception as e:
            print("ERROR:", str(e))
            self.send_json({"error": str(e)}, 500)


    # ===== HANDLE PUT (UPDATE) =====
    def do_PUT(self):
        try:
            path = self.path.rstrip('/')
            if path.startswith("/mahasiswa/"):

                # ambil ID dari URL
                id = path.split("/")[-1]

                length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(length)

                data = json.loads(body)

                url = f"{SUPABASE_URL}?id=eq.{id}"

                token = self.get_auth_token()
                r = requests.patch(url, headers=get_headers(token), data=json.dumps(data))

                result = safe_json(r)

                self.send_json(result, r.status_code)

            else:
                self.send_json({"error": "endpoint tidak ditemukan"}, 404)

        except Exception as e:
            self.send_json({"error": str(e)}, 500)


    # ===== HANDLE DELETE =====
    def do_DELETE(self):
        try:
            path = self.path.rstrip('/')
            if path.startswith("/mahasiswa/"):

                id = path.split("/")[-1]

                url = f"{SUPABASE_URL}?id=eq.{id}"

                token = self.get_auth_token()
                r = requests.delete(url, headers=get_headers(token))

                result = safe_json(r)

                self.send_json(result, r.status_code)

            else:
                self.send_json({"error": "endpoint tidak ditemukan"}, 404)

        except Exception as e:
            self.send_json({"error": str(e)}, 500)


# ===== MENJALANKAN SERVER =====
def run():
    server_address = ('0.0.0.0', 8000)                        # jalankan di port 8000
    httpd = HTTPServer(server_address, APIHandler)           # inisialisasi server
    print("Server running at http://localhost:8000")         # info ke user
    httpd.serve_forever()                                    # server berjalan terus


# ===== ENTRY POINT =====
if __name__ == "__main__":
    run()                                                    # jalankan server
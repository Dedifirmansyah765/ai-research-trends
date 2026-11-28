# Panduan Deployment (Cloudflare + GitHub + Firebase)

Langkah di bawah ini mengikuti yang sudah dijalankan pada proyek ini.

## 1. GitHub

1. Buat repository kosong (tanpa README, .gitignore, atau lisensi).
2. Di folder proyek: `git init`, `git branch -M main`.
3. Periksa keamanan sebelum commit: `git check-ignore -v .env` harus mencetak satu baris, dan `git status --short` tidak boleh memuat `.env`, `node_modules`, `backups`, atau file kunci.
4. Atur identitas: `git config --global user.name "NAMA"` dan `git config --global user.email "ALAMAT_NOREPLY_GITHUB"`. Gunakan alamat noreply dari github.com/settings/emails agar email asli tidak tertanam di commit.
5. `git add .`, `git commit -m "..."`, `git remote add origin ALAMAT_REPOSITORY`, `git push -u origin main`.

Rutinitas berikutnya: ubah file, `git add -A`, cek `git status --short`, `git commit -m "..."`, `git push`.

## 2. Cloudflare

1. Buat akun gratis di dash.cloudflare.com.
2. Create app, pilih Import a repository (GitHub), izinkan akses hanya untuk repository proyek ini.
3. Pengaturan build:

| Kolom | Isi |
|---|---|
| Project name | sama dengan `name` di `wrangler.jsonc` |
| Build command | `npm run build` |
| Deploy command | `npx wrangler deploy` |
| Path | `/` |

4. **Build variables** (bukan variabel runtime, karena Vite menanamkan nilainya saat build): `NODE_VERSION` = `20`, dan tujuh variabel `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_DATABASE_URL`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_STORAGE_BUCKET`, `VITE_FIREBASE_MESSAGING_SENDER_ID`, `VITE_FIREBASE_APP_ID` dengan nilai dari `.env`.
5. Pastikan `wrangler.jsonc` ada di repository sebelum build pertama. File ini mengarahkan hasil build ke `./dist` dan mengaktifkan mode single-page-application agar halaman seperti `/topics` tetap terbuka saat dimuat ulang.
6. Setiap `git push` ke `main` memicu build dan deploy baru.

## 3. Firebase

1. Realtime Database, tab Rules: tempel isi `database.rules.json`, lalu Publish.
2. Uji di Rules playground: `get` pada `/public/metadata` tanpa login harus diizinkan, `set` harus ditolak.
3. Uji langsung: alamat `ALAMAT_DATABASE/.json` harus menjawab `Permission denied`, sedangkan `ALAMAT_DATABASE/public/metadata.json` menampilkan data.

## 4. Verifikasi setelah deploy

- Overview menampilkan angka dan grafik (bukan pesan Firebase belum dikonfigurasi).
- Membuka `/topics` dan `/forecast` langsung lalu menekan F5 tetap menampilkan halaman.
- Tampilan di ponsel, tema gelap/terang, dan bahasa EN/ID berfungsi.

## 5. Masalah umum

| Gejala | Penyebab dan perbaikan |
|---|---|
| "Firebase is not configured" di situs online | Variabel `VITE_FIREBASE_*` belum ada di Build variables. Tambahkan, lalu Retry build. |
| 404 saat memuat ulang `/topics` | `wrangler.jsonc` belum ada atau tidak memuat `not_found_handling: single-page-application`. |
| Deploy gagal setelah build berhasil | Nama proyek di Cloudflare berbeda dengan `name` di `wrangler.jsonc`. |
| Data kosong atau "Permission denied" di situs | Periksa aturan Firebase dan node `public/` (jalankan migrasi). |
| `npm run dev` galat di komputer lokal | Pastikan perintah dijalankan dari folder proyek dan `.env` terisi. |

# kalendarmy-data

Data awam untuk aplikasi **Kalendar MY** (Aplika Studio): cuti umum dan negeri, cuti sekolah, tarikh gaji penjawat awam dan waktu solat.
Repo ini menjadi "backend" aplikasi. GitHub Pages menerbitkan folder `public/` di **https://data.aplikastudio.com**, dengan jsDelivr sebagai sandaran:
`https://cdn.jsdelivr.net/gh/tripurnomo21/kalendarmy-data@main/public`.

> Kalendar MY ialah aplikasi bebas dan tidak berkaitan dengan Kerajaan Malaysia.
> Rujuk sumber rasmi: kabinet.gov.my (cuti umum), moe.gov.my (cuti sekolah), e-solat.gov.my (waktu solat), anm.gov.my (gaji).

## Struktur

```
source/            ← SUNTING DI SINI (CSV/JSON mentah)
  holidays_YYYY.csv
  school_YYYY.csv
  payday_YYYY.csv
  observances.json, states.json, zones.json
scripts/
  build.py         ← source/ → public/*.json + manifest.json (versi naik automatik)
  validate.py      ← semak format, tarikh, kod negeri, pendua
  fetch_solat.py   ← ambil waktu solat setahun untuk 60 zon (api.waktusolat.app)
public/            ← output terbina (JANGAN sunting tangan, kecuali CNAME)
  manifest.json
  holidays/YYYY.json, school/YYYY.json, payday/YYYY.json
  solat/YYYY/ZONE.json
```

## Cara aplikasi mengemas kini

1. Aplikasi memuat turun `manifest.json` sekali sehari (WorkManager), apabila pengguna menekan **Semak kemas kini**, atau apabila menerima mesej FCM `action=sync`.
2. Hanya fail yang nombor `v`nya lebih tinggi daripada salinan di peranti dimuat turun.
3. Fail disahkan dahulu sebelum menggantikan data lama. Jika gagal, data lama dikekalkan.
4. Cuti yang mempunyai lajur `added` dikira sebagai cuti baharu. Aplikasi memaparkan lencana **Baharu**, sepanduk dan notifikasi untuknya.

Pengguna tidak perlu mengemas kini aplikasi di Play Store.

## Format `holidays_YYYY.csv`

| lajur | contoh | nota |
|---|---|---|
| date | 2027-08-31 | YYYY-MM-DD |
| name_ms / name_en | Hari Kebangsaan / National Day | |
| type | federal / state / special | `special` = cuti peristiwa |
| states | SGR;KUL;PJY | kosong untuk `federal` |
| except | KDH | negeri yang dikecualikan (pilihan) |
| tentative | 1 | tarikh tertakluk anak bulan |
| added | 2027-06-10 | tarikh pengumuman, isi untuk cuti tambahan |

Kod negeri: JHR KDH KTN MLK NSN PHG PRK PLS PNG SBH SWK SGR TRG KUL LBN PJY.

Cuti gantian **tidak** perlu dimasukkan. Aplikasi mengiranya sendiri ikut Seksyen 3 Akta Cuti 1951 dan hari rehat mingguan setiap negeri (Jumaat untuk Kedah, Kelantan dan Terengganu; Ahad untuk negeri lain).
Masukkan cuti gantian secara manual hanya jika kerajaan mengumumkan tarikh yang berbeza daripada peraturan itu. Gunakan `type=special` dan isi lajur `added`.

## Aliran kerja biasa

**Kerajaan umumkan cuti peristiwa:**
1. Tambah baris dalam `source/holidays_YYYY.csv` (isi `added`).
2. Commit ke `main`. Workflow *Build & deploy* membina, mengesahkan dan menerbitkan dalam ~1 minit.
3. (Pilihan) Hantar mesej FCM ke topik `all` dengan data `action=sync` supaya peranti mengemas kini serta-merta. Untuk notifikasi kelihatan, gunakan tajuk dan teks.

**Takwim tahun baharu (HKA):**
1. Cipta `source/holidays_YYYY.csv`, `school_YYYY.csv` dan `payday_YYYY.csv`.
2. Jalankan workflow *Sync waktu solat* secara manual dengan input tahun baharu.

**Uji secara tempatan:**
```bash
python3 scripts/build.py && python3 scripts/validate.py
python3 scripts/fetch_solat.py 2027     # pilihan, ~60 zon × 12 bulan
```

## Workflows

| fail | bila | apa |
|---|---|---|
| `validate.yml` | PR / cawangan lain | bina + sahkan sahaja |
| `deploy.yml` | push ke `main` | bina, sahkan, commit `public/`, terbit ke Pages |
| `solat-sync.yml` | setiap Isnin + manual | ambil waktu solat tahun semasa & depan, lalu deploy |

## Lesen

Data cuti dan jadual disusun daripada pengumuman awam kerajaan. Data waktu solat daripada e-Solat JAKIM melalui api.waktusolat.app.
Skrip dalam repo ini: MIT.

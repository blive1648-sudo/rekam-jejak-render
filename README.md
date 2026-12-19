# Rekam Jejak Render

Pipeline render video dokumenter vertikal 3D untuk kanal **Rekam Jejak IDN**
(Instagram [@rekamjejakidn](https://www.instagram.com/rekamjejakidn/)).

Setiap episode adalah scene [Three.js](https://threejs.org/) yang dirender
frame-by-frame secara deterministik di headless Chromium (Playwright +
SwiftShader), di-encode H.264 lewat WebCodecs + mp4-muxer, lalu segmen-segmennya
digabung dengan ffmpeg. Render berat dijalankan di GitHub Actions secara
paralel per segmen, sehingga satu episode 1080×1920 selesai jauh lebih cepat
daripada render serial di satu mesin.

## Cara kerja

```
episodes/<nama>/index.html   scene Three.js, expose window.ready + renderAt(t)
episodes/<nama>/episode.json { "totalFrames": 4563, "fps": 30 }
episodes/<nama>/audio/mix.mp3 (opsional) VO + backsound final
        │
        ▼  GitHub Actions (.github/workflows/render.yml)
prepare ──► render (matrix, 1 job per segmen) ──► assemble (ffmpeg concat + mux audio)
        │
        ▼
artifact: <nama>-final.mp4 (1080×1920, 30 fps)
```

Kontrak scene:

- `window.ready` — Promise yang resolve saat scene siap dirender.
- `window.renderAt(t)` — menggambar frame pada detik `t` secara deterministik
  (tanpa bergantung jam dinding), ke canvas `#c` (WebGL) dan canvas overlay
  kedua (teks 2D). Query `?render=1&scale=<0.8|1>` diterima scene.
- Teks layar maksimal 3 kata, timing dikunci per kata ke voiceover dan
  diverifikasi lokal sebelum episode masuk repo (verifikasi sinkronisasi
  teks–VO tidak dijalankan di CI).

## Menjalankan render

GitHub → tab **Actions** → **Render episode** → **Run workflow**:

| Input      | Isi                                                        |
|------------|------------------------------------------------------------|
| `episode`  | nama folder di `episodes/` (mis. `sample`)                 |
| `scale`    | `1` = true 1080×1920, `0.8` = render 864×1536 lalu upscale |
| `segments` | jumlah job paralel (default 12)                            |

Hasil akhir tersedia sebagai artifact `<episode>-final` di halaman run.
Artifact segmen juga disimpan per job untuk debugging.

## Render lokal

```bash
npm ci
pip install playwright && playwright install chromium
HTML=episodes/sample/index.html SCALE=1 python3 render/render.py 0 0 90
```

## Struktur

- `render/render.py` — renderer satu segmen (Playwright + WebCodecs).
- `render/plan.py` — membagi total frame menjadi segmen untuk matrix CI.
- `episodes/sample/` — episode contoh 3 detik untuk smoke test pipeline.
- `.github/workflows/render.yml` — workflow render paralel + assembly.

Tidak ada kredensial di repo ini; publikasi video dilakukan di luar CI.

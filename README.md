Judul game: Tank Battle
Tema game: Pertarungan tank 1 lawan 1 di arena.

Cara menjalankan:
1. Pastikan Python dan pygame sudah terpasang.
2. Jalankan file main.py

Kontrol:
- LEFT / RIGHT : putar tank
- W / S         : maju / mundur
- SPACE         : tembak
- R             : restart setelah game over

Logika inti tetap sama:
- Player melawan 1 bot.
- Kedua tank memiliki HP.
- Pemain bergerak, membidik, dan menembak sampai salah satu HP habis.
- Saat salah satu HP menjadi 0, game selesai dan bisa di-restart.

Peningkatan yang ditambahkan:
- Struktur project dibuat modular ke beberapa file.
- Arena memiliki obstacle.
- Ada supply crate (heal / rapid fire) sebagai item interaktif.
- Bot memiliki AI lebih baik: dodge, line of sight, dan aiming lebih rapi.
- Collision dibuat lebih presisi dengan rect/circle collision.

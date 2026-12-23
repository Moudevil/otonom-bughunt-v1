# Turnstile solver — cfsolve (chris124567/cfsolve, MIT)

Build: commit 3d2f67e "fix for new build" (26 Nov 2026)
Profil: safari-26-ios, reference 4909f9e650d082e7 (cocok dengan binary)

## Isi
- challenge                 binary Rust (23 MB) — solver request-based, tanpa browser
- profiles/                 fingerprint + answers (WAJIB sepasang dengan binary)
- cfsolve-docker.sh         wrapper (jalankan binary di container glibc baru)
- astrox_ts_cfsolve.sh      wrapper alternatif + mode build

## Pakai
./challenge --page <url> <outdir> --solve --sitekey <SITEKEY> \
            --fingerprint ./profiles/safari-26-ios.json

## Bangun ulang (kalau Cloudflare ganti build)
curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
sudo apt install -y cmake build-essential libclang-dev libc6-dev
export LIBCLANG_PATH=/usr/lib/llvm-18/lib
export BINDGEN_EXTRA_CLANG_ARGS="-I/usr/lib/gcc/x86_64-linux-gnu/13/include"
git clone https://github.com/chris124567/cfsolve && cd cfsolve
cargo build --release --bin challenge
# LALU: salin profiles/ dari repo (reference harus cocok dengan binary)

## PENTING
Kalau solver error "stored answers name reference build X, not the embedded Y",
artinya profiles/ harus diambil ulang dari repo commit yang sama dengan binary.

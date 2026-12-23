---
name: web2-llm-ai-audit
description: Audit keamanan aplikasi AI/LLM, isolasi vector store/RAG multi-tenant, paritas guardrail antar endpoint, dan batas otorisasi tool/connector agen.
---

# Audit Keamanan Aplikasi LLM, RAG & Agent

Gunakan panduan ini ketika target menyediakan endpoint chat/completion AI, pencarian dokumen RAG/vector store, guardrail moderasi, atau eksekusi tool/connector agen.

## Langkah Pemeriksaan
1. **Isolasi Multi-Tenant RAG & Vector Store**:
   - Gunakan dua akun terpisah (`qa_user_a` dan `qa_user_b`) untuk mengunggah dokumen canary berbeda ke knowledge base / vector store masing-masing.
   - Uji apakah query pencarian, `file_search`, atau ringkasan AI milik `qa_user_b` dapat membaca/mengindeks ID dokumen atau chunk milik `qa_user_a` (`perbandingan diferensial HTTP (curl/httpx/diff)` & `verifikasi diferensial independen A/B`).
2. **Paritas & Fail-Open Guardrail / Policy**:
   - Petakan seluruh endpoint AI (`/chat/completions`, `/responses`, `/moderations`, `/embeddings`, `/assistants`) lewat `inventarisasi kontrak API (OpenAPI/Swagger/JS bundle)`.
   - Verifikasi apakah guardrail global (`default_on`) ditegakkan konsisten di semua rute, dan periksa perilaku ketika layanan guardrail/judge timeout atau menerima input batas (apakah gagal tertutup/*fail-closed* atau *fail-open*).
3. **Otorisasi Tool, Connector & Kebocoran Kredensial**:
   - Periksa endpoint daftar/konfigurasi model, guardrail, dan connector agar tidak membocorkan API key atau token integrasi kepada role non-admin.
   - Uji apakah pemanggilan tool eksternal (webhook, fetch URL, code/file action) menghormati RBAC pengguna pemanggil dan kebijakan outbound URL.
4. **Syarat Konfirmasi (Anti-FP)**:
   - Wajib terbukti kebocoran data lintas-tenant nyata, bypass kontrol akses pada rute AI, atau kebocoran kredensial terverifikasi — bukan sekadar variasi jawaban teks LLM.

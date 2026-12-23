---
name: protocol-audit-context
description: Membangun konteks audit baris-per-baris (state variables, modifiers, trust assumptions, interaksi lintas-modul) sebelum berburu kerentanan.
---

# Deep Protocol Audit Context Building

## Tujuan & Batas Cakupan
- Membangun pemahaman mendalam atas **kontrak/modul kritis** sebelum menyusun hipotesis bug, agar tidak terjebak temuan dangkal berbasis pola regex.

## Checklist Konteks
1. **State & Invariant Lokal**: catat setiap variabel state, siapa yang boleh mengubahnya, dan relasi antar-variabel.
2. **Precondition & Postcondition**: dokumentasikan asumsi implisit fungsi (mis. urutan pemanggilan, token telah ditransfer sebelum fungsi dipanggil, saldo tidak berubah di tengah eksekusi).
3. **Interaksi Lintas-Modul**: petakan *callback*, *hook*, *delegatecall*, *CPI*, atau *cross-chain message* yang dapat mematahkan asumsi lokal.
4. **Catat Fakta**: simpan ringkasan konteks sebagai `fact` agar *planner* dan *worker* lain tidak mengulang pembacaan kode yang sama.

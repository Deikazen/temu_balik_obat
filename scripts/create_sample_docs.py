import os

SAMPLE_MEDICINES = {
    "parasetamol.txt": (
        "Jenis: Obat\n"
        "Nama: Parasetamol (Asetaminofen)\n"
        "Kategori: Analgesik dan Antipiretik\n"
        "Indikasi: Meredakan demam, panas, sakit kepala, migrain, sakit gigi, nyeri otot, "
        "dan nyeri ringan akibat flu atau pilek.\n"
        "Peringatan: Jangan melebihi 4000 mg per hari. Hindari alkohol karena berisiko merusak hati.\n"
        "Sinonim: panadol, sanmol, penurun panas"
    ),
    "ibuprofen.txt": (
        "Jenis: Obat\n"
        "Nama: Ibuprofen\n"
        "Kategori: Obat Anti Inflamasi Non Steroid (OAINS)\n"
        "Indikasi: Meredakan demam, peradangan, bengkak, sakit kepala, nyeri gigi, "
        "nyeri haid, nyeri otot, nyeri punggung, dan nyeri sendi.\n"
        "Peringatan: Minum setelah makan untuk mencegah iritasi lambung.\n"
        "Sinonim: proris, brufen, anti nyeri, anti radang"
    ),
    "setirizin.txt": (
        "Jenis: Obat\n"
        "Nama: Setirizin\n"
        "Kategori: Antihistamin\n"
        "Indikasi: Meredakan gejala alergi seperti bersin, hidung meler, mata gatal dan berair, "
        "demam jerami, serta biduran atau gatal alergi.\n"
        "Peringatan: Dapat menyebabkan kantuk ringan.\n"
        "Sinonim: cetirizine, alergi, biduran"
    ),
    "loratadin.txt": (
        "Jenis: Obat\n"
        "Nama: Loratadin\n"
        "Kategori: Antihistamin Non Sedatif\n"
        "Indikasi: Meredakan rinitis alergi, bersin, hidung tersumbat, mata berair, "
        "dan ruam kulit biduran menahun.\n"
        "Peringatan: Konsultasikan ke dokter bila memiliki gangguan hati atau ginjal.\n"
        "Sinonim: loratadine, allegra, alergi"
    ),
    "dekstrometorfan.txt": (
        "Jenis: Obat\n"
        "Nama: Dekstrometorfan\n"
        "Kategori: Antitusif (Penekan Batuk)\n"
        "Indikasi: Meredakan batuk kering dan iritasi tenggorokan akibat radang ringan "
        "saluran napas, sakit tenggorokan, atau flu.\n"
        "Peringatan: Jangan dikombinasikan dengan obat resep golongan MAOI.\n"
        "Sinonim: dextromethorphan, obat batuk kering"
    ),
    "guaifenesin.txt": (
        "Jenis: Obat\n"
        "Nama: Guaifenesin\n"
        "Kategori: Ekspektoran\n"
        "Indikasi: Membantu mengencerkan dahak dan lendir di saluran napas untuk meredakan "
        "batuk berdahak serta melegakan dada.\n"
        "Peringatan: Minum banyak air saat mengonsumsi obat ini.\n"
        "Sinonim: batuk berdahak, pengencer dahak"
    ),
    "omeprazol.txt": (
        "Jenis: Obat\n"
        "Nama: Omeprazol\n"
        "Kategori: Penghambat Pompa Proton (PPI)\n"
        "Indikasi: Mengobati nyeri lambung, asam lambung naik, penyakit refluks "
        "gastroesofagus (GERD), maag, dan tukak lambung akibat asam lambung berlebih.\n"
        "Peringatan: Bukan untuk meredakan nyeri lambung yang datang tiba-tiba.\n"
        "Sinonim: omeprazole, maag, asam lambung, mag"
    ),
    "loperamid.txt": (
        "Jenis: Obat\n"
        "Nama: Loperamid\n"
        "Kategori: Antidiare\n"
        "Indikasi: Mengatasi gejala diare akut, diare saat bepergian, kram perut, "
        "dan buang air besar cair.\n"
        "Peringatan: Jaga asupan cairan dan gunakan oralit.\n"
        "Sinonim: loperamide, diare, mencret"
    ),
}

SAMPLE_DISEASES = {
    "demam.txt": (
        "Jenis: Penyakit\n"
        "Nama: Demam\n"
        "Pembahasan: Demam adalah kenaikan suhu tubuh, sering di atas 38 derajat Celsius, "
        "yang biasanya disebabkan infeksi virus atau bakteri. Demam adalah tanda tubuh "
        "sedang melawan infeksi.\n"
        "Gejala: Suhu tubuh tinggi, panas, menggigil, berkeringat, sakit kepala, nyeri otot, "
        "lemas, kehilangan nafsu makan, dan dehidrasi.\n"
        "Penyebab: Flu, pilek, infeksi tenggorokan, infeksi telinga, infeksi saluran kemih, "
        "radang paru, atau infeksi lain.\n"
        "Penanganan: Istirahat cukup dan minum banyak cairan. Obat penurun demam seperti "
        "parasetamol atau ibuprofen dapat menurunkan suhu tubuh. Segera ke dokter bila demam "
        "lebih dari tiga hari, suhu di atas 39,5 derajat Celsius, atau disertai leher kaku dan sesak napas.\n"
        "Sinonim: panas, meriang, suhu tinggi, demam"
    ),
    "diabetes.txt": (
        "Jenis: Penyakit\n"
        "Nama: Diabetes Melitus\n"
        "Pembahasan: Diabetes adalah penyakit kronis yang ditandai kadar gula darah tinggi "
        "karena pankreas menghasilkan terlalu sedikit insulin (tipe 1) atau tubuh tidak "
        "merespons insulin dengan baik (tipe 2).\n"
        "Gejala: Sering haus, sering buang air kecil, cepat lapar, berat badan turun tanpa sebab, "
        "lemas, pandangan kabur, luka sulit sembuh, dan kesemutan di tangan atau kaki.\n"
        "Penyebab: Diabetes tipe 1 bersifat autoimun. Diabetes tipe 2 berkaitan dengan "
        "riwayat keluarga, kelebihan berat badan, kurang aktivitas fisik, pola makan tidak sehat, dan usia.\n"
        "Penanganan: Pola makan sehat, olahraga teratur, pemantauan gula darah, dan obat "
        "seperti metformin. Diabetes tipe 1 memerlukan suntik insulin. Konsultasikan ke dokter.\n"
        "Sinonim: kencing manis, gula darah, glukosa, diabetes"
    ),
    "vertigo.txt": (
        "Jenis: Penyakit\n"
        "Nama: Vertigo\n"
        "Pembahasan: Vertigo adalah sensasi semu bahwa lingkungan atau tubuh berputar, "
        "disebabkan gangguan di telinga dalam atau pusat keseimbangan di otak.\n"
        "Gejala: Kepala berputar, pusing berputar, kehilangan keseimbangan, mual, muntah, "
        "berkeringat, telinga berdenging, dan sulit fokus melihat.\n"
        "Penyebab: Vertigo posisi paroksismal benigna (BPPV), labirinitis, penyakit Meniere, "
        "migrain, infeksi telinga dalam, atau cedera kepala.\n"
        "Penanganan: Berbaring di tempat aman dan hindari gerakan kepala mendadak. Obat "
        "seperti meklizin, betahistin, atau dimenhidrinat dapat meredakan gejala. Manuver Epley "
        "membantu BPPV. Segera ke dokter bila disertai pandangan ganda, bicara pelo, atau kelemahan.\n"
        "Sinonim: pusing berputar, keseimbangan, vertigo"
    ),
}


def generate_documents(output_dir: str = "documents/txt") -> None:
    os.makedirs(output_dir, exist_ok=True)
    all_docs = {**SAMPLE_MEDICINES, **SAMPLE_DISEASES}
    for filename, content in all_docs.items():
        filepath = os.path.join(output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
    print(
        f"Berhasil membuat {len(all_docs)} file dokumen obat & penyakit di folder '{output_dir}/'.")


if __name__ == "__main__":
    generate_documents()

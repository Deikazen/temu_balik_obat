from backend.file_manager import DocumentFileManager
from backend.preprocessor import TextPreprocessor
from backend.vsm_engine import VSMSearchEngine


def select_document(file_manager: DocumentFileManager) -> str:
    files = file_manager.list_files()
    if not files:
        print(
            f"Tidak ada file .txt ditemukan di direktori '{file_manager.directory}'.")
        return ""

    print(f"\nDaftar File di Direktori '{file_manager.directory}':")
    for idx, f in enumerate(files, start=1):
        print(f"  [{idx}] {f['filename']} ({f['size_bytes']} bytes)")

    choice = input("Pilih nomor atau nama file: ").strip()
    if choice.isdigit():
        num = int(choice)
        if 1 <= num <= len(files):
            return str(files[num - 1]["filename"])
    else:
        for f in files:
            if str(f["filename"]).lower() == choice.lower():
                return str(f["filename"])

    print("Pilihan file tidak valid.")
    return ""


def main():
    file_manager = DocumentFileManager(directory="documents")
    preprocessor = TextPreprocessor()

    while True:
        print("\n" + "=" * 70)
        print("APLIKASI TEMU BALIK INFORMASI REKOMENDASI OBAT (NAZIEF-ADRIANI + VSM)")
        print(f"Direktori aktif: ./{file_manager.directory}")
        print("=" * 70)
        print("[1] Tampilkan list file pada direktori/folder")
        print("[2] Baca isi satu dokumen file tertentu")
        print("[3] Proses preprocessing, hasil stemming, & jumlah kata dasar per file")
        print(
            "[4] Cari obat berdasarkan query gejala & hitung kemiripan ke SEMUA dokumen")
        print("[5] Ganti direktori/folder dokumen")
        print("[0] Keluar")
        print("-" * 70)

        menu = input("Pilih menu > ").strip()

        # FITUR 1: Menampilkan list file pada suatu direktori atau folder
        if menu == "1":
            files = file_manager.list_files()
            if not files:
                print(
                    f"Folder '{file_manager.directory}' kosong atau tidak ditemukan.")
                continue

            print(
                f"\nDitemukan {len(files)} file dokumen di folder '{file_manager.directory}':")
            print("-" * 55)
            print(f"{'No':<4} | {'Nama File':<30} | {'Ukuran':<12}")
            print("-" * 55)
            for idx, f in enumerate(files, start=1):
                print(
                    f"{idx:<4} | {f['filename']:<30} | {f['size_bytes']} bytes")
            print("-" * 55)

        # FITUR 2: Membaca satu dokumen file tertentu
        elif menu == "2":
            filename = select_document(file_manager)
            if not filename:
                continue

            content = file_manager.read_file(filename)
            print(f"\n--- ISI DOKUMEN: {filename} ---")
            print(content)
            print("-" * (22 + len(filename)))

        # FITUR 3, 4, 5: Preprocessing lengkap, hasil stemming, & jumlah kata dasar per file
        elif menu == "3":
            filename = select_document(file_manager)
            if not filename:
                continue

            content = file_manager.read_file(filename)
            result = preprocessor.process_document(content)

            print(f"\n=== HASIL PREPROCESSING DOKUMEN: {filename} ===")
            print(f"\n1. Case Folding:\n   {result['case_folded']}")
            print(
                f"\n2. Tokenizing ({len(result['tokens'])} token):\n   {result['tokens']}")
            print(
                f"\n3. Filtering / Stopword Removal ({len(result['filtered_tokens'])} token):\n   {result['filtered_tokens']}")

            print("\n4. Hasil Stemming Nazief-Adriani (Token Sebelum -> Kata Dasar):")
            changed_pairs = [
                f"{orig} -> {stem}"
                for orig, stem in result["stemming_pairs"]
                if orig != stem
            ]
            unchanged_count = len(
                result["stemming_pairs"]) - len(changed_pairs)
            print(
                f"   Kata yang mengalami pemotongan imbuhan ({len(changed_pairs)} kata):")
            print(
                f"   {', '.join(changed_pairs) if changed_pairs else '(Tidak ada perubahan imbuhan)'}")
            print(
                f"   Kata yang sudah berbentuk dasar ({unchanged_count} kata).")

            print(
                f"\n5. Daftar Kata Dasar (Stem) & Jumlah Kemunculannya (Total unik: {result['unique_stem_total']} kata):")
            print("-" * 42)
            print(f"{'No':<4} | {'Kata Dasar (Stem)':<22} | {'Jumlah':<8}")
            print("-" * 42)
            for idx, (stem, count) in enumerate(result["stem_counts"].items(), start=1):
                print(f"{idx:<4} | {stem:<22} | {count:<8}")
            print("-" * 42)

        # FITUR 6: Perhitungan kemiripan query dengan SETIAP dokumen (VSM)
        elif menu == "4":
            corpus = file_manager.load_all_documents()
            if not corpus:
                print(
                    f"Folder '{file_manager.directory}' tidak memiliki dokumen untuk diindeks.")
                continue

            query = input(
                "\nMasukkan query keluhan/gejala (contoh: 'demam dan sakit kepala') > ").strip()
            if not query:
                print("Query tidak boleh kosong.")
                continue

            engine = VSMSearchEngine(documents=corpus, preprocessor=preprocessor)
            search_output = engine.search_all_documents(query)
            q_prep = search_output["query_preprocessing"]

            print("\n=== PREPROCESSING QUERY ===")
            print(f"Case Folding : {q_prep['case_folded']}")
            print(f"Tokenizing   : {q_prep['tokens']}")
            print(f"Filtering    : {q_prep['filtered_tokens']}")
            print(f"Hasil Stem   : {q_prep['stemmed_tokens']}")
            print(
                f"Bobot TF-IDF Query : {search_output['query_tfidf']} (Norm ||q|| = {search_output['query_norm']})")

            print(
                "\n=== HASIL PERHITUNGAN KEMIRIPAN (VSM - COSINE SIMILARITY) KE SETIAP DOKUMEN ===")
            print("-" * 105)
            print(
                f"{'Rank':<5} | {'Nama File':<22} | {'Dot (q.d)':<10} | "
                f"{'||d||':<8} | {'Cosine Sim':<11} | {'Kata Dasar Cocok'}"
            )
            print("-" * 105)
            for item in search_output["results"]:
                matched_str = ", ".join(
                    item.matched_stems) if item.matched_stems else "-"
                print(
                    f"#{item.rank:<4} | {item.filename:<22} | {item.dot_product:<10.4f} | "
                    f"{item.doc_norm:<8.4f} | {item.cosine_similarity:<11.4f} | {matched_str}"
                )
            print("-" * 105)

            top_doc = search_output["results"][0]
            if top_doc.cosine_similarity > 0:
                print(
                    f"\nRekomendasi Utama: {top_doc.filename} (Skor Kemiripan: {top_doc.cosine_similarity:.4f})")
            else:
                print(
                    "\nTidak ada dokumen yang memiliki kemiripan (skor 0.0000) dengan query tersebut.")

        elif menu == "5":
            new_dir = input("Masukkan nama/path folder baru > ").strip()
            if new_dir:
                file_manager.set_directory(new_dir)
                print(f"Direktori berhasil diubah ke '{new_dir}'.")

        elif menu == "0":
            print("Program selesai.")
            break

        else:
            print("Pilihan menu tidak dikenal.")


if __name__ == "__main__":
    main()

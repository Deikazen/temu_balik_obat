import os
import re
import requests


def fetch_openfda_to_txt(limit: int = 30, output_dir: str = "documents/txt") -> None:
    os.makedirs(output_dir, exist_ok=True)
    url = (
        "https://api.fda.gov/drug/label.json"
        '?search=openfda.product_type:"HUMAN+OTC+DRUG"+AND+_exists_:indications_and_usage'
        f"&limit={limit}"
    )
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    records = response.json().get("results", [])

    saved = 0
    for idx, item in enumerate(records, start=1):
        openfda = item.get("openfda", {})
        generic_list = openfda.get("generic_name", [])
        if not generic_list:
            continue

        generic = generic_list[0].title()
        brand = ", ".join(openfda.get("brand_name", ["Generic"])).title()
        category = ", ".join(openfda.get(
            "pharm_class_epc", ["OTC Medication"]))
        indications = " ".join(item.get("indications_and_usage", [])).strip()
        warnings = " ".join(item.get("warnings", []))[:400].strip()

        safe_slug = re.sub(r"[^a-z0-9]+", "_", generic.lower()).strip("_")[:40]
        filename = f"fda_{idx:03d}_{safe_slug}.txt"

        content = (
            f"Drug Name: {generic} ({brand})\n"
            f"Category: {category}\n"
            f"Indications: {indications}\n"
            f"Warnings: {warnings}\n"
        )
        with open(os.path.join(output_dir, filename), "w", encoding="utf-8") as f:
            f.write(content)
        saved += 1

    print(
        f"Berhasil mengunduh {saved} dokumen obat openFDA ke folder '{output_dir}/'.")


if __name__ == "__main__":
    fetch_openfda_to_txt(limit=30)

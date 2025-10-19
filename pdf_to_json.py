import os, json, pdfplumber, questionary
from openai import OpenAI
import numpy as np
from dotenv import load_dotenv

# === LOAD ENVIRONMENT VARIABLES ===
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise ValueError("❌ OPENAI_API_KEY not found in .env file. Please add it first.")

client = OpenAI(api_key=OPENAI_API_KEY)


# === PDF TEXT + COORDINATE EXTRACTION ===
def get_data_and_coordinates_from_pdf(pdf_path, output_jsonl, merge_threshold=3.0, line_tolerance=1.5):
    all_lines = []

    print(f"🔍 Processing {pdf_path}...")
    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            chars = page.chars
            if not chars:
                continue

            lines = {}
            for ch in chars:
                y_key = round(ch["top"], 1)
                lines.setdefault(y_key, []).append(ch)

            word_records = []
            for y, line_chars in sorted(lines.items()):
                line_chars = sorted(line_chars, key=lambda c: c["x0"])
                current_word = ""
                word_x0, word_x1, word_top, word_bottom = None, None, None, None
                last_x1 = None

                for ch in line_chars:
                    if last_x1 is None:
                        current_word = ch["text"]
                        word_x0, word_x1 = ch["x0"], ch["x1"]
                        word_top, word_bottom = ch["top"], ch["bottom"]
                    else:
                        gap = ch["x0"] - last_x1
                        if gap <= merge_threshold:
                            current_word += ch["text"]
                            word_x1 = ch["x1"]
                        else:
                            if current_word.strip():
                                word_records.append({
                                    "page": page_number,
                                    "text": current_word.strip(),
                                    "x0": word_x0,
                                    "x1": word_x1,
                                    "top": word_top,
                                    "bottom": word_bottom
                                })
                            current_word = ch["text"]
                            word_x0, word_x1 = ch["x0"], ch["x1"]
                            word_top, word_bottom = ch["top"], ch["bottom"]
                    last_x1 = ch["x1"]

                if current_word.strip():
                    word_records.append({
                        "page": page_number,
                        "text": current_word.strip(),
                        "x0": word_x0,
                        "x1": word_x1,
                        "top": word_top,
                        "bottom": word_bottom
                    })

            grouped_lines = []
            word_records.sort(key=lambda w: (w["top"], w["x0"]))
            current_line = []
            current_top = None

            for w in word_records:
                if current_top is None:
                    current_top = w["top"]
                    current_line = [w]
                elif abs(w["top"] - current_top) <= line_tolerance:
                    current_line.append(w)
                else:
                    merged_text = " ".join([word["text"] for word in sorted(current_line, key=lambda x: x["x0"])])
                    x0 = min(word["x0"] for word in current_line)
                    x1 = max(word["x1"] for word in current_line)
                    top = min(word["top"] for word in current_line)
                    bottom = max(word["bottom"] for word in current_line)
                    grouped_lines.append({
                        "page": page_number,
                        "text": merged_text.strip(),
                        "x0": round(x0, 2),
                        "x1": round(x1, 2),
                        "top": round(top, 2),
                        "bottom": round(bottom, 2)
                    })
                    current_line = [w]
                    current_top = w["top"]

            if current_line:
                merged_text = " ".join([word["text"] for word in sorted(current_line, key=lambda x: x["x0"])])
                x0 = min(word["x0"] for word in current_line)
                x1 = max(word["x1"] for word in current_line)
                top = min(word["top"] for word in current_line)
                bottom = max(word["bottom"] for word in current_line)
                grouped_lines.append({
                    "page": page_number,
                    "text": merged_text.strip(),
                    "x0": round(x0, 2),
                    "x1": round(x1, 2),
                    "top": round(top, 2),
                    "bottom": round(bottom, 2)
                })

            all_lines.extend(grouped_lines)

    with open(output_jsonl, "w", encoding="utf-8") as f:
        for line in all_lines:
            json.dump(line, f, ensure_ascii=False)
            f.write("\n")

    print(f"\n📄 PDF Contents and Coordinates JSONL saved to: {output_jsonl}")
    return output_jsonl


# === STAGE 2: ANALYZE JSONL WITH GPT ===
def analyze_pdf_jsonl(jsonl_path, output_dir):
    print(f"\n🤖 Starting analysis using LLM for {jsonl_path}...\n")

    with open(jsonl_path, "r", encoding="utf-8") as f:
        all_str_per_page = [json.loads(line) for line in f]

    no_hal_daftar_isi = 0
    for item in all_str_per_page:
        if "daftar isi" in item["text"].lower():
            no_hal_daftar_isi = item["page"]
            break

    if not no_hal_daftar_isi:
        print("⚠️ 'Daftar Isi' not found. Skipping AI analysis.")
        return

    def get_data_from_page(data, pages):
        return [item for item in data if item["page"] in pages]

    page_daftar_isi = get_data_from_page(all_str_per_page, [no_hal_daftar_isi])

    daftar_isi_llm = f"=== Data Daftar Isi ===\n{page_daftar_isi}"
    instruksi_daftar_isi = """
    Buatkan lah aku sebuah json untuk key berikut:
    {"Assets (Current / Non-current)" : [],
    "Liabilities (Current / Non-current)" : [],
    "Equity" : [], 
    "Income Statement Items" : [],
    "Others" : []}

    Instruksi:
    - Dari Daftar Isi yang kau punya, berikan aku sebuah json untuk mappingan halamannya. 
    - Misal jika di daftar isi yaitu 5-7, maka isilah dengan [5, 6, 7].
    - Jawablah dengan memberikan aku json, tanpa kata lain darimu.
    """

    response = client.chat.completions.create(
        model="gpt-5",
        messages=[
            {"role": "system", "content": daftar_isi_llm},
            {"role": "user", "content": instruksi_daftar_isi},
        ],
    )

    mapping_halaman_hasil_akhir = json.loads(response.choices[0].message.content)
    result_final_json = []

    for key, value in mapping_halaman_hasil_akhir.items():

        if 'others' in key.lower():
            continue
        
        print(f"🧩 Processing data for {key}...")
        data_key_x = get_data_from_page(all_str_per_page, (np.array(value) + no_hal_daftar_isi).tolist())
        data_for_llm = f"=== Data For {key} ===\n{data_key_x}"

        instruksi_akhir = f"""
        Buatkan lah aku sebuah json dengan beberapa key dari data yang kau punya, terkait {key}.
        Perhatikan koordinat bottom dan top dari setiap data milikmu, karena bisa jadi akan membantu mu dalam membuat json untuk terkait {key}.
        Cukup berikan format json saja, tanpa tambahan kata darimu.
        '{key}' : <hasil key dari datamu>
        """

        response = client.chat.completions.create(
            model="gpt-5",
            messages=[
                {"role": "system", "content": data_for_llm},
                {"role": "user", "content": instruksi_akhir},
            ],
        )

        result_final_json.append(json.loads(response.choices[0].message.content))
        print(f"✅ Finished {key}")

    # === SAVE FINAL RESULT ===
    base_name = os.path.basename(output_dir)
    output_path = os.path.join(output_dir, f"{base_name}_final_result.json")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result_final_json, f, ensure_ascii=False, indent=4)

    print(f"\n💾 Saved AI analysis results to: {output_path}")


# === INTERACTIVE ENTRY ===
def interactive_prompt():
    input_folder = "input"
    os.makedirs(input_folder, exist_ok=True)
    os.makedirs("output", exist_ok=True)

    pdf_files = [f for f in os.listdir(input_folder) if f.lower().endswith(".pdf")]

    if not pdf_files:
        print(f"⚠️ No PDF files found in folder '{input_folder}'.")
        print("Please add some PDFs and try again.")
        return

    selected_file = questionary.select(
        "📂 What data would you like to process?",
        choices=pdf_files
    ).ask()

    if not selected_file:
        print("❌ No file selected. Exiting.")
        return

    pdf_path = os.path.join(input_folder, selected_file)
    base_name = os.path.splitext(selected_file)[0]
    output_subdir = os.path.join("output", base_name)
    os.makedirs(output_subdir, exist_ok=True)

    output_jsonl = os.path.join(output_subdir, f"{base_name}_pdf_data_coordinates.jsonl")

    print(f"\n✅ Selected: {selected_file}")
    print(f"📁 Output folder: {output_subdir}")
    print("Starting extraction...\n")

    jsonl_path = get_data_and_coordinates_from_pdf(pdf_path, output_jsonl)

    # --- NEW PART: Run LLM analysis ---
    analyze_pdf_jsonl(jsonl_path, output_subdir)


if __name__ == "__main__":
    interactive_prompt()

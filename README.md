
# 📄 PDF Financial Report Analyzer

This tool extracts text and coordinates from PDF financial reports and uses OpenAI LLM to analyze and structure the data into JSON format. It was created by Mohammad Aufar for the sole purpose of finishing the recruitment screening test on Fineksi.

---

## 🚀 Features
- Interactive command-line interface (select PDF files using arrow keys).
- Extracts every text line with coordinates using `pdfplumber`.
- Automatically creates a JSONL file per PDF.
- Sends data to GPT for intelligent financial structure recognition.
- Saves final AI-analyzed results in a formatted JSON file.

---

## 🧩 Folder Structure
```
project_root/
│
├── input/                       # Put your PDF files here
├── output/                      # Results will be saved here
│   └── <PDF_NAME>/              # Each PDF gets its own folder
│       ├── <PDF_NAME>_pdf_data_coordinates.jsonl
│       └── EKAD - LAPORAN KEUANGAN TAHUNAN 2021_final_result.json
├── .env                         # Contains your OpenAI API key
├── requirements.txt
└── main.py                      # The main script
```

---

## ⚙️ Installation

### 1. Clone the repository or copy the script
```bash
git clone https://github.com/yourusername/pdf-financial-analyzer.git
cd pdf-financial-analyzer
```

### 2. Create a virtual environment (optional but recommended)
```bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Create a `.env` file
In the project root, create a `.env` file containing your OpenAI API key:
```
OPENAI_API_KEY=sk-your-api-key-here
```

### 5. Add PDFs
Put your financial report PDFs inside the `input/` folder.

---

## ▶️ Usage

Run the main script:
```bash
python main.py
```

Then:
1. Select the PDF file using the arrow keys and press **Enter**.
2. The script will extract text and coordinates.
3. GPT will analyze the content.
4. Results are saved in `output/<PDF_NAME>/`.

---

## 📂 Output Files

| File | Description |
|------|--------------|
| `<PDF_NAME>_pdf_data_coordinates.jsonl` | Contains extracted text lines with coordinates. |
| `EKAD - LAPORAN KEUANGAN TAHUNAN 2021_final_result.json` | The final structured data analyzed by GPT. |

---

## 🧠 Notes
- The script uses `gpt-5` model for analysis (you can change it in code if needed).
- Make sure your `.env` key has access to the model.
- The process may take time depending on the PDF size and number of pages.

---

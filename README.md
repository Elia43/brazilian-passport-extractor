# 🛂 Passport Information Extractor

**AI-Powered Document Processing | OpenAI GPT-4o & Anthropic Claude | Python / Tkinter**

> A desktop GUI application that extracts structured information from passport images using state-of-the-art vision AI models. Supports both OpenAI (GPT-4o) and Anthropic (Claude 3.5 Sonnet) with a single configuration switch.

---

## 📌 Project Overview

This tool automates passport data extraction using multimodal AI vision APIs. It accepts one or two passport page images, applies automatic image enhancement for better OCR accuracy, and returns structured JSON data containing all key passport fields.

Built as a practical computer vision + API integration project demonstrating real-world document processing, image preprocessing, and multi-provider AI architecture.

**Key technical highlights:**
- Dual AI provider support — swap between OpenAI and Claude with one line change
- Automatic image enhancement pipeline (contrast, sharpness, unsharp mask) before API submission
- Retry logic with model fallback (GPT-4o → GPT-4-vision-preview)
- Threaded processing to keep UI responsive during API calls
- Structured JSON output with save and clipboard export
- API keys loaded from environment variables — never hardcoded

---

## 🖥️ Features

- Upload main passport page and optional additional page
- Automatic image enhancement for better text recognition
- Extracts 10 structured fields from passport
- Displays results in a clean table view
- Export results as JSON file or copy to clipboard
- Raw API response viewer for debugging
- Works with both OpenAI and Anthropic APIs

---

## 📋 Extracted Fields

| Field | Description |
|---|---|
| `passport_number` | Alphanumeric passport identifier |
| `surname` | Holder's family name |
| `given_names` | Holder's first and middle names |
| `nationality` | Nationality as printed |
| `place_of_birth` | City/country of birth |
| `date_of_birth` | Date of birth |
| `sex` | Sex as printed on document |
| `date_of_issue` | Issue date |
| `date_of_expiry` | Expiry date |
| `issuing_authority` | Issuing authority |

---

## ⚙️ Installation

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/passport-information-extractor.git
cd passport-information-extractor
```

### 2. Install dependencies
```bash
pip install openai anthropic pillow python-dotenv
```

### 3. Set up your API keys
```bash
# Copy the example env file
cp .env.example .env
```

Edit `.env` and add your API key:
```
OPENAI_API_KEY=your-openai-api-key-here
# OR
ANTHROPIC_API_KEY=your-anthropic-api-key-here
```

### 4. Choose your AI provider
Open `passport_detector.py` and set line 10:
```python
USE_OPENAI = True   # Use OpenAI GPT-4o
USE_OPENAI = False  # Use Anthropic Claude 3.5 Sonnet
```

### 5. Run the application
```bash
python passport_detector.py
```

---

## 🚀 Usage

1. Launch the app — it will show which API is active in the top right
2. Click **"Select Main Page"** and choose your passport image
3. Optionally click **"Select Additional Page"** for a second page
4. Click **"Extract Passport Information"**
5. View structured results in the **Results** tab
6. Export as JSON or copy to clipboard

---

## 🔧 Technical Architecture

```
passport_detector.py
│
├── PassportDetector (main class)
│   ├── setup_ui()               — Tkinter tabs: Upload / Results / Raw Data
│   ├── enhance_image()          — Contrast + sharpness + unsharp mask pipeline
│   ├── start_processing_thread()— Non-blocking UI via threading
│   ├── extract_with_openai()    — GPT-4o vision API with retry + model fallback
│   ├── extract_with_claude()    — Claude 3.5 Sonnet vision API
│   └── parse_json_response()    — Robust JSON extraction via regex
│
└── main()                       — Dependency check + window launch
```

---

## 🔒 Security & Privacy

- **API keys** are loaded from a `.env` file — never hardcoded or committed to Git
- **Passport images** are processed locally, temporarily enhanced, then the enhanced copy is deleted automatically after processing
- **Output JSON** is saved only when explicitly requested by the user
- The `.gitignore` excludes all image files (`*.jpg`, `*.png`, etc.) to prevent accidental upload of sensitive documents

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `openai` | OpenAI GPT-4o vision API |
| `anthropic` | Claude 3.5 Sonnet vision API |
| `pillow` | Image loading, enhancement, display |
| `python-dotenv` | Load API keys from `.env` file |
| `tkinter` | GUI framework (included with Python) |

Install all at once:
```bash
pip install openai anthropic pillow python-dotenv
```

---

## ⚠️ Limitations & Future Work

**Current Limitations:**
- Extraction accuracy depends on image quality and lighting
- Score estimate logic is heuristic — best results with clear, well-lit scans
- Currently optimised for Brazilian passports; other passport formats may need prompt adjustment

**Future Work:**
- [ ] Support for additional passport formats (Lebanese, US, EU)
- [ ] Batch processing for multiple passports
- [ ] MRZ (Machine Readable Zone) direct parsing as fallback
- [ ] Confidence scores per extracted field
- [ ] FastAPI REST endpoint for server-side deployment
- [ ] PDF input support

---

## 📄 License

MIT License — see `LICENSE` for details.

---

*Passport Information Extractor · Python / Tkinter · OpenAI GPT-4o & Anthropic Claude 3.5*

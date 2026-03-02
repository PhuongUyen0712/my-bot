# Multimodal RAG (ClassIn)

## 1) Cài đặt
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# sửa GOOGLE_API_KEY trong .env
```

> OCR: nếu muốn bật OCR ảnh, cài **Tesseract** (Windows) và thêm vào PATH.

## 2) Build index từ PDF
```powershell
python scripts\build_index.py --pdf_dir documents --strategy vlm
```

Chiến lược `--strategy`:
- `text`: chỉ text PDF
- `ocr`: text + OCR từ ảnh
- `vlm`: text + VLM caption ảnh (Proposed)

## 3) Chạy app
```powershell
streamlit run app.py
```

## 4) Ablation studies
Chuẩn bị bộ `gold_dataset.jsonl` (mỗi dòng 1 sample):
```json
{"id":"q1","question":"...","screenshot_path":"path/to.png","reference_answer":"..."}
```

Chạy:
```powershell
python scripts\run_experiments.py --gold gold_dataset.jsonl --out results\experiments.csv
```

### Thí nghiệm 1 (quan trọng): Indexing Strategy
Tự động build 3 index và chạy benchmark:
```powershell
python scripts\ablation_indexing.py --gold gold_dataset.jsonl --out results\ablation_indexing.csv
```

### (Tuỳ chọn) Tự sinh bộ test nháp
Sinh `gold_dataset_auto.jsonl` từ ảnh trích xuất trong PDF (bạn nên duyệt/lọc lại trước khi dùng để báo cáo):
```powershell
python scripts\generate_gold_dataset.py --pdf_dir documents --out gold_dataset_auto.jsonl --n 30
```

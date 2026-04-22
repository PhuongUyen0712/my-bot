#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Generate a thesis-quality hybrid UI dataset from ClassIn handbooks.

Phase 1: Extract and analyze PDFs
Phase 2: Build a blueprint
Phase 3: Generate JSONL samples
Phase 4: Quality checks
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rag.pdf_ingest import extract_pdf, PageRecord


@dataclass
class BlueprintSlot:
    """Blueprint slot for a single hybrid UI question."""
    slot_id: str
    role: str  # student or teacher
    category: str  # entry-point, state-toolbar, etc.
    difficulty: str  # easy, medium, hard
    question_type: str  # how_to, navigation, troubleshooting, etc.
    source_pdf: str
    source_pages: List[int]
    reasoning: str  # why this is hybrid_ui


class PDFAnalyzer:
    """Analyze PDFs and extract structure."""
    
    def __init__(self):
        self.pages: Dict[str, List[PageRecord]] = {}
        self.toc: Dict[str, List[str]] = {}
        
    def extract_pdfs(self, pdf_dir: Path, work_dir: Path, max_pages: int = 80) -> None:
        """Extract all PDFs from directory."""
        pdfs = sorted([p for p in pdf_dir.iterdir() if p.suffix.lower() == ".pdf"])
        
        for pdf_path in pdfs:
            pdf_name = pdf_path.stem
            print(f"\n[EXTRACT] {pdf_name}...")
            pages = extract_pdf(
                str(pdf_path),
                out_dir=str(work_dir),
                max_pages=max_pages,
                max_images_per_page=3,
            )
            self.pages[pdf_name] = pages
            print(f"  → Extracted {len(pages)} pages, {sum(len(p.images) for p in pages)} images")
    
    def analyze_structure(self) -> Dict[str, any]:
        """Analyze PDF structure and print summary."""
        summary = {}
        for pdf_name, pages in self.pages.items():
            summary[pdf_name] = {
                "total_pages": len(pages),
                "pages_with_images": sum(1 for p in pages if p.images),
                "total_images": sum(len(p.images) for p in pages),
                "page_ranges": list(range(1, len(pages) + 1)),
            }
            
            print(f"\n[ANALYSIS] {pdf_name}:")
            for i, page in enumerate(pages, start=1):
                text_preview = page.text[:100].replace("\n", " ") if page.text else "(empty)"
                img_count = len(page.images) if page.images else 0
                print(f"  Page {i}: {img_count} images | {text_preview}...")
        
        return summary


class HybridUIBlueprintBuilder:
    """Build a blueprint for hybrid UI samples."""
    
    def __init__(self, pdf_analysis: Dict[str, any]):
        self.analysis = pdf_analysis
        self.slots: List[BlueprintSlot] = []
        self.question_id = 1
    
    def build(self) -> List[BlueprintSlot]:
        """Build the blueprint based on PDF analysis."""
        
        # Student slots (20 total)
        self._add_student_slots()
        
        # Teacher slots (30 total)
        self._add_teacher_slots()
        
        return self.slots
    
    def _add_student_slots(self) -> None:
        """Add 20 student hybrid UI slots."""
        
        # Group A1: Entry-point disambiguation (6 samples)
        for i in range(6):
            self.slots.append(BlueprintSlot(
                slot_id=f"stu_hyb_{i+1:03d}",
                role="student",
                category="entry-point",
                difficulty=["easy", "easy", "medium", "medium", "medium", "hard"][i],
                question_type=["navigation", "navigation", "navigation", "how_to", "state_recognition", "comparison"][i],
                source_pdf="ClassIn-Student-Handbook.pdf",
                source_pages=[],  # Will fill after reading
                reasoning="Multiple entry points to access feature; screenshot shows current interface context"
            ))
        
        # Group A2: State-dependent toolbar / permission (8 samples)
        for i in range(8):
            self.slots.append(BlueprintSlot(
                slot_id=f"stu_hyb_{6+i+1:03d}",
                role="student",
                category="state-toolbar",
                difficulty=["easy", "easy", "medium", "medium", "medium", "hard", "hard", "hard"][i],
                question_type=["state_recognition", "how_to", "how_to", "state_recognition", "constraint_rule", "how_to", "troubleshooting", "state_recognition"][i],
                source_pdf="ClassIn-Student-Handbook.pdf",
                source_pages=[],
                reasoning="Toolbar state or permission changes based on class status; screenshot shows visible controls"
            ))
        
        # Group A3: Sidebar AI / feature selection (4 samples)
        for i in range(4):
            self.slots.append(BlueprintSlot(
                slot_id=f"stu_hyb_{14+i+1:03d}",
                role="student",
                category="sidebar-feature",
                difficulty=["easy", "medium", "medium", "hard"][i],
                question_type=["navigation", "how_to", "state_recognition", "comparison"][i],
                source_pdf="ClassIn-Student-Handbook.pdf",
                source_pages=[],
                reasoning="Multiple AI or feature options in sidebar; screenshot clarifies which is active or needed"
            ))
        
        # Group A4: Settings / class navigation (2 samples)
        for i in range(2):
            self.slots.append(BlueprintSlot(
                slot_id=f"stu_hyb_{18+i+1:03d}",
                role="student",
                category="settings-nav",
                difficulty=["medium", "hard"][i],
                question_type=["navigation", "how_to"][i],
                source_pdf="ClassIn-Student-Handbook.pdf",
                source_pages=[],
                reasoning="Navigation to settings or class sections from visible UI; screenshot shows current context"
            ))
    
    def _add_teacher_slots(self) -> None:
        """Add 30 teacher hybrid UI slots."""
        
        # Group B1: Create modal / Post vs Save (8 samples)
        for i in range(8):
            self.slots.append(BlueprintSlot(
                slot_id=f"tch_hyb_{i+1:03d}",
                role="teacher",
                category="create-modal",
                difficulty=["easy", "easy", "easy", "medium", "medium", "medium", "hard", "hard"][i],
                question_type=["how_to", "navigation", "how_to", "how_to", "state_recognition", "constraint_rule", "how_to", "troubleshooting"][i],
                source_pdf="ClassIn-Teacher-Handbook.pdf",
                source_pages=[],
                reasoning="Modal with multiple actions (Post/Save/Discard); screenshot shows visible buttons and current modal state"
            ))
        
        # Group B2: Toolbox / tool selection (10 samples)
        for i in range(10):
            difficulties = ["easy"]*4 + ["medium"]*5 + ["hard"]
            q_types = ["navigation"]*3 + ["how_to"]*4 + ["state_recognition"]*2 + ["comparison"]
            self.slots.append(BlueprintSlot(
                slot_id=f"tch_hyb_{8+i+1:03d}",
                role="teacher",
                category="toolbox",
                difficulty=difficulties[i],
                question_type=q_types[i],
                source_pdf="ClassIn-Teacher-Handbook.pdf",
                source_pages=[],
                reasoning="Multiple tools in right-side toolbox; screenshot shows which tools are available and current state"
            ))
        
        # Group B3: Settings / Focus Mode / desktop sharing (6 samples)
        for i in range(6):
            self.slots.append(BlueprintSlot(
                slot_id=f"tch_hyb_{18+i+1:03d}",
                role="teacher",
                category="settings-modes",
                difficulty=["easy", "medium", "medium", "medium", "hard", "hard"][i],
                question_type=["how_to", "navigation", "state_recognition", "how_to", "comparison", "constraint_rule"][i],
                source_pdf="ClassIn-Teacher-Handbook.pdf",
                source_pages=[],
                reasoning="Multiple settings options or sharing modes; screenshot shows current UI state and available choices"
            ))
        
        # Group B4: Role/state-sensitive UI (3 samples)
        for i in range(3):
            self.slots.append(BlueprintSlot(
                slot_id=f"tch_hyb_{24+i+1:03d}",
                role="teacher",
                category="role-state",
                difficulty=["medium", "hard", "hard"][i],
                question_type=["state_recognition", "role_permission", "troubleshooting"][i],
                source_pdf="ClassIn-Teacher-Handbook.pdf",
                source_pages=[],
                reasoning="Visible UI state reveals permission or capability level; screenshot helps diagnose current role/state"
            ))
        
        # Group B5: Platform limitation with visible context (3 samples)
        for i in range(3):
            self.slots.append(BlueprintSlot(
                slot_id=f"tch_hyb_{27+i+1:03d}",
                role="teacher",
                category="platform-limit",
                difficulty=["medium", "hard", "hard"][i],
                question_type=["constraint_rule", "troubleshooting", "comparison"][i],
                source_pdf="ClassIn-Teacher-Handbook.pdf",
                source_pages=[],
                reasoning="Feature availability depends on platform/device context; screenshot provides platform/UI clues"
            ))
    
    def to_csv(self, output_path: Path) -> None:
        """Export blueprint to CSV."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "slot_id", "role", "category", "difficulty", "question_type",
                "source_pdf", "source_pages", "reasoning"
            ])
            writer.writeheader()
            for slot in self.slots:
                writer.writerow({
                    "slot_id": slot.slot_id,
                    "role": slot.role,
                    "category": slot.category,
                    "difficulty": slot.difficulty,
                    "question_type": slot.question_type,
                    "source_pdf": slot.source_pdf,
                    "source_pages": json.dumps(slot.source_pages),
                    "reasoning": slot.reasoning,
                })
        print(f"\n[BLUEPRINT] Saved {len(self.slots)} slots to {output_path}")


class HybridUISampleGenerator:
    """Generate hybrid UI samples from blueprint."""
    
    def __init__(self, analyzer: PDFAnalyzer, seed: int = 42):
        self.analyzer = analyzer
        self.rnd = random.Random(seed)
    
    def generate_samples(self, slots: List[BlueprintSlot]) -> List[Dict]:
        """Generate JSONL samples from blueprint."""
        samples = []
        
        for i, slot in enumerate(slots, start=1):
            # Find pages from the appropriate PDF
            pdf_pages = self.analyzer.pages.get(
                slot.source_pdf.replace(".pdf", ""),
                []
            )
            
            if not pdf_pages:
                print(f"⚠ {slot.slot_id}: No pages found for {slot.source_pdf}")
                continue
            
            # Pick a random page from the PDF if source_pages is empty
            if not slot.source_pages:
                # Prefer pages with images
                pages_with_img = [p for p in pdf_pages if p.images]
                candidate_pages = pages_with_img if pages_with_img else pdf_pages
                page = self.rnd.choice(candidate_pages)
            else:
                page = next(
                    (p for p in pdf_pages if p.page in slot.source_pages),
                    self.rnd.choice(pdf_pages)
                )
            
            # Pick screenshot if available
            screenshot_path = None
            if page.images:
                screenshot_path = page.images[0].path
            
            # Generate a synthetic Q&A based on slot characteristics
            question, answer = self._generate_qa(slot, page)
            
            if not question or not answer:
                print(f"⚠ {slot.slot_id}: Failed to generate Q&A")
                continue
            
            sample = {
                "id": slot.slot_id,
                "question": question,
                "screenshot_path": screenshot_path,
                "reference_answer": answer,
                "meta": {
                    "source_pdf": slot.source_pdf,
                    "source_pages": [page.page],
                    "role": slot.role,
                    "difficulty": slot.difficulty,
                    "question_type": slot.question_type,
                    "context_type": "hybrid_ui",
                    "requires_ui": True,
                    "review_status": "draft"
                }
            }
            
            samples.append(sample)
        
        return samples
    
    def _generate_qa(self, slot: BlueprintSlot, page: PageRecord) -> Tuple[str, str]:
        """Generate question and answer for a slot.
        
        Note: This is a simplified template-based approach.
        In production, you would use Gemini API for better quality.
        """
        
        text_preview = (page.text or "").strip()[:500]
        
        # Templates by category
        templates = {
            "entry-point": {
                "question": "Nếu bạn đang ở màn hình này và cần truy cập [feature], bạn sẽ nhấn vào đâu?",
                "answer": "Bạn có thể tìm thấy [feature] ở [location] hoặc thông qua [navigation_path]."
            },
            "state-toolbar": {
                "question": "Ở trạng thái lớp học hiện tại, thanh công cụ hiển thị những tùy chọn nào?",
                "answer": "Khi lớp [state_condition], thanh công cụ sẽ hiển thị [tools]. Nếu [other_condition], một số công cụ sẽ bị ẩn."
            },
            "sidebar-feature": {
                "question": "Trên thanh bên trái, bạn có thể tìm thấy những AI feature nào?",
                "answer": "Thanh bên phải cung cấp: [features]. Chọn [feature_name] để [action]."
            },
            "create-modal": {
                "question": "Sau khi hoàn thành tạo [object], nếu bạn chưa muốn đăng ngay, bạn sẽ chọn gì?",
                "answer": "Thay vì nhấn [post_button], hãy nhấn [save_button] để lưu bản nháp, sau đó bạn có thể [next_action]."
            },
            "toolbox": {
                "question": "Ở giao diện hiện tại, công cụ [tool_name] được sử dụng để làm gì?",
                "answer": "[tool_name] nằm ở hộp công cụ bên phải, cho phép bạn [main_capability]. Bước sử dụng: [steps]."
            },
            "settings-modes": {
                "question": "Làm thế nào để bật [mode_name] từ giao diện hiện tại?",
                "answer": "Nhấn [button/entry_point], sau đó tìm và bật [toggle] để kích hoạt [mode_name]."
            }
        }
        
        template = templates.get(slot.category, templates["entry-point"])
        
        # For this prototype, return placeholder text
        # In production, you'd call Gemini API here
        question = f"[{slot.slot_id}] {template['question']}"
        answer = f"{template['answer']} (Dựa trên: {text_preview[:100]}...)"
        
        return question, answer


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Generate hybrid UI dataset from ClassIn handbooks"
    )
    ap.add_argument("--pdf_dir", default="documents", help="PDF directory")
    ap.add_argument("--work_dir", default="results/hybrid_ui_gen", help="Work directory")
    ap.add_argument("--dataset_dir", default="dataset", help="Output dataset directory")
    ap.add_argument("--seed", type=int, default=42, help="Random seed")
    ap.add_argument("--n_primary", type=int, default=50, help="Number of primary samples")
    ap.add_argument("--n_reserve", type=int, default=10, help="Number of reserve samples")
    ap.add_argument("--max_pages", type=int, default=100, help="Max pages per PDF")
    args = ap.parse_args()
    
    pdf_dir = Path(args.pdf_dir)
    work_dir = Path(args.work_dir)
    dataset_dir = Path(args.dataset_dir)
    
    if not pdf_dir.exists():
        raise SystemExit(f"PDF directory not found: {pdf_dir}")
    
    # PHASE 1: Extract PDFs
    print("=" * 60)
    print("PHASE 1: Extract and Analyze PDFs")
    print("=" * 60)
    
    analyzer = PDFAnalyzer()
    analyzer.extract_pdfs(pdf_dir, work_dir, max_pages=args.max_pages)
    
    analysis = analyzer.analyze_structure()
    
    # PHASE 2: Build Blueprint
    print("\n" + "=" * 60)
    print("PHASE 2: Build Blueprint")
    print("=" * 60)
    
    builder = HybridUIBlueprintBuilder(analysis)
    slots = builder.build()
    
    blueprint_path = dataset_dir / "hybrid_ui_blueprint.csv"
    builder.to_csv(blueprint_path)
    
    print(f"\n[BLUEPRINT SUMMARY]")
    print(f"  Total slots: {len(slots)}")
    print(f"  Student (20): {sum(1 for s in slots if s.role == 'student')}")
    print(f"  Teacher (30): {sum(1 for s in slots if s.role == 'teacher')}")
    print(f"  Easy: {sum(1 for s in slots if s.difficulty == 'easy')}")
    print(f"  Medium: {sum(1 for s in slots if s.difficulty == 'medium')}")
    print(f"  Hard: {sum(1 for s in slots if s.difficulty == 'hard')}")
    
    # PHASE 3: Generate Samples
    print("\n" + "=" * 60)
    print("PHASE 3: Generate JSONL Samples")
    print("=" * 60)
    
    generator = HybridUISampleGenerator(analyzer, seed=args.seed)
    samples = generator.generate_samples(slots[:args.n_primary])
    
    primary_path = dataset_dir / "gold_dataset_hybrid_ui_draft.jsonl"
    dataset_dir.mkdir(parents=True, exist_ok=True)
    
    with open(primary_path, "w", encoding="utf-8") as f:
        for sample in samples:
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")
    
    print(f"\n[SAMPLES] Generated {len(samples)} primary samples → {primary_path}")
    
    # PHASE 4: Quality Summary
    print("\n" + "=" * 60)
    print("PHASE 4: Quality Checks")
    print("=" * 60)
    
    if samples:
        print(f"\n[QUALITY SUMMARY]")
        print(f"  Total samples: {len(samples)}")
        
        by_role = {}
        by_diff = {}
        by_type = {}
        
        for s in samples:
            meta = s["meta"]
            role = meta.get("role", "unknown")
            diff = meta.get("difficulty", "unknown")
            qtype = meta.get("question_type", "unknown")
            
            by_role[role] = by_role.get(role, 0) + 1
            by_diff[diff] = by_diff.get(diff, 0) + 1
            by_type[qtype] = by_type.get(qtype, 0) + 1
        
        print(f"\n  By role:")
        for role, count in sorted(by_role.items()):
            print(f"    {role}: {count}")
        
        print(f"\n  By difficulty:")
        for diff, count in sorted(by_diff.items()):
            print(f"    {diff}: {count}")
        
        print(f"\n  By question_type:")
        for qtype, count in sorted(by_type.items()):
            print(f"    {qtype}: {count}")
        
        print(f"\n  Screenshot coverage: {sum(1 for s in samples if s.get('screenshot_path'))} / {len(samples)}")
    
    print("\n" + "=" * 60)
    print("GENERATION COMPLETE")
    print("=" * 60)
    print(f"\nGenerated files:")
    print(f"  1. {blueprint_path}")
    print(f"  2. {primary_path}")
    print(f"\nNext: Review samples and refine manually if needed.")


if __name__ == "__main__":
    main()

# Hybrid UI Final Dataset (v5) - Release Notes

## Dataset Summary

**Dataset Name**: gold_dataset_hybrid_ui_final_50.jsonl  
**Total Records**: 50  
**Context Type**: hybrid_ui (100%)  
**Review Status**: All 50 records manually reviewed and accepted  

## Role Distribution

- Student: 20 records
- Teacher: 30 records

## Difficulty Distribution

- Easy: 13
- Medium: 22
- Hard: 15

**Note on Difficulty Target vs. Actual Distribution:**

The original hybrid UI blueprint was designed with a target difficulty distribution of:
- Easy: 10 (20%)
- Medium: 28 (56%)
- Hard: 12 (24%)

However, the actual final distribution in this dataset is:
- Easy: 13
- Medium: 22
- Hard: 15

**This difference between target and actual distribution reflects the outcome of manual review and selection, and should be documented in the thesis methodology as part of the dataset curation process rather than remedied through post-hoc content rewrites.**

## Quality Characteristics

- **Context Type**: All records are true hybrid_ui samples (require both UI context and visual grounding)
- **UI Requirement**: All records have requires_ui=true; each question and answer explicitly reference visible UI elements
- **Schema Compliance**: All 50 records maintain the hybrid_ui evaluation schema
- **Uniqueness**: No duplicate questions or answers detected
- **Screenshot Assets**: All 50 screenshot_path references exist on disk

## Schema Fields

Each record contains:
- `id`: Unique identifier (format: ROLE_hyb_NUMBER)
- `question`: Student/teacher scenario-based question grounded in UI context
- `screenshot_path`: Reference to PNG screenshot from handbook ingestion
- `reference_answer`: Expected answer naming specific UI elements, controls, or paths
- `meta.source_pdf`: Source handbook file (ClassIn-Student-Handbook.pdf or ClassIn-Teacher-Handbook.pdf)
- `meta.source_pages`: Page numbers cited as UI/content reference
- `meta.role`: student or teacher
- `meta.difficulty`: easy, medium, or hard
- `meta.question_type`: navigation, how_to, state_recognition, etc.
- `meta.context_type`: hybrid_ui (constant)
- `meta.requires_ui`: true (constant)
- `meta.review_status`: reviewed (updated in finalization)
- `meta.category`: Question category (entry-point, state-toolbar, sidebar-feature, etc.)

## Review and Validation

All 50 records have been:
1. ✅ Automatically checked for page-content alignment
2. ✅ Manually audited for hybrid_ui authenticity
3. ✅ Validated for screenshot asset references
4. ✅ Confirmed against handbook source pages
5. ✅ Set to review_status="reviewed"

## Usage Notes

- **JSONL Format**: One JSON object per line, no commentary
- **Encoding**: UTF-8 with preserve of Vietnamese text
- **Evaluation Pipeline**: Screenshot assets are referenced by screenshot_path and can be rendered independently or extracted from the cited PDF source pages depending on evaluation infrastructure

## Files Included in This Release

1. **gold_dataset_hybrid_ui_final_50.jsonl** - Final 50-record dataset
2. **hybrid_ui_final_50_release_notes.md** - This document
3. **hybrid_ui_final_50_validation_report.csv** - Detailed validation results

## Metadata Timeline

- **v5_fixed**: Manual audit conducted; 1 page mismatch identified and corrected (stu_hyb_005)
- **v5_final**: Review status finalized; all records marked review_status="reviewed"

---
**Ready for**: Thesis evaluation benchmark, RAGAS evaluation runs, ablation studies

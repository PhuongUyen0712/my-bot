# Hybrid UI Dataset v4: Semantic Quality Improvements

## Overview
Rewrote 16 out of 50 records (32%) to improve semantic quality and UI-grounding.
Kept 34 records (68%) that already had strong hybrid_ui characteristics.

## Final Quality Metrics (v4)
- ✅ Total rows: 50
- ✅ Student records: 20
- ✅ Teacher records: 30
- ✅ Non-empty screenshot_path: 50/50
- ✅ Existing screenshot files: 50/50
- ✅ Duplicate questions: 0
- ✅ Duplicate answers: 0
- ✅ Total issues: 0

## Core Improvements Made

### 1. Eliminated Essay-Like Answers
**Example: stu_hyb_001**
- ❌ Before: Listed 6 ways to enter class in numbered format (~180 chars)
- ✅ After: Single fastest path (Dynamic Island) with justification (2 sentences, ~120 chars)
- **UI Gain**: Screenshot shows Dynamic Island at top → fastest entry when class is starting

### 2. Removed Vision-Only Trivia Questions
**Example: stu_hyb_010**
- ❌ Before: "Bạn thấy những công cụ vẽ nào có sẵn?" (what drawing tools do you see)
- ✅ After: "Nếu giáo viên yêu cầu đánh dấu vùng quan trọng trên bảng thì nên dùng công cụ nào?" (which tool to highlight important area)
- **UI Gain**: Task-driven question with clear user goal; answer names specific tool (Paint Brush) vs trivia

### 3. Replaced Vague Abstract Language
**Example: stu_hyb_004**
- ❌ Before: "đi theo nhánh nào" (which branch to follow) - abstract
- ✅ After: "nên nhấn vào khu vực nào" (which area to click) + specific zones named
- **UI Gain**: Answer now names visible UI zones: "Lớp học/To-do ở trung tâm" vs "cài đặt/hồ sơ ở góc"

### 4. Added Concrete UI Anchors
**Example: stu_hyb_019**
- ❌ Before: Answer "vào mục cài đặt tương ứng" (go to corresponding settings) - generic
- ✅ After: "Nhấn vào biểu tượng Hồ sơ/Tài khoản (thường ở góc màn hình), sau đó chọn mục Cài đặt hệ thống"
- **UI Gain**: Names exact icon (Profile/Account), location (corner), and disambiguates system vs class settings

### 5. Made Mobile UI Questions Platform-Specific
**Example: stu_hyb_005**
- ❌ Before: "nên đi theo nhánh nào" (which branch) - vague on mobile
- ✅ After: "nên chọn tab nào trên thanh dưới" (which tab on bottom bar)
- **UI Gain**: Mobile-specific language: "tab trên thanh dưới" clearly refers to mobile bottom navigation

### 6. Named Specific Controls in Modal/Dialog Questions
**Example: tch_hyb_003**
- ❌ Before: "(1) Tên chương (tối đa 100 ký tự), (2) Các nội dung học..." - numbered list
- ✅ After: "Trường Tên chương (Unit Name) là bắt buộc, tối đa 100 ký tự. Nhập tên rồi nhấn Create để hoàn tất."
- **UI Gain**: Concise required-field answer; mentions visible constraint (100 chars) and action button (Create)

**Example: tch_hyb_007**
- ❌ Before: "Kiểm tra cấu hình ghi" (check recording configuration) - vague
- ✅ After: "Bật tùy chọn Auto Record hoặc đảm bảo Recording enabled"
- **UI Gain**: Names exact visible controls: Auto Record toggle, Recording enabled checkbox

### 7. Added Disambiguation for Near-Miss Paths
**Example: stu_hyb_003**
- ❌ Before: "đường nào phù hợp nhất" (which path is most suitable) - too broad
- ✅ After: "nên chọn mục nào?" + answer explicitly says "Không chọn AI Tutor/Analytics vì..."
- **UI Gain**: Explicit non-choice reasoning teaches why NOT to pick AI sidebar for scheduled class entry

**Example: stu_hyb_006**
- ❌ Before: Answer "chọn lối vào từ thẻ lớp hoặc lịch" (enter from class card or calendar) - generic
- ✅ After: "Nhấn vào thẻ lớp có hiển thị thời gian khớp với giờ hiện tại"
- **UI Gain**: Teaches discrimination: "thẻ lớp có hiển thị thời gian khớp" = error-reducing visual cue

### 8. Clarified Toolbox/Settings Spatial Language
**Example: tch_hyb_013**
- ❌ Before: "rà nhanh danh sách công cụ nâng cao, bạn mở khu vực nào trước?" - vague
- ✅ After: "muốn truy cập nhóm công cụ nâng cao...thì nên mở khu vực nào?" + answer "Mở Vali công cụ (Toolbox) ở phía bên tay phải màn hình lớp học"
- **UI Gain**: Spatial positioning: "bên tay phải màn hình lớp học" + visual feedback "danh sách sẽ hiện ra"

## Semantic Quality Principles Applied

Each rewritten record now satisfies:

1. ✅ **Clear visible_ui_anchor**: Exact button/tab/icon/state/position named
2. ✅ **Concrete user goal**: Question mentions specific task context
3. ✅ **UI gain**: Screenshot disambiguates correct control/path/state vs text-only generic answer
4. ✅ **Precise answer**: Starts with exact action/control/state, not vague filler
5. ✅ **Concise format**: 1-3 sentences, operational style, no essays
6. ✅ **Natural Vietnamese**: Direct, task-oriented, avoids placeholder phrases
7. ✅ **Handbook-grounded**: Answer tied to visible UI and/or handbook rule

## Failure Modes Avoided

❌ Removed patterns:
- "mở đúng khu vực" (open correct area) without naming area
- "chọn mục phù hợp" (choose suitable option) without naming option
- "đi theo nhánh phù hợp" (follow suitable branch) - abstract branching metaphor
- "kiểm tra trạng thái hiện tại" (check current state) without state indicator
- "các trường bắt buộc" (required fields) without naming fields
- "mục tương ứng" (corresponding item) - vague correspondence
- Numbered lists (1) (2) (3) in answers
- Vision-only trivia ("bạn thấy gì" without user goal)

## Category-Level Quality

### Student Records (20 total)
- **entry-point** (6): All now name specific entry icon/button/card/tab
- **state-toolbar** (7): All identify exact tool or permission state indicator
- **sidebar-feature** (4): All distinguish left-side AI features by function
- **settings-nav** (3): All specify icon location and navigation path

### Teacher Records (30 total)
- **create-modal** (8): All name required fields, Post vs Save as draft buttons, constraints
- **toolbox** (11): All name specific tool in Toolbox with spatial positioning
- **settings-modes** (5): All specify mode controls and transition actions
- **role-state** (3): All tie admin menu visibility to role permissions
- **platform-limit** (3): All reference handbook platform constraints (VNC not on phone/tablet)

## Comparison: Text-Only vs UI-Aware RAG

Each sample now provides measurable **UI gain**:

### Text-Only Baseline Behavior (Expected)
- Answers generic "vào lớp học" (enter class) without specifying Dynamic Island vs To-do vs class card
- Lists all 6 entry paths equally without prioritizing fastest for current state
- Says "check recording settings" without naming Auto Record toggle
- Suggests "open toolbox" without specifying right-side location

### UI-Aware System Advantage (After v4 Rewrites)
- Identifies Dynamic Island as fastest when "lớp đang bắt đầu" visible at top
- Disambiguates "thẻ lớp có hiển thị thời gian khớp" vs generic class list
- Names exact control: "Auto Record toggle" or "Recording enabled checkbox"
- Provides spatial grounding: "Toolbox ở phía bên tay phải" + feedback "danh sách sẽ hiện ra"

## Ready for Evaluation

v4 is now suitable for:
- ✅ Fair comparison of text-only vs multimodal RAG systems
- ✅ Academic thesis evaluation with clear UI-grounding rationale
- ✅ Manual quality review with visible_ui_anchor and ui_gain documented in rewrite plan
- ✅ Extension with additional samples using same quality principles

## Output Files
- **Dataset**: `dataset/gold_dataset_hybrid_ui_draft_v4.jsonl`
- **Rewrite Plan**: `dataset/hybrid_ui_rewrite_plan_v1.csv` (full reasoning per record)
- **Quality Report**: `dataset/hybrid_ui_v4_quality_report.csv` (validation metrics)

---

**Next Step Recommendation**: Manual spot-check of 5-10 rewritten records to confirm UI gain is clear in actual screenshots before merging into final dataset.

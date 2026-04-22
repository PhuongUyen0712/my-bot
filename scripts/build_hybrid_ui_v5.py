import csv
import json
from pathlib import Path
from collections import Counter

import pandas as pd

WORKSPACE = Path("e:/o g/Cao học/Master/Tốt nghiệp/my-bot")
V4_PATH = WORKSPACE / "dataset" / "gold_dataset_hybrid_ui_draft_v4.jsonl"
REVIEW_XLSX = WORKSPACE / "dataset" / "hybrid_ui_v4_full_review_by_chatgpt.xlsx"
V5_PATH = WORKSPACE / "dataset" / "gold_dataset_hybrid_ui_draft_v5.jsonl"
CHANGE_LOG_PATH = WORKSPACE / "dataset" / "hybrid_ui_v5_change_log.csv"

# Manual edits for ids marked rewrite/replace in the review sheet.
UPDATES = {
    "stu_hyb_003": {
        "question": "Trong ảnh này, nếu muốn vào đúng buổi học sắp diễn ra từ bảng bên phải, bạn nên bấm vào đâu?",
        "reference_answer": "Nhấn nút 'Vào lớp' trong mục To-do ở bên phải màn hình. Mục này dẫn thẳng vào buổi học đang được liệt kê theo lịch hiện tại.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0022_img_00.png",
        "source_pages": [22],
    },
    "stu_hyb_004": {
        "question": "Ở giao diện chính này, nếu Dynamic Island chưa hiện nhưng To-do có buổi sắp học, thao tác đúng là gì?",
        "reference_answer": "Mở mục To-do bên phải và nhấn 'Vào lớp' tại đúng buổi học. Đây là entry point phù hợp khi chưa có Dynamic Island đang chạy.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0022_img_00.png",
        "source_pages": [22],
    },
    "stu_hyb_005": {
        "question": "Trên giao diện mobile có thanh Dynamic Island, muốn vào lớp ngay thì bạn bấm entry point nào?",
        "reference_answer": "Nhấn trực tiếp vào Dynamic Island rồi chọn 'Vào lớp'. Đây là lối vào nhanh nhất khi lớp đang hiển thị trên thanh động.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0061_img_00.png",
        "source_pages": [61],
    },
    "stu_hyb_006": {
        "question": "Ở màn hình này, nếu bạn đã mở Lịch học và muốn vào đúng buổi theo ngày đã chọn, thao tác chính xác là gì?",
        "reference_answer": "Trong mục 'Lịch học', chọn đúng ngày rồi nhấn nút 'Vào lớp' của buổi tương ứng. Cách này bám đúng lịch đang hiển thị trên UI.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0024_img_00.png",
        "source_pages": [24],
    },
    "stu_hyb_007": {
        "question": "Trong màn hình lớp học trên thiết bị di động này, khi muốn xin phát biểu thì bạn nhấn control nào?",
        "reference_answer": "Nhấn nút 'Giơ tay' trên thanh công cụ lớp học. Nút này gửi tín hiệu xin phát biểu tới giáo viên ngay trong buổi học.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0070_img_00.png",
        "source_pages": [70],
    },
    "stu_hyb_011": {
        "question": "Ở trang công cụ Cloud Disk này, điều kiện nào phải đúng thì học viên mới mở được tài liệu?",
        "reference_answer": "Nút Cloud Disk phải khả dụng và tài liệu phải là tệp học viên đã tải lên hoặc được nhà trường cấp quyền truy cập. Nếu chưa có quyền truy cập tệp, Cloud Disk không mở được nội dung đó.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0035_img_00.png",
        "source_pages": [35],
    },
    "stu_hyb_013": {
        "question": "Ở thanh công cụ mobile hiện tại, nếu bạn chỉ thấy Chat và Giơ tay thì trạng thái quyền của học viên là gì?",
        "reference_answer": "Đó là trạng thái chưa được cấp quyền tương tác đầy đủ. Khi được cấp quyền, thanh công cụ sẽ xuất hiện thêm các tool như bút vẽ hoặc tẩy.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0070_img_00.png",
        "source_pages": [70],
    },
    "stu_hyb_014": {
        "question": "Trong cùng màn hình mobile này, dấu hiệu UI nào cho biết học viên vừa được cấp quyền tương tác?",
        "reference_answer": "Dấu hiệu là thanh công cụ xuất hiện thêm các nút tương tác như Bút vẽ hoặc Chụp màn hình thay vì chỉ Chat và Giơ tay. Sự thay đổi số lượng tool là tín hiệu cấp quyền.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0070_img_00.png",
        "source_pages": [70],
    },
    "stu_hyb_018": {
        "question": "Ở sidebar trái của lớp học, nếu bạn cần xem điểm yếu theo báo cáo tiến độ trước khi hỏi chi tiết, bạn chọn mục nào trước?",
        "reference_answer": "Chọn 'AI Learning Analytics' trước để xem phân tích tiến độ. Sau đó mới mở 'AI Tutor' nếu cần hỏi sâu theo từng điểm yếu.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0052_img_00.png",
        "source_pages": [52],
    },
    "stu_hyb_019": {
        "question": "Trong cửa sổ Tài khoản/Cài đặt đang mở, muốn chỉnh hệ thống lớp học thì bạn chọn mục menu nào?",
        "reference_answer": "Chọn mục 'Cài đặt hệ thống - Lớp học' trong menu cài đặt. Sau đó chỉnh các tùy chọn lớp học như camera hoặc micro theo nhu cầu.",
        "screenshot_path": "results/ingest/images/ClassIn-Student-Handbook/page_0057_img_00.png",
        "source_pages": [57],
    },
    "tch_hyb_002": {
        "question": "Từ giao diện chính LMS trong ảnh này, nếu muốn chuẩn bị nội dung dạy trước giờ lên lớp thì bạn vào mục nào?",
        "reference_answer": "Mở mục 'Teaching Plan' ở màn hình chính LMS. Đây là điểm vào để tạo và chỉnh sửa kế hoạch dạy trước buổi học.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0042_img_00.png",
        "source_pages": [42],
    },
    "tch_hyb_004": {
        "question": "Trong hộp thoại Create Lesson ở ảnh này, để mời thêm trợ giảng cho buổi học, bạn cần điền vào trường nào?",
        "reference_answer": "Điền ở trường 'Co-teachers' trong Create Lesson. Trường này dùng để thêm trợ giảng, tách biệt với trường Teacher.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0057_img_00.png",
        "source_pages": [57],
    },
    "tch_hyb_006": {
        "question": "Trong màn hình quản lý Unit này, nếu muốn bỏ một chương nhưng vẫn giữ các hoạt động đang có, bạn chọn hướng xử lý nào?",
        "reference_answer": "Chọn phương án chuyển các hoạt động sang Unit khác trước khi xóa Unit hiện tại. Không chọn xóa vĩnh viễn nếu vẫn cần giữ nội dung.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0053_img_01.png",
        "source_pages": [53],
    },
    "tch_hyb_007": {
        "question": "Ở phần Recording Settings trong Create Lesson hiện tại, nếu buổi học bắt buộc ghi hình thì bạn cần chỉnh control nào trước?",
        "reference_answer": "Bật nút gạt (toggle) ghi hình trong mục Recording Settings sang trạng thái ON. Xác nhận trạng thái ON rồi mới Post hoặc Save as draft.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0060_img_00.png",
        "source_pages": [60],
    },
    "tch_hyb_011": {
        "question": "Ở giao diện bảng ghi chú (Small blackboard) này, khi cuộn sang trang bảng đen khác thì bảng ghi chú sẽ ở trạng thái nào?",
        "reference_answer": "Bảng ghi chú giữ vị trí cố định tương đối và di chuyển theo khi bạn cuộn các trang bảng đen. Bạn cũng có thể kéo bảng ghi chú sang vị trí khác bằng chuột.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0212_img_00.png",
        "source_pages": [212],
    },
    "tch_hyb_013": {
        "question": "Trong màn hình mô tả công cụ Browser này, để mở trình duyệt tích hợp bạn bắt đầu bằng control nào?",
        "reference_answer": "Nhấn biểu tượng vali (Toolbox) ở thanh công cụ bên phải, rồi chọn 'Browser'. Đây là đường vào đúng cho trình duyệt tích hợp.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0192_img_00.png",
        "source_pages": [192],
    },
    "tch_hyb_014": {
        "question": "Ở nhóm công cụ này, nếu mục tiêu là mở file có sẵn thay vì phát màn hình máy tính, bạn chọn tool nào?",
        "reference_answer": "Chọn 'Open File' trong Toolbox. Chỉ dùng 'Desktop Sharing' khi cần phát thao tác trực tiếp từ màn hình máy tính.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0159_img_00.png",
        "source_pages": [159, 160],
    },
    "tch_hyb_015": {
        "question": "Trong phần công cụ truyền thông ở trang này, nếu bạn cần gửi trao đổi công khai cho cả lớp theo dạng chat thì nên dùng công cụ nào?",
        "reference_answer": "Dùng 'Live Chat' để gửi nội dung công khai theo luồng chat của lớp. 'Video Gallery' dùng cho bố cục camera, không phải để nhắn tin.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0204_img_00.png",
        "source_pages": [204],
    },
    "tch_hyb_016": {
        "question": "Bạn cần mở Browser nhưng chưa thấy ngay trên thanh công cụ chính của lớp; thao tác tìm đúng là gì?",
        "reference_answer": "Mở biểu tượng vali (Toolbox) ở cạnh phải trước, rồi chọn 'Browser' trong danh sách công cụ. Browser nằm trong Toolbox chứ không ở thanh công cụ chính.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0192_img_00.png",
        "source_pages": [192],
    },
    "tch_hyb_017": {
        "question": "Dấu hiệu nào cho biết bạn đã mở đúng Toolbox để dùng Open File?",
        "reference_answer": "Sau khi nhấn biểu tượng vali, danh sách công cụ xuất hiện và có mục 'Open File'. Khi thấy mục này, bạn đang ở đúng Toolbox.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0159_img_00.png",
        "source_pages": [159],
    },
    "tch_hyb_018": {
        "question": "Ở nhóm tool này, khi cần phát toàn bộ màn hình thao tác thì chọn mục nào thay vì Lưu/Chia sẻ bảng?",
        "reference_answer": "Chọn 'Desktop Sharing' trong Toolbox để phát màn hình thao tác. 'Lưu/Chia sẻ' chỉ dùng để lưu hoặc chia sẻ nội dung bảng đen.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0160_img_00.png",
        "source_pages": [160],
    },
    "tch_hyb_019": {
        "question": "Trong hộp Teacher Desktop Sharing ở ảnh này, nếu chỉ muốn chia sẻ một vùng màn hình thì bạn chọn chế độ nào?",
        "reference_answer": "Chọn chế độ 'Custom Area' trong Teacher Desktop Sharing. Chế độ này chỉ phát vùng bạn khoanh, thay vì toàn bộ Desktop.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0161_img_00.png",
        "source_pages": [161],
    },
    "tch_hyb_020": {
        "question": "Ở giao diện chia sẻ màn hình hiện tại, nếu cần đổi từ một cửa sổ sang cửa sổ khác ngay trong giờ dạy thì thao tác hợp lệ là gì?",
        "reference_answer": "Trong hộp Teacher Desktop Sharing, nhấn 'New Sharing' rồi chọn cửa sổ mới cần phát. Xác nhận nguồn mới để thay thế luồng chia sẻ hiện tại.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0161_img_00.png",
        "source_pages": [161],
    },
    "tch_hyb_021": {
        "question": "Ở phần cài đặt giơ tay của trang này, muốn học viên tự động được lên bảng khi giơ tay thì bạn bật nút nào?",
        "reference_answer": "Bật tùy chọn 'Tự động lên bảng khi giơ tay' trong menu giơ tay ở góc dưới bên phải. Khi bật, học viên giơ tay sẽ được đưa lên bảng tự động.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0158_img_00.png",
        "source_pages": [158],
    },
    "tch_hyb_022": {
        "question": "Từ giao diện lớp học trong ảnh, đường thao tác đúng để bật tự động lên bảng khi giơ tay là gì?",
        "reference_answer": "Nhấn biểu tượng giơ tay ở góc dưới bên phải, rồi bật công tắc tự động lên bảng. Hai bước này áp dụng ngay trong phiên dạy hiện tại.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0158_img_00.png",
        "source_pages": [158],
    },
    "tch_hyb_023": {
        "question": "Khi công tắc tự động lên bảng đang bật ở màn hình này, hệ quả vận hành chính là gì?",
        "reference_answer": "Học viên giơ tay sẽ được đưa lên bảng tự động mà không cần duyệt thủ công từng lần. Vì vậy chỉ nên bật khi lớp cần phản hồi nhanh.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0158_img_00.png",
        "source_pages": [158],
    },
    "tch_hyb_024": {
        "question": "Nếu lớp có nhiều học viên giơ tay liên tục, ở cài đặt này bạn nên làm gì để tránh lên bảng tự động quá nhiều?",
        "reference_answer": "Tắt công tắc tự động lên bảng khi giơ tay. Khi tắt, giáo viên sẽ chọn thủ công học viên nào được lên bảng.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0158_img_00.png",
        "source_pages": [158],
    },
    "tch_hyb_025": {
        "question": "Trong Create Lesson ở ảnh này, dấu hiệu UI nào cho thấy bạn đang ở màn hình phân vai cho buổi học?",
        "reference_answer": "Sự xuất hiện đồng thời các trường 'Student', 'Teacher' và 'Co-teachers' cho thấy đây là màn hình phân vai người tham gia. Từ đây bạn gán đúng vai trò trước khi đăng bài.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0057_img_00.png",
        "source_pages": [57],
    },
    "tch_hyb_026": {
        "question": "Nếu muốn thêm một người hỗ trợ buổi học nhưng không gán họ là giáo viên chính, bạn phải nhập họ vào trường nào?",
        "reference_answer": "Nhập vào trường 'Co-teachers'. Không nhập vào trường 'Teacher' nếu không muốn gán vai trò giáo viên chính.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0057_img_00.png",
        "source_pages": [57],
    },
    "tch_hyb_027": {
        "question": "Trong Create Lesson, bạn đã thêm người hỗ trợ nhưng họ không ghi hình được; cần kiểm tra quy tắc vai trò nào?",
        "reference_answer": "Kiểm tra xem họ được thêm ở trường 'Co-teachers' hay 'Teacher'. Theo handbook, chỉ Teacher đứng lớp mới có quyền record, Co-Teacher thì không.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0057_img_00.png",
        "source_pages": [16, 57],
    },
    "tch_hyb_029": {
        "question": "Nếu màn hình hiện tại đã mở được công cụ VNC, kết luận đúng về nền tảng đang dùng là gì?",
        "reference_answer": "Bạn đang ở nền tảng được hỗ trợ VNC (desktop hoặc laptop). Điện thoại và máy tính bảng không hiển thị hoặc không dùng được công cụ này.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0203_img_00.png",
        "source_pages": [203],
    },
    "tch_hyb_030": {
        "question": "Với cùng tác vụ điều khiển từ xa, khi UI có nút VNC như ảnh này thì nên chọn luồng nào?",
        "reference_answer": "Chọn luồng VNC trực tiếp trên thiết bị hiện tại vì công cụ đã khả dụng trên UI. Trên mobile hoặc tablet sẽ không có tùy chọn này nên phải dùng phương án khác.",
        "screenshot_path": "results/ingest/images/ClassIn-Teacher-Handbook/page_0203_img_00.png",
        "source_pages": [203],
    },
}

REASON_MAP = {
    "anchor_too_generic": "anchor_mismatch",
    "context_type_mismatch": "context_type_mismatch",
    "answer_too_broad": "answer_too_broad",
    "weak_grounding": "weak_ui_gain",
    "text_only_risk": "text_only_risk",
    "duplicate_pattern": "weak_ui_gain",
    "none": "none",
}


def load_v4_records(path: Path):
    recs = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def pages_to_str(pages):
    if isinstance(pages, str):
        return pages
    if isinstance(pages, list):
        return ", ".join(str(x) for x in pages)
    return ""


def main():
    v4_records = load_v4_records(V4_PATH)
    by_id = {r["id"]: r for r in v4_records}

    review_df = pd.read_excel(REVIEW_XLSX, sheet_name="ReviewAll50")
    review_df = review_df.fillna("")

    # Build v5 records in the original v4 order.
    v5_records = []
    change_rows = []

    for rec in v4_records:
        rec_id = rec["id"]
        row = review_df.loc[review_df["id"] == rec_id]
        if row.empty:
            raise ValueError(f"Missing review decision for id={rec_id}")
        rv = row.iloc[0].to_dict()
        decision = str(rv.get("final_decision", "")).strip().lower()
        primary_issue = str(rv.get("primary_issue", "none")).strip().lower()

        old_question = rec["question"]
        old_pages = rec["meta"]["source_pages"]
        old_pdf = rec["meta"]["source_pdf"]

        action = "unchanged"
        new_rec = json.loads(json.dumps(rec, ensure_ascii=False))

        if decision == "keep":
            action = "unchanged"
        elif decision in {"rewrite", "replace"}:
            if rec_id not in UPDATES:
                raise ValueError(f"No update payload found for {rec_id} ({decision})")
            up = UPDATES[rec_id]
            new_rec["question"] = up["question"]
            new_rec["reference_answer"] = up["reference_answer"]
            new_rec["screenshot_path"] = up["screenshot_path"]
            new_rec["meta"]["source_pages"] = up["source_pages"]
            action = "rewritten" if decision == "rewrite" else "replaced"
        else:
            raise ValueError(f"Invalid decision '{decision}' for {rec_id}")

        # Ensure mandatory hybrid fields are preserved.
        new_rec["meta"]["context_type"] = "hybrid_ui"
        new_rec["meta"]["requires_ui"] = True

        v5_records.append(new_rec)

        reason_category = REASON_MAP.get(primary_issue, primary_issue or "none")
        new_pages = new_rec["meta"]["source_pages"]
        new_pdf = new_rec["meta"]["source_pdf"]

        change_rows.append(
            {
                "id": rec_id,
                "action": action,
                "old_final_decision": decision,
                "reason_category": reason_category,
                "old_question": old_question,
                "new_question": new_rec["question"],
                "old_source_pdf": old_pdf,
                "old_source_pages": pages_to_str(old_pages),
                "new_source_pdf": new_pdf,
                "new_source_pages": pages_to_str(new_pages),
                "notes": str(rv.get("review_notes", "")).strip(),
            }
        )

    # Validation
    if len(v5_records) != 50:
        raise ValueError(f"Expected 50 records, got {len(v5_records)}")

    role_counts = Counter(r["meta"]["role"] for r in v5_records)
    if role_counts.get("student", 0) != 20 or role_counts.get("teacher", 0) != 30:
        raise ValueError(f"Role distribution invalid: {role_counts}")

    for r in v5_records:
        if r["meta"].get("context_type") != "hybrid_ui":
            raise ValueError(f"context_type mismatch for {r['id']}")

    # Check screenshot paths exist.
    missing_paths = []
    for r in v5_records:
        p = WORKSPACE / r["screenshot_path"]
        if not p.exists():
            missing_paths.append((r["id"], r["screenshot_path"]))
    if missing_paths:
        msg = "\n".join(f"{rid}: {sp}" for rid, sp in missing_paths[:20])
        raise ValueError(f"Missing screenshot paths:\n{msg}")

    # Write JSONL
    with open(V5_PATH, "w", encoding="utf-8") as f:
        for r in v5_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Write change log
    fieldnames = [
        "id",
        "action",
        "old_final_decision",
        "reason_category",
        "old_question",
        "new_question",
        "old_source_pdf",
        "old_source_pages",
        "new_source_pdf",
        "new_source_pages",
        "notes",
    ]
    with open(CHANGE_LOG_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in change_rows:
            w.writerow(row)

    # Basic duplicate checks for exact question/answer
    q_counts = Counter(r["question"] for r in v5_records)
    a_counts = Counter(r["reference_answer"] for r in v5_records)
    dup_q = sum(1 for _, c in q_counts.items() if c > 1)
    dup_a = sum(1 for _, c in a_counts.items() if c > 1)

    print("Generated:")
    print(V5_PATH)
    print(CHANGE_LOG_PATH)
    print("Counts:")
    print(f"- total={len(v5_records)}")
    print(f"- student={role_counts.get('student', 0)}")
    print(f"- teacher={role_counts.get('teacher', 0)}")
    print(f"- duplicate_question_count={dup_q}")
    print(f"- duplicate_answer_count={dup_a}")
    print("Actions:")
    ac = Counter(r["action"] for r in change_rows)
    print(dict(ac))


if __name__ == "__main__":
    main()

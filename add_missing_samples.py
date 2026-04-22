import json

# Load existing records
with open("dataset/gold_dataset_hybrid_ui_draft.jsonl", encoding="utf-8") as f:
    records = [json.loads(line) for line in f if line.strip()]

print(f"Loaded {len(records)} existing records")

# Additional samples to reach 50 (need 4 more: 1 student, 3 teacher)
additional_samples = [
    {
        "id": "stu_hyb_020",
        "question": "Bạn vừa hoàn thành một buổi học trực tuyến với giáo viên. Bạn muốn xem lại bài giảng này để ôn tập. Bạn sẽ tìm tính năng này ở đâu?",
        "screenshot_path": None,
        "reference_answer": "Sau khi buổi học kết thúc, bạn có thể vào mục 'Phát triển' (Development) hoặc 'Báo cáo học tập' (Learning Report). Bạn sẽ thấy video bài giảng được ghi lại, nhấn vào nó để xem lại. Bạn cũng có thể xem báo cáo chi tiết về hoạt động của mình trong buổi học.",
        "meta": {
            "source_pdf": "ClassIn-Student-Handbook.pdf",
            "source_pages": [37],
            "role": "student",
            "difficulty": "medium",
            "question_type": "navigation",
            "context_type": "hybrid_ui",
            "category": "entry-point",
            "requires_ui": True,
            "reasoning": "Screenshot helps identify which report or video section is visible",
            "review_status": "draft"
        }
    },
    {
        "id": "tch_hyb_028",
        "question": "Bạn muốn tạo bài kiểm tra (Test) để đánh giá học viên. Bạn sẽ bắt đầu từ đâu?",
        "screenshot_path": None,
        "reference_answer": "Trong chương trình học (Course), chọn chương (Unit) mà bạn muốn thêm bài kiểm tra. Nhấn nút 'Tạo bài kiểm tra mới' hoặc 'Create Test'. Một hộp thoại sẽ xuất hiện cho phép bạn cấu hình câu hỏi, thời gian làm bài, và các tùy chọn khác. Sau đó, chọn 'Đăng' (Post) hoặc 'Lưu nháp' (Save as draft).",
        "meta": {
            "source_pdf": "ClassIn-Teacher-Handbook.pdf",
            "source_pages": [65],
            "role": "teacher",
            "difficulty": "medium",
            "question_type": "how_to",
            "context_type": "hybrid_ui",
            "category": "create-modal",
            "requires_ui": True,
            "reasoning": "Modal dialog shows form fields and action buttons",
            "review_status": "draft"
        }
    },
    {
        "id": "tch_hyb_029",
        "question": "Bạn có nhu cầu kiểm tra kỹ thuật của thiết bị (camera, micro, loa) trước khi bắt đầu giảng dạy. Nơi nào trong ClassIn cho phép bạn làm điều này?",
        "screenshot_path": None,
        "reference_answer": "Trước khi vào buổi học, bạn sẽ thấy một màn hình 'Kiểm tra thiết bị' (Check Device). Tại đây, bạn có thể: (1) Bật/tắt camera và kiểm tra hình ảnh, (2) Kiểm tra micro bằng cách nói và nghe lại, (3) Kiểm tra loa. Đảm bảo tất cả thiết bị hoạt động bình thường trước khi vào lớp học thực tế.",
        "meta": {
            "source_pdf": "ClassIn-Teacher-Handbook.pdf",
            "source_pages": [17, 18],
            "role": "teacher",
            "difficulty": "easy",
            "question_type": "navigation",
            "context_type": "hybrid_ui",
            "category": "settings-nav",
            "requires_ui": True,
            "reasoning": "Device check dialog shows visible controls and preview",
            "review_status": "draft"
        }
    },
    {
        "id": "tch_hyb_030",
        "question": "Khi dạy bài, bạn muốn giáo viên khác (Co-Teacher) có thể xem toàn bộ nội dung bạn dạy và hỗ trợ bạn. Bạn có thể thêm Co-Teacher vào buổi học ở đâu?",
        "screenshot_path": None,
        "reference_answer": "Trong cài đặt buổi học (Lesson Settings), tìm mục 'Thêm giáo viên' (Add Teacher) hoặc 'Quản lý giáo viên' (Manage Teachers). Bạn sẽ thấy một danh sách các giáo viên có thể thêm vào buổi học. Chọn nhóm giáo viên khác hoặc nhập thông tin giáo viên khác, sau đó lưu. Co-Teacher sẽ nhận được lời mời để tham gia buổi học.",
        "meta": {
            "source_pdf": "ClassIn-Teacher-Handbook.pdf",
            "source_pages": [35, 36],
            "role": "teacher",
            "difficulty": "hard",
            "question_type": "how_to",
            "context_type": "hybrid_ui",
            "category": "role-state",
            "requires_ui": True,
            "reasoning": "Settings dialog shows teacher management options based on lesson configuration",
            "review_status": "draft"
        }
    }
]

# Append to JSONL
with open("dataset/gold_dataset_hybrid_ui_draft.jsonl", "a", encoding="utf-8") as f:
    for sample in additional_samples:
        f.write(json.dumps(sample, ensure_ascii=False) + "\n")

print(f"Added {len(additional_samples)} samples")
print(f"Total now: {len(records) + len(additional_samples)}")

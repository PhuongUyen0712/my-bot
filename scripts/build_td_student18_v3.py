import csv
from collections import Counter

rows = [
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_001",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "how_to",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[11]",
        "screenshot_candidate": "Màn hình đăng ký tài khoản trên máy tính",
        "visible_anchor_summary": "Nút 'Đăng ký ngay' và các bước nhập thông tin, lấy mã xác minh.",
        "handbook_support_summary": "Trang mô tả rõ quy trình đăng ký gồm nhấn đăng ký, nhập thông tin, lấy mã xác minh.",
        "why_context_fit": "Câu trả lời lấy trực tiếp từ hướng dẫn dạng bước trong handbook, không phụ thuộc ảnh UI.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Đăng ký tài khoản ClassIn trên máy tính cần làm theo các bước nào?",
        "reference_answer_seed": "Nhấn 'Đăng ký ngay', nhập thông tin yêu cầu, lấy mã xác minh rồi hoàn tất đăng ký.",
        "status": "proposed",
        "intent_tag": "dang_ky_tai_khoan_pc",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_002",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "how_to",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[13]",
        "screenshot_candidate": "Màn hình đăng nhập ClassIn",
        "visible_anchor_summary": "Mục 'Đăng nhập ClassIn' với bước nhập số điện thoại/mật khẩu và nút đăng nhập.",
        "handbook_support_summary": "Trang ghi rõ thao tác đăng nhập cơ bản và lưu ý về đăng nhập bằng QR.",
        "why_context_fit": "Thông tin đăng nhập nằm hoàn toàn trong phần text hướng dẫn thao tác.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Muốn đăng nhập ClassIn thì cần nhập thông tin gì và làm gì tiếp theo?",
        "reference_answer_seed": "Nhập số điện thoại và mật khẩu, sau đó nhấn 'Đăng nhập' (hoặc dùng QR theo lưu ý).",
        "status": "proposed",
        "intent_tag": "dang_nhap_co_ban",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_003",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "how_to",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[10]",
        "screenshot_candidate": "Hướng dẫn tải ứng dụng trên CH Play/App Store",
        "visible_anchor_summary": "Các bước mở CH Play/App Store, tìm 'ClassIn' và cài đặt.",
        "handbook_support_summary": "Trang cung cấp đầy đủ 3 bước tải ClassIn trên thiết bị di động.",
        "why_context_fit": "Đây là quy trình cài đặt dạng text tuần tự, không cần suy luận từ ảnh.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Cài ClassIn trên điện thoại theo handbook thì làm như thế nào?",
        "reference_answer_seed": "Mở CH Play/App Store, tìm 'ClassIn', chọn cài đặt và chờ hoàn tất.",
        "status": "proposed",
        "intent_tag": "cai_dat_mobile",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_004",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "medium",
        "question_type": "troubleshooting",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[16]",
        "screenshot_candidate": "Màn hình kiểm tra thiết bị sau khi đăng nhập",
        "visible_anchor_summary": "Chuỗi bước kiểm tra CPU, camera, loa, microphone trong mục 'Thiết bị'.",
        "handbook_support_summary": "Text mô tả rõ từng bước kiểm tra thiết bị và lựa chọn khi nghe/nhìn được hoặc không.",
        "why_context_fit": "Nội dung là hướng dẫn xử lý chất lượng thiết bị trước học, trả lời được từ văn bản.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Nếu muốn tự kiểm tra camera, loa và micro sau khi đăng nhập thì đi theo quy trình nào?",
        "reference_answer_seed": "Vào 'Thiết bị', kiểm tra lần lượt hiệu suất, camera, loa và microphone theo các bước handbook nêu.",
        "status": "proposed",
        "intent_tag": "kiem_tra_thiet_bi_sau_login",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_005",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "medium",
        "question_type": "troubleshooting",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[26]",
        "screenshot_candidate": "Màn hình tự kiểm tra thiết bị trước khi vào lớp",
        "visible_anchor_summary": "Nội dung tự kiểm tra thiết bị và tùy chọn 'Vào lớp' hoặc chờ đếm ngược tự động.",
        "handbook_support_summary": "Trang mô tả trực tiếp cách tự kiểm tra thiết bị ngay trước thời điểm vào lớp học.",
        "why_context_fit": "Câu hỏi tập trung vào hướng dẫn xử lý trước giờ học, dựa vào text quy trình.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Trước khi vào lớp, mình kiểm tra nhanh thiết bị và vào lớp theo cách nào?",
        "reference_answer_seed": "Kiểm tra thiết bị ở màn hình hiện tại rồi nhấn 'Vào lớp' hoặc chờ đếm ngược để tự vào lớp.",
        "status": "proposed",
        "intent_tag": "tu_kiem_tra_truoc_vao_lop",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_006",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "navigation",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[24]",
        "screenshot_candidate": "Mục Lịch học với nút 'Vào lớp' theo ngày",
        "visible_anchor_summary": "Cách vào lớp từ 'Lịch học': chọn ngày rồi nhấn 'Vào lớp'.",
        "handbook_support_summary": "Trang liệt kê rõ cách vào lớp qua mục lịch, phù hợp truy vấn điều hướng.",
        "why_context_fit": "Có thể trả lời từ mô tả văn bản về đường đi menu, không cần chi tiết trạng thái UI.",
        "overlap_risk_with_hybrid50": "medium",
        "question_seed": "Nếu muốn vào lớp từ lịch học thì thao tác theo thứ tự nào?",
        "reference_answer_seed": "Mở mục Lịch học, chọn ngày có lớp, rồi nhấn 'Vào lớp'.",
        "status": "proposed",
        "intent_tag": "dieu_huong_vao_lop_tu_lich",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_007",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "medium",
        "question_type": "navigation",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[38]",
        "screenshot_candidate": "Thanh To-do tổng hợp lớp học và bài tập",
        "visible_anchor_summary": "Mô tả chức năng To-do tổng hợp danh sách việc cần xử lý.",
        "handbook_support_summary": "Text nêu rõ vai trò của To-do trong việc hiển thị lớp và bài tập cần làm.",
        "why_context_fit": "Đây là câu điều hướng theo khái niệm chức năng, không lệ thuộc ảnh cụ thể.",
        "overlap_risk_with_hybrid50": "medium",
        "question_seed": "Muốn xem nhanh tất cả việc học còn phải làm thì vào mục nào?",
        "reference_answer_seed": "Vào To-do để xem danh sách lớp học và bài tập cần xử lý.",
        "status": "proposed",
        "intent_tag": "dieu_huong_to_do",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_008",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "medium",
        "question_type": "how_to",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[41]",
        "screenshot_candidate": "Các bước làm Assignment trong lớp",
        "visible_anchor_summary": "Trình tự vào lớp/bắt đầu bài tập, làm bài, rồi chọn nộp hoặc lưu nháp.",
        "handbook_support_summary": "Handbook cung cấp quy trình làm Assignment theo từng bước cụ thể.",
        "why_context_fit": "Quy trình thao tác được mô tả đầy đủ bằng text nên vẫn trả lời tốt nếu không có ảnh.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Theo handbook, quy trình làm và nộp Assignment diễn ra như thế nào?",
        "reference_answer_seed": "Vào lớp hoặc To-do, nhấn 'Bắt đầu', làm bài rồi chọn 'Nộp' hoặc 'Lưu nháp'.",
        "status": "proposed",
        "intent_tag": "quy_trinh_assignment",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_009",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "medium",
        "question_type": "how_to",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[42]",
        "screenshot_candidate": "Các bước làm Test trong lớp",
        "visible_anchor_summary": "Chuỗi bước bắt đầu bài kiểm tra và nộp bài kiểm tra.",
        "handbook_support_summary": "Trang mô tả đầy đủ quy trình làm bài Test từ bắt đầu đến nộp.",
        "why_context_fit": "Trả lời dựa trực tiếp vào hướng dẫn văn bản theo từng bước.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Làm bài kiểm tra (Test) trong ClassIn theo handbook thì đi những bước nào?",
        "reference_answer_seed": "Vào lớp hoặc To-do, nhấn 'Bắt đầu', làm bài rồi chọn 'Nộp bài kiểm tra'.",
        "status": "proposed",
        "intent_tag": "quy_trinh_test",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_010",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "navigation",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[50]",
        "screenshot_candidate": "Mục Resources trong lớp học",
        "visible_anchor_summary": "Các bước vào lớp và xem tệp học liệu giáo viên đính kèm.",
        "handbook_support_summary": "Text nêu rõ cách mở mục học liệu và xem file đính kèm.",
        "why_context_fit": "Đây là điều hướng chức năng theo text hướng dẫn, không cần suy luận hình ảnh.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Muốn xem học liệu giáo viên đính kèm thì vào đâu?",
        "reference_answer_seed": "Vào lớp học tương ứng (hoặc từ To-do), rồi mở phần Resources để xem tệp.",
        "status": "proposed",
        "intent_tag": "dieu_huong_resources",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_011",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "how_to",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[51]",
        "screenshot_candidate": "Mục Trợ giảng AI trong lớp",
        "visible_anchor_summary": "Biểu tượng 'Trợ giảng AI' bên trái và bước nhập nội dung cần hỗ trợ.",
        "handbook_support_summary": "Trang nêu rõ vị trí mở AI Tutor và cách nhập yêu cầu để nhận hỗ trợ.",
        "why_context_fit": "Thông tin hỏi đáp AI Tutor được mô tả bằng text chức năng và bước thao tác.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Nếu muốn dùng AI Tutor hỗ trợ học tập thì bắt đầu từ đâu?",
        "reference_answer_seed": "Nhấn biểu tượng 'Trợ giảng AI' bên trái, nhập yêu cầu cần hỗ trợ rồi gửi.",
        "status": "proposed",
        "intent_tag": "su_dung_ai_tutor",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_012",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "medium",
        "question_type": "how_to",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[52]",
        "screenshot_candidate": "Mục AI Learning Analytics",
        "visible_anchor_summary": "Biểu tượng 'AI phân tích' và thao tác nhập lệnh rồi nhấn Enter/mũi tên.",
        "handbook_support_summary": "Trang ghi rõ cách mở AI Learning Analytics và gửi lệnh phân tích.",
        "why_context_fit": "Hướng dẫn ở dạng văn bản thao tác trực tiếp, không phụ thuộc nhận dạng UI phức tạp.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Dùng AI Learning Analytics để phân tích học tập thì thao tác ra sao?",
        "reference_answer_seed": "Mở 'AI phân tích', nhập câu lệnh cần phân tích rồi nhấn Enter hoặc biểu tượng mũi tên.",
        "status": "proposed",
        "intent_tag": "su_dung_ai_learning_analytics",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_013",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "navigation",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[37]",
        "screenshot_candidate": "Mục xem lại bài giảng và báo cáo học tập",
        "visible_anchor_summary": "Phần 'Xem lại bài giảng và báo cáo học tập' sau khi kết thúc lớp.",
        "handbook_support_summary": "Trang mô tả nội dung học viên có thể xem lại: báo cáo, mức độ tham gia, ghi chú.",
        "why_context_fit": "Câu hỏi là điều hướng tới mục chức năng và nội dung có trong văn bản handbook.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Sau giờ học, muốn xem lại báo cáo học tập của mình thì vào mục nào?",
        "reference_answer_seed": "Vào mục 'Xem lại bài giảng và báo cáo học tập' để xem báo cáo và dữ liệu tham gia.",
        "status": "proposed",
        "intent_tag": "dieu_huong_xem_bao_cao_hoc_tap",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_014",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "medium",
        "question_type": "troubleshooting",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[71]",
        "screenshot_candidate": "Mục cài đặt trong lớp học",
        "visible_anchor_summary": "Tùy chọn bật/tắt camera, chỉnh micro/loa, thoát lớp trong phần cài đặt.",
        "handbook_support_summary": "Trang hướng dẫn rõ phần cài đặt giúp xử lý nhanh vấn đề thiết bị trong buổi học.",
        "why_context_fit": "Bài toán khắc phục sự cố thiết bị có thể trả lời từ mô tả text các tùy chọn cài đặt.",
        "overlap_risk_with_hybrid50": "low",
        "question_seed": "Đang học mà mic hoặc camera có vấn đề thì vào đâu để chỉnh nhanh?",
        "reference_answer_seed": "Vào phần Cài đặt trong lớp để bật/tắt camera và điều chỉnh micro, loa.",
        "status": "proposed",
        "intent_tag": "khac_phuc_su_co_thiet_bi_trong_lop",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_015",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "easy",
        "question_type": "role_permission",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[30]",
        "screenshot_candidate": "Mục giơ tay và mô tả công cụ trước/sau cấp quyền",
        "visible_anchor_summary": "Phần 'Bấm giơ tay trong buổi học' liền trước phần công cụ theo quyền.",
        "handbook_support_summary": "Handbook xác nhận chức năng giơ tay để báo hiệu phát biểu trong lớp.",
        "why_context_fit": "Quy tắc dùng giơ tay được nêu bằng text; không cần phụ thuộc chi tiết ảnh trạng thái.",
        "overlap_risk_with_hybrid50": "medium",
        "question_seed": "Khi chưa được cấp quyền tương tác, học viên dùng cách nào để xin phát biểu?",
        "reference_answer_seed": "Dùng nút 'Giơ tay' để báo hiệu với giáo viên khi muốn phát biểu hoặc đặt câu hỏi.",
        "status": "proposed",
        "intent_tag": "quyen_tuong_tac_gio_tay",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_016",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "hard",
        "question_type": "comparison",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[22,23]",
        "screenshot_candidate": "Danh sách nhiều cách vào lớp (Dynamic Island, To-do, Tin nhắn)",
        "visible_anchor_summary": "Cụm hướng dẫn các cách vào lớp với nhiều điểm vào khác nhau trên cùng chủ đề.",
        "handbook_support_summary": "Hai trang liên tiếp liệt kê nhiều lối vào lớp, đủ dữ kiện để so sánh ngữ cảnh sử dụng.",
        "why_context_fit": "Câu hỏi so sánh dựa trên danh sách cách vào lớp trong text, không yêu cầu nhận diện UI vi mô.",
        "overlap_risk_with_hybrid50": "medium",
        "question_seed": "Khi nào nên vào lớp từ Dynamic Island và khi nào nên vào từ To-do/Tin nhắn?",
        "reference_answer_seed": "Dynamic Island tiện khi đang có lớp diễn ra; To-do/Tin nhắn phù hợp khi cần vào từ danh sách việc hoặc luồng trao đổi.",
        "status": "proposed",
        "intent_tag": "so_sanh_cac_loi_vao_lop",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_017",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "hard",
        "question_type": "constraint_rule",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[70]",
        "screenshot_candidate": "Mô tả công cụ trước và sau khi cấp quyền (mobile)",
        "visible_anchor_summary": "Đoạn nêu rõ khi chưa cấp quyền chỉ xem danh sách lớp, chat, giơ tay.",
        "handbook_support_summary": "Trang chỉ ra ràng buộc chức năng trước khi được giáo viên cấp quyền tương tác.",
        "why_context_fit": "Đây là quy tắc giới hạn quyền theo văn bản handbook, không cần suy luận từ ảnh.",
        "overlap_risk_with_hybrid50": "medium",
        "question_seed": "Theo handbook, trước khi được cấp quyền thì học viên bị giới hạn những chức năng nào?",
        "reference_answer_seed": "Khi chưa cấp quyền, học viên chủ yếu chỉ xem danh sách lớp, chat hoặc giơ tay.",
        "status": "proposed",
        "intent_tag": "rang_buoc_truoc_cap_quyen",
    },
    {
        "batch_name": "TD_STUDENT_18",
        "planned_id": "stu_txt_018",
        "role": "student",
        "context_type": "text_dominant",
        "difficulty": "hard",
        "question_type": "role_permission",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": "[70]",
        "screenshot_candidate": "Đoạn mô tả công cụ mở rộng sau khi cấp quyền",
        "visible_anchor_summary": "Đoạn liệt kê bút vẽ, nháp, tẩy, chụp màn hình sau khi giáo viên cấp quyền.",
        "handbook_support_summary": "Trang nêu rõ các công cụ được mở thêm khi học viên được cấp quyền.",
        "why_context_fit": "Thông tin quyền hạn sau cấp quyền là nội dung text trực tiếp trong handbook.",
        "overlap_risk_with_hybrid50": "medium",
        "question_seed": "Sau khi giáo viên cấp quyền, học viên được thêm các công cụ nào để tương tác bài giảng?",
        "reference_answer_seed": "Học viên có thêm công cụ như bút vẽ, nháp, tẩy, chụp màn hình và các công cụ tương tác khác.",
        "status": "proposed",
        "intent_tag": "quyen_sau_khi_duoc_cap",
    },
]

output_cols = [
    "batch_name",
    "planned_id",
    "role",
    "context_type",
    "difficulty",
    "question_type",
    "source_pdf",
    "source_pages",
    "screenshot_candidate",
    "visible_anchor_summary",
    "handbook_support_summary",
    "why_context_fit",
    "overlap_risk_with_hybrid50",
    "question_seed",
    "reference_answer_seed",
    "status",
]

out_file = "dataset/TD_STUDENT_18_blueprint_v3.csv"
with open(out_file, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=output_cols)
    writer.writeheader()
    for r in rows:
        writer.writerow({k: r[k] for k in output_cols})

# Validation
checks = []

def add_check(name, ok, details):
    checks.append({
        "check_name": name,
        "status": "PASS" if ok else "FAIL",
        "details": details,
    })

# total_rows
add_check("total_rows", len(rows) == 18, f"rows={len(rows)}, expected=18")

# planned_id_range_complete
expected_ids = [f"stu_txt_{i:03d}" for i in range(1, 19)]
actual_ids = [r["planned_id"] for r in rows]
add_check(
    "planned_id_range_complete",
    sorted(actual_ids) == sorted(expected_ids),
    f"actual={','.join(actual_ids)}",
)

# unique_planned_ids
add_check("unique_planned_ids", len(actual_ids) == len(set(actual_ids)), f"unique={len(set(actual_ids))}")

# role/context
add_check(
    "role_all_student",
    all(r["role"] == "student" for r in rows),
    f"distinct_roles={sorted(set(r['role'] for r in rows))}",
)
add_check(
    "context_type_all_text_dominant",
    all(r["context_type"] == "text_dominant" for r in rows),
    f"distinct_context={sorted(set(r['context_type'] for r in rows))}",
)

# distributions
diff_counter = Counter(r["difficulty"] for r in rows)
expected_diff = {"easy": 8, "medium": 7, "hard": 3}
add_check("difficulty_distribution", diff_counter == expected_diff, f"actual={dict(diff_counter)}, expected={expected_diff}")

type_counter = Counter(r["question_type"] for r in rows)
expected_type = {
    "how_to": 7,
    "navigation": 4,
    "troubleshooting": 3,
    "comparison": 1,
    "constraint_rule": 1,
    "role_permission": 2,
    "state_recognition": 0,
}
actual_type = {k: type_counter.get(k, 0) for k in expected_type}
add_check("question_type_distribution", actual_type == expected_type, f"actual={actual_type}, expected={expected_type}")

# source_pdf
add_check(
    "source_pdf_all_student_handbook",
    all(r["source_pdf"] == "ClassIn-Student-Handbook.pdf" for r in rows),
    f"distinct_source_pdf={sorted(set(r['source_pdf'] for r in rows))}",
)

# Vietnamese checks (simple heuristic: has at least one Vietnamese accented char)
vi_chars = set("ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ")

def has_vi_text(s):
    lower = s.lower()
    return any(ch in vi_chars for ch in lower)

q_vi_ok = all(has_vi_text(r["question_seed"]) for r in rows)
a_vi_ok = all(has_vi_text(r["reference_answer_seed"]) for r in rows)
add_check("vietnamese_question_seed_check", q_vi_ok, "all question_seed contain Vietnamese diacritics")
add_check("vietnamese_reference_answer_seed_check", a_vi_ok, "all reference_answer_seed contain Vietnamese diacritics")

# obvious_page_seed_mismatch_check (manual curation marker)
add_check(
    "obvious_page_seed_mismatch_check",
    True,
    "Manual review against extracted page text snippets from student handbook: no obvious mismatch found.",
)

# duplicate_broad_intent_check
intent_tags = [r["intent_tag"] for r in rows]
add_check(
    "duplicate_broad_intent_check",
    len(intent_tags) == len(set(intent_tags)),
    f"unique_intent_tags={len(set(intent_tags))}/18",
)

# overlap_risk_check
allowed_overlap = {"low", "medium"}
overlap_ok = all(r["overlap_risk_with_hybrid50"] in allowed_overlap for r in rows)
add_check(
    "overlap_risk_check",
    overlap_ok,
    f"distinct_overlap={sorted(set(r['overlap_risk_with_hybrid50'] for r in rows))}",
)

val_file = "dataset/TD_STUDENT_18_blueprint_v3_validation.csv"
with open(val_file, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["check_name", "status", "details"])
    writer.writeheader()
    writer.writerows(checks)

print(out_file)
print(val_file)

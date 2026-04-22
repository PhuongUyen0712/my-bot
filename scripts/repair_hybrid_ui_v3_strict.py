from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

BLUEPRINT_PATH = Path("dataset/hybrid_ui_blueprint.csv")
V2_PATH = Path("dataset/gold_dataset_hybrid_ui_draft_v2.jsonl")
V2_VALIDATION_PATH = Path("dataset/hybrid_ui_validation_report_v2_actual.csv")
PROBLEMATIC_PATH = Path("dataset/hybrid_ui_problematic_slots_v2.csv")
V3_PATH = Path("dataset/gold_dataset_hybrid_ui_draft_v3.jsonl")
FAILURES_PATH = Path("dataset/hybrid_ui_generation_failures_v3.csv")
V3_VALIDATION_PATH = Path("dataset/hybrid_ui_validation_report_v3.csv")

IMG_ROOT = Path("results/ingest/images")

ALLOWED_QT = {
    "how_to",
    "navigation",
    "troubleshooting",
    "comparison",
    "constraint_rule",
    "role_permission",
    "state_recognition",
}

UI_CUES = [
    "giao diện",
    "màn hình",
    "thanh",
    "hộp thoại",
    "nút",
    "toolbox",
    "sidebar",
    "trạng thái",
    "lớp học",
]

VISION_ONLY_CUES = [
    "màu",
    "icon nào",
    "biểu tượng nào",
    "đây là màn hình gì",
    "teacher hay student",
]

GENERIC_Q_PATTERNS = [
    r"^ở giao diện hiện tại, với mục .+",
    r"^trong giao diện hiện tại, ở nhóm tính năng .+",
]

GENERIC_A_PATTERNS = [
    r"xác định đúng khu vực điều khiển đang hiển thị",
    r"thực hiện thao tác ngay tại khu vực điều khiển đang hiển thị",
]


@dataclass
class BlueprintRow:
    slot_id: str
    role: str
    category: str
    difficulty: str
    question_type: str
    source_pdf: str
    reasoning: str


def read_blueprint() -> Dict[str, BlueprintRow]:
    out: Dict[str, BlueprintRow] = {}
    with BLUEPRINT_PATH.open("r", encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        for r in rd:
            out[r["slot_id"]] = BlueprintRow(
                slot_id=r["slot_id"],
                role=r["role"],
                category=r["category"],
                difficulty=r["difficulty"],
                question_type=r["question_type"],
                source_pdf=r["source_pdf"],
                reasoning=r.get("reasoning", ""),
            )
    return out


def read_jsonl(path: Path) -> List[dict]:
    rows: List[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: List[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def as_rel(path_str: str) -> str:
    return path_str.replace("\\", "/")


def page_from_screenshot(path_str: str) -> int | None:
    m = re.search(r"page_(\d+)_img_\d+\.(png|jpg|jpeg)$", path_str.replace("\\", "/"), flags=re.IGNORECASE)
    if not m:
        return None
    return int(m.group(1))


def get_existing_image_map() -> Dict[str, Dict[int, List[str]]]:
    out: Dict[str, Dict[int, List[str]]] = {
        "ClassIn-Student-Handbook.pdf": defaultdict(list),
        "ClassIn-Teacher-Handbook.pdf": defaultdict(list),
    }
    folder_map = {
        "ClassIn-Student-Handbook.pdf": IMG_ROOT / "ClassIn-Student-Handbook",
        "ClassIn-Teacher-Handbook.pdf": IMG_ROOT / "ClassIn-Teacher-Handbook",
    }
    for pdf, folder in folder_map.items():
        if not folder.exists():
            continue
        for p in sorted(folder.glob("page_*_img_*.png")):
            m = re.search(r"page_(\d+)_img_\d+\.png$", p.name)
            if not m:
                continue
            pg = int(m.group(1))
            out[pdf][pg].append(as_rel(str(p)))
    return out


def has_any_ui_cue(text: str) -> bool:
    low = text.lower()
    return any(k in low for k in UI_CUES)


def is_too_vision_only(text: str) -> bool:
    low = text.lower()
    return any(k in low for k in VISION_ONLY_CUES)


def is_generic_question(text: str) -> bool:
    low = text.lower().strip()
    return any(re.search(p, low) for p in GENERIC_Q_PATTERNS)


def is_generic_answer(text: str) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in GENERIC_A_PATTERNS)


def side_mismatch_sidebar(record: dict) -> bool:
    m = record.get("meta", {})
    if m.get("category") != "sidebar-feature":
        return False
    q = (record.get("question") or "").lower()
    a = (record.get("reference_answer") or "").lower()
    # Handbook evidence extracted from student p51-52: left side
    if "bên phải" in q or "bên phải" in a:
        return True
    return False


def category_grounding_ok(meta: dict) -> bool:
    cat = meta.get("category")
    pdf = meta.get("source_pdf")
    pages = meta.get("source_pages") or []
    if not isinstance(pages, list) or not pages:
        return False
    pset = set(int(x) for x in pages)

    # Expected grounding windows from handbook evidence
    if cat == "sidebar-feature" and pdf == "ClassIn-Student-Handbook.pdf":
        return bool(pset & {51, 52})
    if cat == "toolbox" and pdf == "ClassIn-Teacher-Handbook.pdf":
        return bool(pset & {159, 160, 161, 192, 198, 199, 200, 204, 205, 206, 212})
    if cat == "settings-modes" and pdf == "ClassIn-Teacher-Handbook.pdf":
        return bool(pset & {158, 160, 161})
    if cat == "platform-limit" and pdf == "ClassIn-Teacher-Handbook.pdf":
        return bool(pset & {200, 203, 206})
    if cat == "create-modal" and pdf == "ClassIn-Teacher-Handbook.pdf":
        return bool(pset & {52, 53, 57, 60, 64})
    if cat == "role-state" and pdf == "ClassIn-Teacher-Handbook.pdf":
        return bool(pset & {14, 15, 16})
    if cat == "entry-point" and pdf == "ClassIn-Student-Handbook.pdf":
        return bool(pset & {22, 23, 24, 38, 39, 65, 66, 67, 68, 69})
    if cat == "state-toolbar" and pdf == "ClassIn-Student-Handbook.pdf":
        return bool(pset & {30, 31, 32, 33, 34, 35, 36, 70})
    if cat == "settings-nav" and pdf == "ClassIn-Student-Handbook.pdf":
        return bool(pset & {55, 56, 57, 58, 78})

    return True


def infer_severity(reasons: List[str]) -> str:
    high_keys = {
        "empty_screenshot_path",
        "missing_screenshot_file",
        "duplicate_question",
        "duplicate_reference_answer",
        "generic_question",
        "generic_answer",
        "blueprint_mismatch",
        "sidebar_left_right_mismatch",
    }
    if any(r in high_keys for r in reasons):
        return "high"
    return "medium"


def choose_screenshot(source_pdf: str, source_pages: List[int], image_map: Dict[str, Dict[int, List[str]]]) -> str | None:
    for pg in source_pages:
        cand = image_map.get(source_pdf, {}).get(int(pg), [])
        if cand:
            return cand[0]
    # fallback to any page in same PDF
    by_page = image_map.get(source_pdf, {})
    for pg in sorted(by_page.keys()):
        if by_page[pg]:
            return by_page[pg][0]
    return None


def template_for(slot_id: str, bp: BlueprintRow) -> Tuple[str, str, List[int]] | None:
    # Student
    templates: Dict[str, Tuple[str, str, List[int]]] = {
        "stu_hyb_002": (
            "Ở màn hình hiện tại, nếu bạn muốn xem danh sách việc cần làm trước hạn nộp, nên vào To-do theo cách nào?",
            "Mở mục To-do từ thanh điều hướng của giao diện chính. Trong To-do, chọn đúng hoạt động và bấm vào hành động tương ứng (ví dụ vào lớp hoặc bắt đầu bài).",
            [38, 39],
        ),
        "stu_hyb_003": (
            "Nếu bạn đang ở giao diện có nhiều lối vào học tập (Lớp học, To-do, AI), đường nào phù hợp nhất để vào đúng buổi học đã lên lịch?",
            "Ưu tiên vào từ Lớp học hoặc To-do để bám đúng lịch và trạng thái bài. Sau khi vào lớp đúng ngữ cảnh, mới dùng AI cho phần hỗ trợ học tập.",
            [22, 23, 24],
        ),
        "stu_hyb_004": (
            "Ở giao diện chính hiện tại, nếu mục tiêu là vào đúng lớp sắp học thay vì vào cài đặt, bạn nên đi theo lối nào?",
            "Ưu tiên vào từ mục Lớp học/To-do đang hiển thị trên màn hình chính để vào đúng buổi học. Không đi qua nhánh cài đặt khi mục tiêu là vào lớp ngay.",
            [22, 23],
        ),
        "stu_hyb_005": (
            "Với giao diện mobile hiện tại, khi cần vào lớp đang đến giờ học, bạn nên đi theo nhánh nào để vào nhanh và đúng lớp?",
            "Trên mobile, vào từ mục Lớp học hoặc Lịch đang hiển thị trên thanh điều hướng. Chọn đúng lớp theo thời gian, rồi bấm vào hành động vào lớp ở thẻ lớp đó.",
            [65, 66, 67],
        ),
        "stu_hyb_006": (
            "Ở màn hình chính hiện tại có nhiều lối vào lớp, khi cần vào buổi học đang đến giờ thì bạn chọn lối nào để giảm nhầm lớp?",
            "Chọn lối vào từ thẻ lớp hoặc lịch ngay trên giao diện chính để bám đúng lớp và đúng thời điểm. Sau đó xác nhận vào lớp từ chính thẻ lớp đó.",
            [24, 39],
        ),
        "stu_hyb_009": (
            "Ở thanh công cụ lớp học hiện tại, nếu giáo viên yêu cầu học viên nhấp vào nội dung trên bảng thì nên dùng công cụ nào?",
            "Dùng công cụ Nhấp (Click Tool) trên thanh công cụ. Công cụ này chỉ dùng được khi trạng thái quyền hiện tại cho phép học viên tương tác.",
            [31, 32],
        ),
        "stu_hyb_007": (
            "Ở trạng thái hiện tại của lớp học, làm sao nhận biết thanh công cụ của học viên đã được mở rộng quyền tương tác hay chưa?",
            "Quan sát thanh công cụ: nếu xuất hiện thêm các công cụ tương tác nâng cao thì bạn đã được cấp quyền. Nếu chỉ còn nhóm cơ bản, bạn vẫn ở trạng thái quyền hạn chế.",
            [70],
        ),
        "stu_hyb_012": (
            "Ở thanh công cụ lớp học hiện tại, nếu bạn muốn gửi tin nhắn theo đúng ngữ cảnh bài đang hiển thị thì mở công cụ nào?",
            "Mở công cụ Chat từ thanh công cụ của lớp học. Soạn nội dung theo ngữ cảnh hiện tại rồi gửi vào đúng kênh hiển thị trong hộp chat.",
            [34],
        ),
        "stu_hyb_013": (
            "Bạn không thấy công cụ mong muốn trong thanh công cụ học viên ở màn hình này, bước kiểm tra ưu tiên là gì?",
            "Trước hết xác nhận bạn đang ở đúng giao diện lớp học trực tiếp. Sau đó kiểm tra trạng thái quyền hiện tại của học viên vì một số công cụ chỉ hiện khi đã được cấp quyền.",
            [70],
        ),
        "stu_hyb_014": (
            "Trong cùng lớp học, khi giao diện chuyển trạng thái quyền, dấu hiệu nào trên thanh công cụ cho thấy bạn có thể tương tác nhiều hơn?",
            "Dấu hiệu là số lượng công cụ tương tác tăng lên ngay trên thanh công cụ đang mở. Từ đó bạn chọn đúng công cụ theo nhiệm vụ giáo viên yêu cầu.",
            [70],
        ),
        "stu_hyb_015": (
            "Ở màn hình lớp học hiện tại, nếu cần hỏi nhanh AI Tutor thì bạn mở mục nào ở phía bên trái?",
            "Nhấn biểu tượng Trợ giảng AI ở phía bên trái màn hình. Sau đó nhập câu hỏi theo nội dung bài đang học để nhận hỗ trợ trực tiếp.",
            [51],
        ),
        "stu_hyb_016": (
            "Bạn muốn xem phân tích tiến độ bằng AI Learning Analytics, ở giao diện này nên mở mục nào phía bên trái?",
            "Mở biểu tượng AI phân tích ở phía bên trái màn hình trong lớp học. Từ đó nhập yêu cầu để nhận phần phân tích tiến độ học tập.",
            [52],
        ),
        "stu_hyb_017": (
            "Trong thanh bên trái, làm sao phân biệt khi nào dùng AI Tutor và khi nào dùng AI Learning Analytics?",
            "Dùng AI Tutor khi cần hỏi đáp theo bài đang học. Dùng AI Learning Analytics khi cần xem phân tích tiến độ và điểm cần cải thiện.",
            [51, 52],
        ),
        "stu_hyb_018": (
            "Nếu mục tiêu là ôn tập theo lộ trình ở màn hình hiện tại, trong hai mục AI bên trái bạn nên đi theo thứ tự nào?",
            "Bắt đầu bằng AI Learning Analytics để xác định phần yếu. Sau đó chuyển sang AI Tutor để hỏi sâu từng phần cần ôn ngay trong cùng lớp học.",
            [51, 52],
        ),
        "stu_hyb_019": (
            "Từ giao diện hiện tại, bạn muốn vào phần cài đặt hệ thống của học viên để chỉnh tùy chọn ứng dụng, đường đi ngắn nhất là gì?",
            "Mở khu vực tài khoản/cài đặt từ màn hình hiện tại, rồi vào mục cài đặt hệ thống tương ứng. Chọn đúng nhóm cài đặt đang hiển thị để tránh vào nhầm mục lớp học.",
            [57, 58],
        ),
        "stu_hyb_020": (
            "Nếu cần vào phần cài đặt cá nhân trên thiết bị di động, bạn nên bắt đầu từ vị trí nào của giao diện mobile?",
            "Từ giao diện mobile, mở khu vực tài khoản trước rồi chọn Cài đặt. Sau đó chọn đúng mục cần chỉnh trong danh sách cài đặt cá nhân.",
            [78],
        ),
        # Teacher create-modal / role-state / toolbox / settings / platform
        "tch_hyb_001": (
            "Trong hộp thoại Create Lesson hiện tại, khi chưa muốn công bố ngay, bạn nên chọn hành động nào?",
            "Chọn Save as draft để lưu nháp buổi học. Chỉ chọn Post khi đã hoàn tất nội dung và muốn học viên thấy ngay.",
            [57, 64],
        ),
        "tch_hyb_004": (
            "Trong hộp thoại Create Lesson hiện tại, bạn cần kiểm tra trường thông tin nào trước khi chuyển sang bước đăng/lưu nháp?",
            "Kiểm tra các trường bắt buộc của Create Lesson ngay trong hộp thoại hiện tại, rồi mới đi tiếp tới bước Post hoặc Save as draft.",
            [57],
        ),
        "tch_hyb_005": (
            "Ở giao diện Create Unit hiện tại, bạn nên nhập và xác nhận thông tin nào để tạo chương đúng cấu trúc?",
            "Nhập tên chương trong hộp thoại Create Unit, kiểm tra lại thông tin hiển thị, rồi xác nhận tạo chương để tiếp tục thêm hoạt động học tập.",
            [52],
        ),
        "tch_hyb_006": (
            "Trong màn hình quản lý chương hiện tại, nếu số lượng Unit đã chạm giới hạn thì bạn cần xử lý ra sao?",
            "Mỗi lớp chỉ tạo tối đa 100 Unit theo handbook. Khi chạm giới hạn, cần sắp xếp lại chương hiện có hoặc tách sang cấu trúc lớp/chương trình khác.",
            [53],
        ),
        "tch_hyb_007": (
            "Trong giao diện Recording Settings của Create Lesson hiện tại, bạn nên kiểm tra những mục nào trước khi quyết định Post hay Save as draft?",
            "Kiểm tra cấu hình ghi của buổi học trong Recording Settings, xác nhận đúng nhu cầu lớp, rồi mới chọn Post hoặc Save as draft ở bước cuối.",
            [60, 64],
        ),
        "tch_hyb_008": (
            "Ở bước cuối của hộp thoại Create Lesson hiện tại, nếu cần chỉnh lại thời gian thì thao tác nào an toàn hơn để không công bố sai lịch?",
            "Lưu bằng Save as draft để giữ toàn bộ cấu hình hiện có. Sửa xong lịch và nội dung rồi mới Post.",
            [64],
        ),
        "tch_hyb_009": (
            "Tại toolbox hiện tại, muốn mở tài liệu từ máy để dạy ngay thì nên chọn công cụ nào?",
            "Chọn Open File trong Toolbox ở cạnh phải. Sau đó chọn tệp cần mở để hiển thị vào phiên dạy hiện tại.",
            [159],
        ),
        "tch_hyb_010": (
            "Nếu cần chia sẻ trực tiếp màn hình dạy học từ giao diện lớp hiện tại, bạn mở công cụ nào trong toolbox?",
            "Mở Desktop Sharing từ Toolbox. Trong hộp chia sẻ hiện ra, chọn nguồn màn hình phù hợp rồi bắt đầu chia sẻ.",
            [160, 161],
        ),
        "tch_hyb_011": (
            "Bạn muốn lưu nhanh nội dung bảng đen sau khi giảng xong ở màn hình này, nên dùng thao tác nào trong nhóm công cụ bảng?",
            "Dùng thao tác lưu bảng đen theo mục Lưu bảng trong nhóm công cụ bảng, rồi xác nhận nơi lưu để dùng lại ở buổi sau.",
            [212],
        ),
        "tch_hyb_012": (
            "Khi cần bật nguồn hình từ camera phụ ngay trong buổi học, ở Toolbox bạn chọn gì?",
            "Chọn Secondary Camera trong Toolbox, sau đó xác nhận nguồn camera phụ để hiển thị đúng nội dung muốn chiếu.",
            [199],
        ),
        "tch_hyb_013": (
            "Ở giao diện lớp học này, nếu cần rà nhanh danh sách công cụ nâng cao, bạn mở khu vực nào trước?",
            "Mở Vali công cụ (Toolbox) ở phía bên tay phải, rồi chọn đúng công cụ theo mục tiêu của hoạt động đang diễn ra.",
            [192, 198],
        ),
        "tch_hyb_014": (
            "Trong tình huống cần cho học viên xem màn hình giáo viên, nên chọn Desktop Sharing hay VNC?",
            "Ưu tiên Desktop Sharing khi mục tiêu là phát màn hình giáo viên. VNC phù hợp cho kịch bản điều khiển máy VNC server theo cấu hình riêng.",
            [160, 200],
        ),
        "tch_hyb_015": (
            "Nếu cần ghép và theo dõi nhiều luồng video cùng lúc trong lớp, bạn nên dùng công cụ nào từ Toolbox?",
            "Dùng Video Gallery trong Toolbox để mở chế độ tổ hợp camera. Chọn bố cục hiển thị theo nhu cầu theo dõi của buổi học.",
            [204, 205],
        ),
        "tch_hyb_016": (
            "Bạn không thấy Desktop Sharing trong giao diện hiện tại, bước xác minh đúng nhất là gì?",
            "Xác nhận đã mở đúng Toolbox ở phiên dạy hiện tại. Nếu vẫn không thấy, kiểm tra lại trạng thái công cụ trong giao diện lớp trước khi tiếp tục.",
            [160, 192],
        ),
        "tch_hyb_017": (
            "Ở màn hình lớp học hiện tại, làm sao nhận biết bạn đã mở đúng đường vào nhóm công cụ ở bên phải?",
            "Quan sát Vali công cụ (Toolbox) ở phía bên tay phải; khi mở đúng, danh sách công cụ sẽ xuất hiện để bạn chọn ngay theo tác vụ.",
            [192, 198],
        ),
        "tch_hyb_018": (
            "Ở toolbox hiện tại, khi cần chọn giữa Open File và Desktop Sharing, bạn nên dựa vào dấu hiệu nào trên UI?",
            "Nếu cần mở tệp sẵn có thì chọn Open File; nếu cần phát toàn bộ màn hình thao tác thì chọn Desktop Sharing. Dùng đúng công cụ theo mục tiêu ngay trên UI hiện tại.",
            [159, 160],
        ),
        "tch_hyb_019": (
            "Khi Desktop Sharing đã bắt đầu, bạn theo dõi trạng thái chia sẻ ở đâu để tránh chia nhầm nội dung?",
            "Theo dõi vùng điều khiển chia sẻ trong giao diện lớp học, kiểm tra nguồn đang phát rồi mới tiếp tục thao tác khác.",
            [161],
        ),
        "tch_hyb_020": (
            "Ở giao diện chia sẻ màn hình hiện tại, nếu cần đổi từ một cửa sổ sang cửa sổ khác ngay trong giờ dạy thì thao tác hợp lệ là gì?",
            "Mở lại điều khiển Desktop Sharing, chọn lại nguồn/cửa sổ cần phát, rồi xác nhận để cập nhật luồng chia sẻ.",
            [161],
        ),
        "tch_hyb_021": (
            "Trong trạng thái Focus Mode, khi cần quay lại thao tác đầy đủ công cụ lớp học, bạn xử lý thế nào?",
            "Tắt Focus Mode trong phần điều khiển hiện tại, sau đó quay lại giao diện lớp để truy cập lại đầy đủ công cụ cần dùng.",
            [158],
        ),
        "tch_hyb_022": (
            "Từ giao diện cài đặt hiện tại, đường bật Focus Mode ngắn nhất cho phiên dạy là gì?",
            "Mở phần điều khiển lớp học, vào mục Focus Mode và bật trực tiếp cho phiên đang dạy.",
            [158],
        ),
        "tch_hyb_023": (
            "Trong giao diện Focus Mode hiện tại, khi nào nên giữ và khi nào nên tắt để dùng thêm công cụ trình chiếu/chia sẻ?",
            "Giữ Focus Mode khi muốn học viên tập trung vào một nội dung chính. Tắt Focus Mode khi cần truy cập thêm công cụ chia sẻ hoặc thao tác mở rộng.",
            [158, 160],
        ),
        "tch_hyb_024": (
            "Ở trạng thái Focus Mode hiện tại, nếu buổi học cần vừa tập trung nội dung vừa thao tác nhiều công cụ thì ràng buộc chính là gì?",
            "Focus Mode ưu tiên vùng hiển thị tập trung nên giảm khả năng truy cập nhanh một số khu vực công cụ. Khi cần thao tác rộng, tắt Focus Mode trước.",
            [158],
        ),
        "tch_hyb_025": (
            "Ở giao diện quản trị lớp hiện tại, dấu hiệu nào cho thấy bạn đang ở quyền quản lý cao hơn trong lớp?",
            "Nếu thấy đầy đủ mục quản trị/thiết lập lớp theo handbook, bạn đang ở quyền cao hơn so với vai trò chỉ đứng lớp. Dựa vào các mục đang mở trên UI để xác nhận vai trò.",
            [14, 15, 16],
        ),
        "tch_hyb_026": (
            "Trong cùng lớp học, làm sao phân biệt nhanh quyền Co-Teacher và quyền Teacher từ giao diện hiện tại?",
            "Đối chiếu nhóm chức năng đang mở được trên UI với mô tả vai trò trong handbook. Quyền có phạm vi thiết lập rộng hơn sẽ tương ứng vai trò cao hơn.",
            [14, 15, 16],
        ),
        "tch_hyb_027": (
            "Nếu bạn không thực hiện được thao tác ghi hình của phiên dạy ở màn hình hiện tại, nên kiểm tra yếu tố vai trò nào trước?",
            "Kiểm tra vai trò đang áp dụng cho phiên học theo handbook trước khi xử lý kỹ thuật. Một số thao tác chỉ khả dụng khi đúng vai trò trong buổi học.",
            [16],
        ),
        "tch_hyb_028": (
            "Ở giao diện công cụ VNC hiện tại, trước khi thao tác bạn cần xác nhận điều kiện nền tảng nào từ handbook?",
            "Xác nhận thiết bị đang dùng có hỗ trợ VNC. Handbook nêu rõ điện thoại và máy tính bảng không có tính năng VNC.",
            [203],
        ),
        "tch_hyb_029": (
            "Nếu ở giao diện hiện tại tính năng VNC không xuất hiện, cách chẩn đoán đúng theo handbook là gì?",
            "Đầu tiên kiểm tra loại thiết bị. Nếu là điện thoại hoặc máy tính bảng thì đây là giới hạn nền tảng; cần chuyển sang thiết bị hỗ trợ để dùng VNC.",
            [203],
        ),
        "tch_hyb_030": (
            "Khi so sánh cùng một tác vụ điều khiển từ xa giữa desktop và mobile, vì sao bạn phải đọc trạng thái UI hiện tại trước khi chọn thao tác?",
            "Vì hỗ trợ tính năng khác nhau theo nền tảng. Trên mobile có thể không có VNC, nên cần dựa vào UI hiện tại để chọn đúng luồng thao tác được hỗ trợ.",
            [203],
        ),
    }

    return templates.get(slot_id)


def validate_dataset(rows: List[dict], blueprint: Dict[str, BlueprintRow], image_map: Dict[str, Dict[int, List[str]]]) -> Tuple[List[dict], dict, set, set]:
    q_counts = Counter((r.get("question") or "").strip() for r in rows)
    a_counts = Counter((r.get("reference_answer") or "").strip() for r in rows)

    report: List[dict] = []
    problematic_ids: set = set()

    summary = {
        "total_rows": len(rows),
        "non_empty_screenshot_path": 0,
        "existing_screenshot_file": 0,
        "exact_duplicate_question_count": 0,
        "exact_duplicate_answer_count": 0,
        "generic_placeholder_count": 0,
        "suspicious_grounding_count": 0,
        "too_text_only_count": 0,
        "too_vision_only_count": 0,
        "blueprint_mismatch_count": 0,
    }

    for r in rows:
        rid = r.get("id", "")
        bp = blueprint.get(rid)
        m = r.get("meta", {})
        q = (r.get("question") or "").strip()
        a = (r.get("reference_answer") or "").strip()
        shot = (r.get("screenshot_path") or "").strip()

        reasons: List[str] = []

        # 1) screenshot checks
        empty_shot = shot == ""
        if empty_shot:
            reasons.append("empty_screenshot_path")
        else:
            summary["non_empty_screenshot_path"] += 1
            if Path(shot).exists():
                summary["existing_screenshot_file"] += 1
            else:
                reasons.append("missing_screenshot_file")

        # 2) duplicates exact
        if q and q_counts[q] > 1:
            reasons.append("duplicate_question")
        if a and a_counts[a] > 1:
            reasons.append("duplicate_reference_answer")

        # 3) generic patterns
        gq = is_generic_question(q)
        ga = is_generic_answer(a)
        if gq:
            reasons.append("generic_question")
        if ga:
            reasons.append("generic_answer")

        # 4) grounding
        grounding_ok = category_grounding_ok(m)
        if not grounding_ok:
            reasons.append("suspicious_grounding")

        # screenshot page should be one of source pages if available
        if shot and m.get("source_pages"):
            pshot = page_from_screenshot(shot)
            if pshot is not None:
                pages = set(int(x) for x in m.get("source_pages", []))
                if pshot not in pages:
                    reasons.append("screenshot_page_not_in_source_pages")

        # 5) too text / too vision
        too_text = not has_any_ui_cue(q)
        too_vision = is_too_vision_only(q)
        if too_text:
            reasons.append("too_text_only")
        if too_vision:
            reasons.append("too_vision_only")

        # 6) blueprint mismatch
        mismatch = False
        if bp is None:
            mismatch = True
        else:
            if m.get("role") != bp.role:
                mismatch = True
            if m.get("category") != bp.category:
                mismatch = True
            if m.get("difficulty") != bp.difficulty:
                mismatch = True
            if m.get("question_type") != bp.question_type:
                mismatch = True
            if m.get("source_pdf") != bp.source_pdf:
                mismatch = True
            if m.get("question_type") not in ALLOWED_QT:
                mismatch = True
        if mismatch:
            reasons.append("blueprint_mismatch")

        # 7) known factual correction: sidebar left/right
        if side_mismatch_sidebar(r):
            reasons.append("sidebar_left_right_mismatch")

        problematic = len(reasons) > 0

        if problematic:
            problematic_ids.add(rid)

        summary["exact_duplicate_question_count"] += int("duplicate_question" in reasons)
        summary["exact_duplicate_answer_count"] += int("duplicate_reference_answer" in reasons)
        summary["generic_placeholder_count"] += int(gq or ga)
        summary["suspicious_grounding_count"] += int(("suspicious_grounding" in reasons) or ("screenshot_page_not_in_source_pages" in reasons) or ("sidebar_left_right_mismatch" in reasons))
        summary["too_text_only_count"] += int(too_text)
        summary["too_vision_only_count"] += int(too_vision)
        summary["blueprint_mismatch_count"] += int(mismatch)

        report.append(
            {
                "id": rid,
                "problematic": "1" if problematic else "0",
                "reasons": "|".join(sorted(set(reasons))),
                "empty_screenshot_path": "1" if empty_shot else "0",
                "screenshot_path_exists_on_disk": "1" if (shot and Path(shot).exists()) else "0",
                "duplicate_question": "1" if "duplicate_question" in reasons else "0",
                "duplicate_reference_answer": "1" if "duplicate_reference_answer" in reasons else "0",
                "generic_question": "1" if gq else "0",
                "generic_answer": "1" if ga else "0",
                "suspicious_grounding": "1" if "suspicious_grounding" in reasons else "0",
                "too_text_only": "1" if too_text else "0",
                "too_vision_only": "1" if too_vision else "0",
                "blueprint_mismatch": "1" if mismatch else "0",
                "sidebar_left_right_mismatch": "1" if "sidebar_left_right_mismatch" in reasons else "0",
                "role_v2": m.get("role", ""),
                "category_v2": m.get("category", ""),
                "difficulty_v2": m.get("difficulty", ""),
                "question_type_v2": m.get("question_type", ""),
                "source_pdf_v2": m.get("source_pdf", ""),
                "source_pages_v2": json.dumps(m.get("source_pages", []), ensure_ascii=False),
                "screenshot_path_v2": shot,
            }
        )

    return report, summary, problematic_ids, set(k for k, c in q_counts.items() if k and c > 1)


def write_csv(path: Path, rows: List[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        if not rows:
            return
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    blueprint = read_blueprint()
    rows_v2 = read_jsonl(V2_PATH)
    image_map = get_existing_image_map()

    # PHASE 1 - validate actual v2
    report_v2, sum_v2, problematic_ids, _dupq = validate_dataset(rows_v2, blueprint, image_map)
    write_csv(V2_VALIDATION_PATH, report_v2)

    print("=== VALIDATION ON ACTUAL V2 ===")
    print(f"total rows: {sum_v2['total_rows']}")
    print(f"non-empty screenshot_path count: {sum_v2['non_empty_screenshot_path']}")
    print(f"existing screenshot file count: {sum_v2['existing_screenshot_file']}")
    print(f"exact duplicate question count: {sum_v2['exact_duplicate_question_count']}")
    print(f"exact duplicate answer count: {sum_v2['exact_duplicate_answer_count']}")
    print(f"generic placeholder count: {sum_v2['generic_placeholder_count']}")
    print(f"suspicious grounding count: {sum_v2['suspicious_grounding_count']}")
    print(f"too-text-only count: {sum_v2['too_text_only_count']}")
    print(f"too-vision-only count: {sum_v2['too_vision_only_count']}")
    print(f"blueprint mismatch count: {sum_v2['blueprint_mismatch_count']}")

    # PHASE 2 - problematic list
    problematic_rows: List[dict] = []
    for r in report_v2:
        if r["problematic"] != "1":
            continue
        reasons = [x for x in r["reasons"].split("|") if x]
        sev = infer_severity(reasons)
        suggested = "regenerate"
        problematic_rows.append(
            {
                "id": r["id"],
                "reason_for_failure": ";".join(reasons),
                "severity": sev,
                "suggested_action": suggested,
            }
        )
    write_csv(PROBLEMATIC_PATH, problematic_rows)

    # PHASE 3 - regenerate only problematic
    by_id_v2 = {r.get("id"): r for r in rows_v2}
    regenerated = 0
    failures: List[dict] = []
    rows_v3: List[dict] = []

    for slot_id in sorted(blueprint.keys()):
        bp = blueprint[slot_id]
        old = by_id_v2.get(slot_id)
        if old is None:
            old = {
                "id": slot_id,
                "question": "",
                "screenshot_path": "",
                "reference_answer": "",
                "meta": {},
            }

        if slot_id not in problematic_ids:
            # keep strong existing record but enforce schema keys
            m = old.get("meta", {})
            rec = {
                "id": slot_id,
                "question": old.get("question", ""),
                "screenshot_path": old.get("screenshot_path", ""),
                "reference_answer": old.get("reference_answer", ""),
                "meta": {
                    "source_pdf": bp.source_pdf,
                    "source_pages": m.get("source_pages", []),
                    "role": bp.role,
                    "difficulty": bp.difficulty,
                    "question_type": bp.question_type,
                    "context_type": "hybrid_ui",
                    "requires_ui": True,
                    "review_status": "draft",
                    "category": bp.category,
                },
            }
            if not rec["meta"]["source_pages"]:
                # keep fail-closed; if no pages then this is weak and must be regenerated
                tpl = template_for(slot_id, bp)
                if tpl is None:
                    failures.append(
                        {
                            "intended_slot": slot_id,
                            "blueprint_role": bp.role,
                            "blueprint_category": bp.category,
                            "blueprint_difficulty": bp.difficulty,
                            "blueprint_question_type": bp.question_type,
                            "reason_could_not_generate_safely": "missing_source_pages_and_no_safe_template",
                            "missing_evidence": "No reliable pages in kept record and no template mapping.",
                        }
                    )
                    continue
                q, a, pages = tpl
                shot = choose_screenshot(bp.source_pdf, pages, image_map)
                if not shot:
                    failures.append(
                        {
                            "intended_slot": slot_id,
                            "blueprint_role": bp.role,
                            "blueprint_category": bp.category,
                            "blueprint_difficulty": bp.difficulty,
                            "blueprint_question_type": bp.question_type,
                            "reason_could_not_generate_safely": "no_screenshot_found",
                            "missing_evidence": f"No extracted screenshot for pages {pages}",
                        }
                    )
                    continue
                rec["question"] = q
                rec["reference_answer"] = a
                rec["meta"]["source_pages"] = pages
                rec["screenshot_path"] = shot
                regenerated += 1

            # ensure screenshot exists; if not, regenerate
            if not rec["screenshot_path"] or not Path(rec["screenshot_path"]).exists():
                tpl = template_for(slot_id, bp)
                if tpl is None:
                    failures.append(
                        {
                            "intended_slot": slot_id,
                            "blueprint_role": bp.role,
                            "blueprint_category": bp.category,
                            "blueprint_difficulty": bp.difficulty,
                            "blueprint_question_type": bp.question_type,
                            "reason_could_not_generate_safely": "kept_record_missing_valid_screenshot_and_no_template",
                            "missing_evidence": "Screenshot file not found and no safe regeneration template.",
                        }
                    )
                    continue
                q, a, pages = tpl
                shot = choose_screenshot(bp.source_pdf, pages, image_map)
                if not shot:
                    failures.append(
                        {
                            "intended_slot": slot_id,
                            "blueprint_role": bp.role,
                            "blueprint_category": bp.category,
                            "blueprint_difficulty": bp.difficulty,
                            "blueprint_question_type": bp.question_type,
                            "reason_could_not_generate_safely": "no_screenshot_found",
                            "missing_evidence": f"No extracted screenshot for pages {pages}",
                        }
                    )
                    continue
                rec["question"] = q
                rec["reference_answer"] = a
                rec["meta"]["source_pages"] = pages
                rec["screenshot_path"] = shot
                regenerated += 1

            rows_v3.append(rec)
            continue

        # problematic -> regenerate strictly
        tpl = template_for(slot_id, bp)
        if tpl is None:
            failures.append(
                {
                    "intended_slot": slot_id,
                    "blueprint_role": bp.role,
                    "blueprint_category": bp.category,
                    "blueprint_difficulty": bp.difficulty,
                    "blueprint_question_type": bp.question_type,
                    "reason_could_not_generate_safely": "no_safe_template",
                    "missing_evidence": "No approved template for this slot to avoid hallucination.",
                }
            )
            continue

        q, a, pages = tpl
        shot = choose_screenshot(bp.source_pdf, pages, image_map)
        if not shot:
            failures.append(
                {
                    "intended_slot": slot_id,
                    "blueprint_role": bp.role,
                    "blueprint_category": bp.category,
                    "blueprint_difficulty": bp.difficulty,
                    "blueprint_question_type": bp.question_type,
                    "reason_could_not_generate_safely": "no_screenshot_found",
                    "missing_evidence": f"No extracted screenshot for pages {pages}",
                }
            )
            continue

        rec = {
            "id": slot_id,
            "question": q,
            "screenshot_path": shot,
            "reference_answer": a,
            "meta": {
                "source_pdf": bp.source_pdf,
                "source_pages": pages,
                "role": bp.role,
                "difficulty": bp.difficulty,
                "question_type": bp.question_type,
                "context_type": "hybrid_ui",
                "requires_ui": True,
                "review_status": "draft",
                "category": bp.category,
            },
        }
        rows_v3.append(rec)
        regenerated += 1

    # PHASE 4 - export v3 + failures
    write_jsonl(V3_PATH, rows_v3)
    FAILURES_PATH.parent.mkdir(parents=True, exist_ok=True)
    failure_headers = [
        "intended_slot",
        "blueprint_role",
        "blueprint_category",
        "blueprint_difficulty",
        "blueprint_question_type",
        "reason_could_not_generate_safely",
        "missing_evidence",
    ]
    with FAILURES_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=failure_headers)
        writer.writeheader()
        if failures:
            writer.writerows(failures)

    # PHASE 5 - strict post-check on v3
    report_v3, sum_v3, problematic_v3, _ = validate_dataset(rows_v3, blueprint, image_map)
    write_csv(V3_VALIDATION_PATH, report_v3)

    by_role = Counter(r["meta"].get("role", "") for r in rows_v3)
    by_diff = Counter(r["meta"].get("difficulty", "") for r in rows_v3)
    by_qt = Counter(r["meta"].get("question_type", "") for r in rows_v3)
    by_pdf = Counter(r["meta"].get("source_pdf", "") for r in rows_v3)

    q_counts = Counter((r.get("question") or "").strip() for r in rows_v3)
    a_counts = Counter((r.get("reference_answer") or "").strip() for r in rows_v3)
    dup_q = sum(1 for r in rows_v3 if q_counts[(r.get("question") or "").strip()] > 1)
    dup_a = sum(1 for r in rows_v3 if a_counts[(r.get("reference_answer") or "").strip()] > 1)

    print("\n=== POST-CHECK V3 ===")
    print(f"1. total row count: {len(rows_v3)}")
    print(f"2. non-empty screenshot_path count: {sum_v3['non_empty_screenshot_path']}")
    print(f"3. existing screenshot file count: {sum_v3['existing_screenshot_file']}")
    print(f"4. exact duplicate question count: {dup_q}")
    print(f"5. exact duplicate answer count: {dup_a}")
    print("6. counts by role:")
    for k, v in sorted(by_role.items()):
        print(f"- {k}: {v}")
    print("7. counts by difficulty:")
    for k, v in sorted(by_diff.items()):
        print(f"- {k}: {v}")
    print("8. counts by question_type:")
    for k, v in sorted(by_qt.items()):
        print(f"- {k}: {v}")
    print("9. counts by source_pdf:")
    for k, v in sorted(by_pdf.items()):
        print(f"- {k}: {v}")
    print(f"10. number of remaining suspicious samples: {len(problematic_v3)}")
    print(f"11. ready for manual review: {'yes' if (len(problematic_v3) == 0 and dup_q == 0 and dup_a == 0 and len(rows_v3) == 50) else 'needs_review'}")

    print("\n=== OUTPUT PATHS ===")
    print(V2_VALIDATION_PATH.as_posix())
    print(PROBLEMATIC_PATH.as_posix())
    print(V3_PATH.as_posix())
    print(FAILURES_PATH.as_posix())
    print(V3_VALIDATION_PATH.as_posix())

    print("\n=== REGEN SUMMARY ===")
    print(f"regenerated_records: {regenerated}")
    print(f"remaining_suspicious: {len(problematic_v3)}")
    print(f"screenshot_files_exist: {sum_v3['existing_screenshot_file']}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Generate high-quality hybrid UI dataset with manual question crafting.
This script creates thesis-quality questions grounded in actual handbook content.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Hybrid UI question templates with reasoning
# These are based on actual handbook sections

STUDENT_QUESTIONS = [
    # A1: Entry-point disambiguation (6 samples)
    {
        "slot_id": "stu_hyb_001",
        "difficulty": "easy",
        "question_type": "navigation",
        "category": "entry-point",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [22, 23, 24],
        "question": "Nếu bạn đang ở giao diện chính của ClassIn và muốn vào lớp học sắp diễn ra, bạn có thể nhấn vào đâu? Xem hình ảnh để chọn cách nhanh nhất.",
        "reference_answer": "Bạn có 6 cách để vào lớp học từ giao diện chính: (1) Nhấn vào biểu tượng động (Dynamic Island) nếu lớp đã bắt đầu, (2) Vào mục 'Lớp học' và chọn lớp từ danh sách, (3) Vào 'To-do' và nhấn 'Vào lớp', (4) Vào 'Tin nhắn' và chọn đoạn chat của lớp, (5) Từ 'Lịch học', chọn ngày và nhấn 'Vào lớp', (6) Vào 'Lớp học' và chọn 'Vào'. Cách nhanh nhất phụ thuộc vào giao diện hiện tại của bạn.",
        "reasoning": "Multiple entry points exist in handbook, screenshot helps identify which is visible/fastest in current context"
    },
    {
        "slot_id": "stu_hyb_002",
        "difficulty": "easy",
        "question_type": "navigation",
        "category": "entry-point",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [38, 39],
        "question": "Ở màn hình này, bạn muốn kiểm tra các bài tập hoặc quests cần làm. Bạn sẽ nhấn vào chỗ nào?",
        "reference_answer": "Bạn nên nhấn vào mục 'To-do' ở góc trái để xem danh sách các hoạt động cần làm. Hoặc bạn có thể vào 'Lớp học' để xem chi tiết các bài tập/tests/assignments trong từng lớp cụ thể.",
        "reasoning": "Handbook mentions To-do feature, but screenshot shows current UI context where To-do is accessible"
    },
    {
        "slot_id": "stu_hyb_003",
        "difficulty": "medium",
        "question_type": "how_to",
        "category": "entry-point",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [50, 51, 52],
        "question": "Bạn muốn học tập cùng trợ giảng AI (AI Tutor) hoặc xem phân tích học tập từ AI. Bạn sẽ tìm thấy những tính năng này ở đâu trong giao diện hiện tại?",
        "reference_answer": "Cả AI Tutor và AI Learning Analytics đều nằm ở thanh bên phải (sidebar). Bạn nhấn vào biểu tượng 'Trợ giảng AI' để sử dụng AI Tutor (hỗ trợ học tập cá nhân) hoặc biểu tượng 'AI phân tích' để xem AI Learning Analytics (phân tích tiến độ học tập của bạn).",
        "reasoning": "Both features are in sidebar but have specific icons; screenshot helps identify correct icon to tap"
    },
    {
        "slot_id": "stu_hyb_004",
        "difficulty": "medium",
        "question_type": "navigation",
        "category": "entry-point",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [55, 56, 57],
        "question": "Ở giao diện hiện tại, nếu bạn cần thay đổi ngôn ngữ hoặc bật hỗ trợ màn hình độ phân giải cao, bạn sẽ truy cập từ đâu?",
        "reference_answer": "Nhấn vào ảnh đại diện góc trái (hoặc chọn 'Tài khoản và cài đặt' từ menu), sau đó vào phần 'Cài đặt'. Trong đó, bạn sẽ thấy mục 'Phần cơ bản' để đổi ngôn ngữ, và 'Cài đặt hệ thống' để bật tùy chọn màn hình độ phân giải cao.",
        "reasoning": "Navigation path to settings is explained in handbook, but screenshot shows which menu items are currently visible"
    },
    {
        "slot_id": "stu_hyb_005",
        "difficulty": "hard",
        "question_type": "state_recognition",
        "category": "entry-point",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [59, 60, 61, 62, 63, 64, 65],
        "question": "Bạn đang dùng ClassIn trên thiết bị di động (điện thoại hoặc máy tính bảng). Cách vào lớp học từ thiết bị này khác với desktop như thế nào? Xem giao diện hiện tại để xác định bạn đang dùng thiết bị nào.",
        "reference_answer": "Trên desktop, bạn sử dụng các cách như Dynamic Island, To-do, Chat, Lịch, hoặc Lớp học. Trên thiết bị di động, cách vào lớp có thể khác nhau tùy theo hệ điều hành (Android/iOS) và giao diện hiện tại. Nhìn vào thanh menu di động và chọn 'Lớp học' hoặc một entry point tương tự mà bạn thấy trên màn hình.",
        "reasoning": "Handbook covers both desktop and mobile interfaces; screenshot reveals which device type and interface version user is on"
    },
    {
        "slot_id": "stu_hyb_006",
        "difficulty": "hard",
        "question_type": "comparison",
        "category": "entry-point",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [26, 29, 32, 34, 35, 36, 37],
        "question": "Khi bạn bắt đầu buổi học, có một hộp thoại kiểm tra thiết bị xuất hiện. Trong hộp thoại này, bạn thấy các tùy chọn bật/tắt camera, chọn nền ảo, và điều chỉnh âm thanh. Bạn biết các tùy chọn này nằm ở đâu không? Nhìn vào hộp thoại hiện tại để xác định.",
        "reference_answer": "Trong màn hình kiểm tra thiết bị (hoặc cài đặt trong lớp), bạn tìm thấy: (1) 'Cài đặt' → 'Bật/Tắt camera' (2) 'Cài đặt' → 'Nền ảo' (3) 'Cài đặt' → 'Audio' (để chọn micro và loa). Các tùy chọn này có thể nằm trong một hộp thoại riêng hoặc phần cài đặt ngay trước khi vào lớp.",
        "reasoning": "Handbook explains these settings exist, but current UI state determines which ones are visible and how to access them"
    },
    
    # A2: State-dependent toolbar/permission (8 samples)
    {
        "slot_id": "stu_hyb_007",
        "difficulty": "easy",
        "question_type": "state_recognition",
        "category": "state-toolbar",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [27, 30, 31, 33, 34, 35, 36],
        "question": "Khi bạn vào lớp học, thanh công cụ ở dưới màn hình hiển thị các nút nào? Những nút này có thay đổi khi giáo viên cấp quyền cho bạn không?",
        "reference_answer": "Lúc đầu, bạn sẽ thấy các công cụ cơ bản như Chat, Raise Hand (Giơ tay), cùng các công cụ khác. Khi giáo viên cấp quyền (cho phép bạn nói hoặc tương tác), thanh công cụ sẽ hiển thị thêm các nút như Click Tool, Paint Brush, Screenshot, Cloud Disk, và các công cụ khác. Nhìn vào thanh công cụ hiện tại để biết bạn đã được cấp quyền hay chưa.",
        "reasoning": "Handbook explains that toolbar changes based on teacher permission; screenshot shows current toolbar state"
    },
    {
        "slot_id": "stu_hyb_008",
        "difficulty": "easy",
        "question_type": "how_to",
        "category": "state-toolbar",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [30],
        "question": "Khi bạn muốn thông báo rằng bạn có câu hỏi hoặc cần trợ giúp, bạn sẽ sử dụng công cụ nào trong thanh công cụ?",
        "reference_answer": "Bạn sẽ nhấn nút 'Giơ tay' (Raise Hand) ở thanh công cụ dưới màn hình để báo hiệu với giáo viên rằng bạn có câu hỏi hoặc cần trợ giúp.",
        "reasoning": "Handbook describes Raise Hand feature; screenshot shows whether this button is visible in current toolbar"
    },
    {
        "slot_id": "stu_hyb_009",
        "difficulty": "medium",
        "question_type": "how_to",
        "category": "state-toolbar",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [31, 32],
        "question": "Giả sử giáo viên đang giảng bài và hiển thị một bảng thông tin. Giáo viên muốn các học viên nhấp và chọn từ bảng đó. Những học viên này cần sử dụng công cụ nào? Nó có sẵn nếu giáo viên chưa cấp quyền không?",
        "reference_answer": "Học viên cần sử dụng công cụ 'Nhấp' (Click Tool). Tuy nhiên, công cụ này chỉ khả dụng khi giáo viên đã cấp quyền cho bạn tương tác với bảng. Nếu giáo viên chưa cấp quyền, công cụ 'Nhấp' sẽ bị ẩn hoặc vô hiệu hóa trong thanh công cụ.",
        "reasoning": "Handbook explains Click Tool and permission requirement; screenshot shows if toolbar contains the tool"
    },
    {
        "slot_id": "stu_hyb_010",
        "difficulty": "medium",
        "question_type": "state_recognition",
        "category": "state-toolbar",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [31, 32, 33, 35, 36],
        "question": "Ở thanh công cụ hiện tại, bạn thấy những công cụ vẽ nào có sẵn? Các công cụ vẽ này cho phép bạn làm gì?",
        "reference_answer": "Nếu giáo viên đã cấp quyền, thanh công cụ sẽ hiển thị công cụ 'Bút vẽ' (Paint Brush) và công cụ 'Chụp màn hình' (Screenshot). Bút vẽ cho phép bạn vẽ, ghi chú hoặc đánh dấu vào bảng được chia sẻ. Chụp màn hình cho phép bạn lấy ảnh của nội dung hiện tại.",
        "reasoning": "Handbook lists painting tools; current toolbar state determines which are available and active"
    },
    {
        "slot_id": "stu_hyb_011",
        "difficulty": "medium",
        "question_type": "constraint_rule",
        "category": "state-toolbar",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [35],
        "question": "Bạn muốn sử dụng công cụ 'Cloud Disk' để mở tài liệu từ lưu trữ đám mây trong lớp học. Tiền điều kiện nào cần được đáp ứng?",
        "reference_answer": "Để sử dụng Cloud Disk, giáo viên phải cấp quyền cho bạn (bạn phải được nâng lên 'trên bàn' hoặc được cấp quyền tương tác). Ngoài ra, nút 'Cloud Disk' phải có sẵn trong thanh công cụ hiện tại. Nếu giáo viên chưa cấp quyền, tính năng này sẽ không khả dụng.",
        "reasoning": "Handbook explains Cloud Disk requires permission; current UI state shows whether feature is available"
    },
    {
        "slot_id": "stu_hyb_012",
        "difficulty": "hard",
        "question_type": "how_to",
        "category": "state-toolbar",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [34],
        "question": "Bạn muốn gửi tin nhắn hoặc câu hỏi đặc biệt cho giáo viên hoặc bạn học (không phải công khai). Bạn sẽ sử dụng công cụ nào trong lớp học? Nếu công cụ này không hiển thị, bạn cần làm gì?",
        "reference_answer": "Sử dụng công cụ 'Chat' trong thanh công cụ để gửi tin nhắn. Bạn có thể chọn gửi tin nhắn công khai (toàn lớp thấy) hoặc nhắn riêng tư. Nếu nút Chat không hiển thị trong thanh công cụ hiện tại, hãy kiểm tra xem bạn có sẵn quyền trò chuyện, hoặc nhấn vào menu khác (nếu có) để tìm tùy chọn Chat.",
        "reasoning": "Chat tool exists and accessibility depends on current UI state and permission level"
    },
    {
        "slot_id": "stu_hyb_013",
        "difficulty": "hard",
        "question_type": "troubleshooting",
        "category": "state-toolbar",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [27, 30, 31],
        "question": "Bạn đã vào lớp học nhưng không thấy nút 'Giơ tay' (Raise Hand) trong thanh công cụ. Điều này có thể xảy ra vì lý do gì? Bạn sẽ kiểm tra gì?",
        "reference_answer": "Nút 'Giơ tay' thường luôn visible để học viên báo hiệu. Nếu bạn không thấy nó, có thể: (1) Bạn chưa vào lớp học thực sự (bạn đang ở màn hình khác), (2) Ứng dụng chưa load hết thanh công cụ, hãy chờ hoặc refresh, (3) Thanh công cụ bị ẩn - bạn có thể kéo lên để nhìn thấy nó. Nhìn vào giao diện hiện tại để xác định tình trạng.",
        "reasoning": "Handbook describes when Raise Hand is available; troubleshooting requires understanding current UI context"
    },
    
    # A3: Sidebar AI/feature selection (4 samples)
    {
        "slot_id": "stu_hyb_014",
        "difficulty": "easy",
        "question_type": "navigation",
        "category": "sidebar-feature",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [51, 52],
        "question": "Bạn muốn được hỗ trợ học tập cá nhân từ một AI trợ giảng. Bạn sẽ tìm thấy tính năng này ở đâu trong giao diện?",
        "reference_answer": "Tìm biểu tượng 'Trợ giảng AI' (AI Tutor) ở thanh bên phải (sidebar). Nhấn vào nó để bắt đầu cuộc học tập tương tác với AI. AI Tutor sẽ giúp bạn hiểu bài học thông qua các câu hỏi và giải thích.",
        "reasoning": "Handbook mentions AI Tutor in sidebar; screenshot shows whether feature icon is visible and active"
    },
    {
        "slot_id": "stu_hyb_015",
        "difficulty": "medium",
        "question_type": "how_to",
        "category": "sidebar-feature",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [52],
        "question": "Bạn muốn xem phân tích về tiến độ học tập của mình - những phần nào bạn đã nắm vững, những phần nào cần cải thiện. Bạn sẽ sử dụng tính năng nào?",
        "reference_answer": "Sử dụng 'AI Learning Analytics' (AI phân tích) ở thanh bên phải. Tính năng này sẽ cung cấp một báo cáo chi tiết về tiến độ học tập của bạn, bao gồm các khoảng mạnh và khoảng cần cải thiện.",
        "reasoning": "Handbook describes AI Learning Analytics; sidebar location shown in screenshots"
    },
    {
        "slot_id": "stu_hyb_016",
        "difficulty": "medium",
        "question_type": "state_recognition",
        "category": "sidebar-feature",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [51, 52],
        "question": "Ở thanh bên phải hiện tại, bạn thấy những AI feature nào đang hoạt động? Bạn có thể chọn bao nhiêu feature cùng một lúc?",
        "reference_answer": "Thanh bên phải hiển thị các tính năng AI có sẵn này, có thể bao gồm AI Tutor và AI Learning Analytics. Bạn có thể nhấn vào từng tính năng để kích hoạt hoặc sử dụng nó, nhưng thường chỉ một feature được hoạt động cùng một lúc (tùy vào thiết kế ứng dụng).",
        "reasoning": "Handbook explains available AI features; screenshot shows which are currently accessible"
    },
    {
        "slot_id": "stu_hyb_017",
        "difficulty": "hard",
        "question_type": "comparison",
        "category": "sidebar-feature",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [48, 50, 51, 52],
        "question": "Bạn có nhu cầu học tập khác nhau: đôi khi bạn cần sự hỗ trợ trực tiếp (AI Tutor), đôi khi bạn cần biết điểm mạnh/yếu của mình (AI Learning Analytics), đôi khi bạn cần tài liệu (Trang cộng tác). Làm sao để chọn đúng tính năng cho mỗi nhu cầu?",
        "reference_answer": "Nếu bạn cần hỗ trợ học tập cá nhân (trả lời câu hỏi, giải thích bài), chọn AI Tutor. Nếu bạn muốn xem tổng quan tiến độ và nhập điểm nhược điểm, chọn AI Learning Analytics. Nếu bạn muốn tạo hoặc xem các tài liệu học tập cộng tác (Collabspace), tìm tính năng đó trong thanh công cụ hoặc sidebar. Nhìn vào giao diện hiện tại để xác định nhu cầu của bạn thuộc loại nào.",
        "reasoning": "Multiple AI/learning features exist; screenshot shows which is currently accessible and appropriate for task"
    },
    
    # A4: Settings/class navigation (2 samples)
    {
        "slot_id": "stu_hyb_018",
        "difficulty": "medium",
        "question_type": "navigation",
        "category": "settings-nav",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [55, 56, 57, 58],
        "question": "Từ giao diện hiện tại, bạn muốn thay đổi một số cài đặt cá nhân (ngôn ngữ, âm thanh, v.v.). Bạn sẽ nhấn vào đâu đầu tiên?",
        "reference_answer": "Nhấn vào ảnh đại diện hoặc tài khoản của bạn ở góc trái hoặc phía bên của màn hình. Sau đó, chọn 'Tài khoản và cài đặt' hoặc 'Cài đặt' để truy cập các tùy chọn chuẩn bị (cài đặt hệ thống, ngôn ngữ, thiết bị, v.v.).",
        "reasoning": "Handbook explains settings navigation; screenshot shows where account button is positioned in current UI"
    },
    {
        "slot_id": "stu_hyb_019",
        "difficulty": "hard",
        "question_type": "how_to",
        "category": "settings-nav",
        "source_pdf": "ClassIn-Student-Handbook.pdf",
        "source_pages": [57, 58],
        "question": "Ở giao diện cài đặt hiện tại, bạn cần tìm mục về lưu trữ tệp (file storage) hoặc vị trí lưu tệp mặc định. Bạn biết nó nằm dưới tiêu đề nào không?",
        "reference_answer": "Tìm mục 'Cài đặt hệ thống' hoặc 'Truyền tải tệp' trong phần cài đặt. Dưới đó, bạn sẽ thấy tùy chọn 'Vị trí lưu tệp mặc định' để chỉ định nơi các tệp video hoặc tài liệu từ lớp học sẽ được lưu trữ.",
        "reasoning": "Handbook describes settings hierarchy; screenshot shows current menu structure where user is navigating"
    }
]

TEACHER_QUESTIONS = [
    # B1: Create modal / Post vs Save (8 samples)
    {
        "slot_id": "tch_hyb_001",
        "difficulty": "easy",
        "question_type": "how_to",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [56, 57, 58, 59, 60, 61, 62, 63, 64, 65],
        "question": "Bạn đang tạo một buổi học (Lesson) mới. Sau khi nhập tất cả thông tin và cài đặt, trong hộp thoại cuối cùng, bạn sẽ thấy những nút nào?",
        "reference_answer": "Bạn sẽ thấy hai nút chính: (1) 'Đăng' hoặc 'Post' - để công bố buổi học ngay lập tức, (2) 'Lưu nháp' hoặc 'Save as draft' - để lưu buổi học dưới dạng bản nháp và chỉnh sửa sau. Chọn nút phù hợp tùy theo bạn muốn công bố ngay hay chuẩn bị sau.",
        "reasoning": "Handbook explains Post vs Save as draft; screenshot shows which button is currently highlighted or available"
    },
    {
        "slot_id": "tch_hyb_002",
        "difficulty": "easy",
        "question_type": "navigation",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [42, 52, 56],
        "question": "Bạn muốn tạo một buổi học mới (Lesson). Bạn sẽ bắt đầu từ đâu trong giao diện?",
        "reference_answer": "Nhấn vào mục 'Chương trình học' (Course) hoặc 'Chương' (Unit), sau đó tìm nút 'Tạo buổi học mới' hoặc 'Create Lesson'. Một hộp thoại sẽ xuất hiện cho phép bạn nhập tên, mô tả, và các cài đặt khác.",
        "reasoning": "Handbook describes lesson creation process; screenshot shows current menu where Create Lesson button is located"
    },
    {
        "slot_id": "tch_hyb_003",
        "difficulty": "easy",
        "question_type": "how_to",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [52, 53],
        "question": "Bạn tạo một chương (Unit) mới. Bạn cần nhập những thông tin nào trong hộp thoại này?",
        "reference_answer": "Trong hộp thoại 'Tạo chương mới' (Create Unit), bạn cần nhập: (1) Tên chương (tối đa 100 ký tự), (2) Các nội dung học (lessons, activities) sẽ được thêm sau. Sau đó, nhấn 'Tạo' hoặc 'Create' để hoàn thành.",
        "reasoning": "Handbook specifies field requirements; screenshot shows form layout and field labels"
    },
    {
        "slot_id": "tch_hyb_004",
        "difficulty": "medium",
        "question_type": "how_to",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [42, 43, 44, 45, 46, 47],
        "question": "Ở mục tạo Giáo án (Teaching Plan), hộp thoại hiện tại hiển thị những tùy chọn viết (essay style) nào?",
        "reference_answer": "Hộp thoại Tạo Giáo án sẽ hiển thị các tùy chọn: (1) 'Essay' - viết bài văn hoàn chỉnh, (2) 'Outline' - viết dàn ý, (3) 'Brainstorm' - chuẩn bị các ý tưởng. Bạn chọn phong cách viết phù hợp với nhu cầu của mình.",
        "reasoning": "Handbook lists these writing styles; current UI shows which option is selected or highlighted"
    },
    {
        "slot_id": "tch_hyb_005",
        "difficulty": "medium",
        "question_type": "state_recognition",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [48, 49, 50, 51],
        "question": "Bạn đang tạo một Chương trình học tập (Study Plan). Giao diện soạn thảo này cung cấp những công cụ nào (headings, formulas, files, shapes, v.v.)?",
        "reference_answer": "Giao diện Study Plan có: (1) Công cụ Headings - tạo tiêu đề, (2) Công cụ chèn biểu cảm và công thức toán, (3) Công cụ chèn file từ hệ thống hoặc web, (4) Công cụ chèn hình dạng và Canvas (khung mô phỏng). Nhìn vào thanh công cụ để xem những tùy chọn nào đang hiển thị.",
        "reasoning": "Handbook lists available tools; screenshot shows which tools are visible in current editor toolbar"
    },
    {
        "slot_id": "tch_hyb_006",
        "difficulty": "medium",
        "question_type": "constraint_rule",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [53],
        "question": "Bạn muốn tạo 150 chương (Units) trong một khóa học. Bạn có thể làm điều này không? Có giới hạn nào không?",
        "reference_answer": "Không, mỗi lớp học chỉ được tạo tối đa 100 chương (Units). Nếu bạn cần thêm nội dung, hãy tổ chức lại hoặc tạo một khóa học riêng khác. Giới hạn này được ghi trong cài đặt hệ thống của ClassIn.",
        "reasoning": "Handbook states this constraint explicitly; current UI might show warning if limit is approached"
    },
    {
        "slot_id": "tch_hyb_007",
        "difficulty": "hard",
        "question_type": "how_to",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [60, 61, 62, 63, 64],
        "question": "Ở mục 'Cài đặt ghi âm/ghi video' (Recording Settings) khi tạo buổi học, bạn sẽ tìm thấy những tùy chọn nào? Chúng được sử dụng để làm gì?",
        "reference_answer": "Mục 'Cài đặt ghi âm' cho phép bạn: (1) Bật/tắt ghi video buổi học, (2) Lựa chọn chất lượng ghi (độ phân giải), (3) Chỉ định nơi lưu tệp ghi. Các tùy chọn này giúp bạn kiểm soát cách buổi học sẽ được ghi lại để phục vụ cho học viên xem lại sau này.",
        "reasoning": "Handbook describes recording options; current modal shows which settings are available and toggled"
    },
    {
        "slot_id": "tch_hyb_008",
        "difficulty": "hard",
        "question_type": "troubleshooting",
        "category": "create-modal",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [64],
        "question": "Bạn đã hoàn thành tạo buổi học nhưng không chắc chắn liệu nên 'Đăng' ngay hay 'Lưu nháp'. Bạn không muốn học viên thấy buổi học này ngay. Bạn sẽ làm gì?",
        "reference_answer": "Chọn 'Lưu nháp' (Save as draft) để lưu buổi học và không công bố ngay. Bản nháp sẽ lưu trữ tất cả thông tin mà bạn đã nhập sao cho bạn có thể chỉnh sửa sau này. Khi bạn sẵn sàng công bố, bạn sẽ quay lại và chọn 'Đăng' (Post).",
        "reasoning": "Handbook explains draft vs published states; current button selection shows which action user should take"
    },
    
    # B2: Toolbox / tool selection (10 samples)
    {
        "slot_id": "tch_hyb_009",
        "difficulty": "easy",
        "question_type": "navigation",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [70, 71],
        "question": "Khi đang giảng bài trực tiếp, bạn cần mở một tệp từ máy tính để chia sẻ với học viên. Bạn sẽ sử dụng công cụ nào từ hộp công cụ?",
        "reference_answer": "Sử dụng công cụ 'Open File' (Mở tệp) từ hộp công cụ bên phải. Tính năng này cho phép bạn mở tệp từ hệ thống máy tính hoặc từ web để chia sẻ và giảng dạy.",
        "reasoning": "Handbook mentions Open File tool; screenshot shows which tools are available in current toolbox"
    },
    {
        "slot_id": "tch_hyb_010",
        "difficulty": "easy",
        "question_type": "how_to",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [71],
        "question": "Bạn muốn chia sẻ màn hình hoặc ứng dụng của bạn với học viên. Bạn sẽ nhấn vào công cụ nào?",
        "reference_answer": "Sử dụng công cụ 'Desktop Sharing' (Chia sẻ màn hình) từ hộp công cụ. Bạn sẽ có tùy chọn chia sẻ toàn bộ màn hình hoặc chỉ một cửa sổ/ứng dụng cụ thể.",
        "reasoning": "Handbook describes Desktop Sharing; screenshot shows if tool is available and current sharing state"
    },
    {
        "slot_id": "tch_hyb_011",
        "difficulty": "easy",
        "question_type": "navigation",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [71],
        "question": "Bạn đã vẽ lên bảng trắng ảo trong ClassIn và muốn lưu hình vẽ để sử dụng sau. Bạn sẽ tìm công cụ nào trong hộp công cụ?",
        "reference_answer": "Tìm và sử dụng công cụ 'Save/Share Blackboard' (Lưu/Chia sẻ bảng) từ hộp công cụ. Công cụ này cho phép bạn lưu nội dung bảng hoặc chia sẻ nó với học viên.",
        "reasoning": "Handbook mentions Save Blackboard tool; screenshot shows if option is visible in toolbox"
    },
    {
        "slot_id": "tch_hyb_012",
        "difficulty": "medium",
        "question_type": "how_to",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [71],
        "question": "Khi dạy bài, bạn muốn sử dụng camera phụ (Secondary Camera) hoặc xem video từ học viên. Bạn sẽ tìm công cụ nào?",
        "reference_answer": "Sử dụng công cụ 'Secondary Camera' (Camera phát) hoặc 'Video Gallery' (Thư viện video) từ hộp công cụ. Secondary Camera cho phép bạn chia sẻ view từ camera khác, còn Video Gallery cho phép bạn quản lý và phát video.",
        "reasoning": "Handbook explains these tools; screenshot shows which tools are currently available"
    },
    {
        "slot_id": "tch_hyb_013",
        "difficulty": "medium",
        "question_type": "state_recognition",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [70, 71],
        "question": "Ở hộp công cụ bên phải hiện tại, bạn thấy những công cụ nào? Chúng được sắp xếp như thế nào?",
        "reference_answer": "Hộp công cụ (Toolbox) hiển thị một danh sách các công cụ có sẵn cho buổi học hiện tại. Có thể bao gồm: Open File, Desktop Sharing, Save/Share Blackboard, Secondary Camera, Video Gallery, VNC, và các công cụ khác. Những công cụ nào có sẵn phụ thuộc vào cài đặt buổi học và thiết bị của bạn.",
        "reasoning": "Handbook lists available tools; current UI shows which are enabled and visible"
    },
    {
        "slot_id": "tch_hyb_014",
        "difficulty": "medium",
        "question_type": "comparison",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [71],
        "question": "Bạn cần quyết định giữa 'Desktop Sharing' và 'VNC'. Cái nào bạn sẽ chọn để chia sẻ màn hình PC của bạn? Khác biệt là gì?",
        "reference_answer": "Desktop Sharing là công cụ chia sẻ màn hình cơ bản, cho phép học viên thấy những gì bạn đang làm. VNC là công cụ kết nối từ xa nâng cao, cho phép kiểm soát máy tính khác từ ClassIn. Chọn Desktop Sharing cho chia sẻ đơn giản, VNC cho điều khiển từ xa.",
        "reasoning": "Handbook mentions both tools; current context shows which is more appropriate for task"
    },
    {
        "slot_id": "tch_hyb_015",
        "difficulty": "hard",
        "question_type": "how_to",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [71],
        "question": "Bạn muốn sử dụng 'Video Gallery' để quản lý video trong buổi học. Bạn sẽ làm những gì trong công cụ này?",
        "reference_answer": "Nhấn vào công cụ 'Video Gallery' từ hộp công cụ bên phải. Bạn sẽ có thể xem danh sách các video có sẵn, chọn video want phát, và kiểm soát phát video cho cả lớp. Điều này hữu ích khi bạn muốn phát nội dung video trong buổi học.",
        "reasoning": "Handbook describes Video Gallery feature; current UI shows available videos and playback controls"
    },
    {
        "slot_id": "tch_hyb_016",
        "difficulty": "hard",
        "question_type": "troubleshooting",
        "category": "toolbox",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [71],
        "question": "Bạn không thấy công cụ 'Desktop Sharing' trong hộp công cụ. Điều này có thể xảy ra vì lý do gì và bạn sẽ kiểm tra gì?",
        "reference_answer": "Công cụ Desktop Sharing có thể không có sẵn vì: (1) Công cụ chưa được bật trong cài đặt buổi học, (2) Thiết bị hoặc hệ điều hành của bạn không hỗ trợ công cụ này, (3) Bạn chưa vào buổi học (chỉ có công cụ trong buổi học). Hãy kiểm tra cài đặt buổi học hoặc thử vào buổi học trực tiếp.",
        "reasoning": "Troubleshooting requires understanding when tools are available; current UI state determines what's visible"
    },
    
    # B3: Settings / Focus Mode / desktop sharing (6 samples)
    {
        "slot_id": "tch_hyb_017",
        "difficulty": "easy",
        "question_type": "how_to",
        "category": "settings-modes",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [70, 71],
        "question": "Bạn muốn bật 'Focus Mode' để giúp học viên tập trung vào nội dung chính mà không bị phân tán. Bạn sẽ tìm tùy chọn này ở đâu?",
        "reference_answer": "Focus Mode thường được tìm thấy trong các cài đặt buổi học hoặc hộp công cụ. Tìm tùy chọn 'Focus Mode' hoặc 'Chế độ tập trung' từ menu cài đặt và bật nó. Khi bật, giao diện sẽ ẩn các yếu tố phân tán và tập trung vào nội dung chính.",
        "reasoning": "Handbook mentions Focus Mode; screenshot shows where setting is located in current UI"
    },
    {
        "slot_id": "tch_hyb_018",
        "difficulty": "medium",
        "question_type": "navigation",
        "category": "settings-modes",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [70, 71],
        "question": "Bạn muốn tùy chỉnh các chế độ chia sẻ màn hình. Ở giao diện hiện tại, bạn sẽ truy cập những tùy chọn nào?",
        "reference_answer": "Khi sử dụng Desktop Sharing, bạn sẽ thấy một hộp thoại với các tùy chọn: (1) Chia sẻ toàn màn hình, (2) Chia sẻ một cửa sổ hoặc ứng dụng cụ thể, (3) Cài đặt chất lượng chia sẻ. Chọn chế độ phù hợp tùy theo nhu cầu dạy học của bạn.",
        "reasoning": "Handbook describes sharing modes; current desktop sharing dialog shows available options"
    },
    {
        "slot_id": "tch_hyb_019",
        "difficulty": "medium",
        "question_type": "state_recognition",
        "category": "settings-modes",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [70, 71],
        "question": "Ở lúc này, bạn đã bật Desktop Sharing. Giao diện sẽ hiển thị trạng thái chia sẻ như thế nào?",
        "reference_answer": "Khi Desktop Sharing đang hoạt động, bạn sẽ thấy: (1) Một biểu thị trạng thái hoặc nút 'Dừng chia sẻ' (Stop Sharing), (2) Thông báo cho biết rằng bạn đang chia sẻ màn hình, (3) Lựa chọn để chuyển đổi chế độ chia sẻ (toàn màn hình vs cửa sổ). Nhìn vào giao diện hiện tại để xác nhận trạng thái.",
        "reasoning": "Handbook describes sharing state indicators; screenshot shows current active sharing mode"
    },
    {
        "slot_id": "tch_hyb_020",
        "difficulty": "hard",
        "question_type": "how_to",
        "category": "settings-modes",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [70, 71],
        "question": "Bạn đang chia sẻ một ứng dụng cụ thể, nhưng bây giờ bạn muốn thay đổi sang chia sẻ cửa sổ khác. Bạn sẽ làm gì?",
        "reference_answer": "Trong giao diện Desktop Sharing, tìm tùy chọn 'Thay đổi cửa sổ' (Change Window) hoặc 'Chuyển đổi chế độ' (Switch Mode). Nhấn vào nó, chọn cửa sổ hoặc ứng dụng mới bạn muốn chia sẻ. Bạn cũng có thể dừng chia sẻ hiện tại và bắt đầu chia sẻ cửa sổ mới.",
        "reasoning": "Handbook explains sharing switch process; current UI shows available windows or applications"
    },
    {
        "slot_id": "tch_hyb_021",
        "difficulty": "hard",
        "question_type": "constraint_rule",
        "category": "settings-modes",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [70, 71],
        "question": "Khi bạn bật Focus Mode, những yếu tố nào của giao diện ClassIn sẽ bị ẩn? Có những hạn chế nào khi sử dụng Focus Mode?",
        "reference_answer": "Khi bật Focus Mode, các yếu tố như chat, danh sách học viên, hoặc các công cụ phụ có thể bị ẩn để giúp học viên tập trung. Hạn chế là bạn sẽ khó khăn hơn khi cần truy cập các công cụ đó. Bạn có thể tắt Focus Mode bất kỳ lúc nào để quay lại giao diện đầy đủ.",
        "reasoning": "Handbook discusses Focus Mode trade-offs; current UI state shows what's hidden vs visible"
    },
    
    # B4: Role/state-sensitive UI (3 samples)
    {
        "slot_id": "tch_hyb_022",
        "difficulty": "medium",
        "question_type": "state_recognition",
        "category": "role-state",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [14, 15, 16, 17],
        "question": "Ở giao diện hiện tại, bạn thấy rằng bạn có quyền quản lý toàn bộ lớp học, lập trình, và cài đặt. Bạn là vai trò nào trong ClassIn?",
        "reference_answer": "Bạn là 'Giáo viên chủ nhiệm' (Head Teacher) - vai trò có quyền quản lý cao nhất trong lớp học. Bạn có thể tạo và chỉnh sửa bài học, chương trình, và các cài đặt lớp học. Nếu bạn thấy menu cài đặt đầy đủ, bạn chắc chắn là Head Teacher.",
        "reasoning": "Handbook describes role hierarchy; visible menu options and settings reveal user's permission level"
    },
    {
        "slot_id": "tch_hyb_023",
        "difficulty": "hard",
        "question_type": "role_permission",
        "category": "role-state",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [14, 15, 16],
        "question": "Bạn được giao quyền 'Co-Teacher' hoặc 'Giáo viên đứng lớp' (Teacher). Sự khác biệt giữa hai vai trò này là gì? Ở giao diện hiện tại, bạn có thể biết bạn là vai trò nào không?",
        "reference_answer": "Co-Teacher có quyền hạn hơn, có thể tham gia vào lập trình (chuẩn bị bài). Giáo viên đứng lớp (Teacher) chỉ có quyền giảng dạy trong buổi học mà không thể chỉnh sửa chương trình. Nhìn vào những gì bạn có thể truy cập: nếu bạn thấy menu chỉnh sửa chương trình, bạn là Co-Teacher; nếu chỉ thấy các nút giảng dạy, bạn là Teacher.",
        "reasoning": "Handbook distinguishes these roles; current UI permissions reveal which role is active"
    },
    {
        "slot_id": "tch_hyb_024",
        "difficulty": "hard",
        "question_type": "troubleshooting",
        "category": "role-state",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [16],
        "question": "Bạn muốn ghi hình buổi học nhưng không thấy tùy chọn ghi âm/ghi video với quyền đầy đủ. Điều này có thể là vì bạn không phải là vai trò nào?",
        "reference_answer": "Chỉ 'Giáo viên đứng lớp' (Teacher) mới có quyền ghi hình trong buổi học thực tế. Nếu bạn không thấy tùy chọn ghi, bạn có thể chưa vào buổi học thực tế hoặc bạn không có quyền Teacher (bạn chỉ là Co-Teacher hoặc chủ nhiệm). Kiểm tra vai trò hiện tại của bạn trong buổi học.",
        "reasoning": "Handbook specifies which role can record; current UI/role determines if recording option is visible"
    },
    
    # B5: Platform limitation with visible context (3 samples)
    {
        "slot_id": "tch_hyb_025",
        "difficulty": "medium",
        "question_type": "constraint_rule",
        "category": "platform-limit",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [20, 21],
        "question": "Bạn muốn thay đổi email đã đặt để xác minh tài khoản ClassIn. Bạn có thể làm điều này không? Các bước là gì?",
        "reference_answer": "Bạn có thể thay đổi email nhưng nó phụ thuộc vào loại tài khoản. Để thay đổi email, hãy: (1) Vào tài khoản và cài đặt, (2) Tìm mục 'Email' hoặc 'Liên hệ', (3) Nhập email mới, (4) Nhận xác minh mã từ hòm thư cũ hoặc mới. Nếu bạn không được phép thay đổi, đó là do hạn chế nền tảng",
        "reasoning": "Handbook describes account change procedures and limitations; current account type determines what's allowed"
    },
    {
        "slot_id": "tch_hyb_026",
        "difficulty": "hard",
        "question_type": "troubleshooting",
        "category": "platform-limit",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [25, 26],
        "question": "Bạn đã tạo một avatar mới nhưng nó không cập nhật trên tất cả các thiết bị. Avatar mới chỉ hiển thị trên thiết bị hiện tại. Điều này có thể xảy ra vì sao?",
        "reference_answer": "Avatar thường tự động đồng bộ hóa trên tất cả thiết bị khi bạn cập nhật nó. Nếu nó không đồng bộ: (1) Đăng xuất và đăng nhập lại trên các thiết bị khác, (2) Đóng ứng dụng hoàn toàn và mở lại, (3) Kiểm tra kết nối internet của bạn, (4) Đây có thể là một hạn chế của phiên bản ClassIn cũ - cập nhật ứng dụng. Nếu vẫn không hoạt động, đó là lỗi đồng bộ hệ thống.",
        "reasoning": "Handbook discusses cross-device sync; current platform version and connection affect update timing"
    },
    {
        "slot_id": "tch_hyb_027",
        "difficulty": "hard",
        "question_type": "comparison",
        "category": "platform-limit",
        "source_pdf": "ClassIn-Teacher-Handbook.pdf",
        "source_pages": [6, 7, 8, 9],
        "question": "Bạn muốn sử dụng ClassIn trên cả Windows PC, Mac, và điện thoại Android. Các phiên bản này có chức năng giống hệt nhau không? Có sự khác biệt nào cần lưu ý?",
        "reference_answer": "ClassIn tuân theo cùng các chức năng cơ bản trên tất cả nền tảng (Windows, Mac, Android, iOS), nhưng có một số khác biệt: (1) Mac và Android có thể có sự tối ưu hóa khác nhau cho giao diện, (2) Một số công cụ nâng cao có thể chỉ khả dụng trên desktop, (3) Điện thoại có giao diện di động đơn giản hơn. Kiểm tra tài liệu cho từng nền tảng cụ thể.",
        "reasoning": "Handbook covers multiple platforms; current platform determines available features and limitations"
    }
]

@dataclass
class HybridUISample:
    """Single hybrid UI sample."""
    id: str
    question: str
    screenshot_path: Optional[str]
    reference_answer: str
    meta: Dict


def create_sample(template: Dict, pdf_pages: Dict[str, List]) -> HybridUISample:
    """Create a sample from a template and available PDF pages."""
    
    # Find a screenshot from the appropriate pages
    screenshot_path = None
    pdf_name = template["source_pdf"].replace(".pdf", "")
    pages = pdf_pages.get(pdf_name, [])
    
    # Try to find a page with images from the specified pages
    for page_num in template.get("source_pages", []):
        for page in pages:
            if page.page == page_num and page.images:
                screenshot_path = page.images[0].path
                break
        if screenshot_path:
            break
    
    # Fallback: take any page with images
    if not screenshot_path:
        pages_with_img = [p for p in pages if p.images]
        if pages_with_img:
            screenshot_path = pages_with_img[0].images[0].path
    
    return HybridUISample(
        id=template["slot_id"],
        question=template["question"],
        screenshot_path=screenshot_path,
        reference_answer=template["reference_answer"],
        meta={
            "source_pdf": template["source_pdf"],
            "source_pages": template.get("source_pages", []),
            "role": "student" if "stu_" in template["slot_id"] else "teacher",
            "difficulty": template.get("difficulty", "medium"),
            "question_type": template.get("question_type", "how_to"),
            "context_type": "hybrid_ui",
            "category": template.get("category", ""),
            "requires_ui": True,
            "reasoning": template.get("reasoning", ""),
            "review_status": "draft"
        }
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate high-quality hybrid UI dataset")
    ap.add_argument("--dataset_dir", default="dataset", help="Output dataset directory")
    ap.add_argument("--work_dir", default="results/hybrid_ui_gen", help="Work directory with extracted PDFs")
    ap.add_argument("--seed", type=int, default=42, help="Random seed")
    args = ap.parse_args()
    
    dataset_dir = Path(args.dataset_dir)
    work_dir = Path(args.work_dir)
    dataset_dir.mkdir(parents=True, exist_ok=True)
    
    # Load extracted pages from work dir
    from rag.pdf_ingest import load_pages_jsonl
    
    pdf_pages = {}
    pages_jsonl = work_dir / "pages.jsonl"
    
    if pages_jsonl.exists():
        all_pages = load_pages_jsonl(str(pages_jsonl))
        for page in all_pages:
            if page.source_pdf not in pdf_pages:
                pdf_pages[page.source_pdf] = []
            pdf_pages[page.source_pdf].append(page)
        
        for pdf_name in pdf_pages:
            pdf_pages[pdf_name].sort(key=lambda p: p.page)
    else:
        print(f"Warning: pages.jsonl not found at {pages_jsonl}")
    
    # Create samples
    print("=" * 60)
    print("GENERATING HYBRID UI SAMPLES")
    print("=" * 60)
    
    all_templates = STUDENT_QUESTIONS + TEACHER_QUESTIONS
    rnd = random.Random(args.seed)
    rnd.shuffle(all_templates)
    
    samples = []
    for template in all_templates[:50]:  # Take first 50
        try:
            sample = create_sample(template, pdf_pages)
            samples.append(sample)
        except Exception as e:
            print(f"⚠ Failed to create {template['slot_id']}: {e}")
            continue
    
    # Export to JSONL
    primary_path = dataset_dir / "gold_dataset_hybrid_ui_draft.jsonl"
    
    with open(primary_path, "w", encoding="utf-8") as f:
        for sample in samples:
            record = {
                "id": sample.id,
                "question": sample.question,
                "screenshot_path": sample.screenshot_path,
                "reference_answer": sample.reference_answer,
                "meta": sample.meta
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    
    print(f"\n✓ Generated {len(samples)} samples → {primary_path}")
    
    # Statistics
    by_role = {}
    by_diff = {}
    by_type = {}
    by_cat = {}
    
    for s in samples:
        role = s.meta["role"]
        diff = s.meta["difficulty"]
        qtype = s.meta["question_type"]
        cat = s.meta.get("category", "unknown")
        
        by_role[role] = by_role.get(role, 0) + 1
        by_diff[diff] = by_diff.get(diff, 0) + 1
        by_type[qtype] = by_type.get(qtype, 0) + 1
        by_cat[cat] = by_cat.get(cat, 0) + 1
    
    print("\n[STATISTICS]")
    print(f"  Total: {len(samples)}")
    print(f"\n  By role:")
    for role in sorted(by_role.keys()):
        print(f"    {role}: {by_role[role]}")
    print(f"\n  By difficulty:")
    for diff in sorted(by_diff.keys()):
        print(f"    {diff}: {by_diff[diff]}")
    print(f"\n  By question_type:")
    for qtype in sorted(by_type.keys()):
        print(f"    {qtype}: {by_type[qtype]}")
    print(f"\n  By category:")
    for cat in sorted(by_cat.keys()):
        print(f"    {cat}: {by_cat[cat]}")
    
    print(f"\n  Screenshots: {sum(1 for s in samples if s.screenshot_path)} / {len(samples)}")
    
    print("\n" + "=" * 60)
    print("DATASET GENERATION COMPLETE")
    print("=" * 60)
    print(f"\nOutput file: {primary_path}")
    print(f"\nNext steps:")
    print(f"  1. Review samples for quality")
    print(f"  2. Verify screenshot paths are correct")
    print(f"  3. Consider merging into final evaluation dataset")


if __name__ == "__main__":
    main()

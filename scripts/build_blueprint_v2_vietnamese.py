"""Build remaining70_master_blueprint_v2.csv with Vietnamese content and fixes"""
import csv
from collections import Counter

specs = [
    # TD_STUDENT_18 - Text-dominant student questions (Tiếng Việt)
    ("TD_STUDENT_18", "stu_txt_001", "student", "text_dominant", "easy", "how_to", "ClassIn-Student-Handbook.pdf", "[6]", "Account registration requirements", "Quy trình đăng ký tài khoản", "Cách đăng ký tài khoản ClassIn", "text_dominant - có hướng dẫn chi tiết trong handbook", "low", "Để đăng ký tài khoản ClassIn lần đầu cần những thông tin gì?", "Nhập email hoặc số điện thoại, tạo mật khẩu, xác minh qua SMS/email", "proposed"),
    ("TD_STUDENT_18", "stu_txt_002", "student", "text_dominant", "easy", "how_to", "ClassIn-Student-Handbook.pdf", "[10]", "Desktop installation steps", "Cài đặt ClassIn trên Windows", "Các bước cài đặt ClassIn trên máy PC", "text_dominant - hướng dẫn cài đặt", "low", "Quy trình cài đặt ClassIn trên máy tính Windows như thế nào?", "Tải từ website chính thức, vận hành installer, hoàn tất wizard", "proposed"),
    ("TD_STUDENT_18", "stu_txt_003", "student", "text_dominant", "easy", "how_to", "ClassIn-Student-Handbook.pdf", "[13]", "Login process", "Quy trình đăng nhập", "Cách đăng nhập vào ClassIn", "text_dominant - hướng dẫn login", "low", "Để đăng nhập ClassIn, cần nhập những thông tin nào?", "Số điện thoại hoặc email + mật khẩu, hoặc dùng QR code", "proposed"),
    ("TD_STUDENT_18", "stu_txt_004", "student", "text_dominant", "easy", "how_to", "ClassIn-Student-Handbook.pdf", "[30]", "Microphone settings", "Kiểm tra và cấu hình microphone", "Cách kiểm tra microphone trước lớp", "text_dominant - hướng dẫn thiết lập âm thanh", "low", "Cần kiểm tra microphone như thế nào trước khi vào lớp?", "Vào Settings, chọn thiết bị audio, kiểm tra mức âm thanh", "proposed"),
    ("TD_STUDENT_18", "stu_txt_005", "student", "text_dominant", "easy", "how_to", "ClassIn-Student-Handbook.pdf", "[26]", "Camera background setup", "Thay đổi nền camera", "Cách đổi nền cho camera", "text_dominant - hướng dẫn camera", "low", "Làm thế nào để thay đổi nền camera trong ClassIn?", "Settings > Camera > Background, chọn nền hoặc tải ảnh tùy chỉnh", "proposed"),
    ("TD_STUDENT_18", "stu_txt_006", "student", "text_dominant", "medium", "navigation", "ClassIn-Student-Handbook.pdf", "[16]", "Viewing class schedule", "Xem lịch học - Mục các buổi học sắp tới", "Cách xem lịch học sắp tới", "text_dominant - hướng dẫn điều hướng", "low", "Từ menu chính, ở đâu có thể xem danh sách lớp học sắp tới?", "Menu chính > Lịch học hoặc Lịch biểu, hiển thị ngày/giờ học", "proposed"),
    ("TD_STUDENT_18", "stu_txt_007", "student", "text_dominant", "easy", "navigation", "ClassIn-Student-Handbook.pdf", "[33]", "Assignment list access", "Truy cập danh sách bài tập", "Cách tìm danh sách bài tập cần làm", "text_dominant - hướng dẫn điều hướng", "low", "Muốn xem danh sách các bài tập cần làm ở đâu?", "Home > Hoạt động > Bài tập, lọc theo trạng thái hoặc hạn chót", "proposed"),
    ("TD_STUDENT_18", "stu_txt_008", "student", "text_dominant", "medium", "how_to", "ClassIn-Student-Handbook.pdf", "[36]", "Submitting assignments", "Nộp bài tập", "Quy trình nộp bài tập hoàn chỉnh", "text_dominant - hướng dẫn nộp bài", "low", "Cách nộp bài tập đã hoàn thành là gì?", "Tải file, thêm ghi chú nếu cần, nhấn Nộp bài, xác nhận", "proposed"),
    ("TD_STUDENT_18", "stu_txt_009", "student", "text_dominant", "medium", "how_to", "ClassIn-Student-Handbook.pdf", "[37]", "Taking quizzes", "Làm bài kiểm tra trắc nghiệm", "Cách làm bài kiểm tra trực tuyến", "text_dominant - hướng dẫn làm quiz", "low", "Các bước làm bài kiểm tra trong hệ thống là gì?", "Chọn bài kiểm tra, đọc hướng dẫn, trả lời câu hỏi, nộp bài", "proposed"),
    ("TD_STUDENT_18", "stu_txt_010", "student", "text_dominant", "medium", "how_to", "ClassIn-Student-Handbook.pdf", "[39]", "Check-in assignments", "Bài tập điểm danh định kỳ", "Cách hoàn thành bài điểm danh lặp lại", "text_dominant - hướng dẫn check-in", "low", "Làm thế nào để hoàn thành một bài check-in (bài tập định kỳ)?", "Nhấn tác vụ check-in, chọn bắt đầu, điền thông tin yêu cầu, nộp", "proposed"),
    ("TD_STUDENT_18", "stu_txt_011", "student", "text_dominant", "medium", "navigation", "ClassIn-Student-Handbook.pdf", "[41]", "Discussion participation", "Tham gia thảo luận lớp", "Cách tham gia thảo luận trên lớp", "text_dominant - hướng dẫn thảo luận", "low", "Làm thế nào để tham gia thảo luận lớp?", "Tab Thảo luận > đọc đề bài > viết bình luận > gửi", "proposed"),
    ("TD_STUDENT_18", "stu_txt_012", "student", "text_dominant", "medium", "navigation", "ClassIn-Student-Handbook.pdf", "[43]", "Accessing recorded lessons", "Xem lại bài giảng ghi âm", "Cách tìm và phát lại các buổi học ghi âm", "text_dominant - hướng dẫn xem video", "low", "Ở đâu có thể tìm và phát lại các buổi học đã ghi âm?", "Mục Bài giảng ghi âm > chọn buổi > sử dụng điều khiển phát", "proposed"),
    ("TD_STUDENT_18", "stu_txt_013", "student", "text_dominant", "easy", "troubleshooting", "ClassIn-Student-Handbook.pdf", "[11]", "Forgot password recovery", "Khôi phục mật khẩu quên", "Cách khôi phục mật khẩu", "text_dominant - hướng dẫn khôi phục", "low", "Nếu quên mật khẩu ClassIn, cần làm gì?", "Nhấn 'Quên mật khẩu', xác minh qua SĐT/email, đặt lại mật khẩu", "proposed"),
    ("TD_STUDENT_18", "stu_txt_014", "student", "text_dominant", "easy", "troubleshooting", "ClassIn-Student-Handbook.pdf", "[55]", "Device specifications", "Yêu cầu cấu hình thiết bị", "Yêu cầu hệ thống tối thiểu", "text_dominant - quy cách kỹ thuật", "low", "Cấu hình thiết bị tối thiểu để dùng ClassIn hiệu quả là gì?", "RAM, bộ xử lý, tốc độ internet, phiên bản trình duyệt, hệ điều hành", "proposed"),
    ("TD_STUDENT_18", "stu_txt_015", "student", "text_dominant", "hard", "troubleshooting", "ClassIn-Student-Handbook.pdf", "[79]", "Network connection check", "Kiểm tra kết nối mạng", "Cách kiểm tra độ ổn định kết nối internet", "text_dominant - hướng dẫn khắc phục sự cố", "low", "Làm sao kiểm tra xem kết nối internet có đủ ổn định cho lớp online?", "Kiểm tra bandwidth, chạy diagnostic mạng, kiểm tra router", "proposed"),
    ("TD_STUDENT_18", "stu_txt_016", "student", "text_dominant", "hard", "comparison", "ClassIn-Student-Handbook.pdf", "[22]", "Entry point options", "So sánh các điểm vào lớp", "So sánh mục 'To-do' vs 'Lịch học'", "text_dominant - hướng dẫn lựa chọn", "medium", "Khi nào nên dùng điểm vào 'Danh sách việc cần làm' thay vì 'Lịch học'?", "Danh sách để xử lý việc khẩn cấp, Lịch học để điều hướng có kế hoạch", "proposed"),
    ("TD_STUDENT_18", "stu_txt_017", "student", "text_dominant", "hard", "constraint_rule", "ClassIn-Student-Handbook.pdf", "[39]", "Late submission deadline", "Hạn chót nộp bài tập", "Quy tắc nộp bài sau hạn", "text_dominant - hướng dẫn chính sách", "low", "Điều gì xảy ra nếu nộp bài tập sau hạn chót?", "Có thể bị trừ điểm, tuỳ theo chính sách giáo viên cho phép", "proposed"),
    ("TD_STUDENT_18", "stu_txt_018", "student", "text_dominant", "hard", "role_permission", "ClassIn-Student-Handbook.pdf", "[70]", "Student permission restrictions", "Giới hạn quyền của sinh viên", "Quyền hạn đối với sinh viên", "text_dominant - hướng dẫn quyền hạn", "low", "Những hoạt động nào bị hạn chế đối với sinh viên chưa được cấp quyền?", "Vẽ trên bảng, tải file, chia sẻ màn hình đều cần sự cho phép", "proposed"),
    # TD_TEACHER_A_14 - Teacher text-dominant group A
    ("TD_TEACHER_A_14", "tch_txt_001", "teacher", "text_dominant", "easy", "how_to", "ClassIn-Teacher-Handbook.pdf", "[37]", "Course creation", "Tạo khóa học mới", "Các bước tạo khóa học", "text_dominant - hướng dẫn tạo khóa", "low", "Quy trình tạo khóa học mới trong hệ thống là gì?", "Menu Khóa học > Tạo khóa > nhập tên + mô tả > xuất bản", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_002", "teacher", "text_dominant", "easy", "how_to", "ClassIn-Teacher-Handbook.pdf", "[52]", "Unit organization", "Tổ chức bài học thành chương", "Cách sắp xếp bài học thành các chương/đơn vị", "text_dominant - hướng dẫn tổ chức", "low", "Làm thế nào để tổ chức các bài học thành các chương?", "Tạo chương > đặt tên > gán bài học vào chương > lưu", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_003", "teacher", "text_dominant", "easy", "navigation", "ClassIn-Teacher-Handbook.pdf", "[42]", "LMS dashboard access", "Truy cập bảng điều khiển chính", "Cách vào dashboard của hệ quản lý", "text_dominant - hướng dẫn điều hướng", "low", "Sau khi đăng nhập, làm sao để vào dashboard chính của LMS?", "Dashboard hiện ngay, hiển thị khóa học, chương, các tài nguyên", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_004", "teacher", "text_dominant", "easy", "navigation", "ClassIn-Teacher-Handbook.pdf", "[57]", "Creating lesson plans", "Tạo kế hoạch dạy học", "Cách lập kế hoạch bài giảng", "text_dominant - hướng dẫn lập kế hoạch", "low", "Ở đâu trong hệ thống có thể tạo kế hoạch giảng dạy?", "Khóa học > Mục Kế hoạch dạy học, tạo và chỉnh sửa trước lớp", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_005", "teacher", "text_dominant", "easy", "role_permission", "ClassIn-Teacher-Handbook.pdf", "[16]", "Co-teacher access", "Quyền hạn của giáo viên phụ", "Những chức năng của giáo viên phụ", "text_dominant - hướng dẫn quyền hạn", "low", "Giáo viên phụ có thể thực hiện những chức năng nào trong lớp?", "Hỗ trợ nội dung, giúp sinh viên, kiểm soát ở mức lớp học", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_006", "teacher", "text_dominant", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[60]", "Recording settings", "Cấu hình ghi âm các buổi học", "Cách thiết lập ghi âm trước lớp", "text_dominant - cấu hình ghi âm", "low", "Cách cấu hình settings ghi âm trước bài giảng?", "Tạo bài học > settings ghi âm > chọn loại ghi > đặt mã hóa", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_007", "teacher", "text_dominant", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[58]", "Adding students to lesson", "Thêm sinh viên vào bài học", "Cách thêm sinh viên tham gia bài cụ thể", "text_dominant - quản lý học sinh", "low", "Cách thêm sinh viên vào một bài học cụ thể?", "Tạo bài học > trường thêm SV > tìm theo tên/mã > xác nhận", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_008", "teacher", "text_dominant", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[64]", "Scheduling lessons", "Lên lịch và xuất bản bài học", "Quy trình lên lịch và công bố bài học", "text_dominant - lên lịch bài học", "low", "Trình tự chính xác để lên lịch và xuất bản một bài học?", "Đặt thời gian > cấu hình settings > lưu nháp > xuất bản sẵn", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_009", "teacher", "text_dominant", "medium", "navigation", "ClassIn-Teacher-Handbook.pdf", "[52]", "Course announcements", "Đăng thông báo lớp học", "Cách đăng thông báo cho tất cả sinh viên", "text_dominant - quản lý thông báo", "low", "Ở đâu để đăng thông báo mà tất cả sinh viên lớp có thể thấy?", "Khóa học > Thông báo > viết nội dung > phát sóng", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_010", "teacher", "text_dominant", "medium", "navigation", "ClassIn-Teacher-Handbook.pdf", "[42]", "Viewing grades", "Xem điểm sinh viên", "Cách kiểm tra điểm và tiến độ của từng sinh viên", "text_dominant - theo dõi điểm", "low", "Làm sao để kiểm tra điểm và tiến độ học tập của sinh viên?", "Khóa học > Điểm > chọn SV > xem điểm bài tập/bài test", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_011", "teacher", "text_dominant", "hard", "troubleshooting", "ClassIn-Teacher-Handbook.pdf", "[14]", "Student enrollment", "Ghi danh sinh viên vào khóa", "Cách đăng ký/ghi danh sinh viên", "text_dominant - đăng ký sinh viên", "low", "Cách để ghi danh sinh viên vào khóa học?", "Khóa học > Sinh viên > Thêm, nhập theo danh sách, hoặc link chia sẻ", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_012", "teacher", "text_dominant", "medium", "troubleshooting", "ClassIn-Teacher-Handbook.pdf", "[195]", "Audio failure troubleshoot", "Khắc phục microphone hỏng trong lớp", "Xử lý khi microphone không hoạt động giữa lớp", "text_dominant - khắc phục sự cố âm thanh", "low", "Cần làm gì khi microphone bị lỗi giữa buổi giảng trực tuyến?", "Kiểm tra settings thiết bị, test mic, kết nối lại, dùng thiết bị khác", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_013", "teacher", "text_dominant", "hard", "comparison", "ClassIn-Teacher-Handbook.pdf", "[57]", "Publishing vs drafting", "So sánh xuất bản và lưu nháp", "Khi nào nên xuất bản vs giữ nháp", "text_dominant - hướng dẫn quyết định", "medium", "Khi nào nên xuất bản bài học thay vì giữ nháp?", "Nháp để chuẩn bị, xuất bản khi SV cần truy cập ngay", "proposed"),
    ("TD_TEACHER_A_14", "tch_txt_014", "teacher", "text_dominant", "hard", "constraint_rule", "ClassIn-Teacher-Handbook.pdf", "[52]", "Required fields", "Trường bắt buộc khi tạo khóa", "Những trường bắt buộc khi tạo khóa học", "text_dominant - yêu cầu trường", "low", "Những trường nào phải điền bắt buộc khi tạo khóa học?", "Tên khóa + mô tả là bắt buộc, các trường khác tùy chọn", "proposed"),
    # TD_TEACHER_B_13 - Teacher text-dominant group B
    ("TD_TEACHER_B_13", "tch_txt_015", "teacher", "text_dominant", "easy", "how_to", "ClassIn-Teacher-Handbook.pdf", "[115]", "Creating assignments", "Tạo bài tập và mẫu", "Cách tạo bài tập trong hệ thống", "text_dominant - tạo bài tập", "low", "Cách tạo bài tập trong hệ thống là gì?", "Khóa học > Bài tập > Tạo > nhập tên + mô tả + hạn chót", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_016", "teacher", "text_dominant", "easy", "how_to", "ClassIn-Teacher-Handbook.pdf", "[140]", "Auto-grading setup", "Thiết lập tự động chấm điểm quiz", "Cách bật tự động chấm điểm", "text_dominant - cấu hình chấm điểm", "low", "Làm sao để bật tự động chấm điểm cho bài kiểm tra?", "Settings quiz > bật auto-grade > cấu hình điểm từng câu", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_017", "teacher", "text_dominant", "easy", "navigation", "ClassIn-Teacher-Handbook.pdf", "[45]", "Accessing learning materials", "Truy cập thư viện tài nguyên", "Cách tìm và quản lý tài liệu đã tải", "text_dominant - quản lý tài nguyên", "low", "Ở đâu có thể tìm và tổ chức tài liệu giảng dạy đã tải?", "Khóa học > Tài nguyên, sắp xếp theo danh mục, quản lý quyền", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_018", "teacher", "text_dominant", "easy", "navigation", "ClassIn-Teacher-Handbook.pdf", "[48]", "Messaging students", "Gửi tin nhắn riêng cho sinh viên", "Cách nhắn tin trực tiếp một sinh viên", "text_dominant - gửi thông điệp", "low", "Làm sao để gửi tin nhắn riêng cho một sinh viên?", "Hồ sơ SV > Gửi tin nhắn, hoặc Tab Tin nhắn > soạn > gửi", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_019", "teacher", "text_dominant", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[125]", "Group assignments", "Tạo bài tập nhóm", "Cách thiết lập bài tập hợp tác nhóm", "text_dominant - bài tập nhóm", "low", "Cách tạo bài tập nhóm cho sinh viên làm dự án?", "Bài tập > chế độ nhóm > gán đội > đặt quy tắc cộng tác", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_020", "teacher", "text_dominant", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[150]", "Providing feedback", "Cung cấp phản hồi cho bài làm", "Cách viết phản hồi chi tiết cho bài của sinh viên", "text_dominant - cho nhận xét", "low", "Làm thế nào để viết phản hồi chi tiết về bài tập của sinh viên?", "Giao diện chấm > thêm bình luận > làm nổi bật vấn đề > lưu", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_021", "teacher", "text_dominant", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[170]", "Exporting records", "Xuất bản ghi chép lớp", "Cách xuất dữ liệu sinh viên và điểm danh", "text_dominant - xuất dữ liệu", "low", "Cách xuất bản ghi chép sinh viên và dữ liệu điểm danh?", "Mục Báo cáo > chọn loại dữ liệu > chọn định dạng (CSV/PDF) > tải", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_022", "teacher", "text_dominant", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[35]", "Office hours setup", "Thiết lập giờ làm việc", "Cách đặt và thông báo giờ hỏi đáp", "text_dominant - thiết lập giờ hỏi đáp", "low", "Cách thiết lập và công bố giờ hỏi đáp của mình?", "Cài đặt hồ sơ > đặt khung giờ > sinh viên có thể đặt lịch", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_023", "teacher", "text_dominant", "medium", "troubleshooting", "ClassIn-Teacher-Handbook.pdf", "[65]", "Late submission requests", "Xử lý yêu cầu nộp muộn", "Cách xử lý đơn xin gia hạn hạn chót", "text_dominant - xử lý yêu cầu", "low", "Cách xử lý yêu cầu gia hạn hạn chót của sinh viên?", "Xem yêu cầu > điều chỉnh hạn chót > thông báo cho SV > cập nhật hệ thống", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_024", "teacher", "text_dominant", "hard", "troubleshooting", "ClassIn-Teacher-Handbook.pdf", "[190]", "Recovering recordings", "Phục hồi bản ghi bài học", "Xử lý khi bản ghi bài học bị mất hoặc hỏng", "text_dominant - khôi phục ghi âm", "low", "Cần làm gì nếu bản ghi bài học bị mất hoặc hỏng?", "Kiểm tra lưu trữ > liên hệ hỗ trợ > khôi phục từ backup", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_025", "teacher", "text_dominant", "hard", "comparison", "ClassIn-Teacher-Handbook.pdf", "[130]", "Synchronous vs asynchronous", "So sánh phản hồi trực tiếp vs xem lại", "Khi nào nên dùng phản hồi trực tiếp vs xem lại ghi âm", "text_dominant - lựa chọn cách phản hồi", "medium", "Khi nào nên dùng phản hồi trực tiếp thay vì xem lại ghi âm?", "Trực tiếp cho tương tác, ghi âm cho linh hoạt và tôn trọng tốc độ SV", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_026", "teacher", "text_dominant", "hard", "comparison", "ClassIn-Teacher-Handbook.pdf", "[55]", "Rescheduling classes", "Sắp xếp lại lịch lớp bị hủy", "Quy trình tốt nhất để dời lớp học bị hủy", "text_dominant - sắp xếp lại lịch", "medium", "Quy trình tốt nhất để dời buổi lớp bị hủy là gì?", "Thông báo SV sớm > đề xuất thời gian thay thế > cập nhật lịch", "proposed"),
    ("TD_TEACHER_B_13", "tch_txt_027", "teacher", "text_dominant", "hard", "constraint_rule", "ClassIn-Teacher-Handbook.pdf", "[165]", "Student data privacy", "Bảo vệ dữ liệu sinh viên", "Yêu cầu bảo mật dữ liệu sinh viên", "text_dominant - bảo vệ dữ liệu", "low", "Dữ liệu sinh viên nào phải được giữ bí mật?", "Thông tin cá nhân, điểm số, liên lạc chỉ chia sẻ khi có mục đích", "proposed"),
    # UIE_STUDENT_10 - UI-essential student questions
    ("UIE_STUDENT_10", "stu_uie_001", "student", "ui_essential", "easy", "state_recognition", "ClassIn-Student-Handbook.pdf", "[72]", "Connection status indicator", "Biểu tượng trạng thái kết nối", "Dấu hiệu chỉ bạn đã kết nối lớp", "ui_essential - nhận biết trạng thái UI", "low", "Biểu tượng nào trên màn hình cho biết bạn đã kết nối vào lớp?", "Chấm xanh hoặc badge 'Đã kết nối' ở góc trên cùng", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_002", "student", "ui_essential", "easy", "role_permission", "ClassIn-Student-Handbook.pdf", "[27]", "Help signal button", "Nút báo hiệu lỗi kỹ thuật", "Cách báo hiệu giáo viên về sự cố kỹ thuật", "ui_essential - sử dụng phần tử UI", "low", "Cách báo cho giáo viên biết bạn gặp sự cố kỹ thuật?", "Nút giơ tay, nút trợ giúp, hoặc gửi tin nhắn hỗ trợ", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_003", "student", "ui_essential", "medium", "how_to", "ClassIn-Student-Handbook.pdf", "[68]", "Mic mute toggle", "Nút tắt/bật microphone", "Cách tắt hoặc bật microphone trong quá trình lớp", "ui_essential - thao tác UI âm thanh", "low", "Làm sao để tắt hoặc bật microphone trong lớp?", "Nhấn biểu tượng mic trên thanh công cụ, dấu X đỏ = đã tắt", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_004", "student", "ui_essential", "medium", "navigation", "ClassIn-Student-Handbook.pdf", "[77]", "Materials tab access", "Tab truy cập tài liệu chia sẻ", "Cách tìm tài liệu giáo viên chia sẻ trong buổi học", "ui_essential - định vị tab tài nguyên", "low", "Cần nhấn vào đâu để mở tài liệu giáo viên chia sẻ?", "Tab Tài liệu hoặc menu thả xuống, hiển thị trong lớp trực tiếp", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_005", "student", "ui_essential", "medium", "troubleshooting", "ClassIn-Student-Handbook.pdf", "[73]", "Video preview check", "Cửa sổ xem trước video của bạn", "Cách kiểm tra camera của bạn có được phát hay không", "ui_essential - sử dụng cửa sổ xem trước", "low", "Làm sao biết camera của bạn có được phát cho người khác?", "Cửa sổ xem trước cho thấy video, người khác xác nhận trên chat", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_006", "student", "ui_essential", "hard", "troubleshooting", "ClassIn-Student-Handbook.pdf", "[76]", "Reconnection popup flow", "Pop-up tái kết nối tự động", "Cách xử lý khi mất kết nối giữa lớp", "ui_essential - thao tác popup tái kết nối", "low", "Cần làm gì nếu bị mất kết nối từ lớp?", "Chờ popup tái kết nối tự động, nhấn 'Tham gia lại', vào lớp", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_007", "student", "ui_essential", "hard", "constraint_rule", "ClassIn-Student-Handbook.pdf", "[29]", "Toolbar disabled state", "Thanh công cụ khi chưa được cấp quyền", "Tình trạng các nút khi giáo viên chưa cho phép", "ui_essential - nhận biết trạng thái vô hiệu hóa", "medium", "Điều gì xảy ra với thanh công cụ khi giáo viên chưa cho phép?", "Nút vẽ và tương tác bị tắt (xám), chỉ chat và giơ tay hoạt động", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_008", "student", "ui_essential", "hard", "state_recognition", "ClassIn-Student-Handbook.pdf", "[70]", "Whiteboard vs screen share", "Phân biệt bảng trắng với chia sẻ màn hình", "Cách nhận biết giáo viên đang dùng bảng trắng hay chiếu màn hình", "ui_essential - nhận biết loại chia sẻ", "medium", "Làm sao biết giáo viên đang dùng bảng trắng hay chiếu bài thuyết trình?", "Bảng trắng có công cụ vẽ, bài chiếu có nút điều khiển trang", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_009", "student", "ui_essential", "hard", "state_recognition", "ClassIn-Student-Handbook.pdf", "[75]", "On-stage visual indicator", "Dấu hiệu được lên sân khấu", "Biểu tượng cho biết bạn được lên sân khấu", "ui_essential - nhận biết trạng thái sân khấu", "medium", "Biểu tượng nào cho biết bạn được lên sân khấu để vẽ?", "Video của bạn dịch chuyển lên vị trí nổi bật trên màn hình", "proposed"),
    ("UIE_STUDENT_10", "stu_uie_010", "student", "ui_essential", "hard", "role_permission", "ClassIn-Student-Handbook.pdf", "[28]", "Permission grant notification", "Thông báo cấp quyền vẽ", "Cách biết giáo viên vừa cho phép bạn vẽ", "ui_essential - nhận biết thông báo quyền", "medium", "Làm sao biết giáo viên vừa cho phép bạn vẽ?", "Pop-up thông báo, công cụ bị vô hiệu hóa bây giờ sáng, UI làm mới", "proposed"),
    # UIE_TEACHER_A_8 - UI-essential teacher group A
    ("UIE_TEACHER_A_8", "tch_uie_001", "teacher", "ui_essential", "easy", "state_recognition", "ClassIn-Teacher-Handbook.pdf", "[150]", "Attendance counter display", "Bộ đếm sinh viên tham dự", "Vị trí hiển thị số sinh viên đang tham gia", "ui_essential - đọc chỉ số tham dự", "low", "Ở đâu trên màn hình hiển thị số sinh viên tham dự lớp?", "Ở trên cùng cửa sổ lớp, thống kê hiện tại / tổng số SV", "proposed"),
    ("UIE_TEACHER_A_8", "tch_uie_002", "teacher", "ui_essential", "easy", "role_permission", "ClassIn-Teacher-Handbook.pdf", "[158]", "Permission grant button", "Nút cấp quyền cho sinh viên", "Cách cấp quyền sân khấu cho sinh viên từ xa", "ui_essential - nhấn nút cấp quyền", "low", "Cách cấp quyền vẽ cho sinh viên từ xa?", "Chuột phải tên SV > cấp quyền, hoặc dùng bảng điều khiển quyền", "proposed"),
    ("UIE_TEACHER_A_8", "tch_uie_003", "teacher", "ui_essential", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[162]", "Custom screen area", "Chia sẻ vùng màn hình tùy chỉnh", "Cách chia sẻ chỉ một phần của màn hình", "ui_essential - cấu hình vùng chia sẻ", "low", "Cách giới hạn chia sẻ màn hình chỉ một phần cụ thể?", "Chế độ Vùng tùy chỉnh, vẽ ranh giới, sinh viên chỉ thấy vùng đó", "proposed"),
    ("UIE_TEACHER_A_8", "tch_uie_004", "teacher", "ui_essential", "medium", "navigation", "ClassIn-Teacher-Handbook.pdf", "[159]", "Toolbox button location", "Nút Hộp công cụ ở đâu", "Vị trí nút để mở hộp công cụ", "ui_essential - định vị nút Toolbox", "low", "Nút Hộp công cụ ở đâu trên giao diện?", "Thanh công cụ bên phải, biểu tượng cặp sách, nhấn để mở menu", "proposed"),
    ("UIE_TEACHER_A_8", "tch_uie_005", "teacher", "ui_essential", "medium", "state_recognition", "ClassIn-Teacher-Handbook.pdf", "[161]", "Share active status", "Biểu tượng đang chia sẻ màn hình", "Dấu hiệu cho biết bạn đang chia sẻ màn hình", "ui_essential - nhận biết trạng thái chia sẻ", "medium", "Làm sao xác nhận rằng bạn đang chia sẻ màn hình?", "Viền nổi xung quanh vùng chia sẻ, trạng thái ghi 'Đang phát sóng'", "proposed"),
    ("UIE_TEACHER_A_8", "tch_uie_006", "teacher", "ui_essential", "hard", "troubleshooting", "ClassIn-Teacher-Handbook.pdf", "[165]", "Stop sharing button", "Nút ngừng chia sẻ màn hình", "Cách dừng chia sẻ nhưng vẫn ở trong lớp", "ui_essential - nhấn nút dừng chia sẻ", "low", "Cách dừng chia sẻ màn hình nhưng vẫn ở lớp?", "Nhấn nút Dừng/Kết thúc chia sẻ, xác nhận, màn hình ẩn", "proposed"),
    ("UIE_TEACHER_A_8", "tch_uie_007", "teacher", "ui_essential", "hard", "comparison", "ClassIn-Teacher-Handbook.pdf", "[160]", "Choosing sharing mode", "Lựa chọn giữa Mở File vs Chia sẻ Màn hình", "Khi nào dùng Mở File thay vì Chia sẻ màn hình", "ui_essential - lựa chọn chế độ chia sẻ", "medium", "Khi nào nên dùng Mở File thay vì Chia sẻ Màn hình?", "Mở File cho tài liệu cụ thể, Chia sẻ cho demo tác vụ trực tiếp", "proposed"),
    ("UIE_TEACHER_A_8", "tch_uie_008", "teacher", "ui_essential", "hard", "state_recognition", "ClassIn-Teacher-Handbook.pdf", "[157]", "Recording indicator", "Dấu hiệu bài học đang được ghi âm", "Biểu tượng cho biết lớp đang ghi âm", "ui_essential - nhận biết trạng thái ghi hình", "medium", "Biểu tượng nào cho biết bài học đang ghi âm?", "Chấm đỏ, bộ đếm thời gian, hoặc badge 'Đang ghi âm' trên màn hình", "proposed"),
    # UIE_TEACHER_B_7 - UI-essential teacher group B
    ("UIE_TEACHER_B_7", "tch_uie_009", "teacher", "ui_essential", "easy", "state_recognition", "ClassIn-Teacher-Handbook.pdf", "[163]", "Chat notification badge", "Biểu tượng tin nhắn mới", "Dấu hiệu có tin nhắn từ sinh viên", "ui_essential - nhận biết thông báo chat", "low", "Làm sao biết sinh viên vừa gửi tin nhắn?", "Tab Chat hiển thị số chưa đọc, xem trước tin nhắn, hoặc badge", "proposed"),
    ("UIE_TEACHER_B_7", "tch_uie_010", "teacher", "ui_essential", "easy", "role_permission", "ClassIn-Teacher-Handbook.pdf", "[158]", "Hand raise queue", "Hàng chờ giơ tay sinh viên", "Cách nhận thông báo sinh viên giơ tay", "ui_essential - nhận biết hàng chờ giơ tay", "low", "Làm sao biết sinh viên vừa giơ tay?", "Pop-up thông báo, bảng hàng chờ giơ tay hiển thị SV chờ", "proposed"),
    ("UIE_TEACHER_B_7", "tch_uie_011", "teacher", "ui_essential", "medium", "how_to", "ClassIn-Teacher-Handbook.pdf", "[169]", "Annotation tools", "Công cụ chú thích để sửa bài", "Cách vẽ/ghi chú trên bài làm của sinh viên", "ui_essential - sử dụng công cụ vẽ", "low", "Cách vẽ trên bài làm của sinh viên để nhận xét?", "Chọn công cụ bút, chọn màu, vẽ trên bài hiển thị, lưu", "proposed"),
    ("UIE_TEACHER_B_7", "tch_uie_012", "teacher", "ui_essential", "medium", "troubleshooting", "ClassIn-Teacher-Handbook.pdf", "[164]", "Chat management", "Quản lý tin nhắn chat dài", "Cách sắp xếp khi chat quá nhiều tin nhắn", "ui_essential - quản lý giao diện chat", "low", "Cách xử lý khi có quá nhiều tin nhắn trong chat?", "Lưu trữ cũ, xóa lịch sử, hoặc dùng chế độ thread", "proposed"),
    ("UIE_TEACHER_B_7", "tch_uie_013", "teacher", "ui_essential", "hard", "navigation", "ClassIn-Teacher-Handbook.pdf", "[168]", "Poll tool location", "Vị trí công cụ thăm dò ý kiến", "Cách mở tính năng thăm dò/bình chọn", "ui_essential - định vị công cụ poll", "low", "Ở đâu trong menu để tìm công cụ thăm dò ý kiến?", "Hộp công cụ > Công cụ tương tác > Thăm dò, hoặc tìm kiếm", "proposed"),
    ("UIE_TEACHER_B_7", "tch_uie_014", "teacher", "ui_essential", "hard", "constraint_rule", "ClassIn-Teacher-Handbook.pdf", "[155]", "Permission revoke effect", "Tác dụng tắt quyền sinh viên", "Điều gì xảy ra khi bạn thu hồi quyền vẽ", "ui_essential - nhận biết hiệu ứng thu hồi quyền", "medium", "Điều gì xảy ra với thanh công cụ SV khi bạn thu hồi quyền?", "Công cụ bị tắt thành xám, SV chỉ có thể gọi và chat", "proposed"),
    ("UIE_TEACHER_B_7", "tch_uie_015", "teacher", "ui_essential", "medium", "constraint_rule", "ClassIn-Teacher-Handbook.pdf", "[166]", "On-stage limit", "Giới hạn số sinh viên trên sân khấu", "Số lượng sinh viên tối đa được lên sân khấu cùng lúc", "ui_essential - hiểu giới hạn công suất", "medium", "Tối đa bao nhiêu sinh viên có thể lên sân khấu vẽ cùng lúc?", "Giới hạn kỹ thuật có thể cấu hình, thường 4-6, còn lại là khán giả", "proposed"),
]

# Build CSV rows
csv_rows = []
for row_data in specs:
    batch, planned_id, role, context_type, difficulty, qtype, pdf, pages, screenshot, anchor, handbook_support, why_fit, overlap_risk, question, answer, status = row_data
    
    csv_rows.append({
        'batch_name': batch,
        'planned_id': planned_id,
        'role': role,
        'context_type': context_type,
        'difficulty': difficulty,
        'question_type': qtype,
        'source_pdf': pdf,
        'source_pages': pages,
        'screenshot_candidate': screenshot,
        'visible_anchor_summary': anchor,
        'handbook_support_summary': handbook_support,
        'why_context_fit': why_fit,
        'overlap_risk_with_hybrid50': overlap_risk,
        'question_seed': question,
        'reference_answer_seed': answer,
        'status': status
    })

# Validation
print("REMAINING 70 BLUEPRINT V2 VALIDATION")
print("=" * 80)

total = len(csv_rows)
print(f"\nTotal rows: {total}")
assert total == 70, f"Expected 70, got {total}"

ctx_counts = Counter(r['context_type'] for r in csv_rows)
print(f"\nContext types:")
for ctx in ['text_dominant', 'ui_essential']:
    count = ctx_counts[ctx]
    expected = 45 if ctx == 'text_dominant' else 25
    status = "✓" if count == expected else "✗"
    print(f"  {status} {ctx}: {count} (expected {expected})")

role_counts = Counter(r['role'] for r in csv_rows)
print(f"\nRole distribution:")
for role in ['student', 'teacher']:
    count = role_counts[role]
    expected = 28 if role == 'student' else 42
    status = "✓" if count == expected else "✗"
    print(f"  {status} {role}: {count} (expected {expected})")

diff_counts = Counter(r['difficulty'] for r in csv_rows)
print(f"\nDifficulty:")
for diff in ['easy', 'medium', 'hard']:
    count = diff_counts[diff]
    expected = {'easy': 23, 'medium': 26, 'hard': 21}[diff]
    status = "✓" if count == expected else "✗"
    print(f"  {status} {diff}: {count} (expected {expected})")

ids = [r['planned_id'] for r in csv_rows]
assert len(ids) == len(set(ids)), "Duplicate IDs"
print(f"\nID uniqueness: ✓ All 70 unique")

batch_counts = Counter(r['batch_name'] for r in csv_rows)
print(f"\nBatch counts:")
expected_batches = {'TD_STUDENT_18': 18, 'TD_TEACHER_A_14': 14, 'TD_TEACHER_B_13': 13, 'UIE_STUDENT_10': 10, 'UIE_TEACHER_A_8': 8, 'UIE_TEACHER_B_7': 7}
for batch, expected in sorted(expected_batches.items()):
    actual = batch_counts[batch]
    status = "✓" if actual == expected else "✗"
    print(f"  {status} {batch}: {actual} (expected {expected})")

# Check Vietnamese content
vi_seeds = [r['question_seed'] for r in csv_rows if any(ord(c) > 127 for c in r['question_seed'])]
vi_answers = [r['reference_answer_seed'] for r in csv_rows if any(ord(c) > 127 for c in r['reference_answer_seed'])]
print(f"\nVietnamese content check:")
print(f"  ✓ question_seed in Vietnamese: {len(vi_seeds)} / {total}")
print(f"  ✓ reference_answer_seed in Vietnamese: {len(vi_answers)} / {total}")

print("\n" + "=" * 80)

# Write CSV
output_file = 'dataset/remaining70_master_blueprint_v2.csv'
fieldnames = ['batch_name', 'planned_id', 'role', 'context_type', 'difficulty', 'question_type',
              'source_pdf', 'source_pages', 'screenshot_candidate', 'visible_anchor_summary',
              'handbook_support_summary', 'why_context_fit', 'overlap_risk_with_hybrid50',
              'question_seed', 'reference_answer_seed', 'status']

with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(csv_rows)

print(f"✓ Written {len(csv_rows)} rows to {output_file}")

"""Build master blueprint for remaining 70 questions"""
import csv
from collections import defaultdict

# Define the 6 batches with exact specifications
blueprint_rows = []

# Batch 1: TD_STUDENT_18
# Total 18, easy 8, medium 7, hard 3
# question_type: how_to 7, navigation 4, troubleshooting 3, comparison 1, constraint_rule 1, role_permission 2
batch1_specs = [
    ("stu_txt_001", "student", "text_dominant", "easy", "how_to", "ClassIn-Student-Handbook.pdf", [6], "Account registration requirements and steps",
     "Account setup", "What are the minimum requirements to register a ClassIn account?", "Step-by-step account registration with email/phone options", "low"),
    ("stu_txt_002", "student", "text_dominant", "easy", "how_to", "ClassIn-Student-Handbook.pdf", [10], "Desktop download and installation",
     "Windows installation", "How do you install ClassIn on Windows PC for the first time?", "Download from official site, run installer, complete setup wizard", "low"),
    ("stu_txt_003", "student", "text_dominant", "easy", "how_to", ["ClassIn-Student-Handbook.pdf", 13, "Login process with credentials"],
     "Login steps", "What information do you need to enter when logging into ClassIn?", "Phone number or email + password after QR scan or manual entry", "low"),
    ("stu_txt_004", "student", "text_dominant", "easy", "how_to", ["ClassIn-Student-Handbook.pdf", 30, "Device settings and microphone check"],
     "Audio setup", "How do you check and configure your microphone before entering a class?", "Settings menu, select audio device, test microphone levels", "low"),
    ("stu_txt_005", "student", "text_dominant", "easy", "how_to", ["ClassIn-Student-Handbook.pdf", 26, "Camera background setup and effects"],
     "Camera background", "What are the steps to change your camera background in ClassIn?", "Settings > camera > background options, upload custom image", "low"),
    ("stu_txt_006", "student", "text_dominant", "easy", "navigation", ["ClassIn-Student-Handbook.pdf", 16, "Viewing class schedule and upcoming lessons"],
     "Class schedule view", "From the main menu, where do you go to see your upcoming classes?", "Class schedule or calendar section showing upcoming lesson dates/times", "low"),
    ("stu_txt_007", "student", "text_dominant", "easy", "navigation", ["ClassIn-Student-Handbook.pdf", 33, "Accessing assignment list and status"],
     "Assignment list", "How do you find the list of assignments you need to complete?", "Home > Activities > Assignments, filter by status or due date", "low"),
    ("stu_txt_008", "student", "text_dominant", "medium", "how_to", ["ClassIn-Student-Handbook.pdf", 36, "Submitting completed assignments"],
     "Assignment submission", "What is the proper procedure to submit a completed assignment?", "Upload file, add notes if needed, click Submit, confirm confirmation", "low"),
    ("stu_txt_009", "student", "text_dominant", "medium", "how_to", ["ClassIn-Student-Handbook.pdf", 37, "Taking online quizzes and tests"],
     "Quiz process", "What steps do you follow when taking a quiz in the system?", "Select quiz, read instructions, answer questions, submit for grading", "low"),
    ("stu_txt_010", "student", "text_dominant", "medium", "how_to", ["ClassIn-Student-Handbook.pdf", 39, "Check-in recurring assignments"],
     "Check-in assignment", "How do you complete a check-in (recurring assignment)?", "Click check-in task, select start, complete required fields, submit", "low"),
    ("stu_txt_011", "student", "text_dominant", "medium", "navigation", ["ClassIn-Student-Handbook.pdf", 41, "Posting discussion replies and viewing threads"],
     "Discussion participation", "How do you participate in class discussions?", "Navigate to Discussion tab, read prompt, compose reply, post message", "low"),
    ("stu_txt_012", "student", "text_dominant", "medium", "navigation", ["ClassIn-Student-Handbook.pdf", 43, "Accessing recorded lessons playback"],
     "Video playback", "Where do you find and play back previously recorded class sessions?", "Recorded Lessons section, click session, playback controls available", "low"),
    ("stu_txt_013", "student", "text_dominant", "medium", "troubleshooting", ["ClassIn-Student-Handbook.pdf", 11, "Troubleshoot forgot password"],
     "Password recovery", "What should you do if you forget your ClassIn password?", "Use 'Forgot Password' link, verify via phone/email, reset password", "low"),
    ("stu_txt_014", "student", "text_dominant", "medium", "troubleshooting", ["ClassIn-Student-Handbook.pdf", 55, "Device compatibility and system requirements"],
     "Device requirements", "What are the minimum device specifications to use ClassIn effectively?", "RAM, processor, internet speed, browser version, OS compatibility", "low"),
    ("stu_txt_015", "student", "text_dominant", "medium", "troubleshooting", ["ClassIn-Student-Handbook.pdf", 79, "General network connection issues"],
     "Network troubleshooting", "How can you check if your internet connection is stable for online class?", "Bandwidth test, run network diagnostic, check router connection", "low"),
    ("stu_txt_016", "student", "text_dominant", "hard", "comparison", ["ClassIn-Student-Handbook.pdf", 22, "Entry point options for joining class"],
     "Entry point comparison", "When is it better to use 'To-do list' entry point vs. 'Class schedule'?", "To-do for urgent tasks, schedule for planned navigation", "medium"),
    ("stu_txt_017", "student", "text_dominant", "hard", "constraint_rule", ["ClassIn-Student-Handbook.pdf", 39, "Assignment submission deadline rules"],
     "Submission deadline", "What happens if you submit an assignment after the deadline?", "Late submission rules, points deduction, instructor acceptance policy", "low"),
    ("stu_txt_018", "student", "text_dominant", "hard", "role_permission", ["ClassIn-Student-Handbook.pdf", 70, "Student permission levels and restrictions"],
     "Student permissions", "What activities are restricted for students without teacher permission?", "Drawing on board, file upload, screen sharing all require grant", "low"),
]

# Batch 2: TD_TEACHER_A_14
# Total 14, easy 5, medium 6, hard 3
# question_type: how_to 4, navigation 3, troubleshooting 3, comparison 1, constraint_rule 1, role_permission 2
batch2_specs = [
    ("tch_txt_001", "teacher", "text_dominant", "easy", "how_to", ["ClassIn-Teacher-Handbook.pdf", 37, "Creating and launching a course"],
     "Course creation", "What are the basic steps to create a new course in the system?", "Courses menu, create course, set course name, add description, publish", "low"),
    ("tch_txt_002", "teacher", "text_dominant", "easy", "how_to", ["ClassIn-Teacher-Handbook.pdf", 52, "Organizing lessons into units/chapters"],
     "Unit organization", "How do you organize multiple lessons into units for a course?", "Create unit, set unit name, assign lessons to unit, save", "low"),
    ("tch_txt_003", "teacher", "text_dominant", "easy", "navigation", ["ClassIn-Teacher-Handbook.pdf", 42, "Accessing the LMS dashboard and main menu"],
     "LMS navigation", "How do you navigate to the main LMS dashboard after logging in?", "Dashboard appears after login, shows courses, units, and resources", "low"),
    ("tch_txt_004", "teacher", "text_dominant", "easy", "navigation", ["ClassIn-Teacher-Handbook.pdf", 57, "Creating and editing lesson plans"],
     "Lesson planning", "Where do you go in the system to create a teaching plan?", "Courses > Teaching Plan section, create and edit before class", "low"),
    ("tch_txt_005", "teacher", "text_dominant", "easy", "role_permission", ["ClassIn-Teacher-Handbook.pdf", 16, "Access control for co-teachers"],
     "Co-teacher access", "What functions can a co-teacher perform in a lesson?", "Can help with content, assist students, limited to class-level control", "low"),
    ("tch_txt_006", "teacher", "text_dominant", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 60, "Recording settings and video encryption"],
     "Recording setup", "How do you configure recording settings before a lesson?", "Create lesson > recording settings, choose record type, set encryption", "low"),
    ("tch_txt_007", "teacher", "text_dominant", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 58, "Adding students as participants to lesson"],
     "Participant management", "How do you add students to a specific lesson?", "Create lesson, add students field, search by name/ID, confirm", "low"),
    ("tch_txt_008", "teacher", "text_dominant", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 64, "Scheduling and publishing lessons"],
     "Lesson scheduling", "What is the correct sequence to schedule and publish a lesson?", "Set time, configure settings, save as draft, publish when ready", "low"),
    ("tch_txt_009", "teacher", "text_dominant", "medium", "navigation", ["ClassIn-Teacher-Handbook.pdf", 52, "Managing course announcements"],
     "Announcements", "Where do you post course announcements that all students see?", "Course > Announcements section, compose and broadcast message", "low"),
    ("tch_txt_010", "teacher", "text_dominant", "medium", "navigation", ["ClassIn-Teacher-Handbook.pdf", 42, "Viewing student progress and grades"],
     "Grade tracking", "How do you check individual student progress and grades?", "Course > Grades, select student, view assignment/test scores", "low"),
    ("tch_txt_011", "teacher", "text_dominant", "medium", "troubleshooting", ["ClassIn-Teacher-Handbook.pdf", 14, "Student account creation and enrollment"],
     "Student enrollment", "How do you enroll students into your course?", "Courses > Students > Add, bulk import, or sharing enrollment link", "low"),
    ("tch_txt_012", "teacher", "text_dominant", "medium", "troubleshooting", ["ClassIn-Teacher-Handbook.pdf", 195, "Audio failure during live class"],
     "Audio troubleshooting", "What should you do if your microphone stops working mid-class?", "Check device settings, test audio, reconnect mic, or use alternate", "low"),
    ("tch_txt_013", "teacher", "text_dominant", "hard", "comparison", ["ClassIn-Teacher-Handbook.pdf", 57, "Publishing vs. drafting a lesson"],
     "Publish decision", "When should you publish a lesson vs. keeping it as draft?", "Draft for prep work, publish when students need immediate access", "medium"),
    ("tch_txt_014", "teacher", "text_dominant", "hard", "constraint_rule", ["ClassIn-Teacher-Handbook.pdf", 52, "Required vs. optional course fields"],
     "Required fields", "Which fields are mandatory when creating a course?", "Course name and description required, others optional for setup", "low"),
]

# Batch 3: TD_TEACHER_B_13
# Total 13, easy 4, medium 5, hard 4
# question_type: how_to 5, navigation 2, troubleshooting 2, comparison 2, constraint_rule 2
batch3_specs = [
    ("tch_txt_015", "teacher", "text_dominant", "easy", "how_to", ["ClassIn-Teacher-Handbook.pdf", 115, "Creating homework and assignment templates"],
     "Assignment creation", "How do you create an assignment in the system?", "Courses > Assignments > Create, set name, description, due date", "low"),
    ("tch_txt_016", "teacher", "text_dominant", "easy", "how_to", ["ClassIn-Teacher-Handbook.pdf", 140, "Setting up auto-grading for quizzes"],
     "Quiz auto-grading", "How do you enable automatic grading for quiz submissions?", "Quiz settings, enable auto-grade, configure point values", "low"),
    ("tch_txt_017", "teacher", "text_dominant", "easy", "navigation", ["ClassIn-Teacher-Handbook.pdf", 45, "Accessing uploaded learning materials"],
     "Resource library", "Where do you find and organize learning materials you've uploaded?", "Courses > Resources, organize by category, manage access", "low"),
    ("tch_txt_018", "teacher", "text_dominant", "easy", "navigation", ["ClassIn-Teacher-Handbook.pdf", 48, "Sending messages to individual students"],
     "Messaging students", "How do you send a direct message to a student from the system?", "Student profile > Message, or Messages tab, compose and send", "low"),
    ("tch_txt_019", "teacher", "text_dominant", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 125, "Creating group assignments for project work"],
     "Group work", "How do you set up a group assignment for collaboration?", "Assignment > group mode, assign teams, set collaboration rules", "low"),
    ("tch_txt_020", "teacher", "text_dominant", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 150, "Providing feedback on student work"],
     "Feedback system", "How do you leave detailed feedback on student assignments?", "Grading interface, add comment, highlight issues, save feedback", "low"),
    ("tch_txt_021", "teacher", "text_dominant", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 170, "Exporting class records and attendance"],
     "Data export", "How do you export student records and attendance data?", "Reports section, select data type, choose format (CSV/PDF), download", "low"),
    ("tch_txt_022", "teacher", "text_dominant", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 35, "Managing office hours and availability"],
     "Office hours", "How do you set and communicate your office hours to students?", "Profile settings, set availability window, students can book slots", "low"),
    ("tch_txt_023", "teacher", "text_dominant", "medium", "troubleshooting", ["ClassIn-Teacher-Handbook.pdf", 65, "Resolving student late submission requests"],
     "Late submission policy", "How do you handle student requests for deadline extension?", "Review request, adjust deadline, notify student, update records", "low"),
    ("tch_txt_024", "teacher", "text_dominant", "hard", "troubleshooting", ["ClassIn-Teacher-Handbook.pdf", 190, "Recovering lost class recording"],
     "Recording recovery", "What should you do if a lesson recording is missing or corrupted?", "Check storage, contact support, restore from backup if available", "low"),
    ("tch_txt_025", "teacher", "text_dominant", "hard", "comparison", ["ClassIn-Teacher-Handbook.pdf", 130, "Synchronous vs. asynchronous assignment"],
     "Assignment delivery mode", "When should you use live feedback vs. recorded submission review?", "Live for interactive, recorded for flexibility and student pace", "medium"),
    ("tch_txt_026", "teacher", "text_dominant", "hard", "comparison", ["ClassIn-Teacher-Handbook.pdf", 55, "Scheduling makeup lessons"],
     "Rescheduling lessons", "What is the best process to reschedule a cancelled class?", "Notify students early, offer alternative time, update calendar", "medium"),
    ("tch_txt_027", "teacher", "text_dominant", "hard", "constraint_rule", ["ClassIn-Teacher-Handbook.pdf", 165, "Student data privacy and FERPA compliance"],
     "Data privacy", "What data must be kept private for student records?", "Personal info, grades, contact details, only share with purpose", "low"),
]

# Batch 4: UIE_STUDENT_10
# Total 10, easy 2, medium 3, hard 5
# question_type: how_to 1, navigation 1, troubleshooting 2, comparison 0, constraint_rule 1, role_permission 2, state_recognition 3
batch4_specs = [
    ("stu_uie_001", "student", "ui_essential", "easy", "state_recognition", ["ClassIn-Student-Handbook.pdf", 72, "Connection status indicator showing online/offline"],
     "Connection status UI", "What visual indicator tells you that you are connected to the class?", "Green status dot or connected badge in top corner", "low"),
    ("stu_uie_002", "student", "ui_essential", "easy", "role_permission", ["ClassIn-Student-Handbook.pdf", 27, "Notifying teacher of technical issue button"],
     "Help signal control", "How do you alert the teacher that you have a technical problem?", "Raise hand button, click help icon, or send support message", "low"),
    ("stu_uie_003", "student", "ui_essential", "medium", "how_to", ["ClassIn-Student-Handbook.pdf", 68, "Adjust personal mic/camera settings mid-class"],
     "Audio/video adjustment", "How do you mute or unmute your microphone during class?", "Mic icon on toolbar, click to toggle, red X means muted", "low"),
    ("stu_uie_004", "student", "ui_essential", "medium", "navigation", ["ClassIn-Student-Handbook.pdf", 77, "Finding and opening shared materials during lesson"],
     "Resource access button", "Where do you click to access files shared by your teacher?", "Materials tab or dropdown menu, visible during live class", "low"),
    ("stu_uie_005", "student", "ui_essential", "medium", "troubleshooting", ["ClassIn-Student-Handbook.pdf", 73, "Checking if your video is broadcasting correctly"],
     "Video output check", "How can you see if your camera feed is visible to others?", "Self-preview window shows your video, others confirm in chat", "low"),
    ("stu_uie_006", "student", "ui_essential", "hard", "troubleshooting", ["ClassIn-Student-Handbook.pdf", 76, "Reconnecting after sudden network dropout"],
     "Reconnection flow", "What should you do if you get disconnected from a live class?", "Wait for auto-reconnect popup, click 'Rejoin', re-enter class", "low"),
    ("stu_uie_007", "student", "ui_essential", "hard", "constraint_rule", ["ClassIn-Student-Handbook.pdf", 29, "Restrictions when not granted permission"],
     "Permission limits UI", "What happens to your toolbar when teacher hasn't granted permission yet?", "Grey out drawing and interaction tools, only chat and raise hand work", "medium"),
    ("stu_uie_008", "student", "ui_essential", "hard", "state_recognition", ["ClassIn-Student-Handbook.pdf", 70, "Identifying shared whiteboard vs. teacher screen"],
     "Whiteboard recognition", "How do you tell if the teacher is sharing a whiteboard or presentation?", "Whiteboard shows drawing tools, presentation shows page controls", "medium"),
    ("stu_uie_009", "student", "ui_essential", "hard", "state_recognition", ["ClassIn-Student-Handbook.pdf", 75, "Recognition of 'on-stage' status when granted"],
     "On-stage indicator", "What visual clue shows you when you've been brought on-stage?", "Your video position changes to prominent area, spotlight effect", "medium"),
    ("stu_uie_010", "student", "ui_essential", "hard", "role_permission", ["ClassIn-Student-Handbook.pdf", 28, "Teacher permission grant notification"],
     "Permission notification", "How do you know when the teacher grants you drawing permission?", "Pop-up notification, disabled tools become enabled, UI refresh", "medium"),
]

# Batch 5: UIE_TEACHER_A_8
# Total 8, easy 2, medium 3, hard 3
# question_type: how_to 1, navigation 1, troubleshooting 1, comparison 1, constraint_rule 0, role_permission 2, state_recognition 2
batch5_specs = [
    ("tch_uie_001", "teacher", "ui_essential", "easy", "state_recognition", ["ClassIn-Teacher-Handbook.pdf", 150, "Live student participation counter"],
     "Attendance counter", "Where on the screen does the system show live attendance count?", "Top of class window, shows present/total student count", "low"),
    ("tch_uie_002", "teacher", "ui_essential", "easy", "role_permission", ["ClassIn-Teacher-Handbook.pdf", 158, "Button to grant student on-stage permission"],
     "Permission grant control", "How do you remotely grant a student permission to interact?", "Right-click student name, grant permission, or use permissions panel", "low"),
    ("tch_uie_003", "teacher", "ui_essential", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 162, "Adjusting shared screen region during presentation"],
     "Custom screen area", "How do you limit screen sharing to only part of your screen?", "Custom Area mode, draw region boundary, students see only that box", "low"),
    ("tch_uie_004", "teacher", "ui_essential", "medium", "navigation", ["ClassIn-Teacher-Handbook.pdf", 159, "Finding and clicking the Toolbox button"],
     "Toolbox access", "Where is the Toolbox button located and how do you open it?", "Right toolbar, briefcase icon, click to reveal tool options menu", "low"),
    ("tch_uie_005", "teacher", "ui_essential", "medium", "state_recognition", ["ClassIn-Teacher-Handbook.pdf", 161, "Indicator showing desktop sharing is active"],
     "Share active status", "How do you confirm that you are actively sharing your screen right now?", "Border highlight around shared area, status says 'Broadcasting'", "medium"),
    ("tch_uie_006", "teacher", "ui_essential", "hard", "troubleshooting", ["ClassIn-Teacher-Handbook.pdf", 165, "Stopping screen share without ending class"],
     "Stop sharing flow", "How do you stop sharing your screen but stay in class?", "Click stop/end sharing button, confirm, full screen hides", "low"),
    ("tch_uie_007", "teacher", "ui_essential", "hard", "comparison", ["ClassIn-Teacher-Handbook.pdf", 160, "Choosing Open File vs Desktop Sharing tool"],
     "Sharing mode choice", "When should you use Open File tool vs Desktop Sharing?", "Open File for specific document, Sharing for live task demo", "medium"),
    ("tch_uie_008", "teacher", "ui_essential", "hard", "state_recognition", ["ClassIn-Teacher-Handbook.pdf", 157, "Recording indicator during live session"],
     "Recording status", "What visual indicator shows that the lesson is being recorded?", "Red record dot, timer, or 'Recording' badge visible to teacher", "medium"),
]

# Batch 6: UIE_TEACHER_B_7
# Total 7, easy 2, medium 2, hard 3
# question_type: how_to 1, navigation 1, troubleshooting 1, comparison 0, constraint_rule 2, role_permission 1, state_recognition 1
batch6_specs = [
    ("tch_uie_009", "teacher", "ui_essential", "easy", "state_recognition", ["ClassIn-Teacher-Handbook.pdf", 163, "Chat message receive indicator"],
     "Message notification", "How do you see that a student has sent you a message?", "Chat tab shows unread count, message preview or notification badge", "low"),
    ("tch_uie_010", "teacher", "ui_essential", "easy", "role_permission", ["ClassIn-Teacher-Handbook.pdf", 158, "Raising hand request notification from student"],
     "Hand raise notification", "How are you notified when a student raises their hand?", "Alert popup, hand raise queue panel shows waiting students", "low"),
    ("tch_uie_011", "teacher", "ui_essential", "medium", "how_to", ["ClassIn-Teacher-Handbook.pdf", 169, "Using annotation tools to mark student work"],
     "Annotation markup", "How do you draw on student work to provide visual feedback?", "Select pen tool, choose color, draw on displayed student submission", "low"),
    ("tch_uie_012", "teacher", "ui_essential", "medium", "troubleshooting", ["ClassIn-Teacher-Handbook.pdf", 164, "Clearing chat when too many messages accumulate"],
     "Chat management", "How do you manage long message chains during class?", "Archive older messages, clear chat history, or use thread mode", "low"),
    ("tch_uie_013", "teacher", "ui_essential", "hard", "navigation", ["ClassIn-Teacher-Handbook.pdf", 168, "Accessing poll or survey tool from menu"],
     "Poll tool location", "Where do you find the poll feature if not on main toolbar?", "Toolbox menu > Interactive Tools > Polls, or search tools", "low"),
    ("tch_uie_014", "teacher", "ui_essential", "hard", "constraint_rule", ["ClassIn-Teacher-Handbook.pdf", 155, "Limitations on student tool access before permission"],
     "Permission toggle effect", "What happens to student toolbars when you revoke drawing permission?", "Disabled tools turn grey, students can only call and chat", "medium"),
    ("tch_uie_015", "teacher", "ui_essential", "hard", "constraint_rule", ["ClassIn-Teacher-Handbook.pdf", 166, "Maximum students able to be on-stage simultaneously"],
     "On-stage limit", "How many students can be on-stage drawing at the same time?", "Technical limit configurable, typically 4-6, rest in audience", "medium"),
]

# Combine all specs into blueprint
all_specs = batch1_specs + batch2_specs + batch3_specs + batch4_specs + batch5_specs + batch6_specs

for spec in all_specs:
    planned_id, role, context_type, difficulty, question_type, pdf_info_full, visible_anchor, category_desc, question_seed, reference_answer_seed, overlap_risk = spec
    
    source_pdf = pdf_info_full[0]
    source_pages = [pdf_info_full[1]]
    screenshot_candidate_desc = pdf_info_full[2]
    
    # Determine batch name
    if planned_id.startswith("stu_txt"):
        batch_name = "TD_STUDENT_18"
    elif planned_id.startswith("tch_txt_001") or planned_id.startswith("tch_txt_00"):
        batch_name = "TD_TEACHER_A_14" if int(planned_id[7:10]) <= 14 else "TD_TEACHER_B_13"
    elif planned_id.startswith("stu_uie"):
        batch_name = "UIE_STUDENT_10"
    elif planned_id.startswith("tch_uie"):
        if int(planned_id[7:10]) <= 8:
            batch_name = "UIE_TEACHER_A_8"
        else:
            batch_name = "UIE_TEACHER_B_7"
    else:
        batch_name = "UNKNOWN"
    
    blueprint_rows.append({
        'batch_name': batch_name,
        'planned_id': planned_id,
        'role': role,
        'context_type': context_type,
        'difficulty': difficulty,
        'question_type': question_type,
        'source_pdf': source_pdf,
        'source_pages': str(source_pages),
        'screenshot_candidate': screenshot_candidate_desc,
        'visible_anchor_summary': visible_anchor,
        'handbook_support_summary': category_desc,
        'why_context_fit': f"{context_type} question on {category_desc}",
        'overlap_risk_with_hybrid50': overlap_risk,
        'question_seed': question_seed,
        'reference_answer_seed': reference_answer_seed,
        'status': 'proposed'
    })

# Validation
print("REMAINING 70 BLUEPRINT VALIDATION")
print("=" * 80)

total = len(blueprint_rows)
print(f"\nTotal rows: {total}")
assert total == 70, f"Expected 70 rows, got {total}"

# Check quotas
from collections import Counter
context_counts = Counter(r['context_type'] for r in blueprint_rows)
print(f"\nContext types:")
for ctx in ['text_dominant', 'ui_essential']:
    count = context_counts[ctx]
    expected = 45 if ctx == 'text_dominant' else 25
    status = "✓" if count == expected else "✗"
    print(f"  {status} {ctx}: {count} (expected {expected})")

role_counts = Counter(r['role'] for r in blueprint_rows)
print(f"\nRole distribution:")
for role in ['student', 'teacher']:
    count = role_counts[role]
    expected = 28 if role == 'student' else 42
    status = "✓" if count == expected else "✗"
    print(f"  {status} {role}: {count} (expected {expected})")

difficulty_counts = Counter(r['difficulty'] for r in blueprint_rows)
print(f"\nDifficulty distribution:")
for diff in ['easy', 'medium', 'hard']:
    count = difficulty_counts[diff]
    expected = {'easy': 23, 'medium': 26, 'hard': 21}[diff]
    status = "✓" if count == expected else "✗"
    print(f"  {status} {diff}: {count} (expected {expected})")

qtype_counts = Counter(r['question_type'] for r in blueprint_rows)
print(f"\nQuestion type distribution:")
for qtype, count in sorted(qtype_counts.items()):
    print(f"  {qtype}: {count}")

# Check for dups
ids = [r['planned_id'] for r in blueprint_rows]
assert len(ids) == len(set(ids)), "Duplicate IDs found"
print(f"\nID uniqueness: ✓ All 70 IDs unique")

# Check batch assignment
batch_counts = Counter(r['batch_name'] for r in blueprint_rows)
print(f"\nBatch distribution:")
expected_batches = {
    'TD_STUDENT_18': 18,
    'TD_TEACHER_A_14': 14,
    'TD_TEACHER_B_13': 13,
    'UIE_STUDENT_10': 10,
    'UIE_TEACHER_A_8': 8,
    'UIE_TEACHER_B_7': 7
}
for batch, expected in sorted(expected_batches.items()):
    actual = batch_counts[batch]
    status = "✓" if actual == expected else "✗"
    print(f"  {status} {batch}: {actual} (expected {expected})")

print("\n" + "=" * 80)

# Write CSV
output_file = 'dataset/remaining70_master_blueprint.csv'
fieldnames = ['batch_name', 'planned_id', 'role', 'context_type', 'difficulty', 'question_type',
              'source_pdf', 'source_pages', 'screenshot_candidate', 'visible_anchor_summary',
              'handbook_support_summary', 'why_context_fit', 'overlap_risk_with_hybrid50',
              'question_seed', 'reference_answer_seed', 'status']

with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(blueprint_rows)

print(f"✓ Written {len(blueprint_rows)} blueprint rows to {output_file}")

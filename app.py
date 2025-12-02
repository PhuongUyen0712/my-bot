# ==============================================================================
# APP.PY - Trợ lý Hướng dẫn Tính năng Bài tập - ClassIn
# ==============================================================================
import os
import re
import io
import streamlit as st
import google.generativeai as genai
import chromadb
from sentence_transformers import SentenceTransformer
from PIL import Image
from dotenv import load_dotenv

# ==============================================================================
# PHẦN 1: CẤU HÌNH API KEY
# ==============================================================================
load_dotenv() 
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    st.error("Không tìm thấy GOOGLE_API_KEY. Vui lòng set biến môi trường.")
    st.stop()

genai.configure(api_key=GOOGLE_API_KEY)

# ==============================================================================
# PHẦN 2: TẢI MÔ HÌNH
# ==============================================================================
@st.cache_resource
def load_models():
    text_model = genai.GenerativeModel('gemini-2.5-flash')
    vision_model = text_model  # dùng chung flash model cho vision
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    return vision_model, text_model, embedding_model

vision_model, text_model, embedding_model = load_models()

# ==============================================================================
# PHẦN 3: THIẾT LẬP KNOWLEDGE BASE
# ==============================================================================
client = chromadb.Client()
collection = client.get_or_create_collection(name="classin_assignment_docs")

def setup_knowledge_base():
    doc_dir = "documents"
    if not os.path.exists(doc_dir):
        return False

    client.delete_collection(name="classin_assignment_docs")
    global collection
    collection = client.get_or_create_collection(name="classin_assignment_docs")

    for filename in os.listdir(doc_dir):
        if filename.endswith(".md"):
            filepath = os.path.join(doc_dir, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                full_content = f.read()

            # bỏ hình trong docs
            content_without_images = re.sub(r'!\[.*?\]\(.*?\)', '', full_content)
            chunks = content_without_images.split('\n# ')
            processed_chunks = []
            if chunks:
                processed_chunks.append(chunks[0])
                for chunk in chunks[1:]:
                    processed_chunks.append('# ' + chunk)

            chunk_id_counter = 0
            for chunk in processed_chunks:
                if len(chunk.strip()) > 100:
                    embedding = embedding_model.encode(chunk).tolist()
                    chunk_id = f"{filename}_chunk_{chunk_id_counter}"
                    collection.add(
                        embeddings=[embedding],
                        documents=[chunk],
                        ids=[chunk_id]
                    )
                    chunk_id_counter += 1
    return True

knowledge_base_ready = setup_knowledge_base()

# ==============================================================================
# PHẦN 4: HÀM HỖ TRỢ
# ==============================================================================
@st.cache_data(show_spinner="🤖 Đang phân tích ảnh...")
def get_image_description(image_bytes):
    # convert bytes → PIL → gửi cho model
    image = Image.open(io.BytesIO(image_bytes))
    prompt = "Phân tích giao diện người dùng (UI) này và mô tả chi tiết các thành phần, nút bấm, menu, văn bản hiển thị."
    response = vision_model.generate_content([prompt, image])
    return response.text

def retrieve_relevant_documents(query, n_results=3):
    query_embedding = embedding_model.encode(query).tolist()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    return results['documents'][0]

def generate_user_guide(user_question, image_bytes):
    image_description = get_image_description(image_bytes)
    augmented_query = f"Câu hỏi: {user_question}\nMô tả màn hình: {image_description}"
    relevant_docs = retrieve_relevant_documents(augmented_query)
    context_from_docs = "\n\n---\n\n".join(relevant_docs)

    final_prompt = f"""
    Bạn là trợ lý ảo chuyên về ứng dụng ClassIn.
    Hãy tạo hướng dẫn sử dụng chi tiết theo từng bước để trả lời câu hỏi của người dùng.

    **Câu hỏi người dùng:** {user_question}
    **Mô tả màn hình hiện tại:** {image_description}
    **Tài liệu tham khảo:** {context_from_docs}
    """

    response = text_model.generate_content(final_prompt)
    return response.text, image_description, context_from_docs

# ==============================================================================
# PHẦN 5: GIAO DIỆN STREAMLIT
# ==============================================================================
st.set_page_config(layout="wide", page_title="Trợ lý Hướng dẫn ClassIn")
st.title("🤖 Trợ lý Hướng dẫn Tính năng Bài tập - ClassIn")

if knowledge_base_ready:
    st.sidebar.success("✅ Knowledge base đã sẵn sàng")
else:
    st.sidebar.error("🚨 Knowledge base chưa được nạp")

col1, col2 = st.columns([0.4, 0.6])

with col1:
    st.header("Yêu cầu của bạn")
    sample_questions = [
        "Làm thế nào để dùng AI giúp tôi viết?",
        "Hướng dẫn cách cài đặt nâng cao cho bài tập.",
        "Làm sao để xem lại bài làm của học sinh?",
        "AI có thể giúp tôi chấm bài như thế nào?"
    ]
    user_question = st.selectbox("Chọn câu hỏi mẫu:", sample_questions, index=0)
    user_question_custom = st.text_input("Hoặc nhập câu hỏi của bạn:", "")
    if user_question_custom:
        user_question = user_question_custom

    uploaded_file = st.file_uploader("Tải ảnh màn hình", type=["png", "jpg", "jpeg"])
    image_bytes = None
    if uploaded_file:
        image_bytes = uploaded_file.getvalue()
        st.image(Image.open(io.BytesIO(image_bytes)), caption="Ảnh bạn đã tải", use_column_width=True)

with col2:
    st.header("Hướng dẫn từ AI")
    if st.button("🚀 Tạo Hướng dẫn", use_container_width=True):
        if image_bytes and user_question:
            with st.spinner("⏳ Đang xử lý..."):
                try:
                    guide, img_desc, docs = generate_user_guide(user_question, image_bytes)
                    st.subheader("✅ Hướng dẫn chi tiết")
                    st.markdown(guide)

                    with st.expander("🔍 Debug"):
                        st.text_area("Mô tả ảnh", img_desc, height=150)
                        st.text_area("Docs tham khảo", docs, height=200)
                except Exception as e:
                    st.error(f"Đã xảy ra lỗi: {e}")
        else:
            st.error("⚠️ Vui lòng nhập câu hỏi và tải ảnh.")

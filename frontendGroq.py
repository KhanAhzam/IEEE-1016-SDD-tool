import os
import time

import streamlit as st
from chunking import Chunking
from compat import SDDTOCComparator
from summarizerGroq import summarize_text
from data_to_vectorstore import multimodal_retriever
from generateGroq import run_generate, retrieve_existing_content
from helper_functions import create_new_file


st.set_page_config(page_title="IEEE 1016 Chatbot", layout="centered")                               # UI headers
st.title("🤖 IEEE 1016 Chatbot")
st.subheader("📁 Upload SDD File")


with st.sidebar:
    st.header("📂 Uploaded Files")
    upload_folder = "uploads"
    os.makedirs(upload_folder, exist_ok=True)

    uploaded_files = os.listdir(upload_folder)

    with st.container():
        if uploaded_files:
            for filename in uploaded_files:
                if filename.lower().endswith(".pdf"):
                    st.markdown(f"""
                        <div style="padding: 8px; margin-bottom: 5px; background-color: #f0f2f6; border-radius: 6px;">
                            📄 <strong>{filename}</strong>
                        </div>
                    """, unsafe_allow_html=True)
        else:
            st.write("No files uploaded yet.")



if "conversion_status" not in st.session_state:                                                     # Session state setup
    st.session_state.conversion_status = False
if "processing_started" not in st.session_state:
    st.session_state.processing_started = False
if "pdf_ready" not in st.session_state:
    st.session_state.pdf_ready = False
if "pdf_data" not in st.session_state:
    st.session_state.pdf_data = None
if "start_time" not in st.session_state:
    st.session_state.start_time = None

    

uploaded_file = st.file_uploader("Upload .pdf file only", type=["pdf"])                             # File Uploader

if uploaded_file is None:
    st.session_state.conversion_status = False
    st.session_state.processing_started = False
    st.session_state.pdf_ready = False
    st.session_state.pdf_data = None

if uploaded_file is None and st.session_state.get("conversion_status"):                             # Reset state if file is removed
    st.session_state.conversion_status = False
    st.session_state.processing_started = False

if uploaded_file:
    os.makedirs("uploads", exist_ok=True)                                                           # Save file to disk
    file_path = os.path.join("uploads", uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.read())
    
    if uploaded_file and not st.session_state.processing_started:
        if st.button("⚙️ Convert to IEEE 1016 Standard"):                                           # Button to trigger conversion

            st.session_state.start_time = time.time()

            st.session_state.processing_started = True
            st.session_state.conversion_status = True

            with st.spinner("🔍 Step 1: Extracting document content..."):                           # Step 1 --------- Chunking
                chunker = Chunking(file_path)
                chunker.extract_elements()
                section_chunks = chunker.section_chunking()

                text_chunks = [chunk.content for chunk in section_chunks]

                tables = chunker.extract_tables()
                images = chunker.extract_images()

            with st.spinner("🧠 Step 2: Summarizing sections..."):                                   # Step 2 --------- Summarization
                text_summaries = summarize_text(section_chunks)
                image_summaries = []
                table_summaries = []
                # table_summaries = summarize_table(tables)
                # image_summaries = summarize_image(images)

            with st.spinner("🔎 Step 3: Building retrieval system..."):                              # Step 3 ----------- Retriever
                retriever = multimodal_retriever(
                    texts=text_chunks,
                    text_summaries=text_summaries,
                    tables=tables,
                    table_summaries=table_summaries,
                    images=images,
                    image_summaries=image_summaries
                )

            with st.spinner("📑 Step 4: Comparing TOC with IEEE 1016..."):                           # Step 4 ---------- Compare Table of Content with IEEE 1016
                comparator = SDDTOCComparator(file_path)
                comparison_result = comparator.compare_and_report()
                headings = comparison_result["missing_in_pdf"]
                sections = comparison_result["chromadb_sections"]

            with st.spinner("🛠️ Step 5: Generating missing content..."):                             # Step 5 ------------- Generate missing content
                generated_text = run_generate(retriever, headings)
                existing_content = retrieve_existing_content(retriever, sections, headings)

            with st.spinner("📄 Step 6: Creating final PDF..."):                                     # Step 6 -------------- Creating the PDF
                pdf_buffer = create_new_file(
                    sections = sections,
                    generated_text = generated_text,
                    existing_content = existing_content,
                    tables = tables,
                    images = images
                )

            st.session_state.pdf_ready = True
            st.session_state.pdf_data = pdf_buffer

            elapsed_time = time.time() - st.session_state.start_time
            elapsed_minutes = elapsed_time / 60
            st.success(f"✅ IEEE 1016-compliant document generated in {elapsed_minutes:.2f} minutes!")                                  # Success message
            
        if st.session_state.get("pdf_ready"):                                                          # Step 7 ------------- Download button
            st.download_button(
                label="📥 Download IEEE 1016-Compliant PDF",
                data=pdf_buffer,
                file_name="Final_SDD_IEEE1016.pdf",
                mime="application/pdf"
            )

elif st.session_state.conversion_status:                                                               # Conversion feedback
    st.info("Upload a file to begin.")
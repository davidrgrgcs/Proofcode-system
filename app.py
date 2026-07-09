import streamlit as st
import json
import os
import numpy as np
import cv2
from PIL import Image
import imagehash
import hashlib
import time
import uuid

# ------------------- PAGE CONFIG -------------------
st.set_page_config(
    page_title="Proofcode System",
    layout="wide",
)

# ------------------- UI STYLE -------------------
st.markdown("""
<style>
    html, body, .main, .stApp {
        background-color: #ffffff !important;
        color: #111111 !important;
    }
    .block-container {
        padding-top: 2rem;
        max-width: 1000px;
        margin: auto;
    }
    .section-title {
        font-size: 20px;
        font-weight: 600;
        margin-bottom: 18px;
        color: #222222 !important;
    }
    .stButton>button {
        border-radius: 10px;
        height: 42px;
        font-weight: 500;
        background-color: #3b82f6;
        color: white !important;
    }
    .stButton>button:hover {
        background-color: #2563eb;
    }
    .caption-text {
        font-size: 13px;
        color: #666666 !important;
    }
</style>
""", unsafe_allow_html=True)

# ------------------- TITLE -------------------
st.markdown("<h1 style='font-size:32px; font-weight:700;'>Proofcode System</h1>", unsafe_allow_html=True)
st.markdown("<p style='color:#666; margin-bottom:30px;'>Designed by Define New Generation</p>", unsafe_allow_html=True)

# ------------------- DATABASE -------------------
DB_FILE = "media_auth_db.json"

if not os.path.exists(DB_FILE):
    with open(DB_FILE, "w") as f:
        json.dump({}, f)

def load_db():
    with open(DB_FILE, "r") as f:
        return json.load(f)

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=4)

def delete_record(proof):
    db = load_db()
    if proof in db:
        del db[proof]
        save_db(db)

# ------------------- PROOF GENERATION -------------------
def generate_proof(img):
    # 只靠图片内容生成固定编码，永远不变
    hash_val = str(imagehash.phash(img.convert("RGB")))
    proof_code = hashlib.sha256(hash_val.encode()).hexdigest()
    return {
        "proof": proof_code,
        "hash": hash_val,
        "timestamp": "",
        "id": ""
    }

# ------------------- SIGNAL SCORE -------------------
def analyze_signal(img):
    gray = np.array(img.convert("L"))
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    return np.var(laplacian)

# ------------------- VIDEO PROCESSING -------------------
def extract_video_frames(video_path, sample_frame=10, max_frames=3):
    cap = cv2.VideoCapture(video_path)
    frames = []
    count = 0
    while cap.isOpened() and len(frames) < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        if count % sample_frame == 0:
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            frames.append(img)
        count += 1
    cap.release()
    return frames

def generate_video_proof(video_path):
    frames = extract_video_frames(video_path)
    if not frames:
        return None
    return generate_proof(frames[0])

def analyze_video_signal(video_path):
    frames = extract_video_frames(video_path)
    if not frames:
        return 0
    signals = [analyze_signal(f) for f in frames]
    return np.mean(signals)

# ------------------- TABS -------------------
tab1, tab2, tab3 = st.tabs([
    "Generate Proof",
    "Verify Media",
    "Database"
])

# ------------------- GENERATE -------------------
with tab1:
    st.markdown('<p class="section-title">Generate ProofCode</p>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Upload image or video", type=["jpg","png","jpeg","mp4","mov"])

    if uploaded:
        fname = uploaded.name
        is_video = fname.lower().endswith(("mp4","mov"))

        if is_video:
            st.video(uploaded)
            with open("temp_video.mp4", "wb") as f:
                f.write(uploaded.read())

            signal_score = analyze_video_signal("temp_video.mp4")
            st.markdown(f'<p class="caption-text">Signal Score: {round(signal_score,2)}</p>', unsafe_allow_html=True)

            proof_info = generate_video_proof("temp_video.mp4")
            if proof_info:
                proof = proof_info['proof']
                st.success("✅ Media ready — ProofCode generated")
                st.code(proof)

                if st.button("Save Video Proof"):
                    db = load_db()
                    db[proof] = {
                        "hash": proof_info['hash'],
                        "timestamp": proof_info['timestamp'],
                        "filename": fname,
                        "type": "video"
                    }
                    save_db(db)
                    st.info("Saved successfully")
            else:
                st.error("❌ Video processing error")

        else:
            img = Image.open(uploaded)
            st.image(img, width=500)
            signal_score = analyze_signal(img)
            st.markdown(f'<p class="caption-text">Signal Score: {round(signal_score,2)}</p>', unsafe_allow_html=True)

            proof_info = generate_proof(img)
            proof = proof_info['proof']
            st.success("✅ Media ready — ProofCode generated")
            st.code(proof)

            if st.button("Save Image Proof"):
                db = load_db()
                db[proof] = {
                    "hash": proof_info['hash'],
                    "timestamp": proof_info['timestamp'],
                    "filename": fname,
                    "type": "image"
                }
                save_db(db)
                st.info("Saved successfully")

# ------------------- VERIFY -------------------
with tab2:
    st.markdown('<p class="section-title">Verify Media</p>', unsafe_allow_html=True)
    file = st.file_uploader("Upload file to verify", type=["jpg","png","jpeg","mp4","mov"])
    code_input = st.text_input("Enter ProofCode")

    if st.button("Start Verification") and file and code_input:
        db = load_db()
        if code_input not in db:
            st.error("🔴 ProofCode not found in database")
        else:
            is_video = file.name.lower().endswith(("mp4","mov"))
            if is_video:
                with open("temp_verify.mp4","wb") as f:
                    f.write(file.read())
                proof_info = generate_video_proof("temp_verify.mp4")
                signal_score = analyze_video_signal("temp_verify.mp4")
                st.markdown(f'<p class="caption-text">Signal Score: {round(signal_score,2)}</p>', unsafe_allow_html=True)
            else:
                img = Image.open(file)
                proof_info = generate_proof(img)
                signal_score = analyze_signal(img)
                st.markdown(f'<p class="caption-text">Signal Score: {round(signal_score,2)}</p>', unsafe_allow_html=True)

            db_record = db[code_input]
            if proof_info['hash'] == db_record['hash']:
                st.success("🟢 Authentic: content matches registered media")
            else:
                st.warning("🟡 AI-generated/suspected tampering: content differs from registered media")

# ------------------- DATABASE -------------------
with tab3:
    st.markdown('<p class="section-title">Database</p>', unsafe_allow_html=True)
    data = load_db()
    if not data:
        st.info("No records yet")
    else:
        for proof, info in list(data.items()):
            c1, c2, c3, c4 = st.columns([4,1,1,1])
            c1.code(proof)
            c2.write(info['type'])
            c3.write(info['filename'])
            if c4.button("Delete", key=proof):
                delete_record(proof)
                st.rerun()
        st.json(data)

import streamlit as st
import pandas as pd
import random
from datetime import datetime
from collections import defaultdict

# =====================================================
# 1. CẤU HÌNH GIAO DIỆN
# =====================================================

st.set_page_config(
    page_title="English Grammar Assessment",
    page_icon="📚",
    layout="wide"
)

st.title("📚 ENGLISH GRAMMAR ASSESSMENT")
st.caption("Hệ thống kiểm tra và đánh giá ngữ pháp tiếng Anh từ A2 đến C1")

st.markdown("""
Ứng dụng giúp bạn kiểm tra kiến thức ngữ pháp, phát hiện lỗ hổng
và xác định những nội dung cần cải thiện.
""")

# =====================================================
# 2. NGÂN HÀNG CÂU HỎI
# =====================================================

def q(level, topic, question, options, answer, explanation, structure, example, note):
    return {
        "level": level,
        "topic": topic,
        "question": question,
        "options": options,
        "answer": answer,
        "explanation": explanation,
        "structure": structure,
        "example": example,
        "note": note
    }


QUESTIONS = [

    # ================= A2 =================

    q("A2", "Present Simple",
      "She _____ to work every morning.",
      ["go", "goes", "going", "gone"], 1,
      "Chủ ngữ She là ngôi thứ ba số ít nên động từ thêm -s/-es.",
      "S + V(s/es)",
      "She goes to work every morning.",
      "Dùng Present Simple để diễn tả thói quen và sự thật."),

    q("A2", "Present Continuous",
      "Look! The children _____ in the garden.",
      ["play", "plays", "are playing", "played"], 2,
      "Look! cho thấy hành động đang diễn ra tại thời điểm nói.",
      "S + am/is/are + V-ing",
      "The children are playing in the garden.",
      "Thường dùng với now, at the moment, Look!, Listen!."),

    q("A2", "Past Simple",
      "We _____ to Da Lat last summer.",
      ["go", "went", "have gone", "going"], 1,
      "Last summer là dấu hiệu của quá khứ đơn. Go có dạng quá khứ là went.",
      "S + V2/ed",
      "We went to Da Lat last summer.",
      "Dùng khi hành động đã kết thúc tại thời điểm xác định trong quá khứ."),

    q("A2", "Articles",
      "My father is _____ engineer.",
      ["a", "an", "the", "no article"], 1,
      "Engineer bắt đầu bằng âm nguyên âm nên sử dụng an.",
      "an + danh từ đếm được số ít bắt đầu bằng âm nguyên âm",
      "My father is an engineer.",
      "Chọn a/an theo âm đầu, không chỉ theo chữ cái."),

    q("A2", "Comparisons",
      "This exercise is _____ than the previous one.",
      ["easy", "easier", "easiest", "more easy"], 1,
      "Easy là tính từ ngắn kết thúc bằng phụ âm + y, đổi y thành i rồi thêm -er.",
      "S + be + adjective-er + than",
      "This exercise is easier than the previous one.",
      "Tính từ dài thường dùng more + adjective."),

    q("A2", "Modal Verbs",
      "You _____ wear a seat belt when driving.",
      ["should", "might", "would", "could"], 0,
      "Should diễn tả lời khuyên hoặc điều nên làm.",
      "S + should + V nguyên mẫu",
      "You should wear a seat belt.",
      "Sau modal verb luôn dùng động từ nguyên mẫu không to."),

    # ================= B1 =================

    q("B1", "Present Perfect",
      "I _____ this film three times.",
      ["see", "saw", "have seen", "am seeing"], 2,
      "Diễn tả trải nghiệm tính đến hiện tại, không nhấn mạnh thời điểm cụ thể.",
      "S + have/has + V3/ed",
      "I have seen this film three times.",
      "Thường đi với ever, never, already, yet, several times."),

    q("B1", "Past Continuous",
      "I _____ dinner when the phone rang.",
      ["cooked", "was cooking", "have cooked", "am cooking"], 1,
      "Hành động đang diễn ra trong quá khứ thì một hành động khác xen vào.",
      "S + was/were + V-ing when + S + V2",
      "I was cooking when the phone rang.",
      "Past Continuous thường kết hợp Past Simple."),

    q("B1", "Passive Voice",
      "The new bridge _____ last year.",
      ["built", "was built", "is building", "has building"], 1,
      "Cây cầu là đối tượng chịu tác động và last year chỉ quá khứ.",
      "S + was/were + V3/ed",
      "The bridge was built last year.",
      "Câu bị động tập trung vào đối tượng nhận hành động."),

    q("B1", "First Conditional",
      "If it rains tomorrow, we _____ at home.",
      ["stay", "stayed", "will stay", "would stay"], 2,
      "Câu điều kiện loại 1 diễn tả tình huống có thể xảy ra trong tương lai.",
      "If + Present Simple, S + will + V",
      "If it rains, we will stay at home.",
      "Không dùng will trong mệnh đề If thông thường."),

    q("B1", "Reported Speech",
      "She said, 'I am tired.' → She said that she _____ tired.",
      ["is", "was", "has been", "will be"], 1,
      "Khi tường thuật động từ lùi thì từ am thành was trong ngữ cảnh quá khứ.",
      "Present Simple/Continuous → Past tương ứng",
      "She said that she was tired.",
      "Cần chú ý thời gian, đại từ và từ chỉ nơi chốn khi chuyển câu."),

    q("B1", "Relative Clauses",
      "The woman _____ lives next door is a doctor.",
      ["which", "whose", "who", "where"], 2,
      "Who thay thế cho danh từ chỉ người và làm chủ ngữ trong mệnh đề quan hệ.",
      "Person + who + verb",
      "The woman who lives next door is a doctor.",
      "Which thường thay thế vật; where thay thế địa điểm."),

    # ================= B2 =================

    q("B2", "Second Conditional",
      "If I _____ more free time, I would learn another language.",
      ["have", "had", "will have", "am having"], 1,
      "Câu điều kiện loại 2 diễn tả tình huống giả định hoặc khó xảy ra ở hiện tại.",
      "If + Past Simple, S + would + V",
      "If I had more time, I would travel.",
      "Were có thể dùng thay was trong cấu trúc giả định trang trọng."),

    q("B2", "Third Conditional",
      "If they had left earlier, they _____ the train.",
      ["would catch", "will catch", "would have caught", "caught"], 2,
      "Giả định trái với sự thật trong quá khứ.",
      "If + had + V3, S + would have + V3",
      "If they had left earlier, they would have caught the train.",
      "Không dùng cấu trúc này để nói về khả năng thực tế ở hiện tại."),

    q("B2", "Gerund and Infinitive",
      "She suggested _____ a different approach.",
      ["to try", "try", "trying", "tried"], 2,
      "Suggest thường đi với V-ing khi đề xuất một hành động.",
      "Suggest + V-ing",
      "She suggested trying a different approach.",
      "Phân biệt suggest doing something và suggest that someone do something."),

    q("B2", "Causative Form",
      "I had my car _____ yesterday.",
      ["repair", "repaired", "repairing", "to repair"], 1,
      "Cấu trúc have something done diễn tả việc nhờ hoặc thuê người khác làm.",
      "Have + object + V3/ed",
      "I had my car repaired.",
      "Không nhầm với have someone do something."),

    q("B2", "Mixed Conditionals",
      "If I had studied medicine, I _____ a doctor now.",
      ["will be", "would be", "would have been", "am"], 1,
      "Điều kiện quá khứ ảnh hưởng đến kết quả ở hiện tại.",
      "If + had + V3, S + would + V",
      "If I had studied medicine, I would be a doctor now.",
      "Nhận diện mốc thời gian của điều kiện và kết quả."),

    q("B2", "Concession",
      "_____ the heavy rain, the event continued.",
      ["Although", "Despite", "Because", "However"], 1,
      "Despite đi với danh từ hoặc cụm danh từ, không trực tiếp đi với mệnh đề.",
      "Despite + noun/V-ing",
      "Despite the rain, we continued.",
      "Although + S + V; Despite + noun/V-ing."),

    # ================= C1 =================

    q("C1", "Inversion",
      "Rarely _____ such an impressive performance.",
      ["I have seen", "have I seen", "I saw", "did I have seen"], 1,
      "Rarely đứng đầu câu mang nghĩa phủ định nên cần đảo trợ động từ lên trước chủ ngữ.",
      "Rarely + auxiliary + S + V",
      "Rarely have I seen such an impressive performance.",
      "Các từ thường gặp: rarely, seldom, never, hardly, scarcely."),

    q("C1", "Subjunctive",
      "The manager insisted that every employee _____ the form.",
      ["submits", "submitted", "submit", "submitting"], 2,
      "Trong cấu trúc giả định sau insist that, động từ dùng dạng nguyên mẫu.",
      "Insist/recommend/suggest + that + S + V nguyên mẫu",
      "The manager insisted that everyone submit the form.",
      "Cấu trúc này thường xuất hiện trong văn phong trang trọng."),

    q("C1", "Reduced Relative Clauses",
      "The documents _____ yesterday are on the desk.",
      ["signing", "signed", "were signed", "sign"], 1,
      "Documents là đối tượng được ký nên dùng phân từ quá khứ để rút gọn mệnh đề bị động.",
      "Noun + V3/ed",
      "The documents signed yesterday are on the desk.",
      "Phân biệt V-ing chủ động và V3/ed bị động."),

    q("C1", "Cleft Sentences",
      "It was John _____ solved the problem.",
      ["which", "whose", "who", "where"], 2,
      "Cấu trúc It was ... who dùng để nhấn mạnh người thực hiện hành động.",
      "It is/was + phần nhấn mạnh + who/that + clause",
      "It was John who solved the problem.",
      "That thường dùng để nhấn mạnh vật hoặc sự việc."),

    q("C1", "Modal Perfect",
      "You _____ told me earlier. I could have helped.",
      ["should have", "must", "can", "will have"], 0,
      "Should have + V3 diễn tả điều đáng lẽ nên làm nhưng đã không làm.",
      "Should have + V3",
      "You should have told me earlier.",
      "Phân biệt should have, must have, might have và could have."),

    q("C1", "Advanced Linking",
      "The project was expensive; _____, it delivered excellent results.",
      ["nevertheless", "because", "despite", "although"], 0,
      "Nevertheless là trạng từ liên kết diễn tả sự tương phản giữa hai ý.",
      "Clause; nevertheless, clause",
      "The project was expensive; nevertheless, it succeeded.",
      "Không sử dụng nevertheless như một giới từ.")
]


# =====================================================
# 3. KHỞI TẠO SESSION
# =====================================================

if "quiz_questions" not in st.session_state:
    st.session_state.quiz_questions = []

if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False

if "quiz_history" not in st.session_state:
    st.session_state.quiz_history = []

if "quiz_mode" not in st.session_state:
    st.session_state.quiz_mode = "Tổng hợp A2–C1"


# =====================================================
# 4. CHỌN HÌNH THỨC KIỂM TRA
# =====================================================

st.sidebar.header("⚙️ Thiết lập bài kiểm tra")

mode = st.sidebar.selectbox(
    "Chọn cấp độ",
    ["Tổng hợp A2–C1", "A2", "B1", "B2", "C1"]
)

number = st.sidebar.selectbox(
    "Số lượng câu hỏi",
    [10, 15, 20, 24],
    index=2
)

if mode == "Tổng hợp A2–C1":
    st.sidebar.info(
        "Bài kiểm tra tổng hợp sẽ lấy câu hỏi từ cả bốn cấp độ."
    )
else:
    st.sidebar.info(f"Bạn đang chọn cấp độ {mode}.")

st.sidebar.markdown("---")
st.sidebar.markdown("### 📌 Hướng dẫn")
st.sidebar.write("""
1. Chọn cấp độ và số câu hỏi.
2. Nhấn Bắt đầu kiểm tra.
3. Chọn đáp án cho từng câu.
4. Nhấn Nộp bài.
5. Xem phân tích kết quả và kiến thức cần ôn tập.
""")


# =====================================================
# 5. TẠO ĐỀ THI
# =====================================================

def create_exam(mode, number):
    if mode == "Tổng hợp A2–C1":
        selected = []

        # Lấy câu hỏi cân bằng từ các cấp độ
        levels = ["A2", "B1", "B2", "C1"]
        per_level = number // 4
        remainder = number % 4

        for i, level in enumerate(levels):
            pool = [x for x in QUESTIONS if x["level"] == level]
            amount = per_level + (1 if i < remainder else 0)
            selected.extend(random.sample(pool, min(amount, len(pool))))

    else:
        pool = [x for x in QUESTIONS if x["level"] == mode]
        selected = random.sample(pool, min(number, len(pool)))

    random.shuffle(selected)
    return selected


# =====================================================
# 6. BẮT ĐẦU BÀI KIỂM TRA
# =====================================================

if st.button("🚀 BẮT ĐẦU KIỂM TRA", type="primary", use_container_width=True):

    st.session_state.quiz_questions = create_exam(mode, number)
    st.session_state.quiz_submitted = False
    st.session_state.quiz_mode = mode

    for key in list(st.session_state.keys()):
        if key.startswith("answer_"):
            del st.session_state[key]

    st.rerun()


# =====================================================
# 7. HIỂN THỊ CÂU HỎI
# =====================================================

if st.session_state.quiz_questions and not st.session_state.quiz_submitted:

    questions = st.session_state.quiz_questions

    st.markdown("---")
    st.subheader("📝 BÀI KIỂM TRA NGỮ PHÁP")

    st.write(f"Chế độ: **{st.session_state.quiz_mode}**")
    st.write(f"Số lượng câu hỏi: **{len(questions)}**")

    with st.form("grammar_exam"):

        for i, item in enumerate(questions):

            st.markdown(f"### Câu {i + 1}")
            st.caption(
                f"Cấp độ: {item['level']} | Chủ đề: {item['topic']}"
            )

            st.write(item["question"])

            st.radio(
                "Chọn đáp án:",
                item["options"],
                index=None,
                key=f"answer_{i}"
            )

            st.divider()

        submitted = st.form_submit_button(
            "📊 NỘP BÀI VÀ XEM KẾT QUẢ",
            type="primary",
            use_container_width=True
        )

    if submitted:

        missing = [
            i + 1 for i in range(len(questions))
            if st.session_state.get(f"answer_{i}") is None
        ]

        if missing:
            st.warning(
                "Bạn chưa hoàn thành các câu: "
                + ", ".join(map(str, missing))
            )
        else:
            st.session_state.quiz_submitted = True
            st.rerun()


# =====================================================
# 8. CHẤM ĐIỂM VÀ PHÂN TÍCH
# =====================================================

if st.session_state.quiz_questions and st.session_state.quiz_submitted:

    questions = st.session_state.quiz_questions

    results = []
    correct_count = 0

    topic_total = defaultdict(int)
    topic_correct = defaultdict(int)

    level_total = defaultdict(int)
    level_correct = defaultdict(int)

    for i, item in enumerate(questions):

        user_answer = st.session_state.get(f"answer_{i}")
        correct_answer = item["options"][item["answer"]]

        is_correct = user_answer == correct_answer

        if is_correct:
            correct_count += 1
            topic_correct[item["topic"]] += 1
            level_correct[item["level"]] += 1

        topic_total[item["topic"]] += 1
        level_total[item["level"]] += 1

        results.append({
            "Câu": i + 1,
            "Cấp độ": item["level"],
            "Chủ đề": item["topic"],
            "Đáp án của bạn": user_answer,
            "Đáp án đúng": correct_answer,
            "Kết quả": "Đúng" if is_correct else "Sai"
        })

    total = len(questions)
    score = correct_count / total * 100

    st.markdown("---")
    st.title("📊 KẾT QUẢ KIỂM TRA")

    col1, col2, col3 = st.columns(3)

    col1.metric("Số câu đúng", f"{correct_count}/{total}")
    col2.metric("Điểm số", f"{score:.1f}%")
    col3.metric("Số câu sai", total - correct_count)

    st.progress(score / 100)

    # Đánh giá kết quả
    st.subheader("🎯 Đánh giá năng lực")

    if score >= 90:
        st.success("Kết quả rất tốt! Bạn có khả năng vận dụng ngữ pháp khá vững.")
    elif score >= 75:
        st.success("Bạn nắm được phần lớn kiến thức. Cần tiếp tục luyện tập các cấu trúc nâng cao.")
    elif score >= 60:
        st.warning("Bạn đã có nền tảng nhưng vẫn còn một số lỗ hổng ngữ pháp.")
    elif score >= 40:
        st.warning("Bạn cần ôn tập lại các kiến thức nền tảng và luyện tập thường xuyên.")
    else:
        st.error("Bạn nên bắt đầu củng cố ngữ pháp cơ bản trước khi chuyển lên cấp độ cao hơn.")

    # Phân tích từng cấp độ
    st.subheader("📈 Kết quả theo cấp độ CEFR")

    level_rows = []

    for level in ["A2", "B1", "B2", "C1"]:
        if level_total[level] > 0:
            pct = level_correct[level] / level_total[level] * 100

            if pct >= 80:
                assessment = "Vững"
            elif pct >= 60:
                assessment = "Đạt"
            else:
                assessment = "Cần ôn tập"

            level_rows.append({
                "Cấp độ": level,
                "Số câu": level_total[level],
                "Đúng": level_correct[level],
                "Tỷ lệ": f"{pct:.1f}%",
                "Đánh giá": assessment
            })

    st.dataframe(
        pd.DataFrame(level_rows),
        use_container_width=True,
        hide_index=True
    )

    # Phân tích chủ đề
    st.subheader("📚 Phân tích kiến thức theo chủ đề")

    topic_rows = []

    for topic, amount in topic_total.items():
        right = topic_correct[topic]
        pct = right / amount * 100

        topic_rows.append({
            "Chủ đề": topic,
            "Số câu": amount,
            "Đúng": right,
            "Tỷ lệ chính xác": round(pct, 1),
            "Đánh giá": "Tốt" if pct >= 80 else (
                "Trung bình" if pct >= 60 else "Yếu"
            )
        })

    topic_df = pd.DataFrame(topic_rows).sort_values(
        "Tỷ lệ chính xác"
    )

    st.dataframe(
        topic_df,
        use_container_width=True,
        hide_index=True
    )

    st.bar_chart(
        topic_df.set_index("Chủ đề")["Tỷ lệ chính xác"]
    )

    # Gợi ý học tập
    st.subheader("💡 Lộ trình ôn tập đề xuất")

    weak_topics = topic_df[
        topic_df["Tỷ lệ chính xác"] < 60
    ]["Chủ đề"].tolist()

    medium_topics = topic_df[
        (topic_df["Tỷ lệ chính xác"] >= 60) &
        (topic_df["Tỷ lệ chính xác"] < 80)
    ]["Chủ đề"].tolist()

    if weak_topics:
        st.error("Ưu tiên ôn tập:")
        for topic in weak_topics:
            st.write(f"- {topic}")

    if medium_topics:
        st.warning("Cần luyện tập thêm:")
        for topic in medium_topics:
            st.write(f"- {topic}")

    if not weak_topics and not medium_topics:
        st.success("Không có chủ đề nào dưới 80% trong bài kiểm tra này.")

    # Phân tích từng câu
    st.markdown("---")
    st.subheader("🔍 PHÂN TÍCH CHI TIẾT TỪNG CÂU")

    for i, item in enumerate(questions):

        user_answer = st.session_state.get(f"answer_{i}")
        correct_answer = item["options"][item["answer"]]

        is_correct = user_answer == correct_answer

        with st.expander(
            f"Câu {i + 1}: {'✅ Đúng' if is_correct else '❌ Sai'} – {item['topic']}"
        ):

            st.write("**Câu hỏi:**")
            st.write(item["question"])

            st.write(f"**Đáp án của bạn:** {user_answer}")
            st.write(f"**Đáp án chính xác:** {correct_answer}")

            if is_correct:
                st.success("Bạn đã trả lời đúng.")
            else:
                st.error("Bạn cần xem lại kiến thức này.")

            st.markdown("**Giải thích ngữ pháp:**")
            st.write(item["explanation"])

            st.markdown("**Cấu trúc cần nhớ:**")
            st.code(item["structure"])

            st.markdown("**Ví dụ minh họa:**")
            st.info(item["example"])

            st.markdown("**Lưu ý khi sử dụng:**")
            st.write(item["note"])

    # Lưu lịch sử trong phiên
    st.session_state.quiz_history.append({
        "Thời gian": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "Chế độ": st.session_state.quiz_mode,
        "Số câu": total,
        "Số câu đúng": correct_count,
        "Điểm": round(score, 1)
    })

    # Tải kết quả
    st.markdown("---")
    st.subheader("📥 Xuất kết quả")

    result_df = pd.DataFrame(results)

    csv_data = result_df.to_csv(
        index=False,
        encoding="utf-8-sig"
    )

    st.download_button(
        "Tải kết quả kiểm tra CSV",
        data=csv_data,
        file_name="ket_qua_kiem_tra_ngu_phap.csv",
        mime="text/csv",
        use_container_width=True
    )

    # Kiểm tra lại
    if st.button("🔄 LÀM BÀI KIỂM TRA MỚI", use_container_width=True):
        st.session_state.quiz_questions = []
        st.session_state.quiz_submitted = False
        for key in list(st.session_state.keys()):
            if key.startswith("answer_"):
                del st.session_state[key]
        st.rerun()


# =====================================================
# 9. LỊCH SỬ KIỂM TRA
# =====================================================

st.markdown("---")
st.subheader("📖 LỊCH SỬ KIỂM TRA TRONG PHIÊN")

if st.session_state.quiz_history:

    history_df = pd.DataFrame(st.session_state.quiz_history)

    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Tải lịch sử kiểm tra",
        data=history_df.to_csv(
            index=False,
            encoding="utf-8-sig"
        ),
        file_name="lich_su_kiem_tra.csv",
        mime="text/csv"
    )

else:
    st.info("Bạn chưa có kết quả kiểm tra nào trong phiên này.")


# =====================================================
# 10. THÔNG TIN ỨNG DỤNG
# =====================================================

st.markdown("---")

st.caption("""
ENGLISH GRAMMAR ASSESSMENT
Phiên bản 1.0 – Kiểm tra ngữ pháp từ A2 đến C1.

Lưu ý: Kết quả là đánh giá tham khảo dựa trên ngân hàng câu hỏi
hiện có, không thay thế bài thi chứng chỉ CEFR chính thức.
""")

